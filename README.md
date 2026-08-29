
# Milesight Logistics Platform

A full-stack logistics and freight management application designed to streamline load assignments, vehicle tracking, and fleet operations. Built with Django and PostgreSQL, this platform features strict role-based access control and multi-tenant data isolation, ensuring secure and efficient operations for fleet managers and drivers.

## Key Features

* **Role-Based Access Control (RBAC):** Distinct interfaces and permissions for 'Managers' and 'Drivers'. Managers command the fleet dashboard, while drivers receive isolated, specific route assignments.
* **Multi-Tenant Data Isolation:** Engineered secure database querysets ensuring that fleet managers can only view, assign, and manage resources (drivers, vehicles) within their specific fleet.
* **Dynamic Load Assignment:** Relational database architecture mapping users, driver profiles, and trips to prevent data mismatch and ensure accurate freight routing.
* **Production-Ready Deployment:** Configured with dual-environment database routing (SQLite for local sandboxing, Supabase PostgreSQL for live production) and secure static file delivery via WhiteNoise.

## Tech Stack

* **Backend:** Python, Django
* **Database:** PostgreSQL (Supabase - Production), SQLite (Local Development)
* **Hosting & CI/CD:** Render
* **Frontend:** HTML5, CSS, Bootstrap5
* **Asset Management:** WhiteNoise

## Live Demo

🚀 **[Milesight Logistics Platform - Live Deployment](https://milesight-logistics-ddjds-rpsk.onrender.com)**

*(Note: Since hosted on free Render's platform it will take few seconds to boot)*


## Local Setup & Installation

To run this project locally for development and testing:

**1. Clone the repository**
```bash
git clone [https://github.com/sharmaroshan29/milesight.git](https://github.com/yourusername/milesight.git)
cd milesight

**1. Create a virtual environment and activate it **
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate

**1. Install dependecies $ run Development Server**
pip install -r requirements.txt
python manage.py runserver

