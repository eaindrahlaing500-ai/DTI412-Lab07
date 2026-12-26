"""Create local development users for testing the API.

Run:  python manage.py shell -c "exec(open('seed_dev_user.py').read())"
Dev-only credentials -- never use on a real deployment.
"""
from django.contrib.auth import get_user_model

PASSWORD = 'lab07-dev-pass'
USERS = [
    ('student1', 'Somchai', 'Jaidee', 'STUDENT'),
    ('student2', 'Malee', 'Srisuk', 'STUDENT'),
    ('advisor1', 'Anan', 'Wongsa', 'ADVISOR'),
]

User = get_user_model()
for username, first_name, last_name, role in USERS:
    user, created = User.objects.update_or_create(username=username, defaults={'email': f'{username}@example.com', 'first_name': first_name, 'last_name': last_name, 'role': role})
    user.set_password(PASSWORD)
    user.save()
    print('Created' if created else 'Updated', username, role)

