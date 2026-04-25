from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date, timedelta
from decimal import Decimal

from .models import (
    Category, Department, DMA, DMAApplication, Consumer,
    Transaction, GasSale, BillingCycle, Complaint, Notification
)


# ==================== Model Tests ====================

class CategoryModelTest(TestCase):
    """Tests for Category model"""
    
    def setUp(self):
        self.category = Category.objects.create(
            name='Test Category',
            category_type='DMA',
            description='Test description',
            budget_limit=Decimal('10000.00'),
            is_active=True
        )
    
    def test_category_creation(self):
        """Test category is created correctly"""
        self.assertEqual(self.category.name, 'Test Category')
        self.assertEqual(self.category.category_type, 'DMA')
        self.assertTrue(self.category.is_active)
    
    def test_category_str(self):
        """Test category string representation"""
        self.assertIn('Test Category', str(self.category))
        self.assertIn('DMA Operations', str(self.category))
    
    def test_category_ordering(self):
        """Test category ordering by category_type and name"""
        cat2 = Category.objects.create(name='Alpha', category_type='GAS_SALE')
        cat1 = Category.objects.create(name='Beta', category_type='DMA')
        categories = list(Category.objects.filter(
            category_type__in=['DMA', 'GAS_SALE']
        ))
        # DMA should come before GAS_SALE alphabetically
        self.assertEqual(categories[0].category_type, 'DMA')


