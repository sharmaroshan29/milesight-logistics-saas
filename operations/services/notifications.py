
import json
import logging
import os
import urllib.request
import urllib.error

from django.conf import settings


logger = logging.getLogger(__name__)


def send_trip_assignment_email(trip, login_url):
    """
    Send a trip assignment notification through Brevo.
    """

    driver = trip.driver.user

    if not driver.email:
        logger.warning(
            "Cannot send trip assignment email: Driver %s has no email.",
            driver.username
        )
        return False

    api_key = os.environ.get("BREVO_API_KEY")

    if not api_key:
        logger.error("BREVO_API_KEY is not configured.")
        return False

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

    payload = {
        "sender": {
            "name": "Milesight Logistics",
            "email": settings.DEFAULT_FROM_EMAIL
        },
        "to": [
            {
                "email": driver.email,
                "name": driver_name
            }
        ],
        "subject": subject,
        "textContent": message
    }

    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
            logger.info("Trip assignment email accepted by Brevo.")
            return bool(result.get("messageId"))

    except urllib.error.HTTPError as error:
        logger.error(
            "Brevo API error: %s - %s",
            error.code,
            error.read().decode("utf-8", errors="replace")
        )
        return False

    except Exception:
        logger.exception("Failed to send trip assignment email.")
        return False
