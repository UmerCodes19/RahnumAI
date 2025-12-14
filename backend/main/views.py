from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction
from django.db.models import Q

from .models import (
    UserProfile, Course, Enrollment, Assignment, Submission, AIInteraction,
    LearningPath, GradePrediction, WellBeing, ExamPaper, ChatRoom,
    ChatMembership, ChatMessage
)
from .models import CourseMaterial, AttendanceSession, AttendanceRecord, StudentPerformance
from .serializers import (
    UserSerializer, UserProfileSerializer, CourseSerializer, AssignmentSerializer,
    SubmissionSerializer, AIInteractionSerializer, LearningPathSerializer,
    GradePredictionSerializer, WellBeingSerializer, ExamPaperSerializer,
    ChatRoomSerializer, ChatMessageSerializer
)
from .serializers import CourseMaterialSerializer, AttendanceSessionSerializer, AttendanceRecordSerializer, StudentPerformanceSerializer

import joblib
import json
import numpy as np
import random
import uuid
from difflib import SequenceMatcher
from pathlib import Path

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    HAS_SKLEARN = True
except Exception:
    TfidfVectorizer = None
    cosine_similarity = None
    HAS_SKLEARN = False

try:
    from train_ML_Model.modelStressLevel import FEATURE_COLUMNS as STRESS_FEATURE_COLUMNS
except Exception:
    STRESS_FEATURE_COLUMNS = [
        "anxiety_level",
        "self_esteem",
        "mental_health_history",
        "depression",
        "headache",
        "blood_pressure",
        "sleep_quality",
        "breathing_problem",
        "noise_level",
        "living_conditions",
        "safety",
        "basic_needs",
        "academic_performance",
        "study_load",
        "teacher_student_relationship",
        "future_career_concerns",
        "social_support",
        "peer_pressure",
        "extracurricular_activities",
        "bullying",
    ]
try:
    from train_ML_Model.modelPlagiarismDetection import load_model as load_plagiarism_model
except Exception:
    load_plagiarism_model = None
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
try:
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    HAS_TRANSFORMERS = True
except Exception:
    HAS_TRANSFORMERS = False
try:
    from PyPDF2 import PdfReader
    HAS_PYPDF2 = True
except Exception:
    PdfReader = None
    HAS_PYPDF2 = False

# Load ML models if available
MODELS_DIR = Path(__file__).resolve().parents[2] / 'train_ML_Model' / 'models'
KNN_MODEL = None
LEARNING_PATHS = {}
RF_MODEL = None
NB_VECT = None
NB_MODEL = None
T5_TOKENIZER = None
T5_MODEL = None
STRESS_MODEL = None
PLAGIARISM_MODEL = None
STRESS_SCORE_MAP = {
    'low': 8.5,
    'medium': 6.0,
    'high': 3.0,
    'unclassified': 5.0,
}


class SimplePlagiarismModel:
    """Fallback similarity model when the trained artifact is unavailable."""

    def __init__(self):
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=5000) if HAS_SKLEARN else None

    def predict(self, text_a: str, text_b: str):
        if self.vectorizer and cosine_similarity:
            tfidf = self.vectorizer.fit_transform([text_a, text_b])
            cosine = float(cosine_similarity(tfidf[0], tfidf[1])[0][0])
        else:
            # SequenceMatcher provides a coarse similarity when sklearn is unavailable
            cosine = SequenceMatcher(None, text_a, text_b).ratio()
        score = max(0.0, min(cosine * 5.0, 5.0))
        return score, cosine

def _load_models():
    global KNN_MODEL, LEARNING_PATHS, RF_MODEL, NB_VECT, NB_MODEL, T5_TOKENIZER, T5_MODEL, STRESS_MODEL, PLAGIARISM_MODEL
    try:
        knn_path = MODELS_DIR / 'knn_recommender.pkl'
        if knn_path.exists():
            KNN_MODEL = joblib.load(knn_path)
        lp_path = MODELS_DIR / 'learning_paths.json'
        if lp_path.exists():
            with open(lp_path, 'r') as f:
                LEARNING_PATHS = json.load(f)
            # Convert string keys to ints if necessary
            if isinstance(LEARNING_PATHS, dict):
                try:
                    LEARNING_PATHS = {int(k): v for k, v in LEARNING_PATHS.items()}
                except Exception:
                    pass
        rf_path = MODELS_DIR / 'rf_grade_predictor.pkl'
        if rf_path.exists():
            RF_MODEL = joblib.load(rf_path)
        nb_vec_path = MODELS_DIR / 'nb_tfidf_vectorizer.pkl'
        nb_model_path = MODELS_DIR / 'nb_wellbeing_classifier.pkl'
        if nb_vec_path.exists():
            NB_VECT = joblib.load(nb_vec_path)
        if nb_model_path.exists():
            NB_MODEL = joblib.load(nb_model_path)
        if HAS_TRANSFORMERS:
            bert_dir = MODELS_DIR / 'bert_model'
            if bert_dir.exists():
                T5_TOKENIZER = AutoTokenizer.from_pretrained(str(bert_dir))
                T5_MODEL = AutoModelForSeq2SeqLM.from_pretrained(str(bert_dir))
        stress_path = MODELS_DIR / 'stress_level_nb_pipeline.joblib'
        if stress_path.exists():
            STRESS_MODEL = joblib.load(stress_path)
        if load_plagiarism_model and PLAGIARISM_MODEL is None:
            try:
                PLAGIARISM_MODEL = load_plagiarism_model()
            except Exception as plagiarism_error:
                print('Error loading plagiarism model:', plagiarism_error)
        if PLAGIARISM_MODEL is None:
            PLAGIARISM_MODEL = SimplePlagiarismModel()
            print('Loaded fallback plagiarism similarity model (reduced accuracy).')
    except Exception as e:
        # Log error loading models but do not crash the server
        print('Error loading ML models:', e)

_load_models()

MAX_SUBMISSION_TEXT_CHARS = 15000


def _resolve_submission_path(file_field):
    if not file_field:
        return None
    path = getattr(file_field, 'path', None)
    if path and os.path.exists(path):
        return path
    name = getattr(file_field, 'name', None)
    if not name:
        return None
    media_candidate = Path(settings.MEDIA_ROOT) / name
    if media_candidate.exists():
        return str(media_candidate)
    return None


def _read_text_from_path(path):
    if not path or not os.path.exists(path):
        return ''
    ext = Path(path).suffix.lower()
    text = ''
    try:
        if ext == '.docx' and 'Document' in globals() and Document is not None:
            doc = Document(path)
            text = '\n'.join(p.text for p in doc.paragraphs)
        elif ext in {'.pdf'} and HAS_PYPDF2 and PdfReader is not None:
            reader = PdfReader(path)
            chunks = []
            for page in reader.pages:
                try:
                    chunks.append(page.extract_text() or '')
                except Exception:
                    continue
            text = '\n'.join(chunks)
        elif ext in {'.txt', '.md', '.rtf', '.csv'}:
            with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                text = fh.read()
        else:
            with open(path, 'rb') as fh:
                data = fh.read()
                try:
                    text = data.decode('utf-8')
                except Exception:
                    text = data.decode('latin-1', errors='ignore')
    except Exception:
        return ''
    text = (text or '').strip()
    if len(text) > MAX_SUBMISSION_TEXT_CHARS:
        text = text[:MAX_SUBMISSION_TEXT_CHARS]
    return text


