"""
WSGI config for djcrm project - Production Version.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os
import sys
from django.core.wsgi import get_wsgi_application

# Add your project directory to the sys.path
sys.path.append('/path/to/your/project')  # Update this path for Hostinger

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings_production')

application = get_wsgi_application()

# Serve static files in production (if not using a separate web server)
from django.contrib.staticfiles.handlers import StaticFilesHandler
application = StaticFilesHandler(application) 