from django.contrib import admin
from .models import (
    SiteConfiguration, EmailVerificationOTP, Instructor, Course, Module, Lesson, LessonProgress, LearningActivity,
    AccountRecoveryLog, Expense, CourseMaterial, CollaboratingInstitution, InstructorRequest, CourseRevenue,
    EnglishLevelTest, AnonymousQuizAttempt, Quiz, Question, Answer, QuizAttempt, CourseEnrollment, CourseEvaluation
)


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 0
    fields = ['title', 'youtube_video_id', 'order']


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    fields = ['answer_text', 'is_correct', 'order']


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 0
    fields = ['title', 'description', 'order']


class CourseMaterialInline(admin.TabularInline):
    model = CourseMaterial
    extra = 0
    fields = ['title', 'description', 'file', 'file_url', 'material_type', 'order']


@admin.register(Instructor)
class InstructorAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'title', 'is_independent', 'is_approved', 'profit_share_percentage', 'created_at']
    list_filter = ['is_independent', 'is_approved', 'created_at']
    search_fields = ['full_name', 'title', 'expertise_areas']


@admin.register(CollaboratingInstitution)
class CollaboratingInstitutionAdmin(admin.ModelAdmin):
    list_display = ['name', 'signatory_name', 'signatory_title', 'created_at']
    search_fields = ['name', 'signatory_name', 'signatory_title']
    list_filter = ['created_at']


@admin.register(InstructorRequest)
class InstructorRequestAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'email', 'status', 'profit_share_request', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['full_name', 'email', 'expertise_areas']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['approve_requests', 'reject_requests']

    def approve_requests(self, request, queryset):
        updated = queryset.filter(status='pending').update(status='approved')
        self.message_user(request, f'{updated} requests approved.')
    approve_requests.short_description = 'Approve selected requests'

    def reject_requests(self, request, queryset):
        updated = queryset.filter(status='pending').update(status='rejected')
        self.message_user(request, f'{updated} requests rejected.')
    reject_requests.short_description = 'Reject selected requests'


@admin.register(CourseRevenue)
class CourseRevenueAdmin(admin.ModelAdmin):
    list_display = ['course', 'instructor', 'total_sales', 'instructor_share', 'platform_share', 'total_enrollments', 'last_updated']
    list_filter = ['last_updated', 'instructor']
    search_fields = ['course__title', 'instructor__full_name']
    readonly_fields = ['total_sales', 'instructor_share', 'platform_share', 'total_enrollments', 'last_updated']


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'instructor', 'category', 'is_free', 'is_published', 'is_collaborated', 'created_at']
    list_filter = ['is_published', 'is_free', 'is_collaborated', 'category', 'created_at']
    search_fields = ['title', 'description', 'instructor__full_name']
    inlines = [ModuleInline]
    filter_horizontal = ['collaborating_institutions']
    prepopulated_fields = {}


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'order', 'created_at']
    list_filter = ['course', 'created_at']
    search_fields = ['title', 'course__title']
    inlines = [LessonInline, CourseMaterialInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ['title', 'module', 'order', 'created_at']
    list_filter = ['created_at', 'module__course']
    search_fields = ['title', 'youtube_video_id', 'module__title']
    inlines = [CourseMaterialInline]


@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
    list_display = ['title', 'module', 'lesson', 'material_type', 'order', 'created_at']
    list_filter = ['material_type', 'created_at', 'module__course']
    search_fields = ['title', 'description', 'module__title', 'lesson__title']


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'lesson', 'completed', 'completed_at', 'last_viewed_at']
    list_filter = ['completed', 'lesson__module__course']
    search_fields = ['user__username', 'lesson__title']


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['date', 'name', 'amount', 'created_by', 'updated_by']
    list_filter = ['date']
    search_fields = ['name', 'created_by__username']
    readonly_fields = ['created_by', 'created_at', 'updated_by', 'updated_at']


@admin.register(AccountRecoveryLog)
class AccountRecoveryLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'performed_by', 'created_at', 'reason']
    search_fields = ['user__username', 'performed_by__username', 'reason']
    readonly_fields = ['user', 'performed_by', 'actions', 'reason', 'created_at']

    def has_add_permission(self, request):
        return False


@admin.register(SiteConfiguration)
class SiteConfigurationAdmin(admin.ModelAdmin):
    list_display = ['site_name', 'contact_email', 'maintenance_mode', 'allow_registration']
    fieldsets = (
        ('Basic Information', {
            'fields': ('site_name', 'site_logo', 'site_address', 'contact_number', 'contact_email', 'whatsapp_number')
        }),
        ('Certificate Information', {
            'fields': ('executive_director_name', 'executive_director_title', 'executive_director_signature', 'company_stamp', 'company_name', 'company_cnpj', 'company_contact_email')
        }),
        ('Social Media', {
            'fields': ('facebook_url', 'twitter_url', 'linkedin_url', 'instagram_url')
        }),
        ('Settings', {
            'fields': ('maintenance_mode', 'allow_registration', 'max_users')
        }),
    )


admin.site.register(LearningActivity)
admin.site.register(EmailVerificationOTP)


@admin.register(EnglishLevelTest)
class EnglishLevelTestAdmin(admin.ModelAdmin):
    list_display = ['title', 'test_mode', 'total_questions', 'time_limit_minutes', 'is_active', 'created_at']
    list_filter = ['test_mode', 'is_active', 'created_at']
    search_fields = ['title', 'description']


@admin.register(AnonymousQuizAttempt)
class AnonymousQuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['session_key', 'test', 'score', 'passed', 'ip_address', 'attempted_at']
    list_filter = ['passed', 'attempted_at', 'test']
    search_fields = ['session_key', 'ip_address']
    readonly_fields = ['session_key', 'test', 'quiz', 'score', 'passed', 'questions_asked', 'ip_address', 'user_agent', 'attempted_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ['title', 'module', 'pass_percentage', 'time_limit_minutes', 'created_at']
    list_filter = ['module__course', 'created_at']
    search_fields = ['title', 'description', 'module__title']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'question_type', 'quiz', 'order', 'created_at']
    list_filter = ['question_type', 'quiz__module__course', 'created_at']
    search_fields = ['question_text', 'quiz__title']
    inlines = [AnswerInline]


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'is_correct', 'order']
    list_filter = ['is_correct', 'question__quiz__module__course']
    search_fields = ['answer_text', 'question__question_text']


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ['user', 'quiz', 'score', 'passed', 'attempted_at']
    list_filter = ['passed', 'attempted_at', 'quiz__module__course']
    search_fields = ['user__username', 'quiz__title']
    readonly_fields = ['user', 'quiz', 'score', 'passed', 'attempted_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'status', 'full_name', 'phone_number', 'created_at']
    list_filter = ['status', 'created_at', 'course']
    search_fields = ['user__username', 'course__title', 'full_name', 'phone_number']


@admin.register(CourseEvaluation)
class CourseEvaluationAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'recommend_rating', 'material_clarity', 'submitted_at']
    list_filter = ['submitted_at', 'course']
    search_fields = ['user__username', 'course__title']
    readonly_fields = ['submitted_at']