def _extract_submission_text(submission):
    if submission is None or not getattr(submission, 'content', None):
        return ''
    path = _resolve_submission_path(submission.content)
    if not path:
        return ''
    return _read_text_from_path(path)


def _predict_plagiarism_similarity(text_a, text_b):
    global PLAGIARISM_MODEL
    if PLAGIARISM_MODEL is None:
        PLAGIARISM_MODEL = SimplePlagiarismModel()
    if not PLAGIARISM_MODEL or not text_a or not text_b:
        return None
    try:
        score, cosine = PLAGIARISM_MODEL.predict(text_a, text_b)
        score = float(score)
        similarity_percent = max(0.0, min(score / 5.0, 1.0)) * 100.0
        return {
            'score': round(score, 4),
            'similarity_percent': round(similarity_percent, 2),
            'cosine': round(float(cosine), 4),
        }
    except Exception:
        return None

# User Management
@api_view(['POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser])
def signUp(request):
    # Extract and validate required fields
    username = request.data.get('username') or (request.data.get('email') and request.data.get('email').split('@')[0])
    email = request.data.get('email')
    password = request.data.get('password') or request.data.get('pass')
    first_name = request.data.get('first_name') or request.data.get('name')
    last_name = request.data.get('last_name', '')

    if not username or not email or not password:
        return Response({'detail': 'username, email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(username=username).exists():
        return Response({'username': ['A user with that username already exists.']}, status=status.HTTP_400_BAD_REQUEST)

    # Normalize role values coming from frontend to match UserProfile choices
    role = request.data.get('role', 'student')
    if role == 'faculty' or role == 'admin':
        role_db = 'teacher'
    else:
        role_db = role

    profile_pic = None
    # File uploads come in request.FILES when multipart/form-data
    if request.FILES and 'profile_pic' in request.FILES:
        profile_pic = request.FILES.get('profile_pic')

    try:
        with transaction.atomic():
            user = User(username=username, email=email, first_name=first_name or '', last_name=last_name or '')
            user.set_password(password)
            user.save()

            UserProfile.objects.create(
                user=user,
                role=role_db,
                profile_pic=profile_pic
            )

            # Issue JWT tokens so frontend can authenticate immediately
            refresh = RefreshToken.for_user(user)
            user_data = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
            }
            return Response({
                'user': user_data,
                'access': str(refresh.access_token),
                'refresh': str(refresh),
            }, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]

@api_view(['GET', 'PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def getProfile(request):
    try:
        user_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return Response({'detail': 'Profile not found.'}, status=status.HTTP_404_NOT_FOUND)
    if request.method in ('PUT', 'PATCH'):
        data = request.data
        user = request.user
        first_name = data.get('first_name')
        last_name = data.get('last_name')
        email = data.get('email')
        user_fields = []
        if first_name is not None:
            user.first_name = first_name
            user_fields.append('first_name')
        if last_name is not None:
            user.last_name = last_name
            user_fields.append('last_name')
        if email is not None:
            user.email = email
            user_fields.append('email')
        if user_fields:
            user.save(update_fields=user_fields)
        profile_fields = ['phone', 'department', 'enrollment_id', 'bio']
        profile_updated = []
        for field in profile_fields:
            if field in data:
                setattr(user_profile, field, data.get(field))
                profile_updated.append(field)
        if 'profile_pic' in request.FILES:
            user_profile.profile_pic = request.FILES['profile_pic']
            profile_updated.append('profile_pic')
        if profile_updated:
            user_profile.save(update_fields=profile_updated)
    serializer = UserProfileSerializer(user_profile)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def aiModelsStatus(request):
    """Return a simple status of which ML models are loaded on the backend."""
    has_genai_key = bool(getattr(settings, 'GOOGLE_API_KEY', None) or os.environ.get('GOOGLE_API_KEY'))
    status_info = {
        'knn': bool(KNN_MODEL),
        'learning_paths': bool(LEARNING_PATHS),
        'random_forest': bool(RF_MODEL),
        'nb_vectorizer': bool(NB_VECT),
        'nb_model': bool(NB_MODEL),
        'transformers': bool(T5_MODEL and T5_TOKENIZER),
        'google_generative': has_genai_key,
    }
    return Response(status_info)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def genaiTest(request):
    """Small test endpoint to verify Google Generative AI is reachable with configured key.

    POST payload: { "prompt": "..." }
    Returns the raw model text or an error message. This endpoint does NOT accept or store API keys.
    """
    prompt = request.data.get('prompt') or 'Confirm generative API access.'
    model, model_info = _get_generative_model()
    if not model:
        return Response({'error': 'Generative model is not available. Set GOOGLE_API_KEY and restart the server.', 'detail': model_info}, status=status.HTTP_400_BAD_REQUEST)
    try:
        resp = model.generate_content(prompt)
        text = resp.text if hasattr(resp, 'text') else str(resp)
        return Response({'response': text, 'model': model_info})
    except Exception as e:
        return Response({'error': 'Failed to call Generative model', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# Helper check - whether the current user is the teacher of the course
def _is_course_teacher(user, course):
    try:
        profile = user.userprofile
    except Exception:
        profile = None
    # Admin and staff privileges bypass
    if user.is_superuser or user.is_staff:
        return True
    # If the course has a teacher assigned to this user, allow
    if course.teacher == user:
        return True
    # If the user has a teacher profile and they created the course, allow
    if profile and profile.role == 'teacher' and course.created_by == user:
        return True
    return False


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def courseMaterials(request, course_id):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)
    
    # Only course teacher or staff may generate exam papers for a course
    if not _is_course_teacher(request.user, course) and not request.user.is_staff:
        return Response({'detail': 'Not allowed to generate exam paper for this course.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        # Only allow students enrolled in the course or teachers to view materials
        if not (course.students.filter(pk=request.user.pk).exists() or _is_course_teacher(request.user, course)):
            return Response({'detail': 'Not allowed to view materials for this course.'}, status=status.HTTP_403_FORBIDDEN)
        materials = course.materials.all()
        serializer = CourseMaterialSerializer(materials, many=True)
        return Response(serializer.data)

    # POST: only course teacher or creator can upload
    if not _is_course_teacher(request.user, course):
        return Response({'detail': 'Not allowed to upload materials for this course.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = CourseMaterialSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(course=course, uploaded_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def courseStudents(request, course_id):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)
    students = course.students.all()
    serializer = UserSerializer(students, many=True)
    return Response(serializer.data)



@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def coursePerformance(request, course_id):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        performances = StudentPerformance.objects.filter(course=course).select_related('student', 'updated_by')
        serializer = StudentPerformanceSerializer(performances, many=True)
        # Ensure we also provide students list (with defaults when performance missing)
        students = course.students.all()
        students_serializer = UserSerializer(students, many=True)
        # build a student->performance map for missing performance entries
        perf_map = {p['student']['id']: p for p in serializer.data}
        combined = []
        for s in students_serializer.data:
            p = perf_map.get(s['id'])
            if p:
                combined.append(p)
            else:
                combined.append({'id': None, 'course': course.id, 'student': s, 'score': None, 'traits': {}, 'remark': '', 'updated_by': None, 'created_at': None, 'updated_at': None})
        # calculate overall average score
        scores = [p.score for p in performances if p.score is not None]
        overall_avg = sum(scores) / len(scores) if scores else None
        return Response({'performances': combined, 'overall_avg': overall_avg})

    # POST (teacher/admin only) - allows creating/updating a student's performance
    if not _is_course_teacher(request.user, course):
        return Response({'detail': 'Not allowed to assign performance for this course.'}, status=status.HTTP_403_FORBIDDEN)

    payload = request.data
    # Support both list payload and single entry
    entries = payload if isinstance(payload, list) else [payload]
    created_or_updated = []
    try:
        with transaction.atomic():
            for e in entries:
                sid = e.get('student_id') or (e.get('student') and e.get('student').get('id'))
                score = e.get('score')
                remark = e.get('remark', '')
                if not sid:
                    continue
                try:
                    user = User.objects.get(pk=int(sid))
                except Exception:
                    continue
                # Only allow if user is enrolled in course
                if not course.students.filter(pk=user.pk).exists():
                    continue
                # Accept optional traits in payload and save them as JSON
                traits_val = e.get('traits') if isinstance(e, dict) else None
                defaults = {'score': score, 'remark': remark, 'updated_by': request.user}
                if traits_val is not None:
                    defaults['traits'] = traits_val
                perf, created = StudentPerformance.objects.update_or_create(course=course, student=user, defaults=defaults)
                created_or_updated.append(perf)
        serializer = StudentPerformanceSerializer(created_or_updated, many=True)
        return Response({'updated': serializer.data}, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def courseAttendance(request, course_id):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        # Optionally support ?session_id=<id> to return records for a session
        session_id = request.query_params.get('session_id')
        if session_id:
            try:
                session = AttendanceSession.objects.get(pk=int(session_id), course=course)
            except AttendanceSession.DoesNotExist:
                return Response({'detail': 'Session not found.'}, status=status.HTTP_404_NOT_FOUND)
            serializer = AttendanceSessionSerializer(session)
            # compute simple attendance summary
            records = session.records.all()
            present = records.filter(status='present').count()
            absent = records.filter(status='absent').count()
            total = records.count()
            summary = {'session': serializer.data, 'present': present, 'absent': absent, 'total': total}
            return Response(summary)

        # Otherwise, return sessions list with aggregated stats and overall summary
        sessions = AttendanceSession.objects.filter(course=course).order_by('-session_date')
        serializer = AttendanceSessionSerializer(sessions, many=True)
        # compute attendance summary across all sessions
        records = AttendanceRecord.objects.filter(session__course=course)
        total_sessions = sessions.count()
        total_records = records.count()
        total_present = records.filter(status='present').count()
        overall_percent = (total_present / total_records * 100) if total_records > 0 else 0
        return Response({'sessions': serializer.data, 'overall': {'present': total_present, 'records': total_records, 'percent': overall_percent}, 'session_count': total_sessions})

    # POST: create a session + records. only teacher allowed
    if not _is_course_teacher(request.user, course):
        return Response({'detail': 'Not allowed to record attendance for this course.'}, status=status.HTTP_403_FORBIDDEN)

    session_date = request.data.get('session_date')
    records = request.data.get('records', [])
    if not session_date or not isinstance(records, list):
        return Response({'detail': 'session_date and records are required.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Create session and records in transaction
        with transaction.atomic():
            s = AttendanceSession.objects.create(course=course, session_date=session_date, created_by=request.user)
            created_records = []
            for r in records:
                sid = r.get('student_id')
                status_val = r.get('status') or 'absent'
                remark = r.get('remark')
                try:
                    user = User.objects.get(pk=int(sid))
                except Exception:
                    continue
                # only allow if user is enrolled in course
                if not course.students.filter(pk=user.pk).exists():
                    continue
                ar = AttendanceRecord.objects.create(session=s, student=user, status=status_val, remark=remark)
                created_records.append(ar)
        serializer = AttendanceSessionSerializer(s)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# Social / Chat endpoints
def _get_or_create_global_room():
    room, _ = ChatRoom.objects.get_or_create(
        is_global=True,
        defaults={'name': 'General Chat', 'room_type': 'group', 'created_by': None}
    )
    return room


def _user_in_course(user, course):
    if not course:
        return False
    if course.students.filter(pk=user.pk).exists():
        return True
    return _is_course_teacher(user, course)


def _ensure_room_membership(room, user):
    if room.participants.filter(pk=user.pk).exists():
        return True
    if room.is_global:
        ChatMembership.objects.get_or_create(room=room, user=user)
        return True
    if room.course and _user_in_course(user, room.course):
        ChatMembership.objects.get_or_create(room=room, user=user)
        return True
    return False


def _sync_course_members(room, course):
    if not course:
        return
    member_ids = set(course.students.values_list('id', flat=True))
    if course.teacher_id:
        member_ids.add(course.teacher_id)
    if course.created_by_id:
        member_ids.add(course.created_by_id)
    if not member_ids:
        return
    for user in User.objects.filter(id__in=member_ids):
        ChatMembership.objects.get_or_create(room=room, user=user)


def _ensure_default_chat_memberships(user):
    global_room = _get_or_create_global_room()
    ChatMembership.objects.get_or_create(room=global_room, user=user)
    related_courses = Course.objects.filter(
        Q(students=user) | Q(teacher=user) | Q(created_by=user)
    ).distinct()
    if not related_courses.exists():
        return
    course_rooms = ChatRoom.objects.filter(course__in=related_courses)
    for room in course_rooms:
        ChatMembership.objects.get_or_create(room=room, user=user)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def chatRooms(request):
    if request.method == 'GET':
        _ensure_default_chat_memberships(request.user)
        rooms = ChatRoom.objects.filter(participants=request.user).prefetch_related('participants').order_by('-is_global', 'name')
        serializer = ChatRoomSerializer(rooms, many=True, context={'request': request})
        return Response(serializer.data)

    payload = request.data or {}
    name = payload.get('name')
    room_type = payload.get('room_type', 'group')
    participant_ids = payload.get('participants', [])
    course_id = payload.get('course_id')

    if payload.get('is_global'):
        return Response({'detail': 'Global room is managed automatically.'}, status=status.HTTP_400_BAD_REQUEST)

    course = None
    if course_id:
        try:
            course = Course.objects.get(pk=int(course_id))
        except (Course.DoesNotExist, ValueError, TypeError):
            return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)
        if not _is_course_teacher(request.user, course) and not request.user.is_staff:
            return Response({'detail': 'Only the course teacher may create class rooms.'}, status=status.HTTP_403_FORBIDDEN)
        room_type = 'class'
        if not name:
            name = f"{course.title} Chat"

    if not name:
        return Response({'detail': 'Room name is required.'}, status=status.HTTP_400_BAD_REQUEST)

    room = ChatRoom.objects.create(
        name=name,
        room_type=room_type,
        created_by=request.user,
        course=course,
        is_global=False
    )
    ChatMembership.objects.get_or_create(room=room, user=request.user)
    if course:
        _sync_course_members(room, course)
    else:
        for pid in participant_ids:
            try:
                user = User.objects.get(pk=int(pid))
                ChatMembership.objects.get_or_create(room=room, user=user)
            except (User.DoesNotExist, ValueError, TypeError):
                continue
    serializer = ChatRoomSerializer(room, context={'request': request})
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def chatRoomMessages(request, room_id):
    try:
        room = ChatRoom.objects.get(pk=room_id)
    except ChatRoom.DoesNotExist:
        return Response({'detail': 'Chat room not found.'}, status=status.HTTP_404_NOT_FOUND)

    if not _ensure_room_membership(room, request.user):
        return Response({'detail': 'You are not a participant of this chat room.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'GET':
        limit = request.query_params.get('limit')
        qs = room.messages.select_related('sender').order_by('-created_at')
        if limit:
            try:
                qs = qs[:max(1, int(limit))]
            except (ValueError, TypeError):
                qs = qs[:50]
        else:
            qs = qs[:50]
        serializer = ChatMessageSerializer(reversed(list(qs)), many=True)
        return Response({'messages': serializer.data})

    content = (request.data or {}).get('content')
    if not content or not content.strip():
        return Response({'detail': 'Message content is required.'}, status=status.HTTP_400_BAD_REQUEST)
    message = ChatMessage.objects.create(room=room, sender=request.user, content=content.strip())
    serializer = ChatMessageSerializer(message)

    channel_layer = get_channel_layer()
    if channel_layer:
        async_to_sync(channel_layer.group_send)(
            f'chat_{room.id}',
            {
                'type': 'dispatch.message',
                'message': serializer.data,
            }
        )

    return Response(serializer.data, status=status.HTTP_201_CREATED)

# Course Management
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def courses(request):
    if request.method == 'GET':
        # Support filtering by ?enrolled=true|false to show only enrolled or non-enrolled courses
        enrolled_param = request.query_params.get('enrolled')
        taught_param = request.query_params.get('taught')
        if taught_param is not None:
            val = taught_param.lower()
            if val in ('true', '1', 'yes'):
                # Return courses where the current user is the assigned teacher
                # Also include courses created by them (useful if admin created course without teacher attribution)
                try:
                    profile = request.user.userprofile
                except Exception:
                    profile = None
                if request.user.is_staff or profile and profile.role == 'teacher':
                    # Include both teacher-assigned and creator-owned courses for better UX
                    courses = Course.objects.filter(Q(teacher=request.user) | Q(created_by=request.user)).distinct()
                else:
                    courses = Course.objects.filter(teacher=request.user)
            elif val in ('false', '0', 'no'):
                courses = Course.objects.exclude(teacher=request.user)
            else:
                courses = Course.objects.all()
        elif enrolled_param is not None:
            val = enrolled_param.lower()
            if val in ('true', '1', 'yes'):
                courses = Course.objects.filter(students=request.user)
            elif val in ('false', '0', 'no'):
                courses = Course.objects.exclude(students=request.user)
            else:
                courses = Course.objects.all()
        else:
            courses = Course.objects.all()
        serializer = CourseSerializer(courses, many=True, context={'request': request})
        return Response(serializer.data)
    elif request.method == 'POST':
        serializer = CourseSerializer(data=request.data)
        if serializer.is_valid():
            # automatically set teacher if the creator is a teacher role
            profile = getattr(request.user, 'userprofile', None)
            teacher_user = None
            if profile and profile.role == 'teacher':
                teacher_user = request.user
            serializer.save(created_by=request.user, teacher=teacher_user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Assignment Management
@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def getAssignments(request, course_id):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)
    if request.method == 'GET':
        assignments = Assignment.objects.filter(course=course).order_by('-created_at')
        serializer = AssignmentSerializer(assignments, many=True, context={'request': request})
        return Response(serializer.data)

    # POST - create a new assignment (teacher only)
    if not _is_course_teacher(request.user, course):
        return Response({'detail': 'Not allowed to create assignments for this course.'}, status=status.HTTP_403_FORBIDDEN)
    data = request.data.copy()
    # Use serializer to validate
    serializer = AssignmentSerializer(data=data)
    if serializer.is_valid():
        serializer.save(course=course, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def getAssignmentSubmissions(request, assignment_id):
    try:
        assignment = Assignment.objects.get(pk=assignment_id)
    except Assignment.DoesNotExist:
        return Response({'detail': 'Assignment not found.'}, status=status.HTTP_404_NOT_FOUND)
    # Teachers and staff may list all submissions. Students may view only their own submissions.
    if _is_course_teacher(request.user, assignment.course) or request.user.is_staff:
        submissions = assignment.submissions.all().select_related('student')
    else:
        # Non-teacher non-staff (student): allow reading only their own submission(s)
        submissions = assignment.submissions.filter(student=request.user).select_related('student')
    serializer = SubmissionSerializer(submissions, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def assignmentPlagiarismReport(request, assignment_id):
    global PLAGIARISM_MODEL
    if PLAGIARISM_MODEL is None:
        PLAGIARISM_MODEL = SimplePlagiarismModel()
    if PLAGIARISM_MODEL is None:
        return Response({'detail': 'Plagiarism detection model is unavailable on the server.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    try:
        assignment = Assignment.objects.select_related('course').get(pk=assignment_id)
    except Assignment.DoesNotExist:
        return Response({'detail': 'Assignment not found.'}, status=status.HTTP_404_NOT_FOUND)

    if not (_is_course_teacher(request.user, assignment.course) or request.user.is_staff):
        return Response({'detail': 'Not allowed to view plagiarism insights for this assignment.'}, status=status.HTTP_403_FORBIDDEN)

    submissions = list(assignment.submissions.select_related('student').order_by('submitted_at'))
    if not submissions:
        return Response({
            'assignment': {'id': assignment.id, 'title': assignment.title, 'course_id': assignment.course_id},
            'reports': [],
            'pairwise': [],
            'issues': [{'detail': 'No submissions available for analysis.'}],
            'generated_at': timezone.now().isoformat(),
            'total_submissions': 0,
            'analyzed_submissions': 0,
        })

    student_map = {}
    text_map = {}
    issues = []
    for submission in submissions:
        student_map[submission.id] = UserSerializer(submission.student).data if submission.student else None
        text = _extract_submission_text(submission)
        if text:
            text_map[submission.id] = text
        else:
            issues.append({
                'submission_id': submission.id,
                'student': student_map[submission.id],
                'reason': 'File missing, unsupported, or produced no readable text.',
            })

    matches_map = {submission.id: [] for submission in submissions}
    pairwise = []
    for idx, submission_a in enumerate(submissions):
        text_a = text_map.get(submission_a.id)
        if not text_a:
            continue
        for jdx in range(idx + 1, len(submissions)):
            submission_b = submissions[jdx]
            text_b = text_map.get(submission_b.id)
            if not text_b:
                continue
            similarity = _predict_plagiarism_similarity(text_a, text_b)
            if not similarity:
                continue
            pair_entry = {
                'submission_a': submission_a.id,
                'submission_b': submission_b.id,
                'students': [student_map[submission_a.id], student_map[submission_b.id]],
                **similarity,
            }
            pairwise.append(pair_entry)
            matches_map[submission_a.id].append({
                'submission_id': submission_b.id,
                'student': student_map[submission_b.id],
                **similarity,
            })
            matches_map[submission_b.id].append({
                'submission_id': submission_a.id,
                'student': student_map[submission_a.id],
                **similarity,
            })

    reports = []
    for submission in submissions:
        matches = sorted(matches_map.get(submission.id, []), key=lambda item: item['similarity_percent'], reverse=True)
        best_match = matches[0] if matches else None
        reports.append({
            'submission_id': submission.id,
            'student': student_map[submission.id],
            'best_match': best_match,
            'matches': matches,
            'text_available': submission.id in text_map,
        })

    analyzed_count = len(text_map)
    response_payload = {
        'assignment': {'id': assignment.id, 'title': assignment.title, 'course_id': assignment.course_id},
        'generated_at': timezone.now().isoformat(),
        'reports': reports,
        'pairwise': pairwise,
        'issues': issues,
        'total_submissions': len(submissions),
        'analyzed_submissions': analyzed_count,
    }
    if not pairwise:
        response_payload['detail'] = 'No comparable submission pairs were analyzed. Ensure multiple readable files are uploaded.'
    return Response(response_payload)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def submitAssignment(request):
    serializer = SubmissionSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(student=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enrollCourses(request):
    """Enroll current user in a list of course IDs provided in 'course_ids'"""
    course_ids = request.data.get('course_ids', [])
    if not isinstance(course_ids, list):
        return Response({'detail': 'course_ids must be a list of course IDs.'}, status=status.HTTP_400_BAD_REQUEST)
    enrolled_courses = []
    for cid in course_ids:
        try:
            course = Course.objects.get(pk=cid)
        except Course.DoesNotExist:
            continue
        # Create enrollment if not already enrolled
        Enrollment.objects.get_or_create(user=request.user, course=course)
        enrolled_courses.append(course)

    serializer = CourseSerializer(enrolled_courses, many=True, context={'request': request})
    return Response({'enrolled': serializer.data})


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def updateSubmission(request, submission_id):
    try:
        submission = Submission.objects.get(pk=submission_id)
    except Submission.DoesNotExist:
        return Response({'detail': 'Submission not found.'}, status=status.HTTP_404_NOT_FOUND)
    # Only teacher of the course or staff may update submission (e.g., grading)
    if not _is_course_teacher(request.user, submission.assignment.course) and not request.user.is_staff:
        return Response({'detail': 'Not allowed to update this submission.'}, status=status.HTTP_403_FORBIDDEN)
    serializer = SubmissionSerializer(submission, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enrollCourse(request, course_id):
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)
    Enrollment.objects.get_or_create(user=request.user, course=course)
    serializer = CourseSerializer(course, context={'request': request})
    return Response(serializer.data)

# Dashboard
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def getDashboardStats(request):
    # Dummy data - replace with actual logic
    stats = {
        'courses_enrolled': request.user.enrolled_courses.count(),
        'assignments_due': Submission.objects.filter(student=request.user, grade__isnull=True).count(),
        'overall_grade': 'A', # Dummy
    }
    return Response(stats)

import os
import google.generativeai as genai
from django.conf import settings
from django.http import HttpResponse
from io import BytesIO
try:
    from docx import Document
except Exception:
    Document = None

GENAI_MODEL_CANDIDATES = ['gemini-1.5-pro', 'gemini-1.5-flash', 'gemini-pro']


def _get_generative_model():
    api_key = getattr(settings, 'GOOGLE_API_KEY', None) or os.environ.get('GOOGLE_API_KEY')
    if not api_key:
        return (None, 'missing_api_key')

    preferred = getattr(settings, 'GOOGLE_GENAI_MODEL', None) or os.environ.get('GOOGLE_GENAI_MODEL')
    candidates = []
    if preferred:
        candidates.append(preferred)
    for fallback in GENAI_MODEL_CANDIDATES:
        if fallback not in candidates:
            candidates.append(fallback)

    try:
        genai.configure(api_key=api_key)
    except Exception as exc:
        print('Failed to configure Google Generative AI client:', exc)
        return (None, str(exc))

    last_error = None
    for model_name in candidates:
        try:
            genai.get_model(f'models/{model_name}')
            return (genai.GenerativeModel(model_name), model_name)
        except Exception as exc:
            last_error = exc
            print(f'Generative model candidate {model_name} unavailable:', exc)

    return (None, str(last_error) if last_error else 'no_model_available')

# AI Features
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chatWithAI(request):
    
    prompt = request.data.get('prompt')
    if not prompt:
        return Response({"error": "Prompt is required."}, status=status.HTTP_400_BAD_REQUEST)

    model, model_info = _get_generative_model()
    if not model:
        return Response({"error": "Generative model is not available.", 'detail': model_info}, status=status.HTTP_400_BAD_REQUEST)

    try:
        response = model.generate_content(prompt)
        
        # Sanitize response if necessary, here we just use the text part
        response_text = response.text

        # Save the interaction
        interaction = AIInteraction.objects.create(user=request.user, prompt=prompt, response=response_text)
        serializer = AIInteractionSerializer(interaction)
        
        return Response(serializer.data)

    except Exception as e:
        # Log the exception e
        return Response({"error": "Failed to get response from AI model."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generateLearningPath(request):
    # Preferred payload: { topic: str, level: 'beginner'|'intermediate'|'advanced' }
    topic = request.data.get('topic', '').strip()
    level = request.data.get('level', 'beginner')

    # Default/fallback path
    path_data = {'steps': ['Learn A', 'Practice B', 'Master C']}

    try:
        if KNN_MODEL is not None and LEARNING_PATHS:
            # Build a lightweight numeric feature for the knn model inference
            # NOTE: We use a simple hashing function for text -> numeric feature to match a typical training flow.
            topic_hash = sum(ord(c) for c in topic) % 100 if topic else 0
            level_map = {'beginner': 0, 'intermediate': 1, 'advanced': 2}
            level_val = level_map.get(level, 0)
            feat = np.array([[topic_hash, level_val]])
            # KNN returns neighbor indices; we map index to learning path if available
            try:
                neighbors = KNN_MODEL.kneighbors(feat, n_neighbors=1, return_distance=False)
                idx = int(neighbors[0][0])
                # Map using learning paths list/dict keyed by ints
                if isinstance(LEARNING_PATHS, dict):
                    path_data = LEARNING_PATHS.get(idx, None)
                elif isinstance(LEARNING_PATHS, list):
                    path_data = LEARNING_PATHS[idx % len(LEARNING_PATHS)]
            except Exception:
                # fallback to a default
                path_data = {'steps': ['Learn basics', 'Do practice', 'Do project']}

        learning_path = LearningPath.objects.create(user=request.user, path_data=path_data)
        serializer = LearningPathSerializer(learning_path)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': 'Failed to generate learning path', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def downloadExamPaper(request, paper_id):
    try:
        ep = ExamPaper.objects.get(pk=paper_id)
    except ExamPaper.DoesNotExist:
        return Response({'detail': 'Exam paper not found.'}, status=status.HTTP_404_NOT_FOUND)
    # Only course teacher or staff may download
    if not _is_course_teacher(request.user, ep.course) and not request.user.is_staff:
        return Response({'detail': 'Not allowed to download this paper.'}, status=status.HTTP_403_FORBIDDEN)

    data = ep.paper_data or {}
    # Build a Word document
    if Document is None:
        return Response({'error': 'python-docx is not installed on the server.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    doc = Document()
    title = data.get('title') or f'Exam Paper {ep.id}'
    doc.add_heading(title, level=1)
    meta = f"Subject: {data.get('subject', '')} | Difficulty: {data.get('difficulty', '')} | Duration: {data.get('duration_minutes', '')} mins | Total Marks: {data.get('total_marks', '')}"
    doc.add_paragraph(meta)
    doc.add_paragraph('Instructions:')
    doc.add_paragraph(data.get('instructions', ''))

    for sec in data.get('sections', []):
        doc.add_heading(sec.get('name', 'Section'), level=2)
        if sec.get('description'):
            doc.add_paragraph(sec.get('description'))
        for idx, q in enumerate(sec.get('questions', [])):
            qtext = q.get('text', '')
            qmarks = q.get('marks', '')
            doc.add_paragraph(f"Q{idx+1}. {qtext} ({qmarks} marks)")

    bio = BytesIO()
    doc.save(bio)
    bio.seek(0)
    resp = HttpResponse(bio.read(), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    resp['Content-Disposition'] = f'attachment; filename="exam_paper_{ep.id}.docx"'
    return resp


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def updateExamPaper(request, paper_id):
    try:
        ep = ExamPaper.objects.get(pk=paper_id)
    except ExamPaper.DoesNotExist:
        return Response({'detail': 'Exam paper not found.'}, status=status.HTTP_404_NOT_FOUND)
    # Only course teacher or staff may update
    if not _is_course_teacher(request.user, ep.course) and not request.user.is_staff:
        return Response({'detail': 'Not allowed to update this paper.'}, status=status.HTTP_403_FORBIDDEN)

    data = request.data.get('paper_data') or request.data
    ep.paper_data = data
    ep.save()
    serializer = ExamPaperSerializer(ep)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def predictGrades(request):
    # Expected query/body payload: { features: { 'attendance': float, 'avg_score': float, ... } }
    input_features = request.query_params.dict() if request.method == 'GET' else request.data.get('features', {})
    # If data was sent in request.data as dict
    if isinstance(input_features, str):
        try:
            input_features = json.loads(input_features)
        except Exception:
            input_features = {}

    # Default features order that the RF model expects (if trained accordingly)
    feature_order = ['attendance', 'avg_score', 'assignments_completed', 'participation', 'homework_completion']
    feature_vec = []
    for f in feature_order:
        v = input_features.get(f)
        if v is None:
            # set defaults
            v = 0.0
        try:
            feature_vec.append(float(v))
        except Exception:
            feature_vec.append(0.0)

    prediction_data = {'predictions': {}}
    try:
        if RF_MODEL is not None:
            pred = RF_MODEL.predict([feature_vec])[0]
            # If model returns a single numeric score, map to letter grade
            def score_to_letter(score):
                try:
                    s = float(score)
                except Exception:
                    s = 0.0
                if s >= 90:
                    return 'A+'
                if s >= 80:
                    return 'A'
                if s >= 70:
                    return 'B'
                if s >= 60:
                    return 'C'
                return 'D'

            # Single prediction mapped to a sample subject
            prediction_data['predictions'] = {'PredictedScore': pred, 'letter': score_to_letter(pred)}
        else:
            # Fallback
            prediction_data['predictions'] = {'Math': 'A', 'Science': 'B+'}

        grade_prediction = GradePrediction.objects.create(user=request.user, prediction_data=prediction_data)
        serializer = GradePredictionSerializer(grade_prediction)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': 'Failed to predict grades', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _stress_sample_to_text(sample):
    tokens = []
    for feature in STRESS_FEATURE_COLUMNS:
        raw = sample.get(feature, 'unknown')
        val = str(raw).strip()
        if not val:
            val = 'unknown'
        clean = val.replace(' ', '_')
        tokens.append(f'{feature}_{clean}')
    return ' '.join(tokens)


def _normalize_stress_label(label):
    if label is None:
        return 'unclassified'

    raw = label
    try:
        if hasattr(raw, 'item'):
            raw = raw.item()
    except Exception:
        pass

    if isinstance(raw, (list, tuple, set)):
        raw = next(iter(raw), None)
        if raw is None:
            return 'unclassified'
        try:
            if hasattr(raw, 'item'):
                raw = raw.item()
        except Exception:
            pass

    if isinstance(raw, bytes):
        try:
            raw = raw.decode('utf-8', errors='ignore')
        except Exception:
            raw = str(raw)

    value = str(raw).strip().lower()
    synonyms = {
        'low stress': 'low',
        'low_stress': 'low',
        'lowstress': 'low',
        'medium stress': 'medium',
        'medium_stress': 'medium',
        'mediumstress': 'medium',
        'high stress': 'high',
        'high_stress': 'high',
        'highstress': 'high',
    }
    if value in synonyms:
        return synonyms[value]

    simplified = value.replace('stress', '').replace('level', '').replace('class', '')
    simplified = simplified.strip().strip('_- ')
    if simplified in {'low', 'medium', 'high'}:
        return simplified

    numeric_map = {
        '0': 'low',
        '1': 'medium',
        '2': 'high',
    }
    if simplified in numeric_map:
        return numeric_map[simplified]
    try:
        as_float = float(simplified)
        as_int_str = str(int(round(as_float)))
        if as_int_str in numeric_map:
            return numeric_map[as_int_str]
    except Exception:
        pass
    return 'unclassified'


def _stress_guidance(level):
    key = str(level).lower()
    presets = {
        'low': {
            'label': 'Low Stress',
            'score': 8.5,
            'signals': ['Healthy routines', 'Supportive network'],
            'tips': ['Maintain current habits', 'Share strategies with peers']
        },
        'medium': {
            'label': 'Moderate Stress',
            'score': 6.0,
            'signals': ['Inconsistent sleep', 'Fluctuating workload'],
            'tips': ['Prioritize rest', 'Break down study blocks', 'Reach out to mentors']
        },
        'high': {
            'label': 'High Stress',
            'score': 3.0,
            'signals': ['Persistent anxiety', 'Physical fatigue'],
            'tips': ['Contact counselor', 'Create daily grounding routine', 'Limit overload triggers']
        }
    }
    fallback = {
        'label': 'Unclassified',
        'score': 5.0,
        'signals': ['Model confidence limited'],
        'tips': ['Track mood daily', 'Talk with a trusted adult']
    }
    return presets.get(key, fallback)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def analyzeWellBeing(request):
    # Accept text input in body or query
    text = request.data.get('text') or request.query_params.get('text')
    # If no text provided, return a default analysis (backwards compatibility)
    if not text:
        analysis_data = {
            'status': 'neutral',
            'score': 6.5,
            'factors': ['Sleep patterns', 'Study workload', 'Social interaction'],
            'recommendations': ['Keep track of sleep, exercise and study breaks']
        }
        well_being = WellBeing.objects.create(user=request.user, analysis_data=analysis_data)
        serializer = WellBeingSerializer(well_being)
        return Response(serializer.data)

    try:
        if NB_VECT is not None and NB_MODEL is not None:
            X = NB_VECT.transform([text])
            raw_pred = NB_MODEL.predict(X)[0]
            prob_map = None
            try:
                prob_values = NB_MODEL.predict_proba(X)[0]
                prob_map = {str(cls): float(val) for cls, val in zip(NB_MODEL.classes_, prob_values)}
            except Exception:
                prob_map = None

            recs_map = {
                'positive': ['Keep up the good work', 'Maintain routines'],
                'neutral': ['Monitor mood', 'Stay engaged with peers'],
                'negative': ['Consider counseling', 'Check-in with mentor']
            }
            factors_map = {
                'positive': ['Good sleep', 'Active engagement', 'Balanced schedule'],
                'neutral': ['Sporadic breaks', 'Mild stress', 'Average engagement'],
                'negative': ['Overwhelmed', 'Poor sleep', 'High stress']
            }
            score_weights = {'positive': 8.5, 'neutral': 6.0, 'negative': 3.5}

            if prob_map:
                status = max(prob_map.items(), key=lambda item: item[1])[0]
                weighted_score = sum(prob_map.get(cls, 0.0) * score_weights.get(cls, 6.0) for cls in score_weights)
                score = round(weighted_score, 2)
            else:
                status = raw_pred
                score = score_weights.get(raw_pred, 6.0)

            analysis_data = {
                'status': status,
                'raw_prediction': raw_pred,
                'score': score,
                'factors': factors_map.get(status, []),
                'recommendations': recs_map.get(status, ['If you feel overwhelmed, seek support']),
                'probabilities': prob_map
            }
        else:
            analysis_data = {'status': 'unknown', 'score': 5.0, 'factors': [], 'recommendations': ['If you feel overwhelmed, seek support']}

        well_being = WellBeing.objects.create(user=request.user, analysis_data=analysis_data)
        serializer = WellBeingSerializer(well_being)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': 'Failed to analyze wellbeing', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def stressAssessment(request):
    if STRESS_MODEL is None:
        return Response({'detail': 'Stress assessment model is unavailable on the server.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    payload = request.data
    if hasattr(payload, 'dict'):
        payload = payload.dict()
    if isinstance(payload, dict) and isinstance(payload.get('inputs'), dict):
        payload = payload['inputs']

    if not isinstance(payload, dict):
        return Response({'detail': 'Payload must be a JSON object with feature values.'}, status=status.HTTP_400_BAD_REQUEST)

    sample = {}
    missing = []
    for feature in STRESS_FEATURE_COLUMNS:
        if feature not in payload:
            missing.append(feature)
            continue
        value = payload.get(feature)
        try:
            if value is None or value == '':
                raise ValueError('empty')
            num = float(value)
            sample[feature] = int(num) if num.is_integer() else round(num, 2)
        except Exception:
            sample[feature] = value

    if missing:
        return Response({'detail': 'Missing required inputs for assessment.', 'missing': missing}, status=status.HTTP_400_BAD_REQUEST)

    try:
        sample_text = _stress_sample_to_text(sample)
        prediction = STRESS_MODEL.predict([sample_text])[0]
        normalized_label = _normalize_stress_label(prediction)
        probabilities = None
        normalized_probabilities = None
        try:
            proba = STRESS_MODEL.predict_proba([sample_text])[0]
            probabilities = {str(cls): round(float(score), 4) for cls, score in zip(STRESS_MODEL.classes_, proba)}
            normalized_probabilities = {}
            for cls, score in probabilities.items():
                mapped = _normalize_stress_label(cls)
                normalized_probabilities[mapped] = round(normalized_probabilities.get(mapped, 0.0) + float(score), 4)
        except Exception:
            probabilities = None

        dominant_label = normalized_label
        if normalized_probabilities:
            dominant_label = max(normalized_probabilities.items(), key=lambda item: item[1])[0]
            if dominant_label == 'unclassified':
                dominant_label = normalized_label

        guidance = _stress_guidance(dominant_label)
        resolved_score = STRESS_SCORE_MAP.get(dominant_label, guidance.get('score', 5.0))
        analysis_data = {
            'status': dominant_label,
            'raw_prediction': str(prediction),
            'label': guidance['label'],
            'score': resolved_score,
            'factors': guidance['signals'],
            'recommendations': guidance['tips'],
            'probabilities': normalized_probabilities or probabilities,
            'probabilities_raw': probabilities,
            'inputs': sample,
            'model': 'stress_level_nb_pipeline',
            'verdict_key': dominant_label,
            'verdict_score': resolved_score,
        }
        well_being = WellBeing.objects.create(user=request.user, analysis_data=analysis_data)
        serializer = WellBeingSerializer(well_being)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': 'Failed to run stress assessment', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generateExamPaper(request, course_id):
    # Dummy response - replace with actual AI logic
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return Response({'detail': 'Course not found.'}, status=status.HTTP_404_NOT_FOUND)

    # If caller provided full paper_data, persist it directly (used by frontend when saving edited paper)
    if request.data.get('paper_data'):
        data = request.data.get('paper_data')
        exam_paper = ExamPaper.objects.create(course=course, paper_data=data)
        serializer = ExamPaperSerializer(exam_paper)
        return Response(serializer.data)

    # Accept prompt customization
    topic = request.data.get('topic') or request.query_params.get('topic') or course.title
    num_questions = int(request.data.get('num_questions', request.query_params.get('num_questions') or 5))
    difficulty = request.data.get('difficulty') or request.query_params.get('difficulty') or 'medium'

    try:
        # Use Gemini (Google Generative AI) to create a structured exam paper following requested sections
        sections = request.data.get('sections') or []
        subject = request.data.get('subject') or topic
        total_marks = int(request.data.get('total_marks') or request.query_params.get('total_marks') or 0)
        duration_minutes = int(request.data.get('duration_minutes') or request.query_params.get('duration_minutes') or 0)

        paper_data = {
            'title': f'{subject} Examination',
            'instructions': request.data.get('instructions') or 'Answer all questions. Show working where necessary.',
            'subject': subject,
            'difficulty': difficulty,
            'duration_minutes': duration_minutes,
            'total_marks': total_marks,
            'sections': [],
            'generation_source': 'pending',
            'generation_model': None
        }

        # Build a clear prompt asking Gemini to return JSON with a strict schema
        prompt_sections = []
        for sec in sections:
            # each section may be a dict or simple values
            if isinstance(sec, dict):
                prompt_sections.append(f"Section: {sec.get('name')} | Questions: {sec.get('questions')} | Marks: {sec.get('marks')} | Description: {sec.get('description','')}")
            else:
                # assume simple string name
                prompt_sections.append(f"Section: {sec} | Questions: 5 | Marks: 0")

        prompt = (
            "You are an exam generator. Return ONLY a JSON object with the following schema:\n"
            "{ 'title': str, 'instructions': str, 'subject': str, 'difficulty': str, 'duration_minutes': int, 'total_marks': int, 'sections': [ { 'name': str, 'description': str, 'questions': [ { 'text': str, 'marks': number, 'type': str } ] } ] }\n"
            f"Generate questions for subject: {subject} at difficulty: {difficulty}. Total marks: {total_marks}, duration: {duration_minutes} minutes. Sections: { '; '.join(prompt_sections) }\n"
            "Make question types appropriate (mcq, short, long), and distribute marks according to section marks. Return valid JSON only."
        )

        generated_json = None
        fallback_reason = None
        model, model_info = _get_generative_model()
        if model:
            try:
                resp = model.generate_content(prompt)
                text = resp.text if hasattr(resp, 'text') else str(resp)
                import json
                try:
                    generated_json = json.loads(text)
                except Exception:
                    # Try to extract JSON snippet from the text
                    import re
                    m = re.search(r'\{[\s\S]*\}', text)
                    if m:
                        try:
                            generated_json = json.loads(m.group(0))
                        except Exception:
                            generated_json = None
            except Exception as e:
                fallback_reason = f'genai_error({model_info}): {str(e)[:200]}'
        else:
            fallback_reason = f'genai_unavailable: {model_info}'

        if generated_json:
            # validate and normalize structure
            paper_data.update({
                'title': generated_json.get('title', paper_data['title']),
                'instructions': generated_json.get('instructions', paper_data['instructions']),
                'sections': generated_json.get('sections', []),
                'generation_source': 'gemini',
                'generation_model': model_info,
                'generation_prompt': prompt,
            })
            paper_data.pop('fallback_reason', None)
        else:
            if model and not fallback_reason:
                fallback_reason = f'genai_invalid_json: response did not contain valid JSON ({model_info})'
            # Fallback dynamic generation with subject-aware templates
            paper_data['generation_source'] = 'fallback'
            paper_data['generation_model'] = model_info if model_info else None
            if fallback_reason:
                paper_data['fallback_reason'] = fallback_reason
            subject_topics = {
                'mathematics': ['algebraic equations', 'differential calculus', 'probability distributions', 'vectors and matrices', 'geometry proofs', 'number theory'],
                'physics': ['projectile motion', 'thermodynamic cycles', 'wave interference', 'electric circuits', 'quantum states', 'optics'],
                'chemistry': ['stoichiometry', 'redox reactions', 'organic mechanisms', 'thermodynamics', 'equilibrium', 'periodic trends'],
                'computer science': ['algorithm complexity', 'data structures', 'database normalization', 'operating systems', 'network protocols', 'software engineering'],
                'english': ['literary analysis', 'grammar usage', 'comprehension', 'essay writing', 'rhetorical devices', 'poetry analysis'],
                'biology': ['cellular respiration', 'genetics', 'ecosystems', 'human physiology', 'evolutionary theory'],
                'default': ['core concepts', 'case studies', 'applications', 'critical evaluation']
            }
            taxonomy_verbs = {
                'easy': ['Identify', 'Define', 'List', 'Describe'],
                'medium': ['Explain', 'Compare', 'Apply', 'Illustrate'],
                'hard': ['Evaluate', 'Justify', 'Design', 'Critique']
            }
            cognitive_map = {'easy': 'Remember / Understand', 'medium': 'Apply / Analyze', 'hard': 'Evaluate / Create'}

            def infer_question_type(name, default_marks):
                label = (name or '').lower()
                if 'mcq' in label or 'multiple' in label:
                    return 'mcq'
                if 'case' in label or 'essay' in label:
                    return 'case'
                if default_marks <= 2:
                    return 'short'
                if default_marks >= 8:
                    return 'long'
                return 'application'

            def build_question(section_name, topic, base_marks, diff_level):
                q_type = infer_question_type(section_name, base_marks)
                verb = random.choice(taxonomy_verbs.get(diff_level, taxonomy_verbs['medium']))
                cognitive = cognitive_map.get(diff_level, 'Apply')
                estimated_minutes = max(1, int(round(base_marks * 0.8)))
                question_id = str(uuid.uuid4())

                if q_type == 'mcq':
                    options = [f'{chr(65 + idx)}. {verb} the aspect of {topic} scenario {idx+1}' for idx in range(4)]
                    answer = options[random.randint(0, 3)]
                    text = f"{verb} the most accurate statement about {topic} within {section_name}."
                    return {
                        'id': question_id,
                        'text': text,
                        'marks': base_marks,
                        'type': 'mcq',
                        'options': options,
                        'answer': answer,
                        'metadata': {'cognitive_level': cognitive, 'verb': verb, 'estimated_minutes': estimated_minutes},
                        'tags': [subject, section_name, 'mcq']
                    }

                if q_type == 'case':
                    text = (f"{verb} a real-world scenario where {topic} plays a pivotal role. "
                            f"Discuss assumptions, constraints, and provide concluding recommendations.")
                    return {
                        'id': question_id,
                        'text': text,
                        'marks': base_marks,
                        'type': 'case-study',
                        'metadata': {'cognitive_level': cognitive, 'verb': verb, 'estimated_minutes': estimated_minutes + 5},
                        'tags': [subject, section_name, 'case-study']
                    }

                if q_type == 'long':
                    text = (f"{verb} the principles of {topic} and critique their impact within {subject}. "
                            f"Structure your answer with introduction, analysis, and conclusion.")
                    return {
                        'id': question_id,
                        'text': text,
                        'marks': base_marks,
                        'type': 'long',
                        'metadata': {'cognitive_level': cognitive, 'verb': verb, 'estimated_minutes': estimated_minutes + 3},
                        'tags': [subject, section_name, 'long-answer']
                    }

                if q_type == 'short':
                    text = f"{verb} the key characteristics of {topic} in no more than four sentences."
                    return {
                        'id': question_id,
                        'text': text,
                        'marks': base_marks,
                        'type': 'short',
                        'metadata': {'cognitive_level': cognitive, 'verb': verb, 'estimated_minutes': max(1, estimated_minutes // 2)},
                        'tags': [subject, section_name, 'short-answer']
                    }

                # application / default type
                text = (f"{verb} how {topic} can be applied to solve a practical problem in {subject}. "
                        f"Include assumptions, steps, and final outcome.")
                return {
                    'id': question_id,
                    'text': text,
                    'marks': base_marks,
                    'type': 'application',
                    'metadata': {'cognitive_level': cognitive, 'verb': verb, 'estimated_minutes': estimated_minutes},
                    'tags': [subject, section_name, 'application']
                }

            subj_key = (subject or '').lower()
            topic_pool = subject_topics.get(subj_key, subject_topics['default'])
            diff_key = difficulty.lower()

            generated_sections = sections or [{'name': 'General', 'questions': num_questions, 'marks': total_marks}]
            for sec in generated_sections:
                if isinstance(sec, dict):
                    qcount = max(1, int(sec.get('questions', 5)))
                    marks = int(sec.get('marks') if sec.get('marks') is not None else max(1, total_marks // max(1, len(generated_sections))))
                    sec_name = sec.get('name') or 'Section'
                    description = sec.get('description', '')
                else:
                    qcount = max(1, num_questions)
                    marks = max(1, total_marks // max(1, len(generated_sections)))
                    sec_name = sec or 'Section'
                    description = ''

                per_mark = max(1, round(marks / qcount, 2))
                questions = []
                for idx in range(qcount):
                    topic = topic_pool[(idx + random.randint(0, len(topic_pool) - 1)) % len(topic_pool)]
                    questions.append(build_question(sec_name, topic, per_mark, diff_key))

                paper_data['sections'].append({
                    'name': sec_name,
                    'description': description or f'{sec_name} assesses {subject} at {difficulty} level.',
                    'total_marks': marks,
                    'questions': questions
                })

        exam_paper = ExamPaper.objects.create(course=course, paper_data=paper_data)
        serializer = ExamPaperSerializer(exam_paper)
        return Response(serializer.data)
    except Exception as e:
        return Response({'error': 'Failed to generate exam paper', 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)