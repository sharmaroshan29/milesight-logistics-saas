from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import logout, login
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum, Prefetch, Count, F, Value, DecimalField
from .models import Trip, Vehicle, Expense, DriverProfile, ContactMessage
from django.core.exceptions import ObjectDoesNotExist
from .forms import ExpenseForm, VehicleRegistrationForm, TripAssignmentForm, ManagerDriverCreateForm, BusinessSignUpForm
from django.db.models.functions import Coalesce
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction
from django.urls import reverse
from .services.notifications import send_trip_assignment_email
from django.views.decorators.http import require_POST
import json

User = get_user_model()

class RoleBasedLoginView(LoginView):
    template_name = 'login.html'

    def get_success_url(self):
        user = self.request.user
        if user.role == 'MANAGER':
            return '/manager/'
        elif user.role == 'DRIVER':
            return '/driver/'
        return '/'

def custom_logout(request):
    logout(request)
    return redirect('login')

@login_required
def manager_dashboard(request):
    
    if request.user.role != 'MANAGER':
        return redirect('driver_dashboard')

    # 1. Get current date for the monthly reset cycle
    now = timezone.now()

    # 2. Fetch completed trips, filtering strictly for the current month and year
    completed_trips = Trip.objects.filter(
        status__iexact='completed', 
        manager=request.user,
        created_at__year=now.year,
        created_at__month=now.month
    )

    total_revenue = completed_trips.aggregate(Sum('freight_revenue'))['freight_revenue__sum'] or 0
    total_expenses = Expense.objects.filter(trip__in=completed_trips).aggregate(Sum('amount'))['amount__sum'] or 0
    net_margin = total_revenue - total_expenses

    total_distance = 0
    for trip in completed_trips:
        if trip.start_odometer and trip.end_odometer and trip.end_odometer > trip.start_odometer:
            total_distance += (trip.end_odometer - trip.start_odometer)

    if total_distance > 0:
        cpk = round(total_expenses / total_distance, 2)
    else:
        cpk = 0.00

    # READ: Count only this manager's vehicles
    total_vehicles = Vehicle.objects.filter(manager=request.user).count()
    active_vehicles = Vehicle.objects.filter(status__in=['IN_TRANSIT', 'ACTIVE', 'In Transit', 'Active'], manager=request.user).count()

    # READ: Fetch only this manager's active trips
    # active_trips = Trip.objects.filter(manager=request.user).exclude(status__iexact='completed').order_by('-created_at')
    active_trips = Trip.objects.filter(
        manager=request.user
    ).exclude(
        status__iexact='completed'
    ).select_related(
        'vehicle',
        'driver__user'
    ).order_by('-created_at')
    
    context = {
        # 3. Apply the helper function to format large numbers for the UI
        'net_margin': format_currency(net_margin),
        'total_revenue': format_currency(total_revenue),
        'cpk': cpk,
        'total_vehicles': total_vehicles,
        'active_vehicles': active_vehicles,
        'active_trips': active_trips,
    }

    return render(request, 'manager_dashboard.html', context)


@login_required
def driver_dashboard(request):
    if request.user.role != 'DRIVER':
        return redirect('manager_dashboard')
        
    try:
        driver_profile = request.user.driverprofile
        # UPDATED: Fetch the trip if it is either Scheduled or Active
        active_trip = Trip.objects.filter(
            driver=driver_profile,
            status__in=['SCHEDULED', 'ACTIVE'],
            dispatch_status__in=['PENDING', 'ACCEPTED']
        ).select_related(
            'vehicle',
            'driver__user'
        ).first()
    except ObjectDoesNotExist:
        active_trip = None

    recent_expenses = Expense.objects.filter(
        trip__driver=request.user.driverprofile
    ).order_by('-logged_at')[:10]

    context = {
        'active_trip': active_trip,
        'recent_expenses': recent_expenses
    }
    
    return render(request, 'driver_dashboard.html', context=context)


@login_required
def log_expense(request, trip_id):
    if request.user.role != 'DRIVER':
        return redirect('manager_dashboard')
        
    trip = get_object_or_404(Trip, id=trip_id, driver=request.user.driverprofile)
    
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.trip = trip 
            expense.save()
            messages.success(request, f"Success! Rs.{expense.amount} logged for {expense.category}")
            return redirect('driver_dashboard')
        else:
            print("Form Errors:", form.errors)
    else:
        form = ExpenseForm()
        
    context = {'form': form, 'trip': trip}
    return render(request, 'log_expense.html', context)


