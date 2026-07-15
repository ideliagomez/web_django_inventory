import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Q, Max  
from django.utils import timezone
from django.urls import reverse
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from .models import *
from .forms import *
from .utils import get_inventory_data, get_inventory_statistics
from django.db.models import Sum, F, DecimalField
from django.db.models.functions import TruncDate, Cast
from decimal import Decimal
from django.contrib.auth.models import User
from django.http import HttpResponse  

# -------------------- Demo User -------------------- #
def login_demo(request):
    try:
        user = User.objects.get(username='demo')
    except User.DoesNotExist:
        return HttpResponse("""
        <h1>Error: Demo user not configured</h1>
        <p>The user 'demo' does not exist in the database.</p>
        <p>Contact the administrator or create the user manually:</p>
        """, status=500)
    
    login(request, user)
    return redirect('dashboard')

# -------------------- Pagination and Filtering -------------------- #
def paginate_queryset(request, queryset, default_rows=10):
    search_query = request.GET.get('search', '')
    rows_per_page = request.GET.get('rows', default_rows)
    
    try:
        rows_per_page = int(rows_per_page)
    except ValueError:
        rows_per_page = default_rows

    paginator = Paginator(queryset, rows_per_page)
    page_number = request.GET.get('page')
    
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'rows_per_page': rows_per_page,
        'row_options': [5, 10, 25, 50],
    }
    
    return context

# -------------------- Registration and Dashboard -------------------- #
def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})

@login_required
def dashboard(request):
    total_products = Product.objects.count()
    total_clients = Client.objects.count()
    total_suppliers = Supplier.objects.count()
    
    month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Monthly purchases calculation
    monthly_purchases = Purchase.objects.filter(date__gte=month_start).aggregate(
        total=Sum('total_cost'), quantity=Sum('quantity')
    )
    
    # Monthly sales calculation 
    monthly_sales = Sale.objects.filter(creation_date__gte=month_start).aggregate(
        total=Sum('total'), 
        quantity=Sum('quantity')
    )
    
    # Best-selling products 
    top_products = Sale.objects.filter(creation_date__gte=month_start).values(
        'product_id__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum('total')  
    ).order_by('-total_sold')[:5]
    
    # Latest purchases of the month for the dashboard
    latest_purchases = Purchase.objects.filter(date__gte=month_start).select_related(
        'product_id'
    ).order_by('-date')[:5]
    
    context = {
        'total_products': total_products,
        'total_clients': total_clients,
        'total_suppliers': total_suppliers,
        'monthly_purchases': monthly_purchases['total'] or 0,
        'monthly_sales': monthly_sales['total'] or 0,
        'top_products': top_products,
        'latest_purchases': latest_purchases,  
    }
    
    return render(request, 'dashboard.html', context)

# -------------------- Purchases -------------------- #
@login_required
def purchase_list(request):
    purchases_qs = Purchase.objects.all().select_related('supplier_id', 'product_id').order_by('-date')

    if request.GET.get('search'):
        search_query = request.GET.get('search', '')
        purchases_qs = purchases_qs.filter(
            Q(invoice_number__icontains=search_query) |
            Q(supplier_id__company__icontains=search_query) |
            Q(product_id__name__icontains=search_query)
        )
    
    if request.method == 'POST' and 'delete' in request.POST:
        purchase_id = request.POST.get('purchase_id')
        if purchase_id:
            purchase = get_object_or_404(Purchase, pk=purchase_id)
            purchase.delete()
            messages.success(request, 'Purchase deleted successfully.')
            return redirect('purchase_list')
    
    # Handle GET request to prepare deletion
    action = request.GET.get('action', '')
    pk = request.GET.get('pk')
    purchase_to_delete = None
    
    if action == 'delete' and pk:
        purchase_to_delete = get_object_or_404(Purchase, pk=pk)

    context = paginate_queryset(request, purchases_qs, default_rows=10)
    context['purchases'] = context.pop('page_obj')
    context['purchase_to_delete'] = purchase_to_delete
    context['action'] = action
    
    return render(request, 'management/purchases/list.html', context)