class DepartmentModelTest(TestCase):
    """Tests for Department model"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='manager', password='test123')
        self.department = Department.objects.create(
            name='IT Department',
            code='IT001',
            budget=Decimal('50000.00'),
            manager=self.user,
            is_active=True
        )
    
    def test_department_creation(self):
        """Test department is created correctly"""
        self.assertEqual(self.department.name, 'IT Department')
        self.assertEqual(self.department.code, 'IT001')
        self.assertEqual(self.department.budget, Decimal('50000.00'))
    
    def test_department_str(self):
        """Test department string representation"""
        self.assertIn('IT001', str(self.department))
        self.assertIn('IT Department', str(self.department))
    
    def test_department_unique_code(self):
        """Test department code must be unique"""
        with self.assertRaises(Exception):
            Department.objects.create(name='Another', code='IT001')


class DMAModelTest(TestCase):
    """Tests for DMA model"""
    
    def setUp(self):
        self.dma = DMA.objects.create(
            name='Central DMA',
            code='DMA001',
            description='Central district',
            is_active=True
        )
    
    def test_dma_creation(self):
        """Test DMA is created correctly"""
        self.assertEqual(self.dma.name, 'Central DMA')
        self.assertEqual(self.dma.code, 'DMA001')
        self.assertTrue(self.dma.is_active)
    
    def test_dma_str(self):
        """Test DMA string representation"""
        self.assertIn('DMA001', str(self.dma))
        self.assertIn('Central DMA', str(self.dma))
    
    def test_dma_unique_code(self):
        """Test DMA code must be unique"""
        with self.assertRaises(Exception):
            DMA.objects.create(name='Another', code='DMA001')


class DMAApplicationModelTest(TestCase):
    """Tests for DMAApplication model"""
    
    def setUp(self):
        self.dma = DMA.objects.create(name='Test DMA', code='DMA001')
        self.application = DMAApplication.objects.create(
            dma=self.dma,
            customer_name='John Doe',
            status='PENDING',
            corporation_type='PVT_LTD'
        )
    
    def test_application_creation(self):
        """Test DMA application is created correctly"""
        self.assertEqual(self.application.customer_name, 'John Doe')
        self.assertEqual(self.application.status, 'PENDING')
        self.assertEqual(self.application.corporation_type, 'PVT_LTD')
    
    def test_application_str(self):
        """Test application string representation"""
        self.assertIn('John Doe', str(self.application))
        self.assertIn('BP Pending', str(self.application))
    
    def test_application_status_choices(self):
        """Test all status choices work"""
        statuses = ['PENDING', 'CREATED', 'REJECTED', 'DELETED', 'DOC_PENDING']
        for status in statuses:
            app = DMAApplication.objects.create(
                dma=self.dma,
                customer_name=f'Test {status}',
                status=status
            )
            self.assertEqual(app.status, status)


class ConsumerModelTest(TestCase):
    """Tests for Consumer model"""
    
    def setUp(self):
        self.dma = DMA.objects.create(name='Test DMA', code='DMA001')
        self.consumer = Consumer.objects.create(
            consumer_number='CON001',
            name='Test Consumer',
            segment='DOMESTIC',
            status='ACTIVE',
            dma=self.dma,
            address='123 Test Street'
        )
    
    def test_consumer_creation(self):
        """Test consumer is created correctly"""
        self.assertEqual(self.consumer.consumer_number, 'CON001')
        self.assertEqual(self.consumer.name, 'Test Consumer')
        self.assertEqual(self.consumer.segment, 'DOMESTIC')
        self.assertEqual(self.consumer.status, 'ACTIVE')
    
    def test_consumer_str(self):
        """Test consumer string representation"""
        self.assertIn('CON001', str(self.consumer))
        self.assertIn('Test Consumer', str(self.consumer))
    
    def test_consumer_unique_number(self):
        """Test consumer number must be unique"""
        with self.assertRaises(Exception):
            Consumer.objects.create(
                consumer_number='CON001',
                name='Another',
                segment='DOMESTIC'
            )
    
    def test_is_corporation_property(self):
        """Test is_corporation property"""
        # Domestic should not be corporation
        self.assertFalse(self.consumer.is_corporation)
        
        # Commercial should be corporation
        commercial = Consumer.objects.create(
            consumer_number='CON002',
            name='Commercial Corp',
            segment='COMMERCIAL',
            status='ACTIVE'
        )
        self.assertTrue(commercial.is_corporation)
        
        # Industrial should be corporation
        industrial = Consumer.objects.create(
            consumer_number='CON003',
            name='Industrial Ltd',
            segment='INDUSTRIAL',
            status='ACTIVE'
        )
        self.assertTrue(industrial.is_corporation)
    
    def test_consumer_segment_choices(self):
        """Test all segment choices work"""
        segments = ['DOMESTIC', 'COMMERCIAL', 'INDUSTRIAL']
        for segment in segments:
            consumer = Consumer.objects.create(
                consumer_number=f'CON_{segment}',
                name=f'Test {segment}',
                segment=segment,
                status='ACTIVE'
            )
            self.assertEqual(consumer.segment, segment)
    
    def test_consumer_status_choices(self):
        """Test all status choices work"""
        statuses = ['ACTIVE', 'INACTIVE', 'PERM_DISC', 'TEMP_DISC', 'NOT_INTERESTED', 'GSA_DECLINED']
        for status in statuses:
            consumer = Consumer.objects.create(
                consumer_number=f'CON_{status}',
                name=f'Test {status}',
                segment='DOMESTIC',
                status=status
            )
            self.assertEqual(consumer.status, status)


class TransactionModelTest(TestCase):
    """Tests for Transaction model"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='test123')
        self.category = Category.objects.create(name='Test', category_type='DMA')
        self.department = Department.objects.create(name='IT', code='IT001')
        self.transaction = Transaction.objects.create(
            date=date.today(),
            transaction_type='INCOME',
            amount=Decimal('1000.00'),
            description='Test income',
            category=self.category,
            department=self.department,
            status='PENDING',
            reference_number='REF001',
            created_by=self.user
        )
    
    def test_transaction_creation(self):
        """Test transaction is created correctly"""
        self.assertEqual(self.transaction.transaction_type, 'INCOME')
        self.assertEqual(self.transaction.amount, Decimal('1000.00'))
        self.assertEqual(self.transaction.description, 'Test income')
        self.assertEqual(self.transaction.status, 'PENDING')
    
    def test_transaction_str(self):
        """Test transaction string representation"""
        self.assertIn('Test income', str(self.transaction))
        self.assertIn('1000', str(self.transaction))
    
    def test_transaction_type_choices(self):
        """Test transaction type choices"""
        types = ['INCOME', 'EXPENSE']
        for t in types:
            txn = Transaction.objects.create(
                date=date.today(),
                transaction_type=t,
                amount=Decimal('100.00'),
                description=f'Test {t}',
                category=self.category,
                status='PENDING'
            )
            self.assertEqual(txn.transaction_type, t)
    
    def test_transaction_status_choices(self):
        """Test transaction status choices"""
        statuses = ['PENDING', 'APPROVED', 'REJECTED', 'RECONCILED']
        for status in statuses:
            txn = Transaction.objects.create(
                date=date.today(),
                transaction_type='INCOME',
                amount=Decimal('100.00'),
                description=f'Test {status}',
                category=self.category,
                status=status
            )
            self.assertEqual(txn.status, status)


