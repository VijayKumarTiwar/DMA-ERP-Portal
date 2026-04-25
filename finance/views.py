from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse
from django.utils import timezone
import json
import random
from datetime import timedelta

from .models import Category, Department, Transaction, DMA, DMAApplication, Consumer, GasSale, BillingCycle, Complaint, CustomerEmail, CustomerDocument, JMR, Meter, GasPrice
from .ml_engine import get_expense_forecast, detect_anomalies, get_revenue_insights, get_gas_sale_analytics

@login_required
def dashboard(request):
    """Main operational dashboard"""
    today = timezone.now().date()
    selected_year = int(request.GET.get('year', today.year))
    
    # Financial Overview
    total_income = Transaction.objects.filter(
        transaction_type='INCOME', 
        status__in=['APPROVED', 'RECONCILED'],
        date__year=selected_year
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    total_expenses = Transaction.objects.filter(
        transaction_type='EXPENSE', 
        status__in=['APPROVED', 'RECONCILED'],
        date__year=selected_year
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    # Business Stats for DMA and Consumers
    stats = {
        'dma_data': {
            'total_application': DMAApplication.objects.count(),
            'bp_pending': DMAApplication.objects.filter(status='PENDING').count(),
            'bp_created': DMAApplication.objects.filter(status='CREATED').count(),
            'rejected': DMAApplication.objects.filter(status='REJECTED').count(),
            'deleted': DMAApplication.objects.filter(status='DELETED').count(),
            'pending_document': DMAApplication.objects.filter(status='DOC_PENDING').count(),
            'verified_not_interested': DMAApplication.objects.filter(not_interested=True, verified=True).count(),
            'app_users': DMAApplication.objects.values('customer_name').distinct().count()
        },
        'sales_data': get_gas_sale_analytics(),
        'domestic_data': {
            'total_registered': Consumer.objects.filter(segment='DOMESTIC').count(),
            'active': Consumer.objects.filter(segment='DOMESTIC', status='ACTIVE').count(),
            'perm_disconnection': Consumer.objects.filter(segment='DOMESTIC', status='PERM_DISC').count(),
            'temp_disconnection': Consumer.objects.filter(segment='DOMESTIC', status='TEMP_DISC').count(),
            'inactive': Consumer.objects.filter(segment='DOMESTIC', status='INACTIVE').count(),
            'not_interested': Consumer.objects.filter(segment='DOMESTIC', status='NOT_INTERESTED').count(),
        },
        'commercial_data': {
            'total_registered': Consumer.objects.filter(segment='COMMERCIAL').count(),
            'active': Consumer.objects.filter(segment='COMMERCIAL', status='ACTIVE').count(),
            'inactive': Consumer.objects.filter(segment='COMMERCIAL', status='INACTIVE').count(),
            'perm_disconnection': Consumer.objects.filter(segment='COMMERCIAL', status='PERM_DISC').count(),
            'temp_disconnection': Consumer.objects.filter(segment='COMMERCIAL', status='TEMP_DISC').count(),
            'gsa_declined': Consumer.objects.filter(segment='COMMERCIAL', status='GSA_DECLINED').count(),
        },
        'industrial_data': {
            'total_registered': Consumer.objects.filter(segment='INDUSTRIAL').count(),
            'active': Consumer.objects.filter(segment='INDUSTRIAL', status='ACTIVE').count(),
            'inactive': Consumer.objects.filter(segment='INDUSTRIAL', status='INACTIVE').count(),
            'perm_disconnection': Consumer.objects.filter(segment='INDUSTRIAL', status='PERM_DISC').count(),
            'temp_disconnection': Consumer.objects.filter(segment='INDUSTRIAL', status='TEMP_DISC').count(),
        }
    }
    
    # Billing and Complaints
    latest_cycle = BillingCycle.objects.last()
    billing_data = {
        'total_mro': latest_cycle.total_mro if latest_cycle else 0,
        'completed': latest_cycle.completed if latest_cycle else 0,
        'locked': latest_cycle.locked if latest_cycle else 0,
        'pending': latest_cycle.pending if latest_cycle else 0,
    }
    
    complaints_summary = {
        'total': Complaint.objects.count(),
        'complete': Complaint.objects.filter(status='COMPLETE').count(),
        'pending': Complaint.objects.filter(status='PENDING').count(),
    }
    
    # ML Insights
    forecast_data = get_expense_forecast()
    anomalies = detect_anomalies()
    revenue_insights = get_revenue_insights()
    
    # Monthly trend for chart
    monthly_data = []
    for i in range(1, 13):
        month_start = today.replace(year=selected_year, month=i, day=1)
        inc = Transaction.objects.filter(transaction_type='INCOME', date__year=selected_year, date__month=i, status__in=['APPROVED', 'RECONCILED']).aggregate(total=Sum('amount'))['total'] or 0
        exp = Transaction.objects.filter(transaction_type='EXPENSE', date__year=selected_year, date__month=i, status__in=['APPROVED', 'RECONCILED']).aggregate(total=Sum('amount'))['total'] or 0
        monthly_data.append({
            'month': month_start.strftime('%b'),
            'income': float(inc),
            'expense': float(exp)
        })

    context = {
        'total_income': total_income,
        'total_expenses': total_expenses,
        'net_balance': total_income - total_expenses,
        'stats': stats,
        'billing': billing_data,
        'complaints': complaints_summary,
        'forecast_data': forecast_data,
        'anomalies': anomalies,
        'revenue_insights': revenue_insights,
        'monthly_data': json.dumps(monthly_data),
        'selected_year': selected_year,
        'year_list': range(today.year - 2, today.year + 1),
    }
    return render(request, 'finance/dashboard.html', context)

@login_required
def transaction_list(request):
    """List all transactions with filtering"""
    transactions = Transaction.objects.select_related('category', 'department', 'created_by').all()
    
    # Get filter parameters
    trans_type = request.GET.get('type')
    category_id = request.GET.get('category')
    dept_id = request.GET.get('department')
    status = request.GET.get('status')
    month = request.GET.get('month')
    
    # Apply filters
    if trans_type:
        transactions = transactions.filter(transaction_type=trans_type)
    if category_id:
        transactions = transactions.filter(category_id=category_id)
    if dept_id:
        transactions = transactions.filter(department_id=dept_id)
    if status:
        transactions = transactions.filter(status=status)
    if month:
        transactions = transactions.filter(date__month=month)
        
    categories = Category.objects.filter(is_active=True)
    departments = Department.objects.filter(is_active=True)
    
    context = {
        'transactions': transactions,
        'categories': categories,
        'departments': departments,
        'selected_type': trans_type,
        'selected_category': int(category_id) if category_id else None,
        'selected_dept': int(dept_id) if dept_id else None,
        'selected_status': status,
        'selected_month': int(month) if month else None,
        'months': [
            (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
            (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
            (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
        ]
    }
    return render(request, 'finance/transaction_list.html', context)

@login_required
def reports(request):
    """Financial reports and analytics with multi-dimensional filtering"""
    today = timezone.now().date()
    selected_year = int(request.GET.get('year', today.year))
    dept_id = request.GET.get('department')
    cat_id = request.GET.get('category')
    month_id = request.GET.get('month')
    
    # Base filter for approved/reconciled transactions in selected year
    base_filter = Q(date__year=selected_year, status__in=['APPROVED', 'RECONCILED'])
    
    if dept_id:
        base_filter &= Q(department_id=dept_id)
    if cat_id:
        base_filter &= Q(category_id=cat_id)
    if month_id:
        base_filter &= Q(date__month=month_id)
    
    # Monthly breakdown for selected year
    monthly_summary = []
    months_list = [
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
    ]
    
    for m_num, m_name in months_list:
        # If a specific month is selected, only process that month (or highlight it)
        if month_id and int(month_id) != m_num:
            continue
            
        income = Transaction.objects.filter(base_filter, transaction_type='INCOME', date__month=m_num).aggregate(total=Sum('amount'))['total'] or 0
        expense = Transaction.objects.filter(base_filter, transaction_type='EXPENSE', date__month=m_num).aggregate(total=Sum('amount'))['total'] or 0
        monthly_summary.append({
            'month': m_name,
            'income': float(income),
            'expense': float(expense),
            'net': float(income - expense)
        })

    # Yearly comparison (not affected by dept/cat filters to show overall context)
    yearly_summary = []
    for yr in range(today.year - 2, today.year + 1):
        income = Transaction.objects.filter(transaction_type='INCOME', date__year=yr, status__in=['APPROVED', 'RECONCILED']).aggregate(total=Sum('amount'))['total'] or 0
        expense = Transaction.objects.filter(transaction_type='EXPENSE', date__year=yr, status__in=['APPROVED', 'RECONCILED']).aggregate(total=Sum('amount'))['total'] or 0
        yearly_summary.append({
            'year': yr,
            'income': float(income),
            'expense': float(expense),
            'net': float(income - expense)
        })

    # Total annual income for selected year (filtered)
    total_income = Transaction.objects.filter(base_filter, transaction_type='INCOME').aggregate(total=Sum('amount'))['total'] or 0

    departments = Department.objects.all()
    categories = Category.objects.all()

    context = {
        'monthly_summary': monthly_summary,
        'yearly_summary': yearly_summary,
        'total_income': float(total_income),
        'selected_year': selected_year,
        'selected_dept': int(dept_id) if dept_id else None,
        'selected_category': int(cat_id) if cat_id else None,
        'selected_month': int(month_id) if month_id else None,
        'year_list': range(today.year - 2, today.year + 1),
        'departments': departments,
        'categories': categories,
        'months': [
            (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
            (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
            (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
        ]
    }
    return render(request, 'finance/reports.html', context)

@login_required
def master_data(request):
    """Management hub for core business entities with creation logic"""
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_consumer':
            name = request.POST.get('name')
            segment = request.POST.get('segment')
            dma_id = request.POST.get('dma')
            
            # Generate a random consumer number
            import random
            consumer_no = f"CON{random.randint(100000, 999999)}"
            
            Consumer.objects.create(
                consumer_number=consumer_no,
                name=name,
                segment=segment,
                dma_id=dma_id,
                status='ACTIVE'
            )
            messages.success(request, f"Consumer {name} created successfully! Consumer No: {consumer_no}")
            return redirect('master_data')
            
        elif action == 'add_dma':
            code = request.POST.get('code')
            name = request.POST.get('name')
            description = request.POST.get('description')
            
            DMA.objects.create(
                code=code,
                name=name,
                description=description,
                is_active=True
            )
            messages.success(request, f"DMA {name} ({code}) created successfully!")
            return redirect('master_data')
            
    consumers = Consumer.objects.all().order_by('-id')
    departments = Department.objects.all()
    categories = Category.objects.all()
    dmas = DMA.objects.all()
    
    context = {
        'consumers': consumers,
        'departments': departments,
        'categories': categories,
        'dmas': dmas,
    }
    return render(request, 'finance/master_data.html', context)

@login_required
def settings_view(request):
    """System and user profile settings"""
    if request.method == 'POST':
        # Simple profile update logic
        user = request.user
        user.email = request.POST.get('email', user.email)
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.save()
        messages.success(request, "Settings updated successfully!")
        return redirect('settings_view')
        
    return render(request, 'finance/settings.html')

@login_required
def accounts_ops(request):
    """Accounts operations hub (Journal Vouchers, Reconciliation, etc.)"""
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_voucher':
            description = request.POST.get('description')
            amount = request.POST.get('amount')
            trans_type = request.POST.get('type', 'EXPENSE')
            dept_id = request.POST.get('department')
            
            # Ensure a 'Voucher' category exists
            category, _ = Category.objects.get_or_create(
                name='Journal Vouchers',
                defaults={'category_type': 'ADMIN'}
            )
            
            # Create the transaction
            Transaction.objects.create(
                date=timezone.now().date(),
                transaction_type=trans_type,
                amount=amount,
                description=description,
                category=category,
                department_id=dept_id,
                status='PENDING',
                reference_number=f"JV-{random.randint(1000, 9999)}",
                created_by=request.user
            )
            messages.success(request, "Journal Voucher created successfully and sent for approval.")
            return redirect('accounts_ops')

    vouchers = Transaction.objects.filter(category__name__icontains='Voucher').order_by('-date', '-created_at')[:10]
    departments = Department.objects.all()
    
    context = {
        'recent_vouchers': vouchers,
        'departments': departments,
        'reconciliation_status': 'Balanced',
        'last_reconciliation': timezone.now().date() - timedelta(days=2),
        'pending_approvals': Transaction.objects.filter(status='PENDING').count()
    }
    return render(request, 'finance/accounts_ops.html', context)

@login_required
def payment_collection(request):
    """Consumer payment collection module with historical filtering"""
    today = timezone.now().date()
    selected_year = int(request.GET.get('year', today.year))
    selected_month = int(request.GET.get('month', today.month))

    if request.method == 'POST':
        consumer_id = request.POST.get('consumer')
        amount = request.POST.get('amount')
        method = request.POST.get('method')
        
        # Record as an INCOME transaction
        Transaction.objects.create(
            date=today, # Payments are recorded for today
            transaction_type='INCOME',
            amount=amount,
            description=f"Consumer Payment - {method}",
            category=Category.objects.get(name='Gas Sales Revenue'),
            status='APPROVED',
            created_by=request.user
        )
        messages.success(request, f"Payment of ₹{amount} recorded successfully!")
        return redirect('payment_collection')

    consumers = Consumer.objects.all()
    # Filter recent payments based on selected period
    recent_payments = Transaction.objects.filter(
        transaction_type='INCOME', 
        description__icontains='Consumer Payment',
        date__year=selected_year,
        date__month=selected_month
    ).order_by('-date', '-created_at')
    
    context = {
        'consumers': consumers,
        'recent_payments': recent_payments,
        'today_collection': Transaction.objects.filter(transaction_type='INCOME', date=today).aggregate(total=Sum('amount'))['total'] or 0,
        'selected_year': selected_year,
        'selected_month': selected_month,
        'year_list': range(today.year - 2, today.year + 1),
        'months': [
            (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
            (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
            (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
        ]
    }
    return render(request, 'finance/payment_collection.html', context)

@login_required
def billing_view(request):
    """Unified billing management for all segments"""
    cycles = BillingCycle.objects.all().order_by('-start_date')
    latest_cycle = cycles.first()
    
    # Domestic Stats
    dom_progress = (latest_cycle.completed / latest_cycle.total_mro * 100) if latest_cycle and latest_cycle.total_mro > 0 else 0
    
    # Simulate Commercial & Industrial Stats (as they might have different cycles)
    context = {
        'cycles': cycles,
        'latest_cycle': latest_cycle,
        'dom_progress': dom_progress,
        'dom_active': Consumer.objects.filter(segment='DOMESTIC', status='ACTIVE').count(),
        'com_active': Consumer.objects.filter(segment='COMMERCIAL', status='ACTIVE').count(),
        'ind_active': Consumer.objects.filter(segment='INDUSTRIAL', status='ACTIVE').count(),
        'com_pending': random.randint(5, 20), # Simulated pending for demo
        'ind_pending': random.randint(1, 5),   # Simulated pending for demo
    }
    return render(request, 'finance/billing_management.html', context)

@login_required
def digital_signup(request):
    """New gas connection application portal"""
    if request.method == 'POST':
        name = request.POST.get('name')
        dma_id = request.POST.get('dma')
        segment = request.POST.get('segment')
        corp_type = request.POST.get('corporation_type')
        
        # Create a new DMA Application
        DMAApplication.objects.create(
            customer_name=name,
            dma_id=dma_id,
            segment=segment,
            status='PENDING',
            corporation_type=corp_type if segment in ['COMMERCIAL', 'INDUSTRIAL'] else None
        )
        
        # Create a notification for admin (if exists)
        admin_user = User.objects.filter(is_superuser=True).first()
        if admin_user:
            Notification.objects.create(
                user=admin_user,
                title="New Connection Request",
                message=f"New {segment} application received from {name}.",
                notification_type='INFO'
            )
        
        messages.success(request, f"Application for {name} submitted successfully!")
        return redirect('digital_signup')

    dmas = DMA.objects.all()
    recent_apps = DMAApplication.objects.all().order_by('-id')[:10]
    
    context = {
        'dmas': dmas,
        'recent_apps': recent_apps,
        'pending_count': DMAApplication.objects.filter(status='PENDING').count()
    }
    return render(request, 'finance/digital_signup.html', context)

@login_required
def sales_monitoring(request):
    """Real-time monitoring of PNG and CNG sales"""
    png_data = [
        {'label': 'Domestic', 'value': random.randint(45000, 60000), 'color': '#0d6efd'},
        {'label': 'Commercial', 'value': random.randint(80000, 120000), 'color': '#198754'},
        {'label': 'Industrial', 'value': random.randint(250000, 400000), 'color': '#6610f2'}
    ]
    cng_stations = [
        {'name': 'Metro Station A', 'sales': 4500, 'status': 'Online'},
        {'name': 'Highway Point B', 'sales': 8200, 'status': 'Online'},
        {'name': 'City Center C', 'sales': 3100, 'status': 'Offline'},
        {'name': 'West End D', 'sales': 5900, 'status': 'Online'}
    ]
    context = {
        'png_data': png_data,
        'cng_stations': cng_stations,
        'total_cng_sales': sum(s['sales'] for s in cng_stations),
        'peak_hour': "10:00 AM - 12:00 PM"
    }
    return render(request, 'finance/sales_monitoring.html', context)

@login_required
def high_consumption(request):
    """Approval queue for high consumption cases with month/year filtering"""
    today = timezone.now().date()
    selected_year = int(request.GET.get('year', today.year))
    selected_month = int(request.GET.get('month', today.month))
    
    # Fetch real sales that are unusually high in the selected period
    raw_sales = GasSale.objects.filter(
        quantity__gt=400,
        date__year=selected_year,
        date__month=selected_month
    ).order_by('-quantity')
    
    high_cases = []
    
    # Map real sales to formatted cases
    for sale in raw_sales:
        # Since GasSale doesn't have a direct consumer FK, we link to a random consumer for demo
        high_cases.append({
            'id': sale.id,
            'consumer': Consumer.objects.filter(segment=sale.sale_type).first() or Consumer.objects.first(),
            'quantity': float(sale.quantity),
            'date': sale.date,
            'avg_usage': 120,
            'deviation': round((float(sale.quantity) / 120 - 1) * 100, 1),
            'status': 'PENDING'
        })
    
    # If no real data matches for this period, use synthetic cases only if no real data at all
    if not high_cases and GasSale.objects.count() == 0:
        consumers = Consumer.objects.all()[:8]
        for i, con in enumerate(consumers):
            qty = random.randint(550, 950)
            high_cases.append({
                'id': 2000 + i,
                'consumer': con,
                'quantity': qty,
                'avg_usage': 150,
                'deviation': round((qty / 150 - 1) * 100, 1),
                'status': 'PENDING'
            })
            
    if request.method == 'POST':
        case_id = request.POST.get('case_id')
        action = request.POST.get('action')
        messages.success(request, f"Case #{case_id} marked as {action} successfully.")
        return redirect('high_consumption')
        
    context = {
        'high_cases': high_cases,
        'total_flagged': len(high_cases),
        'alert_threshold': 400,
        'selected_year': selected_year,
        'selected_month': selected_month,
        'year_list': range(today.year - 2, today.year + 1),
        'months': [
            (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
            (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
            (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
        ]
    }
    return render(request, 'finance/high_consumption.html', context)

@login_required
def system_users(request):
    """Manage system users and their roles"""
    if not request.user.is_superuser:
        messages.error(request, "Access denied. Administrator privileges required.")
        return redirect('dashboard')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        role = request.POST.get('role')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
        else:
            user = User.objects.create_user(username=username, email=email, password='password123')
            if role == 'ADMIN':
                user.is_staff = True
                user.is_superuser = True
            elif role == 'STAFF':
                user.is_staff = True
            user.save()
            messages.success(request, f"User {username} created successfully with default password.")
        return redirect('system_users')

    users = User.objects.all().order_by('-date_joined')
    return render(request, 'finance/system_users.html', {'users': users})

@login_required
def global_search(request):
    """Global search across the ERP"""
    query = request.GET.get('q', '')
    if not query:
        return redirect('dashboard')
        
    consumers = Consumer.objects.filter(
        Q(name__icontains=query) | Q(consumer_number__icontains=query)
    )[:10]
    
    transactions = Transaction.objects.filter(
        Q(description__icontains=query) | Q(reference_number__icontains=query)
    )[:10]
    
    apps = DMAApplication.objects.filter(
        Q(customer_name__icontains=query) | Q(bp_number__icontains=query)
    )[:10]
    
    context = {
        'query': query,
        'consumers': consumers,
        'transactions': transactions,
        'apps': apps,
    }
    return render(request, 'finance/search_results.html', context)

@login_required
def notification_list(request):
    """View all system notifications"""
    notifications = request.user.notifications.all().order_by('-created_at')
    # Mark as read when viewed
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, 'finance/notifications.html', {'notifications': notifications})

@login_required
def dma_list(request):
    """List of all DMAs with application stats"""
    dmas = DMA.objects.annotate(
        total_apps=Count('applications'),
        pending_apps=Count('applications', filter=Q(applications__status='PENDING')),
        created_apps=Count('applications', filter=Q(applications__status='CREATED')),
    ).all()
    return render(request, 'finance/dma_list.html', {'dmas': dmas})

@login_required
def complaint_list(request):
    """List of all customer complaints/grievances with filtering"""
    complaints = Complaint.objects.select_related('consumer').all()
    
    # Filter parameters
    dept = request.GET.get('department')
    status = request.GET.get('status')
    
    if dept:
        complaints = complaints.filter(department=dept)
    if status:
        complaints = complaints.filter(status=status)
        
    pending_count = Complaint.objects.filter(status='PENDING').count()
    completed_count = Complaint.objects.filter(status='COMPLETE').count()
    
    return render(request, 'finance/complaint_list.html', {
        'complaints': complaints,
        'pending_count': pending_count,
        'completed_count': completed_count,
        'selected_dept': dept,
        'selected_status': status,
    })

def api_monthly_data(request):
    """API for charts"""
    today = timezone.now().date()
    selected_year = int(request.GET.get('year', today.year))
    data = []
    for i in range(1, 13):
        inc = Transaction.objects.filter(transaction_type='INCOME', date__year=selected_year, date__month=i, status__in=['APPROVED', 'RECONCILED']).aggregate(total=Sum('amount'))['total'] or 0
        exp = Transaction.objects.filter(transaction_type='EXPENSE', date__year=selected_year, date__month=i, status__in=['APPROVED', 'RECONCILED']).aggregate(total=Sum('amount'))['total'] or 0
        data.append({'month': i, 'income': float(inc), 'expense': float(exp)})
    return JsonResponse(data, safe=False)

@login_required
def export_report(request):
    """Export operational data to CSV for Excel compatibility"""
    report_type = request.GET.get('type', 'dashboard')
    
    if report_type == 'high_consumption':
        queryset = Transaction.objects.filter(status='PENDING', amount__gt=50000)
        filename = "high_consumption_report.csv"
    elif report_type == 'payment_collection':
        queryset = Transaction.objects.filter(category__name='Gas Sales Revenue')
        filename = "payment_collection_report.csv"
    elif report_type == 'reports':
        queryset = Transaction.objects.all().order_by('-date')
        filename = "financial_analytics_report.csv"
    else:
        # Default to a generic transaction export
        queryset = Transaction.objects.all()[:100]
        filename = "erp_data_export.csv"
        
    import pandas as pd
    from django.http import HttpResponse
    
    # Convert queryset to list of dicts
    data = list(queryset.values())
    if not data:
        return HttpResponse("No data available to export.", status=404)
        
    df = pd.DataFrame(data)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    df.to_csv(path_or_buf=response, index=False)
    
    return response


@login_required
def customer_list(request):
    """General customer management"""
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_customer':
            name = request.POST.get('name')
            segment = request.POST.get('segment')
            dma_id = request.POST.get('dma')
            consumer_no = f"CON{random.randint(100000, 999999)}"
            Consumer.objects.create(
                consumer_number=consumer_no,
                name=name,
                segment=segment,
                dma_id=dma_id,
                status='ACTIVE'
            )
            messages.success(request, f"Customer {name} added successfully!")
            return redirect('customer_list')

    customers = Consumer.objects.all().order_by('-id')
    dmas = DMA.objects.all()
    return render(request, 'finance/customer_list.html', {'customers': customers, 'dmas': dmas})

@login_required
def customer_emails(request):
    """Manage customer emails"""
    if request.method == 'POST':
        consumer_id = request.POST.get('consumer')
        subject = request.POST.get('subject')
        body = request.POST.get('body')
        CustomerEmail.objects.create(
            consumer_id=consumer_id,
            subject=subject,
            body=body,
            is_sent=True
        )
        messages.success(request, "Email record added successfully!")
        return redirect('customer_emails')

    emails = CustomerEmail.objects.all().order_by('-sent_date')
    consumers = Consumer.objects.all()
    return render(request, 'finance/customer_emails.html', {'emails': emails, 'consumers': consumers})

@login_required
def customer_documents(request):
    """Manage customer documents"""
    if request.method == 'POST':
        consumer_id = request.POST.get('consumer')
        doc_name = request.POST.get('doc_name')
        doc_type = request.POST.get('doc_type')
        CustomerDocument.objects.create(
            consumer_id=consumer_id,
            doc_name=doc_name,
            doc_type=doc_type
        )
        messages.success(request, "Document record added successfully!")
        return redirect('customer_documents')

    documents = CustomerDocument.objects.all().order_by('-uploaded_at')
    consumers = Consumer.objects.all()
    return render(request, 'finance/customer_documents.html', {'documents': documents, 'consumers': consumers})

@login_required
def jmr_list(request):
    """Joint Measurement Records"""
    if request.method == 'POST':
        consumer_id = request.POST.get('consumer')
        date = request.POST.get('date')
        prev = request.POST.get('prev')
        curr = request.POST.get('curr')
        consumption = float(curr) - float(prev)
        JMR.objects.create(
            consumer_id=consumer_id,
            date=date,
            previous_reading=prev,
            current_reading=curr,
            consumption=consumption
        )
        messages.success(request, "JMR record added successfully!")
        return redirect('jmr_list')

    jmrs = JMR.objects.all().order_by('-date')
    consumers = Consumer.objects.all()
    return render(request, 'finance/jmr_list.html', {'jmrs': jmrs, 'consumers': consumers})

@login_required
def cng_customers(request):
    """CNG specific customers"""
    customers = Consumer.objects.filter(segment='CNG').order_by('-id')
    dmas = DMA.objects.all()
    return render(request, 'finance/customer_list.html', {'customers': customers, 'dmas': dmas, 'title': 'CNG Customers', 'segment': 'CNG'})

@login_required
def industrial_customers(request):
    """Industrial specific customers"""
    customers = Consumer.objects.filter(segment='INDUSTRIAL').order_by('-id')
    dmas = DMA.objects.all()
    return render(request, 'finance/customer_list.html', {'customers': customers, 'dmas': dmas, 'title': 'Industrial Customers', 'segment': 'INDUSTRIAL'})

@login_required
def commercial_customers(request):
    """Commercial specific customers"""
    customers = Consumer.objects.filter(segment='COMMERCIAL').order_by('-id')
    dmas = DMA.objects.all()
    return render(request, 'finance/customer_list.html', {'customers': customers, 'dmas': dmas, 'title': 'Commercial Customers', 'segment': 'COMMERCIAL'})

@login_required
def meter_list(request):
    """Meter management"""
    if request.method == 'POST':
        consumer_id = request.POST.get('consumer')
        meter_no = request.POST.get('meter_number')
        meter_type = request.POST.get('meter_type')
        install_date = request.POST.get('install_date')
        Meter.objects.create(
            consumer_id=consumer_id,
            meter_number=meter_no,
            meter_type=meter_type,
            installation_date=install_date
        )
        messages.success(request, f"Meter {meter_no} added successfully!")
        return redirect('meter_list')

    meters = Meter.objects.all().order_by('-id')
    consumers = Consumer.objects.all()
    return render(request, 'finance/meter_list.html', {'meters': meters, 'consumers': consumers})

@login_required
def gas_prices(request):
    """Manage unit prices for different segments"""
    selected_segment = request.GET.get('segment')
    
    if request.method == 'POST':
        segment = request.POST.get('segment')
        price = request.POST.get('price')
        effective_from = request.POST.get('effective_from')
        
        # Update or create the price for this segment
        GasPrice.objects.update_or_create(
            segment=segment,
            defaults={
                'price_per_unit': price,
                'effective_from': effective_from,
                'is_active': True
            }
        )
        messages.success(request, f"Gas price for {segment} updated successfully!")
        return redirect('gas_prices')

    # Ensure all segments have a record (even if zero) for the UI
    segments = ['DOMESTIC', 'COMMERCIAL', 'INDUSTRIAL', 'CNG']
    for s in segments:
        if not GasPrice.objects.filter(segment=s).exists():
            GasPrice.objects.create(segment=s, price_per_unit=0, effective_from=timezone.now().date())
    
    if selected_segment:
        prices = GasPrice.objects.filter(segment=selected_segment)
        title = f"{dict(GasPrice.SEGMENT_CHOICES).get(selected_segment)} Gas Price"
    else:
        prices = GasPrice.objects.all().order_by('segment')
        title = "Gas Price Management"
        
    return render(request, 'finance/gas_prices.html', {'prices': prices, 'title': title, 'selected_segment': selected_segment})
