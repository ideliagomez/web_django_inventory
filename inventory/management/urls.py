from django.urls import path
from . import views

urlpatterns = [
    # Demo
    path('demo-login/', views.login_demo, name='login_demo'),

    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Purchases
    path('purchases/', views.purchase_list, name='purchase_list'),
    path('purchases/new/', views.purchase_create, name='purchase_create'), 
    path('purchases/edit/<int:pk>/', views.purchase_edit, name='purchase_edit'),
    
    # Sales
    path('sales/', views.sale_list, name='sale_list'),
    path('sales/new/', views.sale_create, name='sale_create'),
    path('sales/edit/<int:pk>/', views.sale_edit, name='sale_edit'),
       
    # Inventory
    path('inventory/', views.inventory_list, name='inventory_list'),
    
    # Price History
    path('price-history/', views.price_history_list, name='price_history_list'),

    # Main Catalog
    path('catalog/', views.catalog_view, name='catalog'),
    
    # Separate URLs but all in one template
    path('clients/', views.clients_view, name='clients_view'),
    path('products/', views.products_view, name='products_view'),
    path('suppliers/', views.suppliers_view, name='suppliers_view'),
   
    # Sales Analysis
    path('sales-analysis/', views.sales_analysis_list, name='sales_analysis_list'),
    path('sales-analysis/recalculate-all/', views.sales_analysis_recalculate_all, name='sales_analysis_recalculate_all'),
]