@login_required
def complete_trip(request, trip_id):
    if request.user.role != 'DRIVER':
        return redirect('manager_dashboard')
        
    trip = get_object_or_404(Trip, id=trip_id, driver=request.user.driverprofile)
    
    if request.method == 'POST':
        final_odo = request.POST.get('end_odometer')
        if final_odo:
            trip.end_odometer = final_odo
            trip.status = 'COMPLETED'
            trip.save() 
            
            trip.vehicle.status = 'AVAILABLE'
            trip.vehicle.current_odometer = final_odo
            trip.vehicle.save()

            messages.success(request, f"Trip completed! Odometer synced to {final_odo} km.")
            return redirect('driver_dashboard')
            
    context = {'trip': trip}
    return render(request, 'complete_trip.html', context)


@login_required
def vehicle_details(request):
    if request.user.role != 'MANAGER':
        return redirect('driver_dashboard')
        
    # READ: Only show this manager's vehicles
    vehicles = Vehicle.objects.filter(manager=request.user).order_by('-id')
    
    if request.method == 'POST':
        form = VehicleRegistrationForm(request.POST)
        if form.is_valid():
            vehicle = form.save(commit=False)
            vehicle.manager = request.user # WRITE: Stamp manager
            vehicle.save()
            messages.success(request, "New vehicle added to the fleet successfully.")
            return redirect('vehicle_details')
    else:
        form = VehicleRegistrationForm()
        
    context = {'form': form, 'vehicles': vehicles}
    return render(request, 'vehicle_details.html', context)


@login_required
def assign_load(request):
    if request.user.role != 'MANAGER':
        return redirect('driver_dashboard')
        
    form = TripAssignmentForm(request.POST or None)
    
    # SECURITY & BUG FIX: Filter dropdowns
    if 'vehicle' in form.fields and 'driver' in form.fields:
        # 1. Find IDs of vehicles and drivers currently on ACTIVE or SCHEDULED trips
        busy_trips = Trip.objects.filter(
        manager=request.user,
        status__in=['SCHEDULED', 'ACTIVE'],
        dispatch_status__in=['PENDING', 'ACCEPTED']
        )

        busy_driver_ids = busy_trips.values_list('driver_id', flat=True)
        busy_vehicle_ids = busy_trips.values_list('vehicle_id', flat=True)

        # 2. Filter Vehicles: Only show Available vehicles that are NOT in the busy list
        form.fields['vehicle'].queryset = Vehicle.objects.filter(
            manager=request.user, 
            status__iexact='Available'
        ).exclude(id__in=busy_vehicle_ids)
        
        # 3. Filter Drivers: Only show Drivers that are NOT in the busy list
        form.fields['driver'].queryset = DriverProfile.objects.filter(
            user__role='DRIVER', 
            manager=request.user
        ).exclude(id__in=busy_driver_ids)

    # PROCESS FORM    
    if request.method == 'POST' and form.is_valid():
        trip = form.save(commit=False)
        trip.manager = request.user

        trip.status = 'SCHEDULED'
        trip.dispatch_status = 'PENDING'

        trip.save()

        # Generate the absolute login URL
        login_url = request.build_absolute_uri(reverse('login'))

        # Send notification only after successful database commit
        transaction.on_commit(
            lambda: send_trip_assignment_email(trip, login_url),
            robust=True
        )

        messages.success(
            request,
            f"Trip assigned successfully. Trip details forwared to the Driver {trip.driver.user.email}."
        )

        return redirect('manager_dashboard')


    # READ: Ensure dictionary only contains this manager's vehicles
    odometer_dict = {str(v.id): (v.current_odometer or 0) for v in Vehicle.objects.filter(manager=request.user)}

    context = {'form': form, 'odometer_dict': odometer_dict}  
    return render(request, 'assign_load.html', context=context)


@login_required
def trip_history(request):
    if request.user.role != 'MANAGER':
        return redirect('driver_dashboard')
        
    # READ: Only show this manager's completed trips
    trips = Trip.objects.filter(status__iexact='completed', manager=request.user).annotate(
        total_expenses=Coalesce(
            Sum('expenses__amount'), 
            Value(0.00, output_field=DecimalField())
        )
    ).order_by('-updated_at', '-created_at')
    
    context = {'trips': trips}
    return render(request, 'trip_history.html', context=context)


