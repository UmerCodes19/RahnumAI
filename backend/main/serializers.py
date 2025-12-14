from rest_framework import serializers
from django.contrib.auth.models import User
from .models import (
    UserProfile, Course, Assignment, Submission, AIInteraction,
    LearningPath, GradePrediction, WellBeing, ExamPaper,
    ChatRoom, ChatMessage
)
from .models import CourseMaterial, AttendanceSession, AttendanceRecord
from .models import StudentPerformance

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name')

class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer()

    class Meta:
        model = UserProfile
        fields = (
            'user',
            'role',
            'profile_pic',
            'phone',
            'department',
            'enrollment_id',
            'bio',
        )

class CourseSerializer(serializers.ModelSerializer):
    enrolled = serializers.SerializerMethodField()
    is_enrolled = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()
    materials_count = serializers.SerializerMethodField()

    teacher = UserSerializer(read_only=True)

    class Meta:
        model = Course
        fields = '__all__'

    def get_enrolled(self, obj):
        return obj.students.count()

    def get_is_enrolled(self, obj):
        request = self.context.get('request', None)
        if request and request.user and request.user.is_authenticated:
            return obj.students.filter(pk=request.user.pk).exists()
        return False

    def get_name(self, obj):
        # alias 'name' to 'title' for frontend compatibility
        return obj.title

    def get_materials_count(self, obj):
        try:
            return obj.materials.count()
        except Exception:
            return 0

class AssignmentSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    file = serializers.FileField(read_only=False, required=False)
    class Meta:
        model = Assignment
        fields = '__all__'

class SubmissionSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    # Make 'content' writable so file uploads are accepted during submission
    content = serializers.FileField(required=False, allow_null=True)
    
    def validate_grade(self, value):
        # Ensure grade is within allowed range 0 - 10
        if value is None:
            return value
        try:
            v = float(value)
        except (TypeError, ValueError):
            raise serializers.ValidationError('Grade must be a number')
        if v < 0 or v > 10:
            raise serializers.ValidationError('Grade must be between 0 and 10')
        return v
    class Meta:
        model = Submission
        fields = ('id', 'assignment', 'student', 'submitted_at', 'content', 'grade')

class AIInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIInteraction
        fields = '__all__'

class LearningPathSerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningPath
        fields = '__all__'

class GradePredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = GradePrediction
        fields = '__all__'

class WellBeingSerializer(serializers.ModelSerializer):
    class Meta:
        model = WellBeing
        fields = '__all__'

class ExamPaperSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamPaper
        fields = '__all__'


class CourseMaterialSerializer(serializers.ModelSerializer):
    uploaded_by = UserSerializer(read_only=True)

    class Meta:
        model = CourseMaterial
        fields = '__all__'


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = ('id', 'session', 'student', 'status', 'remark', 'recorded_at')


class AttendanceSessionSerializer(serializers.ModelSerializer):
    course = serializers.PrimaryKeyRelatedField(read_only=True)
    created_by = UserSerializer(read_only=True)
    records = AttendanceRecordSerializer(many=True, read_only=True)

    class Meta:
        model = AttendanceSession
        fields = ('id', 'course', 'session_date', 'created_by', 'created_at', 'records')


class StudentPerformanceSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    updated_by = UserSerializer(read_only=True)
    traits = serializers.JSONField(required=False)

    class Meta:
        model = StudentPerformance
        fields = ('id', 'course', 'student', 'score', 'traits', 'remark', 'updated_by', 'created_at', 'updated_at')


class ChatMessageSerializer(serializers.ModelSerializer):
    sender = UserSerializer(read_only=True)

    class Meta:
        model = ChatMessage
        fields = ('id', 'room', 'sender', 'content', 'created_at')


class ChatRoomSerializer(serializers.ModelSerializer):
    participants = UserSerializer(many=True, read_only=True)
    participant_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    course_id = serializers.SerializerMethodField()
    course_title = serializers.SerializerMethodField()

    class Meta:
        model = ChatRoom
        fields = (
            'id',
            'name',
            'room_type',
            'participants',
            'participant_count',
            'last_message',
            'created_at',
            'is_global',
            'course_id',
            'course_title',
        )

    def get_participant_count(self, obj):
        return obj.participants.count()

    def get_last_message(self, obj):
        msg = obj.messages.order_by('-created_at').first()
        if not msg:
            return None
        return ChatMessageSerializer(msg).data

    def get_course_id(self, obj):
        return obj.course_id

    def get_course_title(self, obj):
        return obj.course.title if obj.course else None
