from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, DriverProfile, Vehicle, Trip, Expense, ContactMessage

# 1. Registering CustomUser requires extending Django's default UserAdmin
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    # We add 'role' to the default columns so we can easily see who is a Manager vs Driver
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    
    # This adds the 'role' field to the edit screen in the admin panel
    fieldsets = UserAdmin.fieldsets + (
        ('Fleet Roles', {'fields': ('role',)}),
    )

# 2. Driver Profile
@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'license_number', 'phone_number', 'is_active_driver')
    list_filter = ('is_active_driver',) # Adds a handy filter sidebar

# 3. Vehicle
@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('registration_number', 'vehicle_type', 'status', 'current_odometer')
    list_filter = ('status', 'vehicle_type')

# 4. Trip
@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ('id', 'vehicle', 'driver', 'origin', 'destination', 'status', 'freight_revenue')
    list_filter = ('status',)

# 5. Expense
@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('trip', 'category', 'amount', 'logged_at')
    list_filter = ('category',)

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'created_at')
    search_fields = ('name', 'email')
    readonly_fields = ('name', 'email', 'message', 'created_at')
    list_filter = ('created_at',)