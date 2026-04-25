from django.db import models
from django.contrib.auth.models import User

CORPORATION_TYPES = [
    ('PVT_LTD', 'Private Limited'),
    ('PUB_LTD', 'Public Limited'),
    ('LLP', 'Limited Liability Partnership'),
    ('PARTNERSHIP', 'Partnership'),
    ('PROPRIETORSHIP', 'Sole Proprietorship'),
    ('GOVT', 'Government Corporation'),
    ('NGO', 'Non-Profit Organization'),
]


class Category(models.Model):
    """Corporate expense/revenue categories"""
    CATEGORY_TYPES = [
        ('DMA', 'DMA Operations'),
        ('GAS_SALE', 'Gas Sales'),
        ('DOMESTIC', 'Domestic Segment'),
        ('COMMERCIAL', 'Commercial Segment'),
        ('INDUSTRIAL', 'Industrial Segment'),
        ('CNG', 'CNG Operations'),
        ('REVENUE', 'Revenue'),
        ('OPERATING', 'Operating Expense'),
        ('CAPEX', 'Capital Expenditure'),
        ('ADMIN', 'Administrative'),
        ('HR', 'Human Resources'),
        ('IT', 'Information Technology'),
    ]

    name = models.CharField(max_length=100)
    category_type = models.CharField(max_length=30, choices=CATEGORY_TYPES)
    description = models.TextField(blank=True)
    budget_limit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['category_type', 'name']

    def __str__(self):
        return f"{self.get_category_type_display()} - {self.name}"