class GasSaleModelTest(TestCase):
    """Tests for GasSale model"""
    
    def setUp(self):
        self.gas_sale = GasSale.objects.create(
            date=date.today(),
            sale_type='CNG',
            quantity=Decimal('100.500'),
            amount=Decimal('5000.00')
        )
    
    def test_gas_sale_creation(self):
        """Test gas sale is created correctly"""
        self.assertEqual(self.gas_sale.sale_type, 'CNG')
        self.assertEqual(self.gas_sale.quantity, Decimal('100.500'))
        self.assertEqual(self.gas_sale.amount, Decimal('5000.00'))
    
    def test_gas_sale_str(self):
        """Test gas sale string representation"""
        self.assertIn('CNG', str(self.gas_sale))
        self.assertIn('100.500', str(self.gas_sale))
    
    def test_gas_sale_type_choices(self):
        """Test all sale type choices"""
        sale_types = ['CNG', 'DOMESTIC', 'COMMERCIAL', 'INDUSTRIAL']
        for sale_type in sale_types:
            gs = GasSale.objects.create(
                date=date.today(),
                sale_type=sale_type,
                quantity=Decimal('10.00'),
                amount=Decimal('100.00')
            )
            self.assertEqual(gs.sale_type, sale_type)


class BillingCycleModelTest(TestCase):
    """Tests for BillingCycle model"""
    
    def setUp(self):
        self.cycle = BillingCycle.objects.create(
            name='January 2026',
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
            total_mro=100,
            completed=80,
            locked=10,
            pending=10
        )
    
    def test_billing_cycle_creation(self):
        """Test billing cycle is created correctly"""
        self.assertEqual(self.cycle.name, 'January 2026')
        self.assertEqual(self.cycle.total_mro, 100)
        self.assertEqual(self.cycle.completed, 80)
    
    def test_billing_cycle_str(self):
        """Test billing cycle string representation"""
        self.assertEqual(str(self.cycle), 'January 2026')


class ComplaintModelTest(TestCase):
    """Tests for Complaint model"""
    
    def setUp(self):
        self.dma = DMA.objects.create(name='Test DMA', code='DMA001')
        self.consumer = Consumer.objects.create(
            consumer_number='CON001',
            name='Test',
            segment='DOMESTIC',
            status='ACTIVE',
            dma=self.dma
        )
        self.complaint = Complaint.objects.create(
            complaint_number='COMP001',
            department='TECHNICAL',
            description='Test complaint',
            consumer=self.consumer,
            status='PENDING'
        )
    
    def test_complaint_creation(self):
        """Test complaint is created correctly"""
        self.assertEqual(self.complaint.complaint_number, 'COMP001')
        self.assertEqual(self.complaint.department, 'TECHNICAL')
        self.assertEqual(self.complaint.status, 'PENDING')
    
    def test_complaint_str(self):
        """Test complaint string representation"""
        self.assertIn('COMP001', str(self.complaint))
        self.assertIn('Pending', str(self.complaint))
    
    def test_complaint_unique_number(self):
        """Test complaint number must be unique"""
        with self.assertRaises(Exception):
            Complaint.objects.create(
                complaint_number='COMP001',
                department='TECHNICAL',
                description='Another'
            )
    
    def test_complaint_department_choices(self):
        """Test all department choices"""
        depts = ['TECHNICAL', 'BILLING', 'CUSTOMER_SERVICE', 'SAFETY', 'METER']
        for dept in depts:
            comp = Complaint.objects.create(
                complaint_number=f'COMP_{dept}',
                department=dept,
                description=f'Test {dept}'
            )
            self.assertEqual(comp.department, dept)
    
    def test_complaint_status_choices(self):
        """Test all status choices"""
        statuses = ['PENDING', 'IN_PROGRESS', 'COMPLETE']
        for status in statuses:
            comp = Complaint.objects.create(
                complaint_number=f'COMP_{status}',
                department='TECHNICAL',
                description=f'Test {status}',
                status=status
            )
            self.assertEqual(comp.status, status)


