# In deployment we have checklist commands to execute everytime we deploy so this bash file runs them every deployment

python manage.py collectstatic --no-input

python manage.py migrate

# since using gunicorn instaed of python manage.py runservser

gunicorn djcrm.wsgi  #if digital ocean space  --worker-tmp-dir /dev/shm djcrm.wsgi

# ./ runserver/sh [but no permissions soo...chmod +x [name of file to get permission ..runserver.sh]]