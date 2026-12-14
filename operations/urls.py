from django.urls import path
from django.views.generic import TemplateView
from django.contrib.auth.views import LogoutView
from  . import views

urlpatterns = [
    path('', views.RoleBasedLoginView.as_view(), name='login'),
    path('logout/', views.custom_logout, name='logout'),
    path('manager/', views.manager_dashboard, name='manager_dashboard'),
    path('driver/', views.driver_dashboard, name='driver_dashboard'),
    path('driver/expense/<int:trip_id>/', views.log_expense, name='log_expense'),
    path('driver/complete/<int:trip_id>/', views.complete_trip, name='complete_trip'),
    path('manager/vehicles/', views.vehicle_details, name='vehicle_details'),
    path('manager/load/assign/', views.assign_load, name='assign_load'),
    path('manager/history/', views.trip_history, name='trip_history'),
    path('manager/drivers/', views.driver_details, name='driver_details'),
    path('signup/', views.business_signup, name='business_signup'),
    path('privacy/', TemplateView.as_view(template_name='privacy.html'), name='privacy'),
    path('terms/', TemplateView.as_view(template_name='terms.html'), name='terms'),
    path('contact/', views.contact_us_view, name='contact_us'),
    path('trip/<int:trip_id>/accept/', views.accept_dispatch, name='accept_dispatch'),
    path('trip/<int:trip_id>/details/', views.trip_expense_detail, name='trip_expense_detail'),
    path('trip/<int:trip_id>/accept/', views.accept_dispatch, name='accept_dispatch'),
    path('trip/<int:trip_id>/reject/', views.reject_dispatch, name='reject_dispatch'),
    
]

