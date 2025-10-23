# Project Setup Instructions

## Quick Start (Development)

1. **Clone/Receive the project** and navigate to the project directory:
   ```bash
   cd "CLUB MGT SYS"
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Create environment file** (copy and rename `.env.example` to `.env`):
   ```
   DEBUG=True
   SECRET_KEY=your-secret-key-here-make-it-long-and-random
   READ_DOT_ENV_FILE=True
   ```

5. **Run database migrations**:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create a superuser** (optional):
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server**:
   ```bash
   python manage.py runserver
   ```

## Important Notes

### Current Configuration
- **Database**: Currently using SQLite (development-ready)
- **Static Files**: Configured with WhiteNoise for serving
- **Email**: Set to console backend (emails print to terminal)
- **Authentication**: Custom user model (`leads.User`)

### Environment Variables Needed
Create a `.env` file in the project root with:
```
DEBUG=True
SECRET_KEY=generate-a-long-random-secret-key-here
READ_DOT_ENV_FILE=True
```

### Potential Issues to Watch For

1. **Missing Static Directory**: Ensure `static/` folder exists in project root
2. **Media Directory**: The `media/` folder will be created automatically
3. **Templates**: Templates are in the `templates/` folder at project root
4. **Custom User Model**: The project uses a custom user model, so don't run standard Django auth migrations

### Production Deployment (settings_production.py)
- Switch to PostgreSQL/MySQL database
- Configure proper domain in ALLOWED_HOSTS
- Set up email SMTP settings
- Configure SSL settings

## Troubleshooting

If you get errors:
1. **ModuleNotFoundError**: Run `pip install -r requirements.txt`
2. **Database errors**: Run `python manage.py migrate`
3. **Static files not loading**: Run `python manage.py collectstatic`
4. **Template errors**: Check that `templates/` directory exists

## Apps in this Project
- **leads**: Main CRM functionality with custom User model
- **agents**: Agent management system
- **crispy_forms + crispy_tailwind**: Form styling with Tailwind CSS 