@login_required
def purchase_create(request):
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        if form.is_valid():
            purchase = form.save(commit=False)
            
            # Automatic calculations
            if purchase.quantity and purchase.total_cost:
                purchase.unit_cost = purchase.total_cost / purchase.quantity
            if purchase.unit_cost and purchase.profit_percentage:
                purchase.unit_profit = purchase.unit_cost * (purchase.profit_percentage / 100)
            if purchase.unit_profit and purchase.quantity:
                purchase.total_profit = purchase.unit_profit * purchase.quantity
            if purchase.unit_cost and purchase.unit_profit:
                purchase.price = purchase.unit_cost + purchase.unit_profit

            purchase.save()
            
            # Save to price history 
            product = purchase.product_id
            suggested_price = purchase.price
            
            PriceHistory.objects.create(
                product_id=product,
                suggested_price=suggested_price
            )
            
            messages.success(request, 'Purchase registered successfully.')
            return redirect('purchase_list')
    else:
        form = PurchaseForm()
    
    return render(request, 'management/purchases/form.html', {'form': form})

@login_required
def purchase_edit(request, pk):
    purchase = get_object_or_404(Purchase, pk=pk)
    
    if request.method == 'POST':
        form = PurchaseForm(request.POST, instance=purchase)
        if form.is_valid():
            purchase = form.save(commit=False)
            
            # Recalculate
            if purchase.quantity and purchase.total_cost:
                purchase.unit_cost = purchase.total_cost / purchase.quantity
            if purchase.unit_cost and purchase.profit_percentage:
                purchase.unit_profit = purchase.unit_cost * (purchase.profit_percentage / 100)
            if purchase.unit_profit and purchase.quantity:
                purchase.total_profit = purchase.unit_profit * purchase.quantity
            if purchase.unit_cost and purchase.unit_profit:
                purchase.price = purchase.unit_cost + purchase.unit_profit

            purchase.save()
            
            # Update price history 
            product = purchase.product_id
            suggested_price = purchase.price
            
            PriceHistory.objects.create(
                product_id=product,
                suggested_price=suggested_price
            )
            
            messages.success(request, 'Purchase updated successfully.')
            return redirect('purchase_list')
    else:
        form = PurchaseForm(instance=purchase)
    
    return render(request, 'management/purchases/form.html', {'form': form})

# -------------------- Sales -------------------- #
@login_required
def sale_list(request):
    sales_qs = Sale.objects.select_related('product_id', 'client_id').order_by('-creation_date')

    if request.GET.get('search'):
        search_query = request.GET.get('search', '')
        sales_qs = sales_qs.filter(
            Q(product_id__name__icontains=search_query) |
            Q(client_id__first_name__icontains=search_query) |
            Q(client_id__last_name__icontains=search_query)
        )
    
    # Handle POST request for deletion (from modal)
    if request.method == 'POST' and 'delete' in request.POST:
        sale_id = request.POST.get('sale_id')
        if sale_id:
            sale = get_object_or_404(Sale, pk=sale_id)
            sale.delete()
            messages.success(request, 'Sale deleted successfully.')
            return redirect('sale_list')
    
    # Handle GET request to prepare deletion
    action = request.GET.get('action', '')
    pk = request.GET.get('pk')
    sale_to_delete = None
    
    if action == 'delete' and pk:
        sale_to_delete = get_object_or_404(Sale, pk=pk)

    context = paginate_queryset(request, sales_qs, default_rows=10)
    context['sales'] = context.pop('page_obj')
    context['sale_to_delete'] = sale_to_delete
    context['action'] = action
    
    return render(request, 'management/sales/list.html', context)

