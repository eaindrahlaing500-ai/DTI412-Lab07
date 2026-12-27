# DTI412 Lab 07 - CRUD API with DRF ModelViewSet and Routers

Smart Internship Management System, extended from Lab 06 with nested serializers,
ModelViewSets, custom actions and a DefaultRouter.

## Endpoints

| Method | URL | Who |
|---|---|---|
| GET | `/api/v1/` | API root |
| GET, POST | `/api/v1/students/` | read: logged-in users, create: students |
| GET, PUT, PATCH, DELETE | `/api/v1/students/<id>/` | write: owner |
| GET, POST | `/api/v1/requests/` | read: logged-in users, create: students |
| GET, PUT, PATCH, DELETE | `/api/v1/requests/<id>/` | write: owner |
| POST | `/api/v1/requests/<id>/approve/` and `/reject/` | advisors and admins |

Filter with `?status=APPROVED` and search companies with `?search=TechCorp`.

## Run locally

```powershell
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py shell -c "exec(open('seed_dev_user.py').read())"
python manage.py runserver
```

Use a new database; Lab 06 data is not converted. Log in at `/api-auth/login/` with a
user from `seed_dev_user.py`. Run the tests with `python manage.py test`.

## Example request body

```json
{"student": 1, "company_name": "TechCorp", "position": "Backend Developer Intern",
 "start_date": "2027-01-10", "end_date": "2027-05-30"}
```

Send `student_detail` (`student_id`, `gpa`, `major`) instead of `student` to create or
update your profile in the same request.

The lab report, logs and screenshots are in `docs/`.
