from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from .models import Course, Assignment, Submission, Enrollment
from django.core.files.uploadedfile import SimpleUploadedFile


class SubmissionGradeValidationTests(TestCase):
	def setUp(self):
		# create a teacher and a student
		self.teacher = User.objects.create_user(username='teacher', password='pwd')
		self.student = User.objects.create_user(username='student', password='pwd')
		# create a course and assign teacher
		self.course = Course.objects.create(title='Test Course', description='x', created_by=self.teacher, teacher=self.teacher)
		# enroll student
		Enrollment.objects.create(user=self.student, course=self.course)
		# create an assignment
		self.assignment = Assignment.objects.create(course=self.course, title='A1', description='desc', due_date='2030-01-01T00:00:00Z', created_by=self.teacher)
		# create a dummy submission file
		f = SimpleUploadedFile('test.txt', b'hello')
		self.submission = Submission.objects.create(assignment=self.assignment, student=self.student, content=f)
		self.client = APIClient()

	def test_teacher_cannot_set_grade_above_10(self):
		# authenticate as teacher
		self.client.force_authenticate(user=self.teacher)
		url = f'/api/assignments/submissions/{self.submission.id}/'
		res = self.client.patch(url, {'grade': 12}, format='json')
		self.assertEqual(res.status_code, 400)
		# ensure grade field errors are reported
		self.assertIn('grade', res.data)

	def test_teacher_can_set_grade_within_range(self):
		self.client.force_authenticate(user=self.teacher)
		url = f'/api/assignments/submissions/{self.submission.id}/'
		res = self.client.patch(url, {'grade': 8}, format='json')
		self.assertEqual(res.status_code, 200)
		self.submission.refresh_from_db()
		self.assertEqual(float(self.submission.grade), 8.0)


class ExamPaperGenerationTests(TestCase):
	def setUp(self):
		self.teacher = User.objects.create_user(username='teacher2', password='pwd')
		self.course = Course.objects.create(title='Test Course 2', description='desc', created_by=self.teacher, teacher=self.teacher)
		self.client = APIClient()

	def test_generate_exam_paper_creates_paper(self):
		self.client.force_authenticate(user=self.teacher)
		url = f'/api/ai/generate-exam-paper/{self.course.id}/'
		payload = {'subject': 'Mathematics', 'difficulty': 'easy', 'sections': [{'name': 'Section A', 'questions': 3, 'marks': 30}], 'total_marks': 30, 'duration_minutes': 45}
		res = self.client.post(url, payload, format='json')
		self.assertIn(res.status_code, (200, 201))
		# Should return an exam paper object with paper_data
		self.assertIn('id', res.data)
		self.assertIn('paper_data', res.data)
		pd = res.data['paper_data']
		subject_or_title = (pd.get('subject') or pd.get('title') or '').lower()
		self.assertTrue('mathemat' in subject_or_title)

	def test_teacher_can_update_and_download_paper(self):
		self.client.force_authenticate(user=self.teacher)
		# create a paper
		url = f'/api/ai/generate-exam-paper/{self.course.id}/'
		payload = {'paper_data': {'title': 'T1', 'subject': 'Mathematics', 'sections': [{'name': 'S1', 'questions': [{'text': 'Q1', 'marks': 5}]}]}}
		res = self.client.post(url, payload, format='json')
		self.assertIn(res.status_code, (200, 201))
		paper_id = res.data.get('id')
		# teacher should be able to update
		update_url = f'/api/ai/exam-paper/{paper_id}/'
		upd = self.client.put(update_url, {'paper_data': {'title': 'Updated'}}, format='json')
		self.assertEqual(upd.status_code, 200)
		# and download
		dl_url = f'/api/ai/exam-paper/{paper_id}/download/'
		dl = self.client.get(dl_url)
		self.assertEqual(dl.status_code, 200)

	def test_student_cannot_update_or_download(self):
		# create as teacher
		self.client.force_authenticate(user=self.teacher)
		url = f'/api/ai/generate-exam-paper/{self.course.id}/'
		payload = {'paper_data': {'title': 'T2', 'subject': 'Physics', 'sections': [{'name': 'S1', 'questions': [{'text': 'Q1', 'marks': 5}]}]}}
		res = self.client.post(url, payload, format='json')
		paper_id = res.data.get('id')
		# now authenticate as student
		self.client.force_authenticate(user=self.student)
		update_url = f'/api/ai/exam-paper/{paper_id}/'
		upd = self.client.put(update_url, {'paper_data': {'title': 'Malicious'}}, format='json')
		self.assertEqual(upd.status_code, 403)
		dl_url = f'/api/ai/exam-paper/{paper_id}/download/'
		dl = self.client.get(dl_url)
		self.assertEqual(dl.status_code, 403)
