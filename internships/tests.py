from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import InternshipRequest, StudentProfile

REQUESTS = '/api/v1/requests/'
STUDENTS = '/api/v1/students/'


class InternshipApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create(username='owner', role='STUDENT')
        self.other = User.objects.create(username='other', role='STUDENT')
        self.newbie = User.objects.create(username='newbie', role='STUDENT')
        self.advisor = User.objects.create(username='advisor', role='ADVISOR')
        self.profile = self.make_profile(self.owner, 'S001')
        self.other_profile = self.make_profile(self.other, 'S002')
        self.req = InternshipRequest.objects.create(student=self.profile, **self.payload())
        self.url = f'{REQUESTS}{self.req.pk}/'
        self.client.force_authenticate(self.owner)

    def make_profile(self, user, student_id):
        return StudentProfile.objects.create(user=user, student_id=student_id, gpa='3.00', major='IT')

    def payload(self, **extra):
        return {'company_name': 'TechCorp', 'position': 'Intern',
                'start_date': '2027-01-10', 'end_date': '2027-05-30', **extra}

    def nested(self, **extra):
        return {'student_id': 'S003', 'gpa': '3.50', 'major': 'CS', **extra}

    def post(self, data, url=REQUESTS):
        return self.client.post(url, data, format='json')

    # CRUD
    def test_full_crud(self):
        r = self.post(self.payload(student=self.profile.pk))
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['student_detail']['student_id'], 'S001')
        self.assertEqual(r.data['status'], 'PENDING')
        url = f"{REQUESTS}{r.data['id']}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.put(url, self.payload(student=self.profile.pk, position='Dev'), format='json')
        self.assertEqual((r.status_code, r.data['position']), (200, 'Dev'))
        self.assertEqual(self.client.patch(url, {'position': 'QA'}, format='json').status_code, 200)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_status_is_read_only(self):
        r = self.client.patch(self.url, {'status': 'APPROVED'}, format='json')
        self.assertEqual(r.data['status'], 'PENDING')

    def test_list_has_no_n_plus_one_queries(self):
        InternshipRequest.objects.create(student=self.other_profile, **self.payload())
        with self.assertNumQueries(1):
            self.client.get(REQUESTS)

    # Validation
    def test_end_date_must_be_after_start_date(self):
        for end in ('2027-01-10', '2026-12-01'):
            r = self.post(self.payload(student=self.profile.pk, end_date=end))
            self.assertEqual(r.status_code, 400)
            self.assertIn('end_date', r.data)

    def test_patch_checks_date_against_stored_value(self):
        r = self.client.patch(self.url, {'end_date': '2026-12-01'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_gpa_minimum(self):
        self.client.force_authenticate(self.newbie)
        self.assertEqual(self.post(self.nested(gpa='1.99'), STUDENTS).status_code, 400)
        self.assertEqual(self.post(self.nested(gpa='2.00'), STUDENTS).status_code, 201)

    def test_second_profile_rejected(self):
        self.assertEqual(self.post(self.nested(), STUDENTS).status_code, 400)

    # Challenge A
    def test_nested_create_makes_profile(self):
        self.client.force_authenticate(self.newbie)
        r = self.post(self.payload(student_detail=self.nested()))
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.newbie.student_profile.student_id, 'S003')

    def test_nested_update_changes_profile(self):
        r = self.client.patch(self.url, {'student_detail': {'major': 'AI'}}, format='json')
        self.assertEqual(r.status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual((self.profile.major, self.profile.student_id), ('AI', 'S001'))

    def test_get_response_can_be_put_back(self):
        data = self.client.get(self.url).json()
        self.assertEqual(self.client.put(self.url, data, format='json').status_code, 200)

    def test_nested_errors(self):
        for extra in ({}, {'student_detail': self.nested(student_id='S002')},
                      {'student_detail': self.nested(gpa='1.00')},
                      {'student': self.other_profile.pk, 'student_detail': self.nested()}):
            self.assertEqual(self.post(self.payload(**extra)).status_code, 400, extra)

    # Challenge B
    def test_filter_and_search(self):
        InternshipRequest.objects.create(
            student=self.profile, status='APPROVED', **self.payload(company_name='DataWorks'))
        for query, names in (('status=APPROVED', ['DataWorks']), ('search=techcorp', ['TechCorp']),
                             ('status=APPROVED&search=TechCorp', [])):
            r = self.client.get(f'{REQUESTS}?{query}')
            self.assertEqual([i['company_name'] for i in r.data], names)

    # Challenge C
    def test_anonymous_has_no_access(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(REQUESTS).status_code, 403)

    def test_other_users_can_only_read(self):
        for user in (self.other, self.advisor):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.assertEqual(self.client.patch(self.url, {'position': 'X'}, format='json').status_code, 403)
            self.assertEqual(self.client.delete(self.url).status_code, 403)
            self.assertEqual(self.post(self.payload(student=self.profile.pk)).status_code, 403)

    def test_owner_cannot_reassign_request(self):
        r = self.client.patch(self.url, {'student': self.other_profile.pk}, format='json')
        self.assertEqual(r.status_code, 403)

    # Custom actions
    def test_only_advisor_can_approve_or_reject(self):
        self.assertEqual(self.post({}, self.url + 'approve/').status_code, 403)
        self.client.force_authenticate(self.advisor)
        for name, expected in (('approve', 'APPROVED'), ('reject', 'REJECTED')):
            r = self.post({}, f'{self.url}{name}/')
            self.assertEqual((r.status_code, r.data['data']['status']), (200, expected))
