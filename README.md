# DTI412 Lab 07 - CRUD API with DRF ModelViewSet and Routers

Smart Internship Management System, extended from Lab 06 with nested serializers,
ModelViewSets, custom actions and a DefaultRouter.

## Endpoints

| Method | URL | Purpose |
|---|---|---|
| GET | `/api/v1/` | API root |
| GET, POST | `/api/v1/students/` | list and create student profiles |
| GET, PUT, PATCH, DELETE | `/api/v1/students/<id>/` | one student profile |
| GET, POST | `/api/v1/requests/` | list and create internship requests |
| GET, PUT, PATCH, DELETE | `/api/v1/requests/<id>/` | one internship request |
| POST | `/api/v1/requests/<id>/approve/` and `/reject/` | change the request status |

Creating and changing data needs a login.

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

`student` is the ID of a student profile. The response includes the full profile in
`student_detail`.

The lab report, logs and screenshots are in `docs/`.
