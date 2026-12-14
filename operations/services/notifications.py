
import logging

from django.conf import settings
from django.core.mail import send_mail


logger = logging.getLogger(__name__)


def send_trip_assignment_email(trip, login_url):
    """
    Notify the assigned driver about a newly scheduled trip.
    """

    driver = trip.driver.user

    if not driver.email:
        logger.warning(
            "Cannot send trip assignment email: Driver %s has no email.",
            driver.username
        )
        return 0

    driver_name = driver.get_full_name() or driver.username

    subject = f"New Trip Assigned - {trip.vehicle.registration_number}"

    message = f"""
Hello {driver_name},

A new trip has been assigned to you by your fleet manager.

TRIP DETAILS
--------------------------------
Vehicle: {trip.vehicle.registration_number}
Origin: {trip.origin}
Destination: {trip.destination}
Freight Revenue: Rs. {trip.freight_revenue}
Current Status: {trip.get_status_display()}

WHAT NEXT?
--------------------------------
Please log in to your Milesight Logistics account
to review the trip details and accept or reject
the dispatch.

Login here:
{login_url}

Please do not reply to this automated email.

Regards,
Milesight Logistics Team
"""

    return send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[driver.email],
        fail_silently=False
    )