@login_required
def sale_create(request):
    if request.method == 'POST':
        form = SaleForm(request.POST)
        if form.is_valid():
            sale = form.save(commit=False)
            # The total will be calculated automatically in the model's save()
            sale.save() 
            
            messages.success(request, 'Sale created successfully.')
            return redirect('sale_list')
    else:
        form = SaleForm()

    # Recommended prices by product
    last_prices = PriceHistory.objects.values('product_id') \
        .annotate(last_date=Max('date'))

    recommended_prices = {}
    for item in last_prices:
        history = PriceHistory.objects.get(
            product_id=item['product_id'],
            date=item['last_date']
        )
        recommended_prices[item['product_id']] = float(history.suggested_price)

    # Latest sales
    latest_sales = Sale.objects.select_related('product_id').order_by('-id_sale')[:5]

    context = {
        'form': form,
        'recommended_prices': recommended_prices,
        'latest_sales': latest_sales,
    }

    return render(request, 'management/sales/form.html', context)

@login_required
def sale_edit(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    if request.method == 'POST':
        form = SaleForm(request.POST, instance=sale)
        if form.is_valid():
            sale = form.save(commit=False)
            sale.save()
            
            messages.success(request, 'Sale updated successfully.')
            return redirect('sale_list')
        else:
            messages.error(request, 'Error updating the sale. Please check the data.')
    else:
        form = SaleForm(instance=sale)
        
        # Recommended prices for the edit form
        last_prices = PriceHistory.objects.values('product_id') \
            .annotate(last_date=Max('date'))

        recommended_prices = {}
        for item in last_prices:
            history = PriceHistory.objects.get(
                product_id=item['product_id'],
                date=item['last_date']
            )
            recommended_prices[item['product_id']] = float(history.suggested_price)
    
    # Latest sales
    latest_sales = Sale.objects.select_related('product_id').order_by('-id_sale')[:5]
    
    context = {
        'form': form,
        'recommended_prices': recommended_prices,
        'latest_sales': latest_sales,
        'sale': sale,
    }
    
    return render(request, 'management/sales/form.html', context)

# -------------------- Inventory -------------------- #
@login_required
def inventory_list(request):
    inventory = get_inventory_data()
    search_query = request.GET.get('search', '')
    
    # Filter by search
    if search_query:
        inventory = [
            i for i in inventory 
            if search_query.lower() in i['name'].lower() 
            or (i['brand'] and search_query.lower() in i['brand'].lower())
        ]
    
    # Filter by stock
    stock_filter = request.GET.get('stock', '')
    if stock_filter:
        if stock_filter == 'critical':
            inventory = [i for i in inventory if i['current_stock'] <= 2]
        elif stock_filter == 'low':
            inventory = [i for i in inventory if 3 <= i['current_stock'] <= 5]
        elif stock_filter == 'out_of_stock':
            inventory = [i for i in inventory if i['current_stock'] <= 0]
        elif stock_filter == 'normal':
            inventory = [i for i in inventory if i['current_stock'] > 5]
    
    # Sort
    sort_by = request.GET.get('sort', '')
    if sort_by:
        reverse = sort_by.startswith('-')
        key = sort_by.lstrip('-')
        inventory.sort(key=lambda x: x.get(key, ''), reverse=reverse)
    else:
        # Default sort by name
        inventory.sort(key=lambda x: x['name'].lower())
    
    # Configure pagination
    rows_per_page = int(request.GET.get('rows', 10))
    paginator = Paginator(inventory, rows_per_page)
    
    page_number = request.GET.get('page')
    try:
        page_obj = paginator.get_page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.get_page(1)
    except EmptyPage:
        page_obj = paginator.get_page(paginator.num_pages)
    
    # Calculate statistics of the complete inventory 
    statistics = get_inventory_statistics(inventory)
    
    context = {
        'inventory': page_obj.object_list, 
        'page_obj': page_obj,
        'paginator': paginator,
        'search_query': search_query,
        'rows_per_page': rows_per_page,
        'total_stock': statistics['total_stock'],
        'total_value': statistics['total_value'],
        'low_stock_products': statistics['low_stock_products'],
        'critical_products': statistics['critical_products'],
        'out_of_stock_products': statistics['out_of_stock_products'],
        'now': timezone.now(),
        'row_options': [5, 10, 20, 50, 100],  
    }
    return render(request, 'management/inventory/list.html', context)

# -------------------- Price History -------------------- #
@login_required
def price_history_list(request):
    history_qs = PriceHistory.objects.select_related('product_id').all()

    if request.GET.get('search'):
        search_query = request.GET.get('search', '')
        history_qs = history_qs.filter(
            product_id__name__icontains=search_query
        )

    history_qs = history_qs.order_by('product_id', '-date')
    context = paginate_queryset(request, history_qs, default_rows=10)
    context['price_history'] = context.pop('page_obj')
    
    total_products = Product.objects.count()
    period = f"{timezone.now().strftime('%d/%m/%Y')}"
    
    context.update({
        'total_products': total_products,
        'period': period,
    })

    return render(request, 'management/price_history/list.html', context)


# -------------------- Catalog -------------------- #
@login_required
def catalog_view(request):
    """Main catalog page"""
    return render(request, 'management/catalog/base_catalog.html')



@login_required
def clients_view(request):
    
    # Get parameters
    action = request.GET.get('action', 'list')
    pk = request.GET.get('pk')
    search_query = request.GET.get('search', '')
    
    # Initialize variables
    form = None
    client_editing = None
    client_to_delete = None
    has_sales = False   
    message_shown = False
    
    # Handle POST requests (for create/edit/delete)
    if request.method == 'POST':
        # If it's a deletion
        if 'delete' in request.POST:
            client_id = request.POST.get('client_id')
            if client_id:
                client = get_object_or_404(Client, pk=client_id)
                
                # Check if the client has associated sales
                associated_sales = Sale.objects.filter(client_id=client).exists()
                if associated_sales:
                    messages.error(request, f'Cannot delete client "{client.first_name} {client.last_name}" because they have associated sales. First delete or modify the related sales.')
                else:
                    client.delete()
                    messages.success(request, 'Client deleted successfully.')
                
                message_shown = True
                
                # Redirect to list after deleting
                redirect_url = reverse('clients_view') + '?action=list'
                if search_query:
                    redirect_url += f'&search={search_query}'
                return redirect(redirect_url)
        
        # If it's a creation or edition
        else:
            # Determine if it's edition or creation based on presence of pk
            if 'pk' in request.GET or 'client_id' in request.POST:
                if 'client_id' in request.POST:
                    pk = request.POST.get('client_id')
                elif 'pk' in request.GET:
                    pk = request.GET.get('pk')
                
                if pk:
                    client_editing = get_object_or_404(Client, pk=pk)
                    form = ClientForm(request.POST, instance=client_editing)
                    action = 'edit'
                else:
                    form = ClientForm(request.POST)
                    action = 'create'
            else:
                form = ClientForm(request.POST)
                action = 'create'
            
            if form.is_valid():
                form.save()
                if action == 'edit':
                    messages.success(request, 'Client updated successfully.')
                else:
                    messages.success(request, 'Client created successfully.')
                message_shown = True
                
                # Redirect to list after saving
                redirect_url = reverse('clients_view') + '?action=list'
                if search_query:
                    redirect_url += f'&search={search_query}'
                return redirect(redirect_url)
            else:
                messages.error(request, 'Error saving the client. Please check the data.')
                message_shown = True
    
    # Handle GET requests
    elif request.method == 'GET':
        if action == 'edit' and pk:
            # Prepare edit form
            client_editing = get_object_or_404(Client, pk=pk)
            form = ClientForm(instance=client_editing)
            
        elif action == 'delete' and pk:
            # Prepare deletion confirmation
            client_to_delete = get_object_or_404(Client, pk=pk)
            # Check if it has associated sales to show warning
            if client_to_delete:
                has_sales = Sale.objects.filter(client_id=client_to_delete).exists()
            
        elif action == 'create':
            # Prepare empty form for creation
            form = ClientForm()
    
    clients_qs = Client.objects.all().order_by('-creation_date')
    
    if search_query:
        clients_qs = clients_qs.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )
    
    # Pagination
    rows_per_page = request.GET.get('rows', 10)
    try:
        rows_per_page = int(rows_per_page)
    except ValueError:
        rows_per_page = 10
    
    paginator = Paginator(clients_qs, rows_per_page)
    page_number = request.GET.get('page', 1)
    
    try:
        clients = paginator.page(page_number)
    except (PageNotAnInteger, EmptyPage):
        clients = paginator.page(1)
    
    # If there's no active form, create an empty one for the main form
    if form is None:
        form = ClientForm()
    
    context = {
        'action': action,
        'search_query': search_query,
        'clients': clients,
        'client_form': form,
        'client_editing': client_editing,
        'client_to_delete': client_to_delete,
        'has_sales': has_sales,
        'rows_per_page': rows_per_page,
        'row_options': [5, 10, 25, 50],
        'message_shown': message_shown,
    }
    
    return render(request, 'management/catalog/clients.html', context)


