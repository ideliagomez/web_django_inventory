from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import *
from django.utils import timezone

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Email")
    
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
        labels = {
            'username': 'Username',
            'password1': 'Password',
            'password2': 'Confirm Password',
        }

class PurchaseForm(forms.ModelForm):
    # Calculated fields
    unit_cost = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={
        'class':'form-control', 'step':'0.01', 'readonly':'readonly'
    }))
    unit_profit = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={
        'class':'form-control', 'step':'0.01', 'readonly':'readonly'
    }))
    total_profit = forms.DecimalField(required=False, widget=forms.NumberInput(attrs={
        'class':'form-control', 'step':'0.01', 'readonly':'readonly'
    }))

    class Meta:
        model = Purchase
        fields = '__all__'
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'invoice_number': forms.TextInput(attrs={'class': 'form-control'}),
            'supplier_id': forms.Select(attrs={'class': 'form-control'}),
            'product_id': forms.Select(attrs={'class': 'form-control'}),
            'total_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min':'1'}),
            'profit_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }
        labels = {
            'invoice_number': 'Invoice Number',
            'date': 'Date',
            'supplier_id': 'Supplier',
            'product_id': 'Product',
            'total_cost': 'Total Cost',
            'quantity': 'Quantity',
            'unit_cost': 'Unit Cost',
            'profit_percentage': 'Profit Percentage (%)',
            'price': 'Sale Price',
            'unit_profit': 'Unit Profit',
            'total_profit': 'Total Profit',
        }


class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        fields = '__all__'
        widgets = {
            'product_id': forms.Select(attrs={'class': 'form-control'}),
            'client_id': forms.Select(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'product_id': 'Product',
            'client_id': 'Client',
            'price': 'Price',
            'quantity': 'Quantity',
        }

class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = '__all__'
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'brand': forms.TextInput(attrs={'class': 'form-control'}),
        }

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = '__all__'
        widgets = {
            'company': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'products': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class PriceHistoryForm(forms.ModelForm):
    class Meta:
        model = PriceHistory
        fields = '__all__'
        widgets = {
            'product_id': forms.Select(attrs={'class': 'form-control'}),
            'date': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'suggested_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }
        labels = {
            'product_id': 'Product',
            'date': 'Date',
            'suggested_price': 'Suggested Price',
        }

#--------- Sales Analysis ------------
class SalesAnalysisFilterForm(forms.Form):
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='Start Date'
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='End Date'
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by date...'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default values (last 30 days)
        today = timezone.now().date()
        last_month = today - timezone.timedelta(days=30)
        
        if not self.initial.get('start_date'):
            self.initial['start_date'] = last_month
        if not self.initial.get('end_date'):
            self.initial['end_date'] = today