from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models import Sum
from decimal import Decimal

class Client(models.Model):
    id_client = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    creation_date = models.DateTimeField(auto_now_add=True)
    update_date = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'clients'
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Product(models.Model):
    id_product = models.AutoField(primary_key=True)
    name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100, blank=True, null=True)
    creation_date = models.DateTimeField(auto_now_add=True)
    update_date = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'products'
        verbose_name = 'Product'
        verbose_name_plural = 'Products'

    def __str__(self):
        return self.name

class Supplier(models.Model):
    id_supplier = models.AutoField(primary_key=True)
    company = models.CharField(max_length=200, unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    products = models.TextField(blank=True, null=True)
    creation_date = models.DateTimeField(auto_now_add=True)
    update_date = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'suppliers'
        verbose_name = 'Supplier'
        verbose_name_plural = 'Suppliers'

    def __str__(self):
        return self.company

class Purchase(models.Model):
    id_purchase = models.AutoField(primary_key=True)
    invoice_number = models.CharField(max_length=50, unique=True)
    date = models.DateField()
    supplier_id = models.ForeignKey(Supplier, on_delete=models.RESTRICT, db_column='supplier_id')
    product_id = models.ForeignKey(Product, on_delete=models.RESTRICT, db_column='product_id')
    total_cost = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2)
    profit_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unit_profit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_profit = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        db_table = 'purchases'
        verbose_name = 'Purchase'
        verbose_name_plural = 'Purchases'

    def save(self, *args, **kwargs):
        # Calculate automatic fields
        if not self.unit_cost and self.quantity > 0:
            self.unit_cost = self.total_cost / self.quantity
        
        if self.unit_cost and self.profit_percentage:
            self.price = self.unit_cost * (1 + self.profit_percentage / 100)
            self.unit_profit = self.price - self.unit_cost
            self.total_profit = self.unit_profit * self.quantity
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Purchase #{self.invoice_number} - {self.product_id}"

class Sale(models.Model):
    id_sale = models.AutoField(primary_key=True)
    product_id = models.ForeignKey(Product, on_delete=models.CASCADE, db_column='product_id')
    client_id = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, db_column='client_id')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Unit Price")
    quantity = models.PositiveIntegerField()
    total = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name="Sale Total")
    creation_date = models.DateTimeField(auto_now_add=True)
    update_date = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sales'
        verbose_name = 'Sale'
        verbose_name_plural = 'Sales'

    def __str__(self):
        return f"Sale #{self.id_sale} - {self.product_id}"
    
    def save(self, *args, **kwargs):
        """Automatically calculates the total before saving"""
        if self.price and self.quantity:
            self.total = self.price * self.quantity
        super().save(*args, **kwargs)
    
    @property
    def unit_price(self):
        """Property to access the price (it's already unit price)"""
        return self.price

class PriceHistory(models.Model):
    id_price = models.AutoField(primary_key=True)
    product_id = models.ForeignKey(Product, on_delete=models.CASCADE, db_column='product_id')
    date = models.DateTimeField(default=timezone.now)
    suggested_price = models.DecimalField(max_digits=10, decimal_places=2)
    creation_date = models.DateTimeField(auto_now_add=True)
    update_date = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'price_history'
        verbose_name = 'Price History'
        verbose_name_plural = 'Price Histories'
        ordering = ['-date']

    def __str__(self):
        return f"{self.product_id} - ${self.suggested_price} - {self.date.strftime('%Y-%m-%d')}"

#---------- Sales Analysis ------------
class SalesAnalysis(models.Model):
    date = models.DateField(unique=True, verbose_name="Analysis Date")
    total_sales = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Daily Total Sales")
    average_profit = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Average Profit (20%)")
    savings = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Savings (30% of Average)")
    creation_date = models.DateTimeField(auto_now_add=True)
    update_date = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sales_analysis'
        verbose_name = 'Sales Analysis'
        verbose_name_plural = 'Sales Analyses'
        ordering = ['-date']

    def __str__(self):
        return f"Analysis {self.date} - Total: ${self.total_sales}"

# Function to update analysis
def update_analysis_for_date(date):
    """Function to calculate and update the analysis for a specific date"""

    # Calculate total sales for the day
    total_day = Sale.objects.filter(
        creation_date__date=date
    ).aggregate(total=Sum('total'))['total'] or Decimal('0')
    
    # Calculate metrics
    average_profit = total_day * Decimal('0.20')  # 20%
    savings = average_profit * Decimal('0.30')  # 30% of average
    
    # Create or update the record
    SalesAnalysis.objects.update_or_create(
        date=date,
        defaults={
            'total_sales': total_day,
            'average_profit': average_profit,
            'savings': savings
        }
    )

@receiver(post_save, sender=Sale)
def update_sales_analysis(sender, instance, **kwargs):
    """Update the analysis for the day when a sale is created/edited"""
    sale_date = instance.creation_date.date()
    today = timezone.now().date()
    
    # Only update if the sale is from today (or the corresponding date)
    if sale_date <= today:
        update_analysis_for_date(sale_date)