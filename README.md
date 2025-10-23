# Digital Club Management System

**Description**  
A web-based system to manage university student clubs: membership, events, announcements, and role-based access (admin/organiser/member). Built as my undergraduate capstone project.

**Tech stack**  
- Python 3.x, Django  
- SQLite / PostgreSQL  
- HTML, CSS, Tailwind

**Features**
- User registration & authentication (members, organisers, admins)
- Event creation, RSVPs, attendance tracking
- Member profiles and club roles
- Admin dashboard for reports

**How to run (local)**
1. Create a virtualenv:
   - `python -m venv venv`
   - Activate: `source venv/bin/activate` (mac/linux) or `venv\Scripts\activate` (Windows)
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Migrate DB:
   - `python manage.py migrate`
4. Create superuser:
   - `python manage.py createsuperuser`
5. Run:
   - `python manage.py runserver`
   - Open `http://127.0.0.1:8000`

**Project structure (high level)**  

/club_management/
manage.py
requirements.txt
club_app/
templates/
static/


**What I learned**
- Full-stack Django development, authentication, database design, and documentation.

**License**
MIT

**Contact**
Olayinka Victor Babatunde — yinkababzz007@gmail.com
