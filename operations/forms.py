from django import forms
from .models import Expense, Vehicle, Trip, DriverProfile, Trip
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category', 'amount', 'liters_field', 'receipt_image', 'notes']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select bg-dark text-white border-secondary py-2'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary py-2', 'placeholder': 'e.g. 4500'}),
            'liters_field': forms.NumberInput(attrs={'class': 'form-control bg-dark text-white border-secondary', 'placeholder': 'Enter liters'}),
            'receipt_image': forms.FileInput(attrs={'class': 'form-control bg-dark text-white border-secondary py-2'}),
            'notes': forms.Textarea(attrs={'class': 'form-control bg-dark text-white border-secondary py-2', 'rows': 2, 'placeholder': 'Optional details...'}),
        }

from .models import Vehicle

class VehicleRegistrationForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ['registration_number', 'vehicle_type', 'current_odometer', 'capacity_tons', 'status']
        widgets = {
            'registration_number': forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'e.g. MH-12-AB-1234'}),
            'vehicle_type': forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'e.g. 12 Wheeler Open'}),
            'current_odometer': forms.NumberInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'e.g. 10000'}),
            'capacity_tons': forms.NumberInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'e.g. 25'}),
            'status': forms.Select(attrs={'class': 'form-select bg-light border-0 shadow-sm py-2'}),
        }



class TripAssignmentForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ['vehicle', 'driver', 'origin', 'destination', 'freight_revenue', 'start_odometer']
        widgets = {
            'vehicle': forms.Select(attrs={'class': 'form-select'}),
            'driver': forms.Select(attrs={'class': 'form-select'}),
            'origin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Delhi'}),
            'destination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mumbai'}),
            'freight_revenue': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 75000'}),
            'start_odometer': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 12000'}),
            # 'status': forms.Select(attrs={'class': 'form-select'}),
        }


User = get_user_model()
class ManagerDriverCreateForm(forms.ModelForm):

    first_name = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'Rahul'}))
    last_name = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'Kumar'}))
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'e.g. rahul_driver'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': '••••••••'}))
    email =forms.EmailField(required=True, widget=forms.EmailInput(attrs={
        'class': 'form-control bg-light border-0 shadow-sm py-2',
        'placeholder': 'driver@example.com'
    }))
    

    class Meta:
        model = DriverProfile
        fields = ['phone_number', 'license_number']
        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': '+91 98765 43210'}),
            'license_number': forms.TextInput(attrs={'class': 'form-control bg-light border-0 shadow-sm py-2', 'placeholder': 'DL-14-2024'}),
        }

    def save(self, commit=True):
        
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            password=self.cleaned_data['password'],
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data.get('first_name', ''),
            last_name=self.cleaned_data.get('last_name', ''),
            role='DRIVER' # Force role to DRIVER
        )
        
        
        driver_profile = super().save(commit=False)
        driver_profile.user = user
        if commit:
            driver_profile.save()
        return driver_profile



class BusinessSignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'fleet_name')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply premium styling to all fields automatically
        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control bg-light border-0 shadow-sm py-2',
            })

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'MANAGER'  # Silently enforce the manager role
        if commit:
            user.save()
        return user