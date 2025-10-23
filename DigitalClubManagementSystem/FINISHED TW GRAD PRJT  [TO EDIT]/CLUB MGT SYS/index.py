#!/usr/bin/env python3
"""
Entry point for Django application on Hostinger
This file should be placed in your domain's public_html folder
"""

import sys
import os

# Add your project path to Python path
# Update this path to match your actual project location on Hostinger
project_path = '/home/u123456789/domains/your-domain.com/public_html'  # Update this
sys.path.insert(0, project_path)

# Set Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djcrm.settings_production')

# Import Django WSGI application
try:
    from djcrm.wsgi_production import application
    
    # CGI handler for shared hosting
    def application_wrapper(environ, start_response):
        return application(environ, start_response)
    
    # For CGI execution
    if __name__ == '__main__':
        from wsgiref.handlers import CGIHandler
        CGIHandler().run(application)
        
except ImportError as e:
    # Error handling for debugging
    def application(environ, start_response):
        status = '500 Internal Server Error'
        headers = [('Content-type', 'text/plain')]
        start_response(status, headers)
        return [f'Django Import Error: {str(e)}'.encode('utf-8')]
    
    if __name__ == '__main__':
        print("Content-Type: text/plain\n")
        print(f"Django Import Error: {e}")
        print(f"Python Path: {sys.path}")
        print(f"Current Directory: {os.getcwd()}")
        print(f"Project Path: {project_path}")
        print(f"Files in project: {os.listdir(project_path) if os.path.exists(project_path) else 'Path not found'}") 