class Department(models.Model):
    """Corporate departments"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.name}"


class DMA(models.Model):
    """District Metered Area"""
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "DMAs"

    def __str__(self):
        return f"{self.code} - {self.name}"


class DMAApplication(models.Model):
    """Customer applications for gas connections"""
    STATUS_CHOICES = [
        ('PENDING', 'BP Pending'),
        ('CREATED', 'BP Created'),
        ('REJECTED', 'Rejected'),
        ('DELETED', 'Deleted'),
        ('DOC_PENDING', 'Document Pending'),
    ]

    dma = models.ForeignKey(DMA, on_delete=models.CASCADE, related_name='applications')
    customer_name = models.CharField(max_length=255)
    application_date = models.DateField(auto_now_add=True)
    segment = models.CharField(max_length=20, choices=[('DOMESTIC', 'Domestic'), ('COMMERCIAL', 'Commercial'), ('INDUSTRIAL', 'Industrial')], default='DOMESTIC')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    bp_number = models.CharField(max_length=50, blank=True, null=True)
    corporation_type = models.CharField(max_length=30, choices=CORPORATION_TYPES, blank=True, null=True)
    not_interested = models.BooleanField(default=False)
    verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.customer_name} - {self.get_status_display()}"


class Consumer(models.Model):
    """Consumer records for domestic/commercial/industrial segments"""
    SEGMENT_CHOICES = [
        ('DOMESTIC', 'Domestic'),
        ('COMMERCIAL', 'Commercial'),
        ('INDUSTRIAL', 'Industrial'),
        ('CNG', 'CNG'),
    ]
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
        ('PERM_DISC', 'Permanent Disconnection'),
        ('TEMP_DISC', 'Temporary Disconnection'),
        ('NOT_INTERESTED', 'Not Interested'),
        ('GSA_DECLINED', 'GSA Declined'),
    ]

    consumer_number = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    segment = models.CharField(max_length=20, choices=SEGMENT_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    dma = models.ForeignKey(DMA, on_delete=models.SET_NULL, null=True, blank=True)
    corporation_type = models.CharField(max_length=30, choices=CORPORATION_TYPES, blank=True, null=True)
    address = models.TextField(blank=True)
    registered_date = models.DateField(auto_now_add=True)

    @property
    def is_corporation(self):
        return self.segment in ['COMMERCIAL', 'INDUSTRIAL']

    def __str__(self):
        return f"{self.consumer_number} - {self.name}"


class CustomerEmail(models.Model):
    """Emails sent to/from customers"""
    consumer = models.ForeignKey(Consumer, on_delete=models.CASCADE, related_name='emails')
    subject = models.CharField(max_length=255)
    body = models.TextField()
    sent_date = models.DateTimeField(auto_now_add=True)
    is_sent = models.BooleanField(default=False)

    def __str__(self):
        return f"Email to {self.consumer.name}: {self.subject}"


class CustomerDocument(models.Model):
    """Documents uploaded for/by customers"""
    consumer = models.ForeignKey(Consumer, on_delete=models.CASCADE, related_name='documents')
    doc_name = models.CharField(max_length=255)
    doc_type = models.CharField(max_length=100)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_path = models.CharField(max_length=500, blank=True) # For demo, we'll use a path

    def __str__(self):
        return f"{self.doc_name} for {self.consumer.name}"


class JMR(models.Model):
    """Joint Measurement Record"""
    consumer = models.ForeignKey(Consumer, on_delete=models.CASCADE, related_name='jmrs')
    date = models.DateField()
    previous_reading = models.DecimalField(max_digits=12, decimal_places=2)
    current_reading = models.DecimalField(max_digits=12, decimal_places=2)
    consumption = models.DecimalField(max_digits=12, decimal_places=2)
    remarks = models.TextField(blank=True)

    def __str__(self):
        return f"JMR for {self.consumer.name} on {self.date}"


class Meter(models.Model):
    """Gas meter details"""
    consumer = models.ForeignKey(Consumer, on_delete=models.SET_NULL, null=True, blank=True, related_name='meters')
    meter_number = models.CharField(max_length=50, unique=True)
    meter_type = models.CharField(max_length=50)
    installation_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Meter {self.meter_number} ({self.meter_type})"


class Transaction(models.Model):
    """Financial transactions"""
    TYPES = [('INCOME', 'Income'), ('EXPENSE', 'Expense')]
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('RECONCILED', 'Reconciled'),
    ]

    date = models.DateField()
    transaction_type = models.CharField(max_length=20, choices=TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='transactions')
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    reference_number = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.date} - {self.description} - ₹{self.amount}"


class GasSale(models.Model):
    """Daily gas sale records"""
    SALE_TYPES = [
        ('CNG', 'CNG'),
        ('DOMESTIC', 'Domestic'),
        ('COMMERCIAL', 'Commercial'),
        ('INDUSTRIAL', 'Industrial'),
    ]

    date = models.DateField()
    sale_type = models.CharField(max_length=20, choices=SALE_TYPES)
    quantity = models.DecimalField(max_digits=12, decimal_places=3, help_text="In SCM")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.date} - {self.sale_type} - {self.quantity} SCM"


class BillingCycle(models.Model):
    """Domestic billing cycle tracking"""
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    total_mro = models.IntegerField(default=0)
    completed = models.IntegerField(default=0)
    locked = models.IntegerField(default=0)
    pending = models.IntegerField(default=0)

    def __str__(self):
        return self.name


class Complaint(models.Model):
    """Grievance/complaint tracking"""
    DEPT_CHOICES = [
        ('TECHNICAL', 'Technical'),
        ('BILLING', 'Billing'),
        ('CUSTOMER_SERVICE', 'Customer Service'),
        ('SAFETY', 'Safety'),
        ('METER', 'Meter Operations'),
    ]
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETE', 'Complete'),
    ]

    complaint_number = models.CharField(max_length=50, unique=True)
    department = models.CharField(max_length=30, choices=DEPT_CHOICES)
    description = models.TextField()
    consumer = models.ForeignKey(Consumer, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    filed_date = models.DateField(auto_now_add=True)
    resolved_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-filed_date']

    def __str__(self):
        return f"{self.complaint_number} - {self.get_status_display()}"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    notification_type = models.CharField(max_length=50, choices=[('INFO', 'Info'), ('WARNING', 'Warning'), ('DANGER', 'Danger'), ('SUCCESS', 'Success')], default='INFO')

    def __str__(self):
        return self.title


class GasPrice(models.Model):
    """Configuration for gas unit prices"""
    SEGMENT_CHOICES = [
        ('DOMESTIC', 'Domestic'),
        ('COMMERCIAL', 'Commercial'),
        ('INDUSTRIAL', 'Industrial'),
        ('CNG', 'CNG'),
    ]
    segment = models.CharField(max_length=20, choices=SEGMENT_CHOICES, unique=True)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price per SCM or KG")
    effective_from = models.DateField()
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.get_segment_display()} - {self.price_per_unit}"
