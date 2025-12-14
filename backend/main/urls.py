from django.urls import path
from . import views
from .views import LoginView
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    # User Management
    path('signup/', views.signUp, name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/', views.getProfile, name='get-profile'),

    # Course Management
    path('courses/', views.courses, name='courses'),

    # Assignment Management
    path('courses/<int:course_id>/assignments/', views.getAssignments, name='get-assignments'),
    path('assignments/<int:assignment_id>/submissions/', views.getAssignmentSubmissions, name='get-assignment-submissions'),
    path('assignments/<int:assignment_id>/plagiarism/', views.assignmentPlagiarismReport, name='assignment-plagiarism'),
    path('assignments/submissions/<int:submission_id>/', views.updateSubmission, name='update-submission'),
    path('assignments/submit/', views.submitAssignment, name='submit-assignment'),

    # Dashboard
    path('dashboard/stats/', views.getDashboardStats, name='get-dashboard-stats'),

    # AI Features
    path('ai/chat/', views.chatWithAI, name='chat-with-ai'),
    path('ai/generate-learning-path/', views.generateLearningPath, name='generate-learning-path'),
    path('ai/predict-grades/', views.predictGrades, name='predict-grades'),
    path('ai/analyze-well-being/', views.analyzeWellBeing, name='analyze-well-being'),
    path('ai/stress-assessment/', views.stressAssessment, name='stress-assessment'),
    path('ai/generate-exam-paper/<int:course_id>/', views.generateExamPaper, name='generate-exam-paper'),
    path('ai/exam-paper/<int:paper_id>/download/', views.downloadExamPaper, name='download-exam-paper'),
    path('ai/exam-paper/<int:paper_id>/', views.updateExamPaper, name='update-exam-paper'),
    path('ai/models/status/', views.aiModelsStatus, name='ai-models-status'),
    path('ai/genai-test/', views.genaiTest, name='genai-test'),


    # Social / Chat
    path('social/chats/', views.chatRooms, name='chat-rooms'),
    path('social/chats/<int:room_id>/messages/', views.chatRoomMessages, name='chat-room-messages'),
    # Enrollment
    path('courses/enroll/', views.enrollCourses, name='enroll-courses'),
    path('courses/<int:course_id>/enroll/', views.enrollCourse, name='enroll-course'),
    # Course materials and attendance
    path('courses/<int:course_id>/materials/', views.courseMaterials, name='course-materials'),
    path('courses/<int:course_id>/students/', views.courseStudents, name='course-students'),
    path('courses/<int:course_id>/attendance/', views.courseAttendance, name='course-attendance'),
    path('courses/<int:course_id>/performance/', views.coursePerformance, name='course-performance'),
]
