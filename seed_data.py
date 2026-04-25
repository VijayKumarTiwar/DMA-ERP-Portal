import os
import django
import random
from datetime import datetime, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from finance.models import Category, Department, DMA, DMAApplication, Consumer, Transaction, GasSale, BillingCycle, Complaint

def seed_data():
    print("Clearing existing data...")
    # Delete children first to avoid ProtectedError
    Transaction.objects.all().delete()
    Complaint.objects.all().delete()
    DMAApplication.objects.all().delete()
    Consumer.objects.all().delete()
    GasSale.objects.all().delete()
    
    # Then delete parents
    Category.objects.all().delete()
    Department.objects.all().delete()
    DMA.objects.all().delete()
    BillingCycle.objects.all().delete()

    print("Seeding data...")
    
    # Create Superuser
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@example.com', 'admin')
        print("Superuser 'admin' created (pass: admin)")

    # Categories
    categories = [
        ('Gas Sales Revenue', 'REVENUE'),
        ('Infrastructure Maintenance', 'OPERATING'),
        ('Administrative Expenses', 'ADMIN'),
        ('DMA Operations', 'DMA'),
        ('Customer Service', 'OPERATING'),
        ('IT Infrastructure', 'IT'),
    ]
    cat_objs = []
    for name, ctype in categories:
        cat, _ = Category.objects.get_or_create(name=name, category_type=ctype, budget_limit=1000000)
        cat_objs.append(cat)

    # Departments
    depts = [('Finance', 'FIN'), ('Operations', 'OPS'), ('Marketing', 'MKT')]
    dept_objs = []
    for name, code in depts:
        d, _ = Department.objects.get_or_create(name=name, code=code)
        dept_objs.append(d)

    # DMAs
    dma_names = ['Zone A-1', 'Zone B-2', 'Zone C-3']
    dma_objs = []
    for name in dma_names:
        dma, _ = DMA.objects.get_or_create(name=name, code=name.replace(' ', ''))
        dma_objs.append(dma)

    # Best Companies (Industrial/Commercial)
    best_companies = [
        ('Tata Consultancy Services', 'PUB_LTD', 'INDUSTRIAL'),
        ('Reliance Industries', 'PUB_LTD', 'INDUSTRIAL'),
        ('Infosys Limited', 'PUB_LTD', 'COMMERCIAL'),
        ('HDFC Bank', 'PUB_LTD', 'COMMERCIAL'),
        ('Wipro Limited', 'PUB_LTD', 'INDUSTRIAL'),
        ('Adani Enterprises', 'PUB_LTD', 'INDUSTRIAL'),
        ('Bharti Airtel', 'PUB_LTD', 'COMMERCIAL'),
        ('ITC Limited', 'PUB_LTD', 'INDUSTRIAL'),
        ('Larsen & Toubro', 'PUB_LTD', 'INDUSTRIAL'),
        ('Mahindra & Mahindra', 'PUB_LTD', 'INDUSTRIAL'),
    ]

    # Applications
    for i in range(40):
        is_company = random.random() > 0.6
        if is_company:
            c_name, c_type, segment = random.choice(best_companies)
        else:
            c_name = f"Customer {i}"
            c_type = None
            segment = 'DOMESTIC'

        DMAApplication.objects.create(
            dma=random.choice(dma_objs),
            customer_name=c_name,
            status=random.choice(['PENDING', 'CREATED', 'REJECTED', 'DOC_PENDING']),
            bp_number=f"BP{1000+i}" if random.random() > 0.3 else None,
            corporation_type=c_type
        )

    # Consumers
    for i in range(20):
        # Add some individuals
        Consumer.objects.create(
            consumer_number=f"CONS{2000+i}",
            name=f"Individual {i}",
            segment='DOMESTIC',
            status=random.choice(['ACTIVE', 'INACTIVE']),
            dma=random.choice(dma_objs)
        )

    # Add Best Companies as Consumers
    for i, (name, c_type, segment) in enumerate(best_companies):
        Consumer.objects.create(
            consumer_number=f"CORP{3000+i}",
            name=name,
            segment=segment,
            status='ACTIVE',
            dma=random.choice(dma_objs),
            corporation_type=c_type
        )

    # Transactions (Historical for ML)
    base_date = datetime.now().date() - timedelta(days=180)
    for i in range(200):
        date = base_date + timedelta(days=i)
        # Income
        Transaction.objects.create(
            date=date,
            transaction_type='INCOME',
            amount=random.randint(50000, 150000),
            description=f"Revenue collection {date}",
            category=cat_objs[0],
            status='APPROVED'
        )
        # Expense
        Transaction.objects.create(
            date=date,
            transaction_type='EXPENSE',
            amount=random.randint(30000, 90000),
            description=f"Operational expense {date}",
            category=random.choice(cat_objs[1:]),
            status='APPROVED'
        )

    # Gas Sales
    for i in range(30):
        date = datetime.now().date() - timedelta(days=i)
        for stype in ['CNG', 'DOMESTIC', 'COMMERCIAL', 'INDUSTRIAL']:
            GasSale.objects.create(
                date=date,
                sale_type=stype,
                quantity=random.randint(100, 500),
                amount=random.randint(10000, 50000)
            )

    # Billing Cycle
    BillingCycle.objects.create(
        name="April 2026 Cycle",
        start_date=datetime.now().date() - timedelta(days=30),
        end_date=datetime.now().date(),
        total_mro=8378,
        completed=6924,
        locked=1176,
        pending=248
    )

    # Complaints
    for i in range(20):
        Complaint.objects.create(
            complaint_number=f"COMP{5000+i}",
            department=random.choice(['TECHNICAL', 'BILLING', 'SAFETY']),
            description="Sample complaint text",
            status=random.choice(['PENDING', 'IN_PROGRESS', 'COMPLETE'])
        )

    print("Data seeding complete!")

if __name__ == '__main__':
    seed_data()