class NotificationModelTest(TestCase):
    """Tests for Notification model"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='notifuser', password='test123')
        self.notification = Notification.objects.create(
            user=self.user,
            title='Test Notification',
            message='Test message',
            is_read=False,
            notification_type='INFO'
        )
    
    def test_notification_creation(self):
        """Test notification is created correctly"""
        self.assertEqual(self.notification.title, 'Test Notification')
        self.assertEqual(self.notification.message, 'Test message')
        self.assertFalse(self.notification.is_read)
        self.assertEqual(self.notification.notification_type, 'INFO')
    
    def test_notification_str(self):
        """Test notification string representation"""
        self.assertEqual(str(self.notification), 'Test Notification')
    
    def test_notification_type_choices(self):
        """Test all notification type choices"""
        types = ['INFO', 'WARNING', 'DANGER', 'SUCCESS']
        for nt in types:
            notif = Notification.objects.create(
                user=self.user,
                title=f'Test {nt}',
                message='Test',
                notification_type=nt
            )
            self.assertEqual(notif.notification_type, nt)


# ==================== View Tests ====================

class DashboardViewTest(TestCase):
    """Tests for dashboard view"""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='test123')
        self.client.force_login(self.user)
        
        # Create test data
        self.dma = DMA.objects.create(name='Test DMA', code='DMA001')
        self.category = Category.objects.create(name='Test', category_type='DMA')
        
        # Create transactions
        Transaction.objects.create(
            date=date(2026, 1, 15),
            transaction_type='INCOME',
            amount=Decimal('10000.00'),
            description='Test Income',
            category=self.category,
            status='APPROVED'
        )
        Transaction.objects.create(
            date=date(2026, 2, 15),
            transaction_type='EXPENSE',
            amount=Decimal('5000.00'),
            description='Test Expense',
            category=self.category,
            status='APPROVED'
        )
    
    def test_dashboard_view_requires_login(self):
        """Test dashboard requires authentication"""
        self.client.logout()
        response = self.client.get('/')
        # Should redirect to login
        self.assertIn(response.status_code, [302, 301])
    
    def test_dashboard_view_loads(self):
        """Test dashboard loads successfully"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_dashboard_context_data(self):
        """Test dashboard has correct context data"""
        response = self.client.get('/')
        self.assertIn('stats', response.context)
        self.assertIn('total_income', response.context)
        self.assertIn('total_expenses', response.context)
    
    def test_dashboard_year_filter(self):
        """Test dashboard year filter works"""
        response = self.client.get('/?year=2025')
        self.assertEqual(response.status_code, 200)


class LoginViewTest(TestCase):
    """Tests for login view"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
    
    def test_login_page_loads(self):
        """Test login page loads"""
        response = self.client.get('/login/')
        self.assertEqual(response.status_code, 200)
    
    def test_login_success(self):
        """Test successful login"""
        response = self.client.post('/login/', {
            'username': 'testuser',
            'password': 'testpass123'
        })
        # Should redirect after login
        self.assertIn(response.status_code, [302, 301])
    
    def test_login_failure(self):
        """Test failed login with wrong password"""
        response = self.client.post('/login/', {
            'username': 'testuser',
            'password': 'wrongpass'
        })
        # Should return to login page with error
        self.assertEqual(response.status_code, 200)


# ==================== URL Tests ====================

class URLTests(TestCase):
    """Tests for URL routing"""
    
    def test_dashboard_url(self):
        """Test dashboard URL resolves"""
        from django.urls import reverse
        url = reverse('dashboard')
        self.assertEqual(url, '/')
    
    def test_transaction_list_url(self):
        """Test transaction list URL resolves"""
        from django.urls import reverse
        url = reverse('transaction_list')
        self.assertEqual(url, '/transactions/')
    
    def test_reports_url(self):
        """Test reports URL resolves"""
        from django.urls import reverse
        url = reverse('reports')
        self.assertEqual(url, '/reports/')
    
    def test_master_data_url(self):
        """Test master data URL resolves"""
        from django.urls import reverse
        url = reverse('master_data')
        self.assertEqual(url, '/master-data/')