@login_required
def products_view(request):
    """All products in a single template"""
    action = request.GET.get('action', 'list')
    pk = request.GET.get('pk')
    search_query = request.GET.get('search', '')
    
    # Initialize variables
    form = None
    product_editing = None
    product_to_delete = None
    has_sales = False  
    has_purchases = False  
    message_shown = False
    
    # Handle POST requests (for create/edit/delete)
    if request.method == 'POST':
        # If it's a deletion
        if 'delete' in request.POST:
            product_id = request.POST.get('product_id')
            if product_id:
                product = get_object_or_404(Product, pk=product_id)
                
                # Check if the product has associated sales
                associated_sales = Sale.objects.filter(product_id=product).exists()
                # Check if the product has associated purchases
                associated_purchases = Purchase.objects.filter(product_id=product).exists()
                
                if associated_sales or associated_purchases:
                    error_message = f'Cannot delete product "{product.name}" because it has '
                    if associated_sales and associated_purchases:
                        error_message += 'associated sales and purchases.'
                    elif associated_sales:
                        error_message += 'associated sales.'
                    else:
                        error_message += 'associated purchases.'
                    error_message += ' First delete or modify the related records.'
                    
                    messages.error(request, error_message)
                else:
                    product.delete()
                    messages.success(request, 'Product deleted successfully.')
                
                message_shown = True
                
                # Redirect to list after deleting
                redirect_url = reverse('products_view') + '?action=list'
                if search_query:
                    redirect_url += f'&search={search_query}'
                return redirect(redirect_url)
        
        # If it's a creation or edition
        else:
            # Determine if it's edition or creation based on presence of pk
            if 'pk' in request.GET or 'product_id' in request.POST:
                if 'product_id' in request.POST:
                    pk = request.POST.get('product_id')
                elif 'pk' in request.GET:
                    pk = request.GET.get('pk')
                
                if pk:
                    product_editing = get_object_or_404(Product, pk=pk)
                    form = ProductForm(request.POST, instance=product_editing)
                    action = 'edit'
                else:
                    form = ProductForm(request.POST)
                    action = 'create'
            else:
                form = ProductForm(request.POST)
                action = 'create'
            
            if form.is_valid():
                form.save()
                if action == 'edit':
                    messages.success(request, 'Product updated successfully.')
                else:
                    messages.success(request, 'Product created successfully.')
                message_shown = True
                
                # Redirect to list after saving
                redirect_url = reverse('products_view') + '?action=list'
                if search_query:
                    redirect_url += f'&search={search_query}'
                return redirect(redirect_url)
            else:
                messages.error(request, 'Error saving the product. Please check the data.')
                message_shown = True
    
    # Handle GET requests
    elif request.method == 'GET':
        if action == 'edit' and pk:
            # Prepare edit form
            product_editing = get_object_or_404(Product, pk=pk)
            form = ProductForm(instance=product_editing)
            
        elif action == 'delete' and pk:
            # Prepare deletion confirmation
            product_to_delete = get_object_or_404(Product, pk=pk)
            # Check if it has associated records to show warning
            if product_to_delete:
                has_sales = Sale.objects.filter(product_id=product_to_delete).exists()
                has_purchases = Purchase.objects.filter(product_id=product_to_delete).exists()
            
        elif action == 'create':
            # Prepare empty form for creation
            form = ProductForm()
    
    products_qs = Product.objects.all().order_by('-creation_date')
    
    if search_query:
        products_qs = products_qs.filter(
            Q(name__icontains=search_query) |
            Q(brand__icontains=search_query) |
            Q(category__icontains=search_query)
        )
    
    # Pagination
    rows_per_page = request.GET.get('rows', 10)
    try:
        rows_per_page = int(rows_per_page)
    except ValueError:
        rows_per_page = 10
    
    paginator = Paginator(products_qs, rows_per_page)
    page_number = request.GET.get('page', 1)
    
    try:
        products = paginator.page(page_number)
    except (PageNotAnInteger, EmptyPage):
        products = paginator.page(1)
    
    # If there's no active form, create an empty one for the main form
    if form is None:
        form = ProductForm()
    
    context = {
        'action': action,
        'search_query': search_query,
        'products': products,
        'product_form': form,
        'product_editing': product_editing,
        'product_to_delete': product_to_delete,
        'has_sales': has_sales,
        'has_purchases': has_purchases,
        'rows_per_page': rows_per_page,
        'row_options': [5, 10, 25, 50],
        'message_shown': message_shown,
    }
    
    return render(request, 'management/catalog/products.html', context)


