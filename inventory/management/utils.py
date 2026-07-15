from django.db.models import Sum, Avg, F, Subquery, OuterRef, Value, IntegerField, DecimalField
from django.db.models.functions import Coalesce
from django.utils import timezone
from .models import Product, Purchase, Sale, PriceHistory

def get_inventory_data():
    """
    Gets inventory data using Django ORM
    Corrected and optimized version
    """
    inventory = []
    
    try:
        # Get all products
        products = Product.objects.all()
        
        for product in products:
            # Calculate total purchases for this product
            total_purchases = Purchase.objects.filter(
                product_id=product
            ).aggregate(total=Sum('quantity'))['total'] or 0
            
            # Calculate total sales for this product
            total_sales = Sale.objects.filter(
                product_id=product
            ).aggregate(total=Sum('quantity'))['total'] or 0
            
            # Calculate average purchase cost
            average_cost = Purchase.objects.filter(
                product_id=product
            ).aggregate(average=Avg('unit_cost'))['average'] or 0
            
            # Get last price history
            last_price = PriceHistory.objects.filter(
                product_id=product
            ).order_by('-date').first()
            
            # Calculate current stock
            current_stock = total_purchases - total_sales
            
            # Calculate total value at cost
            total_value = current_stock * average_cost
            
            # Add to inventory
            inventory.append({
                'product_id': product.id_product,
                'name': product.name,
                'brand': product.brand or '',
                'initial_stock': 0,
                'total_purchases': int(total_purchases),
                'total_sales': int(total_sales),
                'current_stock': int(current_stock),
                'average_cost': float(average_cost),
                'sale_price': float(last_price.suggested_price) if last_price else 0.0,
                'total_value': float(total_value),
                'last_update': product.update_date
            })
        
        return inventory
        
    except Exception as e:
        print(f"Error in get_inventory_data: {e}")
        # In case of error, return empty list
        return []

def get_inventory_product(product_id):
    """
    Gets inventory data for a specific product
    """
    try:
        product = Product.objects.get(id_product=product_id)
        
        # Calculate total purchases
        total_purchases = Purchase.objects.filter(
            product_id=product_id
        ).aggregate(total=Sum('quantity'))['total'] or 0
        
        # Calculate total sales
        total_sales = Sale.objects.filter(
            product_id=product_id
        ).aggregate(total=Sum('quantity'))['total'] or 0
        
        # Calculate average cost
        average_cost = Purchase.objects.filter(
            product_id=product_id
        ).aggregate(average=Avg('unit_cost'))['average'] or 0
        
        # Get last price history
        last_price = PriceHistory.objects.filter(
            product_id=product_id
        ).order_by('-date').first()
        
        # Calculate current stock
        current_stock = total_purchases - total_sales
        
        return {
            'product_id': product.id_product,
            'name': product.name,
            'brand': product.brand or '',
            'initial_stock': 0,
            'total_purchases': int(total_purchases),
            'total_sales': int(total_sales),
            'current_stock': int(current_stock),
            'average_cost': float(average_cost),
            'sale_price': float(last_price.suggested_price) if last_price else 0.0,
            'total_value': float(current_stock * average_cost),
            'last_update': product.update_date
        }
        
    except Product.DoesNotExist:
        return None
    except Exception as e:
        print(f"Error in get_inventory_product: {e}")
        return None

def get_inventory_statistics(inventory_data=None):
    """
    Calculates inventory statistics
    """
    if inventory_data is None:
        inventory_data = get_inventory_data()
    
    if not inventory_data:
        return {
            'total_stock': 0,
            'total_value': 0.0,
            'low_stock_products': 0,
            'critical_products': 0,
            'out_of_stock_products': 0,
            'average_product_value': 0.0
        }
    
    total_stock = sum(item.get('current_stock', 0) for item in inventory_data)
    total_value = sum(item.get('total_value', 0.0) for item in inventory_data)
    low_stock_products = sum(1 for item in inventory_data if item.get('current_stock', 0) <= 5 and item.get('current_stock', 0) > 0)
    critical_products = sum(1 for item in inventory_data if item.get('current_stock', 0) <= 2 and item.get('current_stock', 0) > 0)
    out_of_stock_products = sum(1 for item in inventory_data if item.get('current_stock', 0) <= 0)
    
    average_value = total_value / len(inventory_data) if inventory_data else 0
    
    return {
        'total_stock': total_stock,
        'total_value': total_value,
        'low_stock_products': low_stock_products,
        'critical_products': critical_products,
        'out_of_stock_products': out_of_stock_products,
        'average_product_value': average_value
    }