@login_required
def driver_details(request):
    if request.user.role != 'MANAGER':
        return redirect('driver_dashboard')
        
    # READ: Only show this manager's drivers
    drivers = DriverProfile.objects.filter(manager=request.user).order_by('-id')
    
    if request.method == 'POST':
        form = ManagerDriverCreateForm(request.POST)
        if form.is_valid():
            driver_profile = form.save(commit=False)
            driver_profile.manager = request.user # WRITE: Stamp manager
            driver_profile.save()
            messages.success(request, "New driver account and profile created successfully!")
            return redirect('driver_details')
    else:
        form = ManagerDriverCreateForm()
        
    context = {'form': form, 'drivers': drivers}
    return render(request, 'driver_details.html', context)


def business_signup(request):
    if request.method == 'POST':
        form = BusinessSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('manager_dashboard')
    else:
        form = BusinessSignUpForm()
    
    return render(request, 'signup.html', {'form': form})


# 1. Public view to submit the form
def contact_us_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        message = request.POST.get('message')
        
        # Save to database
        ContactMessage.objects.create(name=name, email=email, message=message)
        
        # Add a success message for the UI
        messages.success(request, 'Your message has been sent successfully!')
        return redirect('contact_us')
        
    return render(request, 'contact.html')


def format_currency(value):
    if value is None:
        return "0"
    
    value = float(value)
    if value >= 1000000:
        return f"{value / 1000000:.1f}M"
    elif value >= 1000:
        return f"{value / 1000:.1f}k"
    else:
        return f"{value:.2f}"




@login_required
@require_POST
def accept_dispatch(request, trip_id):
    if request.user.role != 'DRIVER':
        return redirect('manager_dashboard')
    with transaction.atomic():

        trip = get_object_or_404(
            Trip.objects.select_for_update().select_related('vehicle'),
            id=trip_id,
            driver__user=request.user
        )

        # Only pending dispatches can be accepted
        if trip.dispatch_status != 'PENDING' or trip.status != 'SCHEDULED':
            messages.warning(request, "This dispatch is no longer awaiting your response.")
            return redirect('driver_dashboard')

        trip.dispatch_status = 'ACCEPTED'
        trip.status = 'ACTIVE'
        trip.accepted_at = timezone.now()

        trip.save(update_fields=[
            'dispatch_status',
            'status',
            'accepted_at',
            'updated_at'
        ])

        trip.vehicle.status = 'IN_TRANSIT'
        trip.vehicle.save(update_fields=['status'])

    messages.success(request, "Dispatch accepted successfully. Have a safe journey!")

    return redirect('driver_dashboard')




@login_required
@require_POST
def reject_dispatch(request, trip_id):

    if request.user.role != 'DRIVER':
        return redirect('manager_dashboard')

    with transaction.atomic():

        trip = get_object_or_404(
            Trip.objects.select_for_update(),
            id=trip_id,
            driver__user=request.user
        )

        # Only pending dispatches can be rejected
        if trip.dispatch_status != 'PENDING' or trip.status != 'SCHEDULED':
            messages.warning(request, "This dispatch is no longer awaiting your response.")
            return redirect('driver_dashboard')

        trip.dispatch_status = 'REJECTED'
        trip.save(update_fields=['dispatch_status', 'updated_at'])

    messages.info(request, "Dispatch rejected. Your manager will be notified through the dashboard.")

    return redirect('driver_dashboard')






@login_required
def trip_expense_detail(request, trip_id):
    # Ensure only managers can access this
    if request.user.role != 'MANAGER':
        return redirect('driver_dashboard')
        
    # Fetch the trip, ensuring this manager actually owns it
    trip = get_object_or_404(Trip, id=trip_id, manager=request.user)
    
    # Fetch all expenses linked to this trip
    # If you set related_name='expenses' on the foreign key, you could also use trip.expenses.all()
    expenses = Expense.objects.filter(trip=trip).order_by('-logged_at')
    
    # Calculate the total expense for this specific trip
    total_expense = sum(expense.amount for expense in expenses)
    
    context = {
        'trip': trip,
        'expenses': expenses,
        'total_expense': total_expense
    }
    
    return render(request, 'trip_expense_detail.html', context)