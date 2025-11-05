from django.db import models
from django.contrib.auth.models import AbstractUser
from django.contrib.gis.db import models as gis_models
from django.contrib.gis.geos import Point

class Officer(AbstractUser):
    ROLE_CHOICES = [
        ('superuser', 'Superuser'),
        ('manager', 'Manager'),
        ('admin', 'Branch Admin'),
        ('field_officer', 'Field Officer'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='field_officer')
    branch = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"

class Customer(models.Model):
    LOAN_STATUS_CHOICES = [
        ('active', 'Active'),
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('defaulted', 'Defaulted'),
    ]
    
    name = models.CharField(max_length=100)
    address = models.TextField()
    loan_number = models.CharField(max_length=50, unique=True)
    nic = models.CharField(max_length=20, blank=True, verbose_name="NIC Number")
    branch = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, blank=True)
    loan_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    outstanding_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=LOAN_STATUS_CHOICES, default='active')
    gps_lat = models.FloatField(null=True, blank=True)
    gps_long = models.FloatField(null=True, blank=True)
    location_point = gis_models.PointField(geography=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['loan_number']),
            models.Index(fields=['branch', 'status']),
        ]

    def save(self, *args, **kwargs):
        if self.gps_lat and self.gps_long:
            self.location_point = Point(self.gps_long, self.gps_lat)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.loan_number}"

class Visit(models.Model):
    VISIT_TYPE_CHOICES = [
        ('regular', 'Regular Visit'),
        ('recovery', 'Recovery Visit'),
        ('verification', 'Address Verification'),
    ]
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='visits')
    officer = models.ForeignKey(Officer, on_delete=models.CASCADE, related_name='visits')
    visit_type = models.CharField(max_length=20, choices=VISIT_TYPE_CHOICES, default='regular')
    
    # Location Data
    gps_lat = models.FloatField()
    gps_long = models.FloatField()
    location_point = gis_models.PointField(geography=True, null=True, blank=True)
    address = models.TextField(blank=True)
    location_accuracy = models.FloatField(help_text="GPS accuracy in meters", default=0)
    
    # Visit Details
    photo = models.ImageField(upload_to='visits/%Y/%m/%d/')
    loan_status = models.CharField(max_length=50)
    notes = models.TextField(blank=True)
    customer_feedback = models.TextField(blank=True)
    
    # Auto-captured fields
    customer_name = models.CharField(max_length=100, blank=True)
    customer_id_or_nic = models.CharField(max_length=50, blank=True)
    
    # Timestamps
    timestamp = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['customer', 'timestamp']),
            models.Index(fields=['officer', 'timestamp']),
        ]
        ordering = ['-timestamp']

    def save(self, *args, **kwargs):
        if self.gps_lat and self.gps_long:
            self.location_point = Point(self.gps_long, self.gps_lat)
        
        # Auto-fill customer details if not provided
        if not self.customer_name and self.customer:
            self.customer_name = self.customer.name
        if not self.customer_id_or_nic and self.customer:
            self.customer_id_or_nic = self.customer.nic or self.customer.loan_number
            
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Visit {self.id} - {self.customer.name} by {self.officer.username}"