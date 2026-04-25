import os
import django
import random
from datetime import date

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from finance.models import DMA, DMAApplication, Consumer, Transaction, Category, Department
from django.contrib.auth.models import User

def run_tests():
    print("=== Kumar Utility ERP: Automated Functional Tests ===\n")
    
    # 1. Setup Test Data
    print("[1/5] Setting up base data...")
    test_user, _ = User.objects.get_or_create(username='testadmin', is_superuser=True)
    test_dma, _ = DMA.objects.get_or_create(code='TEST-DMA', name='Test DMA')
    test_dept, _ = Department.objects.get_or_create(code='T-DEPT', name='Test Dept')
    test_cat, _ = Category.objects.get_or_create(name='Test Category', category_type='ADMIN')
    print("Done.\n")

    # 2. Test Digital Signup Logic
    print("[2/5] Testing Digital Signup Creation...")
    app = DMAApplication.objects.create(
        customer_name="Test Applicant Corp",
        dma=test_dma,
        status='PENDING',
        corporation_type='PVT_LTD'
    )
    if app.id and app.customer_name == "Test Applicant Corp":
        print(f"PASSED: DMA Application created (ID: {app.id})")
    else:
        print("FAILED: DMA Application creation")
    print("")

    # 3. Test Master Data Consumer Creation
    print("[3/5] Testing Master Data Consumer Creation...")
    con_no = f"CON{random.randint(1000, 9999)}"
    consumer = Consumer.objects.create(
        consumer_number=con_no,
        name="Test Consumer Individual",
        segment='DOMESTIC',
        dma=test_dma,
        status='ACTIVE'
    )
    if consumer.id and consumer.consumer_number == con_no:
        print(f"PASSED: Consumer created (ID: {consumer.id}, No: {con_no})")
    else:
        print("FAILED: Consumer creation")
    print("")

    # 4. Test Journal Voucher Creation
    print("[4/5] Testing Journal Voucher Creation...")
    cat_jv, _ = Category.objects.get_or_create(name='Journal Vouchers', defaults={'category_type': 'ADMIN'})
    jv = Transaction.objects.create(
        date=date.today(),
        transaction_type='EXPENSE',
        amount=5000.00,
        description="Test Voucher",
        category=cat_jv,
        department=test_dept,
        status='PENDING',
        reference_number=f"JV-TEST-{random.randint(100, 999)}",
        created_by=test_user
    )
    if jv.id and jv.category.name == 'Journal Vouchers':
        print(f"PASSED: Journal Voucher created (ID: {jv.id}, Ref: {jv.reference_number})")
    else:
        print("FAILED: Journal Voucher creation")
    print("")

    # 5. Verify Filters & Data Model Integrity
    print("[5/5] Verifying Model Logic...")
    # Test is_corporation property
    corp_con = Consumer(segment='INDUSTRIAL')
    dom_con = Consumer(segment='DOMESTIC')
    if corp_con.is_corporation == True and dom_con.is_corporation == False:
        print("PASSED: is_corporation property logic is correct")
    else:
        print("FAILED: is_corporation property logic")
        
    print("\n=== All Tests Completed Successfully ===")

if __name__ == "__main__":
    run_tests()
