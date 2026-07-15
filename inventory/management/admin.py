from django.contrib import admin
from .models import *

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('id_client', 'first_name', 'last_name', 'creation_date')
    search_fields = ('first_name', 'last_name')
    list_filter = ('creation_date',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id_product', 'name', 'brand', 'creation_date')
    search_fields = ('name', 'brand')

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('id_supplier', 'company', 'phone', 'creation_date')
    search_fields = ('company', 'phone', 'products')

@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('id_purchase', 'invoice_number', 'date', 'supplier_id', 'product_id', 'total_cost', 'quantity')
    list_filter = ('date', 'supplier_id')
    search_fields = ('invoice_number',)

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('id_sale', 'product_id', 'client_id', 'price', 'quantity', 'creation_date')
    list_filter = ('creation_date', 'client_id')
    date_hierarchy = 'creation_date'

@admin.register(PriceHistory)
class PriceHistoryAdmin(admin.ModelAdmin):
    list_display = ('id_price', 'product_id', 'date', 'suggested_price')
    list_filter = ('date',)
    date_hierarchy = 'date'