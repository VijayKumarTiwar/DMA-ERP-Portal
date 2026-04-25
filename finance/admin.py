from django.contrib import admin
from .models import Category, Department, Transaction, DMA, DMAApplication, Consumer, GasSale, BillingCycle, Complaint

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category_type', 'budget_limit', 'is_active')
    list_filter = ('category_type', 'is_active')
    search_fields = ('name',)

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'manager', 'is_active')
    search_fields = ('name', 'code')

@admin.register(DMA)
class DMAAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'is_active')
    search_fields = ('name', 'code')

@admin.register(DMAApplication)
class DMAApplicationAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'dma', 'status', 'bp_number', 'application_date')
    list_filter = ('status', 'not_interested', 'verified')
    search_fields = ('customer_name', 'bp_number')

@admin.register(Consumer)
class ConsumerAdmin(admin.ModelAdmin):
    list_display = ('consumer_number', 'name', 'segment', 'status', 'dma')
    list_filter = ('segment', 'status')
    search_fields = ('name', 'consumer_number')

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('date', 'transaction_type', 'category', 'amount', 'status')
    list_filter = ('transaction_type', 'status', 'date')
    search_fields = ('description', 'reference_number')
    date_hierarchy = 'date'

@admin.register(GasSale)
class GasSaleAdmin(admin.ModelAdmin):
    list_display = ('date', 'sale_type', 'quantity', 'amount')
    list_filter = ('sale_type', 'date')

@admin.register(BillingCycle)
class BillingCycleAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'total_mro', 'completed')

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('complaint_number', 'department', 'status', 'filed_date')
    list_filter = ('status', 'department')
    search_fields = ('complaint_number', 'description')
