from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.db import models

# Create your models here.
class CustomUser(AbstractUser):
    ROLE_CHOICES =(
        ('MANAGER', 'Manager' ),
        ('DRIVER', 'Driver')
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='DRIVER')
    fleet_name = models.CharField(max_length=150, blank=True, null=True, verbose_name="Fleet Name")
    
class DriverProfile(models.Model):
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name='managed_drivers')
    user =models.OneToOneField(CustomUser, on_delete=models.PROTECT)
    phone_number =models.CharField(max_length=15)
    license_number =models.CharField(max_length=50, unique=True)
    is_active_driver =models.BooleanField(default=True)


    def __str__(self):
        full_name =self.user.get_full_name().strip()
        return f"{full_name} ({self.license_number})"



class Vehicle(models.Model):
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name='managed_vehicles')
    STATUS_CHOICES =(
        ('AVAILABLE', 'Available'),
        ('IN_TRANSIT', 'In Transit'),
        ('MAINTENANCE', 'Maintenance')
    )

    registration_number = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=50)
    capacity_tons = models.DecimalField(max_digits=5, decimal_places=2)
    current_odometer = models.PositiveIntegerField()
    status =models.CharField(max_length=15, choices=STATUS_CHOICES, default='AVAILABLE')

    def __str__(self):
        return self.registration_number


class Trip(models.Model):
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, related_name='managed_trips')
    STATUS_CHOICES =(
        ('SCHEDULED', 'Scheduled'),
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed')
    )


    DISPATCH_STATUS_CHOICES = (
        ('PENDING', 'Pending Response'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
    )

    vehicle = models.ForeignKey(Vehicle, on_delete=models.PROTECT)
    driver = models.ForeignKey(DriverProfile, on_delete=models.PROTECT)

    origin =models.CharField(max_length=100)
    destination =models.CharField(max_length=100)

    freight_revenue =models.DecimalField(max_digits=10, decimal_places=2)

    start_odometer =models.PositiveBigIntegerField(null=True, blank=True)
    end_odometer =models.PositiveBigIntegerField(null=True, blank=True)

    status =models.CharField(max_length=15, choices=STATUS_CHOICES, default='SCHEDULED')
    dispatch_status =models.CharField(max_length=10, choices=DISPATCH_STATUS_CHOICES, default='PENDING')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    accepted_at =models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.vehicle} | {self.origin} | {self.destination}"


class Expense(models.Model):

    CATEGORY_CHOICES =(
        ('FUEL', 'Fuel'),
        ('TOLL', 'FASTag'),
        ('MISC', 'Miscellaneous')
    )

    trip =models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='expenses')
    category =models.CharField(max_length=15, choices=CATEGORY_CHOICES)

    amount =models.DecimalField(max_digits=10, decimal_places=2)
    liters_field = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    receipt_image =models.ImageField(upload_to='reciepts/', null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    logged_at =models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category} - Rs.{self.amount} ({self.trip})"


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Message from {self.name} ({self.email})"