@login_required
def suppliers_view(request):
    action = request.GET.get('action', 'list')
    pk = request.GET.get('pk')
    search_query = request.GET.get('search', '')
    
    # Initialize variables
    form = None
    supplier_editing = None
    supplier_to_delete = None
    has_purchases = False   
    message_shown = False
    
    # Handle POST requests (for create/edit/delete)
    if request.method == 'POST':
        # If it's a deletion
        if 'delete' in request.POST:
            supplier_id = request.POST.get('supplier_id')
            if supplier_id:
                supplier = get_object_or_404(Supplier, pk=supplier_id)
                
                # Check if the supplier has associated purchases
                associated_purchases = Purchase.objects.filter(supplier_id=supplier).exists()
                if associated_purchases:
                    messages.error(request, f'Cannot delete supplier "{supplier.company}" because they have associated purchases. First delete or modify the related purchases.')
                else:
                    supplier.delete()
                    messages.success(request, 'Supplier deleted successfully.')
                
                message_shown = True
                
                # Redirect to list after deleting
                redirect_url = reverse('suppliers_view') + '?action=list'
                if search_query:
                    redirect_url += f'&search={search_query}'
                return redirect(redirect_url)
        
        # If it's a creation or edition
        else:
            # Determine if it's edition or creation based on presence of pk
            if 'pk' in request.GET or 'supplier_id' in request.POST:
                if 'supplier_id' in request.POST:
                    pk = request.POST.get('supplier_id')
                elif 'pk' in request.GET:
                    pk = request.GET.get('pk')
                
                if pk:
                    supplier_editing = get_object_or_404(Supplier, pk=pk)
                    form = SupplierForm(request.POST, instance=supplier_editing)
                    action = 'edit'
                else:
                    form = SupplierForm(request.POST)
                    action = 'create'
            else:
                form = SupplierForm(request.POST)
                action = 'create'
            
            if form.is_valid():
                form.save()
                if action == 'edit':
                    messages.success(request, 'Supplier updated successfully.')
                else:
                    messages.success(request, 'Supplier created successfully.')
                message_shown = True
                
                # Redirect to list after saving
                redirect_url = reverse('suppliers_view') + '?action=list'
                if search_query:
                    redirect_url += f'&search={search_query}'
                return redirect(redirect_url)
            else:
                messages.error(request, 'Error saving the supplier. Please check the data.')
                message_shown = True
    
    # Handle GET requests
    elif request.method == 'GET':
        if action == 'edit' and pk:
            # Prepare edit form
            supplier_editing = get_object_or_404(Supplier, pk=pk)
            form = SupplierForm(instance=supplier_editing)
            
        elif action == 'delete' and pk:
            # Prepare deletion confirmation
            supplier_to_delete = get_object_or_404(Supplier, pk=pk)
            # Check if it has associated purchases to show warning
            if supplier_to_delete:
                has_purchases = Purchase.objects.filter(supplier_id=supplier_to_delete).exists()
            
        elif action == 'create':
            # Prepare empty form for creation
            form = SupplierForm()
    
     
    suppliers_qs = Supplier.objects.all().order_by('-creation_date')
    
    if search_query:
        suppliers_qs = suppliers_qs.filter(
            Q(company__icontains=search_query) |
            Q(contact__icontains=search_query) |
            Q(products__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Pagination
    rows_per_page = request.GET.get('rows', 10)
    try:
        rows_per_page = int(rows_per_page)
    except ValueError:
        rows_per_page = 10
    
    paginator = Paginator(suppliers_qs, rows_per_page)
    page_number = request.GET.get('page', 1)
    
    try:
        suppliers = paginator.page(page_number)
    except (PageNotAnInteger, EmptyPage):
        suppliers = paginator.page(1)
    
    # If there's no active form, create an empty one for the main form
    if form is None:
        form = SupplierForm()
    
    context = {
        'action': action,
        'search_query': search_query,
        'suppliers': suppliers,
        'supplier_form': form,
        'supplier_editing': supplier_editing,
        'supplier_to_delete': supplier_to_delete,
        'has_purchases': has_purchases,
        'rows_per_page': rows_per_page,
        'row_options': [5, 10, 25, 50],
        'message_shown': message_shown,
    }
    
    return render(request, 'management/catalog/suppliers.html', context)


# -------------------- Sales Analysis -------------------- #
@login_required
def sales_analysis_list(request):
    # Get filters from form
    form = SalesAnalysisFilterForm(request.GET or None)
    
    # Base query
    analysis_qs = SalesAnalysis.objects.all()
    
    # Apply date filters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    search_query = request.GET.get('search', '')
    
    if start_date:
        try:
            analysis_qs = analysis_qs.filter(date__gte=start_date)
        except:
            pass
    
    if end_date:
        try:
            analysis_qs = analysis_qs.filter(date__lte=end_date)
        except:
            pass
    
    # Search by date (format YYYY-MM-DD)
    if search_query:
        analysis_qs = analysis_qs.filter(
            Q(date__icontains=search_query)
        )
    
    # Order by date descending
    analysis_qs = analysis_qs.order_by('-date')
    
    # Calculate general totals
    general_totals = analysis_qs.aggregate(
        total_sales=Sum('total_sales'),
        total_profit=Sum('average_profit'),
        total_savings=Sum('savings')
    )
    
    # Handle requests to recalculate analysis
    if request.method == 'POST' and 'recalculate' in request.POST:
        date_str = request.POST.get('date')
        if date_str:
            try:
                from datetime import datetime
                date = datetime.strptime(date_str, '%Y-%m-%d').date()
                update_analysis_for_date(date)
                messages.success(request, f'Analysis for {date} recalculated successfully.')
            except Exception as e:
                messages.error(request, f'Error during recalculation: {str(e)}')
            return redirect(f"{request.path}?{request.GET.urlencode()}")
    
    # Pagination
    context = paginate_queryset(request, analysis_qs, default_rows=10)
    context['analysis_list'] = context.pop('page_obj')
    context['form'] = form
    context['search_query'] = search_query
    context['general_totals'] = general_totals
    
    # Add filter parameters to context to maintain them in pagination
    if start_date:
        context['start_date'] = start_date
    if end_date:
        context['end_date'] = end_date
    
    return render(request, 'management/sales_analysis/list.html', context)

@login_required
def sales_analysis_recalculate_all(request):
    """View to recalculate the entire history"""
    if request.method == 'POST':
        # Get all unique sale dates
        from django.db.models import Count
        
        sale_dates = Sale.objects.annotate(
            sale_date=TruncDate('creation_date')
        ).values('sale_date').annotate(
            total=Count('id_sale')
        ).order_by('sale_date')
        
        total_recalculated = 0
        for item in sale_dates:
            update_analysis_for_date(item['sale_date'])
            total_recalculated += 1
        
        messages.success(request, f'{total_recalculated} days recalculated successfully.')
        return redirect('sales_analysis_list')
    
    return render(request, 'management/sales_analysis/recalculate.html')