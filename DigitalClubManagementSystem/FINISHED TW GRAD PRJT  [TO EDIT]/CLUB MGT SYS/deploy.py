#!/usr/bin/env python
"""
Production Deployment Script for Hostinger
Run this script after uploading your code to Hostinger
"""

import os
import sys
import subprocess

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        if result.stdout:
            print(f"Output: {result.stdout}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed")
        print(f"Error: {e.stderr}")
        return False

def main():
    """Main deployment function"""
    print("🚀 Starting Django deployment for Hostinger...")
    
    # Set production environment
    os.environ['DJANGO_SETTINGS_MODULE'] = 'djcrm.settings_production'
    
    # Commands to run
    commands = [
        ("python manage.py collectstatic --noinput", "Collecting static files"),
        ("python manage.py migrate", "Running database migrations"),
        ("python manage.py createcachetable", "Creating cache table"),
        ("python manage.py check --deploy", "Running deployment checks"),
    ]
    
    # Run each command
    for command, description in commands:
        if not run_command(command, description):
            print(f"\n❌ Deployment failed at: {description}")
            sys.exit(1)
    
    print("\n🎉 Deployment completed successfully!")
    print("\n📋 Next steps:")
    print("1. Update your domain in ALLOWED_HOSTS")
    print("2. Set up your database credentials")
    print("3. Configure your email settings")
    print("4. Test your application")

if __name__ == "__main__":
    main() 