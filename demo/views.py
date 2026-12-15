from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.utils import timezone
from django.urls import reverse
from django.core.mail import send_mail, EmailMessage
from django.conf import settings
from urllib.parse import quote
import requests
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.views.decorators.http import require_POST
import hashlib
import secrets
import qrcode
import io
import base64
from .models import (
    SiteConfiguration, EmailVerificationOTP, Instructor, Course, Module, Lesson, CourseEnrollment, UserProfile, UserSession,
    LessonProgress, LearningActivity, CourseEvaluation, CourseMaterial, CollaboratingInstitution, InstructorRequest, CourseRevenue, is_developer, can_review_payments, has_free_access, is_course_instructor, user_role,
    is_default_password, must_change_password, Quiz, Question, Answer, QuizAttempt, EnglishLevelTest, AnonymousQuizAttempt,
)
from .forms import CustomUserCreationForm, CustomAuthenticationForm, SiteConfigurationForm, EmailVerificationForm, InstructorForm, CourseForm, InstructorCourseForm, ModuleForm, InstructorModuleForm, LessonForm, InstructorLessonForm, PurchaseRequestForm, ProfileEditForm, ForgotPasswordForm, ResetPasswordForm, DeveloperUserCreationForm, ChangePasswordForm, CourseEvaluationForm, CourseMaterialForm, CollaboratingInstitutionForm, InstructorRequestForm


def landing_page(request):
    """
    Public landing page for the e-learning platform
    Redirects authenticated users to dashboard
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    site_config = SiteConfiguration.objects.first()

    # Get featured courses
    featured_courses = Course.objects.filter(
        is_published=True
    ).select_related('instructor').prefetch_related('modules__lessons').annotate(
        lesson_count=Count('modules__lessons', distinct=True),
        module_count=Count('modules', distinct=True)
    )[:6]

    # Get sample courses for hero section (first 3 published courses)
    hero_courses = Course.objects.filter(
        is_published=True
    ).select_related('instructor').prefetch_related('modules__lessons').annotate(
        lesson_count=Count('modules__lessons', distinct=True),
        module_count=Count('modules', distinct=True)
    )[:3]

    # Get statistics
    total_courses = Course.objects.filter(is_published=True).count()
    total_instructors = Instructor.objects.count()
    total_lessons = Lesson.objects.count()

    context = {
        'site_config': site_config,
        'featured_courses': featured_courses,
        'hero_courses': hero_courses,
        'stats': {
            'courses': total_courses,
            'instructors': total_instructors,
            'lessons': total_lessons,
        },
    }
    return render(request, 'demo/landing_page.html', context)


def public_english_test(request, mode='standard'):
    """
    Public English level test - no login required
    Shows questions one by one with navigation
    Prevents cheating by tracking session and showing non-repetitive questions
    Supports three test modes: quick, standard, full
    """
    # Get the active English level test for the specified mode
    test = EnglishLevelTest.objects.filter(is_active=True, test_mode=mode).first()
    if not test:
        # If no test for this mode, get the standard test
        test = EnglishLevelTest.objects.filter(is_active=True, test_mode='standard').first()
        if not test:
            messages.error(request, 'No English level test is currently available.')
            return redirect('landing_page')

    # Ensure session exists
    if not request.session.session_key:
        request.session.create()

    session_key = request.session.session_key

    # Handle POST submission (answering a question)
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'answer':
            # Store the answer for the current question
            question_id = request.POST.get('question_id')
            answer_id = request.POST.get('answer_id')

            # Get or create the answer storage in session
            if 'test_answers' not in request.session:
                request.session['test_answers'] = {}

            if question_id and answer_id:
                request.session['test_answers'][question_id] = answer_id

            # Move to next question
            current_index = int(request.POST.get('current_index', 0))
            request.session['current_index'] = current_index + 1

            return redirect('public_english_test_mode', mode=mode)

        elif action == 'submit':
            # Final submission - process all answers
            return submit_public_english_test(request, test, session_key)

        elif action == 'previous':
            # Go to previous question
            current_index = int(request.POST.get('current_index', 0))
            request.session['current_index'] = max(0, current_index - 1)
            return redirect('public_english_test_mode', mode=mode)

    # Initialize or restore test state
    # Check if mode has changed or if this is a new test
    session_mode = request.session.get('test_mode')
    stored_question_ids = request.session.get('test_question_ids', [])
    # Check if mode changed, if it's a fresh test, or if stored question count doesn't match expected
    mode_changed = (session_mode != mode) or ('test_answers' not in request.session) or (len(stored_question_ids) != test.total_questions)

    if mode_changed:
        # Reset all test data when mode changes or question count doesn't match
        request.session['test_answers'] = {}
        request.session['current_index'] = 0
        request.session['test_mode'] = mode
        request.session['test_question_ids'] = []
        request.session.save()  # Force save to ensure session is updated
        # Store test start time for timer persistence
        if test.time_limit_minutes > 0:
            request.session['test_start_time'] = timezone.now().timestamp()
        else:
            request.session['test_start_time'] = None

        # Get previously asked questions for this session and mode
        previously_asked = []
        recent_attempt = AnonymousQuizAttempt.objects.filter(
            session_key=session_key,
            test__test_mode=mode
        ).order_by('-attempted_at').first()

        if recent_attempt:
            previously_asked = recent_attempt.questions_asked

        # Get all available questions from all quizzes
        all_questions = Question.objects.filter(
            quiz__module__course__category='languages'
        ).prefetch_related('answers').distinct()

        # Filter out previously asked questions to prevent repetition
        available_questions = all_questions.exclude(id__in=previously_asked)

        # If not enough questions left, reset for this session (allow re-test)
        if available_questions.count() < test.total_questions:
            available_questions = all_questions
            previously_asked = []

        # Randomly select questions for this test
        # Use distinct() and ensure we get unique questions
        question_pool = list(available_questions.distinct())
        import random
        random.shuffle(question_pool)
        selected_questions = question_pool[:test.total_questions]

        # Store question IDs in session to ensure consistency
        request.session['test_question_ids'] = [q.id for q in selected_questions]
        request.session.save()  # Save after setting question IDs
    else:
        # Restore question IDs from session
        question_ids = request.session.get('test_question_ids', [])
        selected_questions = list(Question.objects.filter(id__in=question_ids).prefetch_related('answers'))

    # Get current question index
    current_index = request.session.get('current_index', 0)

    # Check if test is complete
    if current_index >= len(selected_questions):
        # All questions answered, redirect to submit
        return redirect('public_english_test_mode', mode=mode)

    current_question = selected_questions[current_index]
    current_answer_id = request.session.get('test_answers', {}).get(str(current_question.id))

    # Calculate remaining time for timer
    time_remaining_seconds = None
    if test.time_limit_minutes > 0:
        test_start_time = request.session.get('test_start_time')
        if test_start_time:
            elapsed = timezone.now().timestamp() - test_start_time
            total_seconds = test.time_limit_minutes * 60
            time_remaining_seconds = max(0, int(total_seconds - elapsed))
            # If time is up, auto-submit
            if time_remaining_seconds <= 0:
                return submit_public_english_test(request, test, session_key)
        else:
            time_remaining_seconds = test.time_limit_minutes * 60

    # Calculate progress percentage
    progress_percentage = int((current_index + 1) / len(selected_questions) * 100) if selected_questions else 0

    # Get all available test modes
    all_modes = EnglishLevelTest.objects.filter(is_active=True).order_by('total_questions')

    context = {
        'test': test,
        'question': current_question,
        'current_index': current_index,
        'total_questions': len(selected_questions),
        'current_answer_id': current_answer_id,
        'all_modes': all_modes,
        'current_mode': mode,
        'time_remaining_seconds': time_remaining_seconds,
        'progress_percentage': progress_percentage,
    }
    return render(request, 'demo/public_english_test.html', context)


def submit_public_english_test(request, test, session_key):
    """
    Submit public English test answers and calculate score
    Redirects to results page
    """
    # Get stored answers from session
    test_answers = request.session.get('test_answers', {})
    question_ids = request.session.get('test_question_ids', [])

    if not test_answers or not question_ids:
        messages.error(request, 'No test data found. Please start the test again.')
        return redirect('public_english_test_mode', mode=test.test_mode)

    # Get all questions for this test
    test_questions = list(Question.objects.filter(id__in=question_ids).prefetch_related('answers'))

    correct_count = 0
    all_questions_review = []
    newly_asked_ids = question_ids.copy()

    for question in test_questions:
        answer_id = test_answers.get(str(question.id))

        # Get all answers for this question
        all_answers = list(question.answers.all())
        correct_answer = next((a for a in all_answers if a.is_correct), None)

        if answer_id:
            try:
                selected_answer = Answer.objects.get(id=answer_id, question=question)
                is_correct = selected_answer.is_correct

                if is_correct:
                    correct_count += 1
                    all_questions_review.append({
                        'question': question.question_text,
                        'your_answer': selected_answer.answer_text,
                        'correct_answer': correct_answer.answer_text if correct_answer else 'N/A',
                        'is_correct': True
                    })
                else:
                    all_questions_review.append({
                        'question': question.question_text,
                        'your_answer': selected_answer.answer_text,
                        'correct_answer': correct_answer.answer_text if correct_answer else 'N/A',
                        'is_correct': False
                    })
            except Answer.DoesNotExist:
                all_questions_review.append({
                    'question': question.question_text,
                    'your_answer': 'No answer selected',
                    'correct_answer': correct_answer.answer_text if correct_answer else 'N/A',
                    'is_correct': False
                })
        else:
            all_questions_review.append({
                'question': question.question_text,
                'your_answer': 'No answer selected',
                'correct_answer': correct_answer.answer_text if correct_answer else 'N/A',
                'is_correct': False
            })

    # Calculate percentage
    total_count = len(test_questions)
    score_percentage = (correct_count / total_count * 100) if total_count > 0 else 0

    # Determine English level based on score
    if score_percentage >= 80:
        level = 'Advanced (C1-C2)'
        passed = True
    elif score_percentage >= 60:
        level = 'Intermediate (B1-B2)'
        passed = True
    elif score_percentage >= 40:
        level = 'Beginner (A1-A2)'
        passed = True
    else:
        level = 'Below Beginner'
        passed = False

    # Get time taken from POST data (calculate from session start if available)
    time_taken_seconds = request.POST.get('time_taken', 0)
    try:
        time_taken_seconds = int(float(time_taken_seconds))
    except (ValueError, TypeError):
        time_taken_seconds = 0

    # Create anonymous quiz attempt to track this session
    AnonymousQuizAttempt.objects.create(
        session_key=session_key,
        test=test,
        score=score_percentage,
        passed=passed,
        questions_asked=newly_asked_ids,
        time_taken_seconds=time_taken_seconds,
        ip_address=UserSession.get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:500]
    )

    # Clear session data
    request.session.pop('test_answers', None)
    request.session.pop('test_question_ids', None)
    request.session.pop('current_index', None)
    request.session.pop('test_mode', None)
    request.session.pop('test_start_time', None)

    # Generate improvement suggestions
    improvement_tips = []
    if score_percentage < 40:
        improvement_tips.append("We recommend starting with beginner English courses to build your foundation.")
    elif score_percentage < 60:
        improvement_tips.append("You have basic knowledge. Intermediate courses will help you improve.")
    elif score_percentage < 80:
        improvement_tips.append("Good job! Advanced courses can help you reach fluency.")
    else:
        improvement_tips.append("Excellent! You have a strong command of English.")

    if len([q for q in all_questions_review if not q['is_correct']]) > 0:
        improvement_tips.append(f"Review the {len([q for q in all_questions_review if not q['is_correct']])} questions you missed for better understanding.")

    # Store results in session for the results page
    request.session['test_results'] = {
        'score': round(score_percentage, 1),
        'level': level,
        'passed': passed,
        'correct_count': correct_count,
        'total_count': total_count,
        'time_taken_seconds': time_taken_seconds,
        'improvement_tips': improvement_tips,
        'all_questions_review': all_questions_review,
        'test_mode': test.test_mode
    }

    return redirect('english_test_results')


def english_test_results(request):
    """
    Display the results of the English level test
    """
    results = request.session.get('test_results')
    if not results:
        messages.error(request, 'No test results found. Please take the test first.')
        return redirect('public_english_test')

    # Clear results from session after displaying
    request.session.pop('test_results', None)

    context = {
        'results': results,
    }
    return render(request, 'demo/english_test_results.html', context)

    # Generate improvement suggestions
    improvement_tips = []
    if score_percentage < 40:
        improvement_tips.append("We recommend starting with beginner English courses to build your foundation.")
    elif score_percentage < 60:
        improvement_tips.append("You have basic knowledge. Intermediate courses will help you improve.")
    elif score_percentage < 80:
        improvement_tips.append("Good job! Advanced courses can help you reach fluency.")
    else:
        improvement_tips.append("Excellent! You have a strong command of English.")

    if incorrect_questions:
        improvement_tips.append(f"Review the {len(incorrect_questions)} questions you missed for better understanding.")

    return JsonResponse({
        'success': True,
        'score': round(score_percentage, 1),
        'level': level,
        'passed': passed,
        'correct_count': correct_count,
        'total_count': total_count,
        'improvement_tips': improvement_tips,
        'incorrect_questions': incorrect_questions[:5]
    })


def login_view(request):
    """
    Custom login view with modern design and single-device session enforcement
    """
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = CustomAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                # Still on the default username+123 password -> must set a new one after login
                if is_default_password(user, password):
                    UserProfile.objects.update_or_create(user=user, defaults={'must_change_password': True})
                
                # Two-factor authentication: email a code and finish the login on the next page
                profile = UserProfile.objects.filter(user=user).first()
                if profile and profile.two_factor_enabled and user.email:
                    if not _send_login_code(user):
                        messages.error(request, 'We could not send your login code right now. Please try again in a few minutes.')
                        return render(request, 'demo/login.html', {'form': form})
                    request.session['2fa_user_id'] = user.id
                    request.session['2fa_attempts'] = 0
                    return redirect('login_2fa')
                
                return _complete_login(request, user)
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = CustomAuthenticationForm()
    
    return render(request, 'demo/login.html', {'form': form})


def _complete_login(request, user):
    """Log the user in, enforce single-device sessions, send login notification, and redirect"""
    login(request, user)
    
    # Get device information
    device_info = UserSession.get_device_info(request)
    
    # Revoke all other sessions for this user (single-device enforcement)
    current_session_key = request.session.session_key
    UserSession.revoke_all_other_sessions(user, current_session_key)
    
    # Create or update session record
    UserSession.objects.update_or_create(
        session_key=current_session_key,
        defaults={
            'user': user,
            'ip_address': device_info['ip_address'],
            'user_agent': device_info['user_agent'],
            'device_type': device_info['device_type'],
            'browser': device_info['browser'],
            'os': device_info['os'],
            'location': device_info['location'],
            'is_active': True
        }
    )
    request.session['last_activity'] = timezone.now().timestamp()
    _send_login_notification(request, user, device_info)
    
    if must_change_password(user):
        messages.info(request, 'For your security, please set a new password before continuing.')
        return redirect('change_password')
    
    messages.success(request, f'Welcome back, {user.username}!')
    return redirect('dashboard')


def _send_login_code(user):
    """Email a 6-digit two-factor login code. Returns False if it couldn't be sent."""
    otp = EmailVerificationOTP.generate_otp(user, user.email)
    try:
        EmailVerificationOTP.send_email(
            subject=f'Your login code - {get_site_name()}',
            message=(
                f'Hi {user.username},\n\n'
                f'Your login code is: {otp.otp_code}\n\n'
                f'It expires in 10 minutes. If you did not try to log in, change your password immediately.\n\n'
                f'The {get_site_name()} Team'
            ),
            recipient_email=user.email,
        )
        return True
    except Exception as e:
        otp.delete()
        print(f"Failed to send 2FA code to {user.email}: {e}")
        return False


def _send_login_notification(request, user, device_info):
    """Email the user about a new login when they have Login Notifications turned on"""
    profile = UserProfile.objects.filter(user=user).first()
    print(f"DEBUG: Login notification check - User: {user.username}, Email: {user.email}, Profile exists: {profile is not None}")
    if profile:
        print(f"DEBUG: Profile - login_notifications: {profile.login_notifications}, is_email_verified: {profile.is_email_verified}")

    if not (profile and profile.login_notifications and user.email):
        print(f"DEBUG: Login notification skipped - conditions not met")
        return

    when = timezone.localtime().strftime('%b %d, %Y at %H:%M')
    print(f"DEBUG: Sending login notification to {user.email}")
    print(f"DEBUG: PLEASE CHECK THIS EMAIL ADDRESS: {user.email}")
    try:
        EmailVerificationOTP.send_email(
            subject=f'New login to your {get_site_name()} account',
            message=(
                f'Hi {user.username},\n\n'
                f'Your account was just logged into.\n\n'
                f'When: {when}\n'
                f'Device: {device_info["device_type"].title()} - {device_info["browser"]} on {device_info["os"]}\n'
                f'IP address: {device_info["ip_address"]}\n\n'
                f'If this was you, you can ignore this email. If it was not you, change your password right away '
                f'and turn on Two-Factor Authentication in Account & Security Settings.\n\n'
                f'The {get_site_name()} Team'
            ),
            recipient_email=user.email,
        )
        print(f"DEBUG: Login notification sent successfully to {user.email}")
    except Exception as e:
        print(f"DEBUG: Failed to send login notification to {user.email}: {e}")
        import traceback
        traceback.print_exc()


def send_password_changed_email(request, user, how='changed'):
    """
    Security alert after a password change or reset.
    Only sent to accounts with a verified email address. Never blocks the password change.
    """
    profile = UserProfile.objects.filter(user=user).first()
    print(f"DEBUG: Password changed email check - User: {user.username}, Email: {user.email}, Profile exists: {profile is not None}")
    if profile:
        print(f"DEBUG: Profile - is_email_verified: {profile.is_email_verified}")

    if not (user.email and profile and profile.is_email_verified):
        print(f"DEBUG: Password changed email skipped - conditions not met")
        return False

    site_config = SiteConfiguration.objects.first()
    site_name = get_site_name()
    device = UserSession.get_device_info(request)
    when = timezone.localtime().strftime('%b %d, %Y at %H:%M')
    action = 'reset using the "Forgot password" option' if how == 'reset' else 'changed'

    contact_lines = []
    if site_config and site_config.contact_email:
        contact_lines.append(f'  Email: {site_config.contact_email}')
    phone = site_config and (site_config.whatsapp_number or site_config.contact_number)
    if phone:
        contact_lines.append(f'  Phone / WhatsApp: {phone}')
    contact = ('\n\nContact us right away:\n' + '\n'.join(contact_lines)) if contact_lines else ''

    message = (
        f'Hi {user.username},\n\n'
        f'The password for your {site_name} account was just {action}.\n\n'
        f'When: {when}\n'
        f'Device: {device["device_type"].title()} - {device["browser"]} on {device["os"]}\n'
        f'IP address: {device["ip_address"]}\n\n'
        f'If this was you, no action is needed.\n\n'
        f'If this was NOT you, your account may be at risk. Please secure it now:\n'
        f'  1. Reset your password immediately: {request.build_absolute_uri(reverse("forgot_password"))}\n'
        f'  2. Check the devices logged into your account and log out any you do not recognise: '
        f'{request.build_absolute_uri(reverse("account_settings"))}\n'
        f'  3. Turn on Two-Factor Authentication in Account & Security Settings.\n'
        f'  4. If you use the same password on other websites, change it there too.'
        f'{contact}\n\n'
        f'Best regards,\nThe {site_name} Team'
    )
    print(f"DEBUG: Sending password changed email to {user.email}")
    try:
        result = EmailVerificationOTP.send_email(
            subject=f'Security alert: your {site_name} password was {"reset" if how == "reset" else "changed"}',
            message=message,
            recipient_email=user.email,
        )
        print(f"DEBUG: Password changed email sent successfully")
        return result
    except Exception as e:
        print(f"DEBUG: Failed to send password-changed email to {user.email}: {e}")
        import traceback
        traceback.print_exc()
        return False


TWO_FACTOR_MAX_ATTEMPTS = 5


def login_2fa_view(request):
    """Second login step: enter the code emailed to the user"""
    user_id = request.session.get('2fa_user_id')
    user = User.objects.filter(id=user_id, is_active=True).first() if user_id else None
    if not user:
        messages.error(request, 'Your login session expired. Please log in again.')
        return redirect('login')
    
    def cancel(message):
        request.session.pop('2fa_user_id', None)
        request.session.pop('2fa_attempts', None)
        messages.error(request, message)
        return redirect('login')
    
    error = None
    if request.method == 'POST':
        if request.POST.get('action') == 'resend':
            if _send_login_code(user):
                messages.success(request, 'A new login code has been sent to your email.')
            else:
                messages.error(request, 'We could not send a new code right now. Please try again shortly.')
            return redirect('login_2fa')
        
        otp, error = EmailVerificationOTP.check_code(user, user.email, request.POST.get('code', ''))
        if not error and otp.mark_used():
            request.session.pop('2fa_user_id', None)
            request.session.pop('2fa_attempts', None)
            return _complete_login(request, user)
        
        attempts = request.session.get('2fa_attempts', 0) + 1
        request.session['2fa_attempts'] = attempts
        if attempts >= TWO_FACTOR_MAX_ATTEMPTS:
            return cancel('Too many incorrect codes. Please log in again.')
        error = error or 'This code has already been used.'
    
    masked = user.email
    name, _, domain = masked.partition('@')
    if domain:
        masked = f'{name[:2]}{"*" * max(len(name) - 2, 1)}@{domain}'
    return render(request, 'demo/login_2fa.html', {'masked_email': masked, 'code_error': error})


@login_required
@require_POST
def update_security_setting(request):
    """Turn a security setting on/off from the Account & Security Settings page"""
    setting = request.POST.get('setting')
    labels = {'two_factor_enabled': 'Two-Factor Authentication', 'login_notifications': 'Login Notifications', 'auto_logout': 'Auto-Logout'}
    if setting not in labels:
        messages.error(request, 'Unknown setting.')
        return redirect('account_settings')
    
    enable = request.POST.get('value') == 'on'
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if enable and setting in ('two_factor_enabled', 'login_notifications') and not request.user.email:
        messages.error(request, f'Add an email address to your profile before turning on {labels[setting]}.')
        return redirect('account_settings')
    if enable and setting == 'two_factor_enabled' and not profile.is_email_verified:
        messages.error(request, 'Verify your email address before turning on Two-Factor Authentication, so you can receive login codes.')
        return redirect('account_settings')
    
    setattr(profile, setting, enable)
    profile.save(update_fields=[setting])
    if setting == 'auto_logout':
        request.session['last_activity'] = timezone.now().timestamp()
    messages.success(request, f'{labels[setting]} turned {"on" if enable else "off"}.')
    return redirect('account_settings')


@login_required
@require_POST
def session_ping(request):
    """Keeps an active user's session alive for Auto-Logout (the middleware records the activity)"""
    return HttpResponse(status=204)


def signup_view(request):
    """
    Custom signup view with email verification
    """
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    # Check if registration is allowed
    site_config = SiteConfiguration.objects.first()
    if site_config and not site_config.allow_registration:
        messages.error(request, 'Registration is currently disabled.')
        return redirect('login')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # Deactivate until email is verified
            user.save()
            
            # Create user profile with phone number
            UserProfile.objects.create(
                user=user,
                phone_number=form.cleaned_data.get('phone_number'),
                is_email_verified=False
            )
            
            # Generate and send OTP
            try:
                otp = EmailVerificationOTP.generate_otp(user, user.email)
                otp.send_otp_email()
                
                # Store user info in session for verification
                request.session['verification_user_id'] = user.id
                request.session['verification_email'] = user.email
                
                messages.success(request, 'Account created! Please check your email for the verification code.')
                return redirect('verify_email')
            except Exception as e:
                user.delete()  # Clean up if email fails
                messages.error(request, f'Failed to send verification email: {str(e)}')
                return redirect('signup')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'demo/signup.html', {'form': form})


def verify_email_view(request):
    """
    View for email verification with OTP
    Handles both signup verification and email change verification
    """
    user_id = request.session.get('verification_user_id')
    verification_email = request.session.get('verification_email')
    is_email_change = request.session.get('is_email_change', False)
    
    if not user_id:
        # e.g. a second (double-tapped) submit after the first one already verified the email
        if request.user.is_authenticated:
            if UserProfile.objects.filter(user=request.user, is_email_verified=True).exists():
                messages.success(request, 'Your email is verified.')
            else:
                messages.error(request, 'Verification session expired. Please try again.')
            return redirect('profile')
        messages.error(request, 'Verification session expired. Please try again.')
        return redirect('signup')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = EmailVerificationForm(request.POST, user=user, email=verification_email)
        if form.is_valid():
            otp = form.otp
            
            # Code was already used by a parallel/double submit: treat as success without redoing the work
            if otp.is_used or not otp.mark_used():
                messages.success(request, 'Your email is verified.')
                return redirect('profile' if is_email_change else 'dashboard')
            else:
                # Mark email as verified in profile
                profile, _ = UserProfile.objects.get_or_create(user=user)
                profile.is_email_verified = True
                profile.save()
                
                # Clear session
                request.session.pop('verification_user_id', None)
                request.session.pop('verification_email', None)
                request.session.pop('is_email_change', None)
                
                if is_email_change:
                    # Email change verification - send confirmation email
                    try:
                        EmailVerificationOTP.send_email(
                            subject=f'Email Verified - {get_site_name()}',
                            message=f'Hi {user.username},\n\nYour email has been successfully verified and updated.\n\nBest regards,\nThe {get_site_name()} Team',
                            recipient_email=user.email
                        )
                    except Exception as e:
                        pass
                    messages.success(request, 'Email verified successfully! Your profile has been updated.')
                    return redirect('profile')
                else:
                    # Signup verification - activate account and login
                    user.is_active = True
                    user.save()
                    
                    # Log the user in
                    login(request, user)
                    
                    # Send welcome email
                    try:
                        EmailVerificationOTP.send_email(
                            subject=f'Welcome to {get_site_name()}!',
                            message=f'Welcome {user.username}!\n\nYour account has been successfully created and verified.\n\nYou can now start exploring our courses and enhance your learning journey.\n\nBest regards,\nThe {get_site_name()} Team',
                            recipient_email=user.email
                        )
                    except Exception as e:
                        pass
                    
                    messages.success(request, 'Email verified successfully! Your account is now active.')
                    return redirect('dashboard')
    else:
        form = EmailVerificationForm(user=user, email=verification_email)
    
    context = {
        'form': form,
        'email': verification_email,
        'is_email_change': is_email_change,
    }
    return render(request, 'demo/verify_email.html', context)


def resend_otp_view(request):
    """
    Resend OTP code
    """
    user_id = request.session.get('verification_user_id')
    email = request.session.get('verification_email')
    
    if not user_id or not email:
        messages.error(request, 'Invalid verification request. Please sign up again.')
        return redirect('signup')
    
    try:
        user = User.objects.get(id=user_id)
        otp = EmailVerificationOTP.generate_otp(user, email)
        otp.send_otp_email()
        messages.success(request, 'New verification code sent to your email.')
    except Exception as e:
        messages.error(request, f'Failed to send verification email: {str(e)}')
    
    return redirect('verify_email')


@login_required
def logout_view(request):
    """
    Custom logout view with session cleanup
    """
    # Mark current session as inactive
    if request.session.session_key:
        try:
            user_session = UserSession.objects.get(
                session_key=request.session.session_key,
                user=request.user
            )
            user_session.is_active = False
            user_session.save()
        except UserSession.DoesNotExist:
            pass
    
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


@login_required
def change_password_view(request):
    """
    Change password. Users on the default username+123 password are sent here and
    cannot use the rest of the site until they set a new one (see ForcePasswordChangeMiddleware).
    """
    forced = must_change_password(request.user)
    if request.method == 'POST':
        form = ChangePasswordForm(request.user, request.POST)
        if form.is_valid():
            old_session_key = request.session.session_key
            form.save()
            # Keep the user logged in (the password hash changed), and keep the single-device
            # session record pointing at the new session key so they aren't logged out
            update_session_auth_hash(request, request.user)
            UserSession.objects.filter(session_key=old_session_key, user=request.user).update(session_key=request.session.session_key)
            send_password_changed_email(request, request.user, how='changed')
            messages.success(request, 'Your password has been changed successfully.')
            return redirect('dashboard')
    else:
        form = ChangePasswordForm(request.user)
    return render(request, 'demo/change_password.html', {'pw_form': form, 'forced': forced})


def forgot_password_view(request):
    """
    Forgot password view - user enters email to receive OTP
    """
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = ForgotPasswordForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            
            # Check if user exists with this email
            try:
                user = User.objects.get(email__iexact=email)
                email = user.email  # use the stored address, whatever case was typed
                
                # Generate and send OTP
                otp = EmailVerificationOTP.generate_otp(user, email)
                try:
                    otp.send_otp_email()
                except Exception as e:
                    otp.delete()
                    print(f"Failed to send password reset OTP to {email}: {e}")
                    messages.error(request, 'We could not send the verification code right now. Please try again later or contact support.')
                    return render(request, 'demo/forgot_password.html', {'form': form})
                
                # Store in session
                request.session['password_reset_user_id'] = user.id
                request.session['password_reset_email'] = email
                
                messages.success(request, 'A verification code has been sent to your email.')
                return redirect('reset_password')
            except User.DoesNotExist:
                messages.error(request, 'No account found with this email address.')
    else:
        form = ForgotPasswordForm()
    
    context = {
        'form': form,
    }
    return render(request, 'demo/forgot_password.html', context)


def reset_password_view(request):
    """
    Reset password view - user enters OTP and new password
    """
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    user_id = request.session.get('password_reset_user_id')
    reset_email = request.session.get('password_reset_email')
    
    if not user_id:
        messages.error(request, 'Password reset session expired. Please try again.')
        return redirect('forgot_password')
    
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            otp_code = form.cleaned_data.get('otp_code')
            new_password = form.cleaned_data.get('new_password')
            
            otp, error = EmailVerificationOTP.check_code(user, reset_email, otp_code)
            
            if not error and otp.mark_used():
                # Set new password
                user.set_password(new_password)
                user.save()
                
                # Clear session
                request.session.pop('password_reset_user_id', None)
                request.session.pop('password_reset_email', None)
                
                # The reset code reached this inbox, so the address is proven to be theirs
                if user.email and user.email.lower() == (reset_email or '').lower():
                    UserProfile.objects.update_or_create(user=user, defaults={'is_email_verified': True})
                send_password_changed_email(request, user, how='reset')
                
                messages.success(request, 'Password reset successfully! Please login with your new password.')
                return redirect('login')
            else:
                messages.error(request, error or 'This verification code has already been used.')
    else:
        form = ResetPasswordForm()
    
    context = {
        'form': form,
        'email': reset_email,
    }
    return render(request, 'demo/reset_password.html', context)


def dashboard(request):
    """
    Dashboard view with role-based content
    """
    if not request.user.is_authenticated:
        return redirect('login')
    
    user = request.user
    enrollments = CourseEnrollment.objects.filter(user=user).select_related('course', 'course__instructor')
    approved = [e for e in enrollments if e.status == 'approved']
    pending_enrollments = [e for e in enrollments if e.status == 'pending']
    rejected_enrollments = [e for e in enrollments if e.status == 'rejected']

    course_ids = [e.course_id for e in approved]
    lessons = Lesson.objects.filter(module__course_id__in=course_ids).select_related('module').order_by(
        'module__order', 'module__created_at', 'order', 'created_at'
    )
    progress = {
        p.lesson_id: p for p in LessonProgress.objects.filter(user=user, lesson__module__course_id__in=course_ids)
    }
    module_counts = dict(
        Module.objects.filter(course_id__in=course_ids).values('course_id').annotate(n=Count('id')).values_list('course_id', 'n')
    )

    lessons_by_course = {cid: [] for cid in course_ids}
    for lesson in lessons:
        lessons_by_course[lesson.module.course_id].append(lesson)

    enrolled_courses = []
    total_lessons_all = completed_lessons_all = 0
    for enrollment in approved:
        course = enrollment.course
        course_lessons = lessons_by_course[course.id]
        completed = [l for l in course_lessons if l.id in progress and progress[l.id].completed]
        viewed = sorted((progress[l.id] for l in course_lessons if l.id in progress), key=lambda p: p.last_viewed_at, reverse=True)
        total = len(course_lessons)

        # Resume at the first incomplete lesson after the most recently viewed one, else the first incomplete lesson
        resume_lesson = None
        if viewed:
            last = viewed[0].lesson_id
            idx = next(i for i, l in enumerate(course_lessons) if l.id == last)
            if not progress[last].completed:
                resume_lesson = course_lessons[idx]
            else:
                resume_lesson = next((l for l in course_lessons[idx + 1:] if l not in completed), None)
        if resume_lesson is None:
            resume_lesson = next((l for l in course_lessons if l not in completed), course_lessons[0] if course_lessons else None)

        enrolled_courses.append({
            'course': course,
            'enrollment': enrollment,
            'total_lessons': total,
            'completed_lessons': len(completed),
            'module_count': module_counts.get(course.id, 0),
            'percent': round(len(completed) * 100 / total) if total else 0,
            'is_completed': total > 0 and len(completed) == total,
            'is_started': bool(viewed),
            'resume_lesson': resume_lesson,
            'last_viewed_at': viewed[0].last_viewed_at if viewed else None,
        })
        total_lessons_all += total
        completed_lessons_all += len(completed)

    # Fetch evaluations for completed courses
    evaluations = {
        e.course_id: e for e in CourseEvaluation.objects.filter(
            user=user,
            course_id__in=[c['course'].id for c in enrolled_courses if c['is_completed']]
        )
    }

    # Attach evaluations to enrolled courses
    for course in enrolled_courses:
        if course['is_completed']:
            course['evaluation'] = evaluations.get(course['course'].id)

    # Most recently studied courses first, then newest enrollments
    enrolled_courses.sort(key=lambda c: (c['last_viewed_at'] is not None, c['last_viewed_at'] or c['enrollment'].created_at), reverse=True)
    continue_course = next((c for c in enrolled_courses if c['is_started'] and not c['is_completed']), None)

    recent_activity = LessonProgress.objects.filter(user=user).select_related('lesson__module__course')[:5]

    recommended_courses = Course.objects.filter(is_published=True).select_related('instructor').exclude(
        enrollments__user=user
    ).annotate(module_count=Count('modules', distinct=True), lesson_count=Count('modules__lessons', distinct=True))[:6]

    context = {
        'user': user,
        'site_config': SiteConfiguration.objects.first(),
        'enrolled_courses': enrolled_courses,
        'continue_course': continue_course,
        'pending_enrollments': pending_enrollments,
        'rejected_enrollments': rejected_enrollments,
        'recent_activity': recent_activity,
        'recommended_courses': recommended_courses,
        'stats': {
            'enrolled': len(enrolled_courses),
            'completed_courses': sum(1 for c in enrolled_courses if c['is_completed']),
            'completed_lessons': completed_lessons_all,
            'total_lessons': total_lessons_all,
            'completion_rate': round(completed_lessons_all * 100 / total_lessons_all) if total_lessons_all else 0,
            'streak': LearningActivity.current_streak(user),
        },
    }
    return render(request, 'demo/dashboard.html', context)


@login_required
def enrolled_courses(request):
    """
    View to display all enrolled courses for the user
    """
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    enrollments = CourseEnrollment.objects.filter(user=user).select_related('course', 'course__instructor')
    approved = [e for e in enrollments if e.status == 'approved']

    course_ids = [e.course_id for e in approved]
    lessons = Lesson.objects.filter(module__course_id__in=course_ids).select_related('module').order_by(
        'module__order', 'module__created_at', 'order', 'created_at'
    )
    progress = {
        p.lesson_id: p for p in LessonProgress.objects.filter(user=user, lesson__module__course_id__in=course_ids)
    }
    module_counts = dict(
        Module.objects.filter(course_id__in=course_ids).values('course_id').annotate(n=Count('id')).values_list('course_id', 'n')
    )

    lessons_by_course = {cid: [] for cid in course_ids}
    for lesson in lessons:
        lessons_by_course[lesson.module.course_id].append(lesson)

    enrolled_courses = []
    for enrollment in approved:
        course = enrollment.course
        course_lessons = lessons_by_course[course.id]
        completed = [l for l in course_lessons if l.id in progress and progress[l.id].completed]
        viewed = sorted((progress[l.id] for l in course_lessons if l.id in progress), key=lambda p: p.last_viewed_at, reverse=True)
        total = len(course_lessons)

        # Resume at the first incomplete lesson after the most recently viewed one, else the first incomplete lesson
        resume_lesson = None
        if viewed:
            last = viewed[0].lesson_id
            idx = next(i for i, l in enumerate(course_lessons) if l.id == last)
            if not progress[last].completed:
                resume_lesson = course_lessons[idx]
            else:
                resume_lesson = next((l for l in course_lessons[idx + 1:] if l not in completed), None)
        if resume_lesson is None:
            resume_lesson = next((l for l in course_lessons if l not in completed), course_lessons[0] if course_lessons else None)

        enrolled_courses.append({
            'course': course,
            'enrollment': enrollment,
            'total_lessons': total,
            'completed_lessons': len(completed),
            'module_count': module_counts.get(course.id, 0),
            'percent': round(len(completed) * 100 / total) if total else 0,
            'is_completed': total > 0 and len(completed) == total,
            'is_started': bool(viewed),
            'resume_lesson': resume_lesson,
            'last_viewed_at': viewed[0].last_viewed_at if viewed else None,
        })

    # Fetch evaluations for completed courses
    evaluations = {
        e.course_id: e for e in CourseEvaluation.objects.filter(
            user=user,
            course_id__in=[c['course'].id for c in enrolled_courses if c['is_completed']]
        )
    }

    # Attach evaluations to enrolled courses
    for course in enrolled_courses:
        if course['is_completed']:
            course['evaluation'] = evaluations.get(course['course'].id)

    # Most recently studied courses first, then newest enrollments
    enrolled_courses.sort(key=lambda c: (c['last_viewed_at'] is not None, c['last_viewed_at'] or c['enrollment'].created_at), reverse=True)

    context = {
        'user': user,
        'site_config': SiteConfiguration.objects.first(),
        'enrolled_courses': enrolled_courses,
    }
    return render(request, 'demo/enrolled_courses.html', context)


@login_required
def certificates(request):
    """
    View to display all certificates earned by the user
    """
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    evaluations = CourseEvaluation.objects.filter(user=user).select_related('course', 'course__instructor', 'enrollment')

    context = {
        'user': user,
        'site_config': SiteConfiguration.objects.first(),
        'certificates': evaluations,
    }
    return render(request, 'demo/certificates.html', context)


@login_required
def course_learning(request, course_id):
    """
    Course learning view
    """
    course = get_object_or_404(Course, id=course_id)
    modules = course.modules.all().prefetch_related('lessons')

    # Get the first lesson from the first module (or first available lesson)
    first_lesson = None
    for module in modules:
        if module.lessons.exists():
            first_lesson = module.lessons.first()
            break

    context = {
        'course': course,
        'modules': modules,
        'current_lesson': first_lesson,
    }
    return render(request, 'demo/course_learning.html', context)


@login_required
def account_settings(request):
    """
    Account settings view with active sessions
    """
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Get all active sessions for the user
    active_sessions = UserSession.objects.filter(
        user=request.user,
        is_active=True
    ).order_by('-last_activity')
    
    # Mark current session
    current_session_key = request.session.session_key
    for session in active_sessions:
        session.is_current = (session.session_key == current_session_key)
    
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    context = {
        'active_sessions': active_sessions,
        'total_sessions': active_sessions.count(),
        'profile': profile,
    }
    return render(request, 'demo/account_settings.html', context)


@login_required
def revoke_session(request, session_id):
    """
    Revoke a specific session
    """
    if request.method == 'POST':
        try:
            session = UserSession.objects.get(id=session_id, user=request.user)
            
            # Don't allow revoking current session
            if session.session_key == request.session.session_key:
                messages.error(request, 'You cannot revoke your current session.')
            else:
                session.revoke()
                messages.success(request, 'Session revoked successfully.')
        except UserSession.DoesNotExist:
            messages.error(request, 'Session not found.')
    
    return redirect('account_settings')


@login_required
def revoke_all_other_sessions(request):
    """
    Revoke all other sessions except the current one
    """
    if request.method == 'POST':
        current_session_key = request.session.session_key
        UserSession.revoke_all_other_sessions(request.user, current_session_key)
        messages.success(request, 'All other sessions have been revoked.')
    
    return redirect('account_settings')


@login_required
@require_POST
def delete_account(request):
    """
    Permanently delete the user's account after confirming their password.
    Related rows (profile, sessions, enrollments, progress) are removed by FK cascade.
    """
    user = request.user
    if not user.check_password(request.POST.get('password', '')):
        messages.error(request, 'Incorrect password. Your account was not deleted.')
        return redirect('account_settings')

    # Drop every tracked Django session so no device stays logged in
    Session.objects.filter(
        session_key__in=UserSession.objects.filter(user=user).values('session_key')
    ).delete()

    if user.email:
        try:
            EmailVerificationOTP.send_email(
                subject=f'Account Deleted - {get_site_name()}',
                message=(
                    f'Hi {user.username},\n\n'
                    f'Your account has been permanently deleted.\n\n'
                    f'If you did not do this, please contact support immediately.\n\n'
                    f'The {get_site_name()} Team'
                ),
                recipient_email=user.email,
            )
        except Exception:
            pass

    logout(request)
    user.delete()
    messages.success(request, 'Your account has been permanently deleted.')
    return redirect('login')


@login_required
def profile_view(request):
    """
    User profile view showing user information and email verification status
    Includes instructor profile editing for approved instructors
    """
    if not request.user.is_authenticated:
        return redirect('login')

    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    # Get instructor profile if exists
    instructor = Instructor.objects.filter(user=request.user).first()

    is_indep_instructor = bool(instructor and instructor.is_independent and instructor.is_approved)
    instructor_form = InstructorForm(instance=instructor) if is_indep_instructor else None
    form = ProfileEditForm(instance=profile, user=request.user)

    # Handle profile editing
    if request.method == 'POST':
        if is_indep_instructor:
            # Edit instructor profile
            instructor_form = InstructorForm(request.POST, request.FILES, instance=instructor)
            if instructor_form.is_valid():
                instructor_form.save()
                messages.success(request, 'Profile updated successfully!')
                return redirect('profile')
        else:
            # Edit user profile
            form = ProfileEditForm(request.POST, request.FILES, instance=profile, user=request.user)
            if form.is_valid():
                # Check if email changed
                new_email = form.cleaned_data.get('email')
                if new_email != request.user.email:
                    if request.FILES.get('profile_picture'):
                        profile.profile_picture = form.cleaned_data['profile_picture']
                        profile.save(update_fields=['profile_picture'])
                    # Generate and send OTP for new email verification FIRST
                    otp = EmailVerificationOTP.generate_otp(request.user, new_email)
                    try:
                        otp.send_otp_email()
                    except Exception as e:
                        # Keep the current email if we can't send the verification code
                        otp.delete()
                        print(f"Failed to send email-change OTP to {new_email}: {e}")
                        messages.error(request, 'We could not send a verification code to your new email right now, so your email was not changed. Please try again later or contact support.')
                        return render(request, 'demo/profile.html', {'form': form, 'profile': profile, 'instructor': instructor})

                    # Store session data for verification
                    request.session['verification_user_id'] = request.user.id
                    request.session['verification_email'] = new_email
                    request.session['is_email_change'] = True
                    request.session['pending_full_name'] = form.cleaned_data.get('full_name')
                    return redirect('verify_email')
                else:
                    form.save()
                    messages.success(request, 'Profile updated successfully!')
                    return redirect('profile')
    else:
        if instructor and instructor.is_independent and instructor.is_approved:
            instructor_form = InstructorForm(instance=instructor)
        else:
            instructor_form = None

        form = ProfileEditForm(instance=profile, user=request.user)

    # Get user's enrollments
    enrollments = CourseEnrollment.objects.filter(user=request.user).order_by('-created_at')

    context = {
        'profile': profile,
        'enrollments': enrollments,
        'instructor': instructor,
        'form': form,
        'instructor_form': instructor_form,
    }
    return render(request, 'demo/profile.html', context)


@login_required
def profile_edit_view(request):
    """
    Edit user profile information
    """
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = ProfileEditForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            # Check if email changed
            new_email = form.cleaned_data.get('email')
            if new_email != request.user.email:
                if request.FILES.get('profile_picture'):
                    profile.profile_picture = form.cleaned_data['profile_picture']
                    profile.save(update_fields=['profile_picture'])
                # Generate and send OTP for new email verification FIRST
                otp = EmailVerificationOTP.generate_otp(request.user, new_email)
                try:
                    otp.send_otp_email()
                except Exception as e:
                    # Keep the current email if we can't send the verification code
                    otp.delete()
                    print(f"Failed to send email-change OTP to {new_email}: {e}")
                    messages.error(request, 'We could not send a verification code to your new email right now, so your email was not changed. Please try again later or contact support.')
                    return render(request, 'demo/profile_edit.html', {'form': form, 'profile': profile})
                
                # Store session data for verification
                request.session['verification_user_id'] = request.user.id
                request.session['verification_email'] = new_email
                request.session['is_email_change'] = True
                
                # Update user email AFTER generating OTP
                request.user.email = new_email
                request.user.save()
                # Reset email verification status since email changed
                profile.is_email_verified = False
                profile.save()
                
                messages.info(request, 'Email updated. Please verify your new email address. An OTP has been sent to your new email.')
                return redirect('verify_email')
            else:
                # Profile updated without email change
                form.save()
                # Send profile update confirmation email
                try:
                    EmailVerificationOTP.send_email(
                        subject=f'Profile Updated - {get_site_name()}',
                        message=f'Hi {request.user.username},\n\nYour profile has been successfully updated.\n\nIf you did not make this change, please contact support immediately.\n\nBest regards,\nThe {get_site_name()} Team',
                        recipient_email=request.user.email
                    )
                except Exception as e:
                    # Don't block the flow if email fails
                    pass
                messages.success(request, 'Profile updated successfully!')
                return redirect('profile')
    else:
        initial_data = {
            'email': request.user.email,
            'full_name': profile.full_name if profile.full_name else '',
            'city': profile.city if profile.city else '',
        }
        form = ProfileEditForm(instance=profile, user=request.user, initial=initial_data)
    
    context = {
        'form': form,
        'profile': profile,
    }
    return render(request, 'demo/profile_edit.html', context)


@login_required
def instructor_list(request):
    """
    List all instructors - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    instructors = Instructor.objects.all()
    context = {
        'instructors': instructors,
    }
    return render(request, 'demo/instructor_list.html', context)


@login_required
def instructor_create(request):
    """
    Create a new instructor - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = InstructorForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Instructor created successfully!')
            return redirect('instructor_list')
    else:
        form = InstructorForm()

    context = {
        'form': form,
    }
    return render(request, 'demo/instructor_form.html', context)


@login_required
def instructor_edit(request, instructor_id):
    """
    Edit an instructor - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    instructor = get_object_or_404(Instructor, id=instructor_id)

    if request.method == 'POST':
        form = InstructorForm(request.POST, request.FILES, instance=instructor)
        if form.is_valid():
            form.save()
            messages.success(request, 'Instructor updated successfully!')
            return redirect('instructor_list')
    else:
        form = InstructorForm(instance=instructor)

    context = {
        'form': form,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_form.html', context)


@login_required
def instructor_delete(request, instructor_id):
    """
    Delete an instructor - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    instructor = get_object_or_404(Instructor, id=instructor_id)

    # Check if instructor has courses
    if instructor.courses_taught.exists():
        messages.error(request, 'Cannot delete instructor because they have assigned courses.')
        return redirect('instructor_list')

    instructor.delete()
    messages.success(request, 'Instructor deleted successfully!')
    return redirect('instructor_list')


@login_required
def institution_list(request):
    """
    List all collaborating institutions - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    institutions = CollaboratingInstitution.objects.all()

    context = {
        'institutions': institutions,
    }
    return render(request, 'demo/institution_list.html', context)


@login_required
def institution_create(request):
    """
    Create a new collaborating institution - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = CollaboratingInstitutionForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Collaborating institution created successfully!')
            return redirect('institution_list')
    else:
        form = CollaboratingInstitutionForm()

    context = {
        'form': form,
    }
    return render(request, 'demo/institution_form.html', context)


@login_required
def institution_edit(request, institution_id):
    """
    Edit a collaborating institution - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    institution = get_object_or_404(CollaboratingInstitution, id=institution_id)

    if request.method == 'POST':
        form = CollaboratingInstitutionForm(request.POST, request.FILES, instance=institution)
        if form.is_valid():
            form.save()
            messages.success(request, 'Collaborating institution updated successfully!')
            return redirect('institution_list')
    else:
        form = CollaboratingInstitutionForm(instance=institution)

    context = {
        'form': form,
        'institution': institution,
    }
    return render(request, 'demo/institution_form.html', context)


@login_required
def institution_delete(request, institution_id):
    """
    Delete a collaborating institution - accessible by developers and admins
    """
    if not (is_developer(request.user) or request.user.is_superuser):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    institution = get_object_or_404(CollaboratingInstitution, id=institution_id)

    # Check if institution has courses
    if institution.courses.exists():
        messages.error(request, 'Cannot delete institution because it is assigned to courses.')
        return redirect('institution_list')

    institution.delete()
    messages.success(request, 'Collaborating institution deleted successfully!')
    return redirect('institution_list')


@login_required
def developer_panel(request):
    """
    Developer panel - only accessible by developers
    """
    if not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    site_config = SiteConfiguration.objects.first()
    if not site_config:
        site_config = SiteConfiguration.objects.create()

    if request.method == 'POST':
        form = SiteConfigurationForm(request.POST, request.FILES, instance=site_config)
        if form.is_valid():
            # Handle signature separately
            if 'executive_director_signature' in request.FILES:
                site_config.executive_director_signature = request.FILES['executive_director_signature']
            form.save()
            messages.success(request, 'Site configuration updated successfully!')
            return redirect('developer_panel')
    else:
        form = SiteConfigurationForm(instance=site_config)

    context = {
        'form': form,
        'site_config': site_config,
        'total_users': User.objects.count(),
        'active_users': User.objects.filter(is_active=True).count(),
    }
    return render(request, 'demo/developer_panel.html', context)


@login_required
def create_user_view(request):
    """
    View for developers to create new users (initial password = username+123) and role selection
    """
    if not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = DeveloperUserCreationForm(request.POST)
        if form.is_valid():
            try:
                user, password = form.save()
            except IntegrityError:
                # Someone created the same username at the same moment
                form.add_error('username', 'This username was just taken. Please choose a different name.')
            else:
                messages.success(request, f'User created successfully! Username: {user.username}, Password: {password}')
                return redirect('developer_panel')
    else:
        form = DeveloperUserCreationForm()
    
    context = {
        'form': form,
    }
    return render(request, 'demo/create_user.html', context)


@login_required
def user_list_view(request):
    """
    View for developers to see all users
    """
    if not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    users = User.objects.all().order_by('-date_joined')
    
    context = {
        'users': users,
    }
    return render(request, 'demo/user_list.html', context)


@login_required
def toggle_user_status_view(request, user_id):
    """
    View for developers to toggle user active status
    """
    if not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deactivating yourself
    if user == request.user:
        messages.error(request, 'You cannot deactivate your own account.')
        return redirect('user_list')
    
    # Prevent deactivating superusers
    if user.is_superuser:
        messages.error(request, 'You cannot deactivate admin accounts.')
        return redirect('user_list')
    
    user.is_active = not user.is_active
    user.save()
    
    status = 'activated' if user.is_active else 'deactivated'
    messages.success(request, f'User {user.username} has been {status}.')
    return redirect('user_list')


@login_required
def delete_user_view(request, user_id):
    """
    View for developers to delete users
    """
    if not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    user = get_object_or_404(User, id=user_id)
    
    # Prevent deleting yourself
    if user == request.user:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('user_list')
    
    # Prevent deleting superusers
    if user.is_superuser:
        messages.error(request, 'You cannot delete admin accounts.')
        return redirect('user_list')
    
    username = user.username
    user.delete()
    messages.success(request, f'User {username} has been deleted.')
    return redirect('user_list')


@login_required
def course_list(request):
    """
    List all published courses with filtering and sorting
    """
    courses = Course.objects.filter(is_published=True).select_related('instructor').prefetch_related('modules__lessons')

    # Search filter
    search_query = request.GET.get('search', '')
    if search_query:
        courses = courses.filter(title__icontains=search_query)

    # Category filter
    category = request.GET.get('category', '')
    if category:
        courses = courses.filter(category=category)

    # Free courses filter
    free_only = request.GET.get('free', '')
    if free_only == 'true':
        courses = courses.filter(is_free=True)

    # Price sorting
    sort_by = request.GET.get('sort', '')
    if sort_by == 'price_low':
        courses = courses.order_by('price')
    elif sort_by == 'price_high':
        courses = courses.order_by('-price')
    else:
        courses = courses.order_by('-created_at')

    context = {
        'courses': courses,
        'search_query': search_query,
        'category': category,
        'free_only': free_only,
        'sort_by': sort_by,
        'categories': Course.CATEGORY_CHOICES,
    }
    return render(request, 'demo/course_list.html', context)


@login_required
def course_detail(request, course_id):
    """
    Course detail page with modules and lessons
    """
    course = get_object_or_404(Course, id=course_id, is_published=True)
    modules = course.modules.all().prefetch_related('lessons').select_related('quiz')

    # Check enrollment status
    enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()
    is_enrolled = enrollment and enrollment.status == 'approved'
    enrollment_status = enrollment.status if enrollment else None

    # Check if user has privileged role (staff, admin, developer)
    is_privileged_user = request.user.is_staff or request.user.is_superuser or is_developer(request.user)

    # Pre-calculate quiz status and lesson completion for each module
    module_quiz_status = {}
    module_lessons_completed = {}
    for module in modules:
        quiz = getattr(module, 'quiz', None)
        if quiz:
            passed_attempt = quiz.attempts.filter(user=request.user, passed=True).first()
            module_quiz_status[module.id] = passed_attempt

        # Check if all lessons in the module are completed
        total_lessons = module.lessons.count()
        if total_lessons > 0:
            completed_lessons = LessonProgress.objects.filter(
                user=request.user,
                lesson__module=module,
                completed=True
            ).count()
            module_lessons_completed[module.id] = (completed_lessons == total_lessons)
        else:
            module_lessons_completed[module.id] = True  # No lessons means requirement is met

    context = {
        'course': course,
        'modules': modules,
        'is_enrolled': is_enrolled,
        'enrollment_status': enrollment_status,
        'notify_whatsapp_url': get_notify_whatsapp_url(enrollment) if enrollment_status == 'pending' else None,
        'has_free_access': has_free_access(request.user) or is_course_instructor(request.user, course),
        'user_role': user_role(request.user),
        'is_course_instructor': is_course_instructor(request.user, course),
        'module_quiz_status': module_quiz_status,
        'module_lessons_completed': module_lessons_completed,
        'is_privileged_user': is_privileged_user,
    }
    return render(request, 'demo/course_detail.html', context)


@login_required
def lesson_view(request, lesson_id):
    """
    View a specific lesson with embedded YouTube video
    """
    lesson = get_object_or_404(Lesson, id=lesson_id)
    module = lesson.module
    course = module.course
    
    # Admin, developer, staff, and course instructor get full access
    if not has_free_access(request.user) and not is_course_instructor(request.user, course):
        # Check if user is enrolled in the course (or if course is free)
        if not course.is_free:
            enrollment = CourseEnrollment.objects.filter(user=request.user, course=course, status='approved').first()
            if not enrollment:
                messages.error(request, 'You need to purchase this course to view this lesson.')
                return redirect('course_detail', course_id=course.id)
    
    # Get all lessons in this module for navigation
    lessons = module.lessons.all()
    previous_lesson, next_lesson_obj = get_adjacent_lessons(lesson)
    
    lesson_progress, created = LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)
    if not created:
        lesson_progress.last_viewed_at = timezone.now()
        lesson_progress.save(update_fields=['last_viewed_at'])
    LearningActivity.log(request.user)
    completed_lesson_ids = set(LessonProgress.objects.filter(
        user=request.user, lesson__module__course=course, completed=True
    ).values_list('lesson_id', flat=True))

    # Check if this lesson can be marked complete (previous lesson must be completed)
    can_mark_complete = True
    if previous_lesson:
        previous_progress = LessonProgress.objects.filter(user=request.user, lesson=previous_lesson).first()
        if not previous_progress or not previous_progress.completed:
            can_mark_complete = False

    # Get materials for this lesson and module
    lesson_materials = lesson.materials.all()
    module_materials = module.materials.all()

    # Calculate progress percentage
    total_lessons = sum(module.lessons.count() for module in course.modules.all())
    completed_count = len(completed_lesson_ids)
    progress_percent = int((completed_count / total_lessons * 100)) if total_lessons > 0 else 0

    # Check if this is the last lesson in the module
    module_lessons = list(module.lessons.all().order_by('order', 'created_at'))
    is_last_lesson_in_module = (module_lessons[-1].id == lesson.id) if module_lessons else False

    # Check if module has a quiz
    has_quiz = hasattr(module, 'quiz') and module.quiz is not None

    # Check if all lessons in the module are completed
    module_lesson_ids = set(module_lessons)
    module_completed_ids = set(LessonProgress.objects.filter(
        user=request.user, lesson__in=module_lesson_ids, completed=True
    ).values_list('lesson_id', flat=True))
    all_module_lessons_completed = module_lesson_ids.issubset(module_completed_ids)

    # Check if user has already passed the quiz
    quiz_passed = False
    if has_quiz:
        passed_attempt = QuizAttempt.objects.filter(
            user=request.user,
            quiz=module.quiz,
            passed=True
        ).first()
        quiz_passed = passed_attempt is not None

    context = {
        'lesson': lesson,
        'module': module,
        'course': course,
        'lessons': lessons,
        'previous_lesson': previous_lesson,
        'next_lesson': next_lesson_obj,
        'is_completed': lesson_progress.completed,
        'completed_lesson_ids': completed_lesson_ids,
        'can_mark_complete': can_mark_complete,
        'lesson_materials': lesson_materials,
        'module_materials': module_materials,
        'progress_percent': progress_percent,
        'is_last_lesson_in_module': is_last_lesson_in_module,
        'has_quiz': has_quiz,
        'all_module_lessons_completed': all_module_lessons_completed,
        'quiz_passed': quiz_passed,
    }
    return render(request, 'demo/lesson_view.html', context)


def get_adjacent_lessons(lesson):
    """
    Return (previous, next) lessons across the whole course, in module/lesson order
    """
    course_lessons = list(Lesson.objects.filter(module__course_id=lesson.module.course_id).order_by(
        'module__order', 'module__created_at', 'order', 'created_at'
    ))
    index = course_lessons.index(lesson)
    previous_lesson = course_lessons[index - 1] if index > 0 else None
    next_lesson = course_lessons[index + 1] if index < len(course_lessons) - 1 else None
    return previous_lesson, next_lesson


@login_required
def next_lesson(request, lesson_id):
    """
    Navigate to the next lesson and mark current as complete if all previous lessons are completed
    This allows free navigation between lessons but only marks completion sequentially
    Enforces quiz completion at the end of each module before proceeding to the next module
    """
    lesson = get_object_or_404(Lesson, id=lesson_id)
    module = lesson.module
    progress, _ = LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)

    # Check if previous lesson was completed (sequential completion requirement)
    previous_lesson, _ = get_adjacent_lessons(lesson)
    can_mark_complete = True
    if previous_lesson:
        previous_progress = LessonProgress.objects.filter(user=request.user, lesson=previous_lesson).first()
        if not previous_progress or not previous_progress.completed:
            can_mark_complete = False

    # Mark as complete only if all previous lessons are completed
    if can_mark_complete and not progress.completed:
        progress.completed = True
        progress.completed_at = timezone.now()
        progress.save(update_fields=['completed', 'completed_at'])

    LearningActivity.log(request.user)

    # Check if this is the last lesson in the current module
    module_lessons = list(module.lessons.all().order_by('order', 'created_at'))
    is_last_lesson_in_module = (module_lessons[-1].id == lesson.id) if module_lessons else False

    # If this is the last lesson in the module, check for quiz requirement
    if is_last_lesson_in_module:
        quiz = getattr(module, 'quiz', None)
        if quiz:
            # Check if user has passed this quiz
            passed_attempt = QuizAttempt.objects.filter(user=request.user, quiz=quiz, passed=True).first()
            if not passed_attempt:
                messages.info(request, f'You must complete the quiz for "{module.title}" before proceeding to the next module.')
                return redirect('quiz', module_id=module.id)

    _, next_lesson_next = get_adjacent_lessons(lesson)

    if next_lesson_next:
        return redirect('lesson_view', lesson_id=next_lesson_next.id)

    # This is the last lesson - check if it can be marked complete before finishing course
    if not can_mark_complete:
        messages.error(request, 'You must complete all previous lessons in sequence before finishing the course.')
        return redirect('lesson_view', lesson_id=lesson.id)

    # Course is complete - check if evaluation is required
    course = lesson.module.course
    evaluation = CourseEvaluation.objects.filter(user=request.user, course=course).first()

    if not evaluation:
        # Redirect to evaluation form
        enrollment = CourseEnrollment.objects.filter(user=request.user, course=course, status='approved').first()
        if enrollment:
            return redirect('course_evaluation', course_id=course.id, enrollment_id=enrollment.id)
    else:
        # Redirect to certificate
        return redirect('certificate', course_id=course.id, evaluation_id=evaluation.id)

    messages.success(request, f'Congratulations! You finished the last lesson of "{course.title}".')
    return redirect('dashboard')


@login_required
@require_POST
def mark_lesson_complete_api(request, lesson_id):
    """
    API endpoint to mark a lesson as complete when video finishes
    Called by the custom video player when the YouTube video reaches 100%
    """
    lesson = get_object_or_404(Lesson, id=lesson_id)
    module = lesson.module
    course = module.course
    
    # Check if user has access to this lesson
    if not has_free_access(request.user) and not is_course_instructor(request.user, course):
        if not course.is_free:
            enrollment = CourseEnrollment.objects.filter(user=request.user, course=course, status='approved').first()
            if not enrollment:
                return JsonResponse({'success': False, 'error': 'Not enrolled'}, status=403)
    
    # Get or create lesson progress
    progress, created = LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)
    
    # Check if previous lesson was completed (sequential completion requirement)
    previous_lesson, _ = get_adjacent_lessons(lesson)
    can_mark_complete = True
    if previous_lesson:
        previous_progress = LessonProgress.objects.filter(user=request.user, lesson=previous_lesson).first()
        if not previous_progress or not previous_progress.completed:
            can_mark_complete = False
    
    # Mark as complete only if all previous lessons are completed
    if can_mark_complete and not progress.completed:
        progress.completed = True
        progress.completed_at = timezone.now()
        progress.save(update_fields=['completed', 'completed_at'])
    
    LearningActivity.log(request.user)
    
    return JsonResponse({
        'success': True,
        'completed': progress.completed,
        'can_mark_complete': can_mark_complete
    })


@login_required
def course_evaluation(request, course_id, enrollment_id):
    """
    Course evaluation form - mandatory for certificate
    """
    course = get_object_or_404(Course, id=course_id)
    enrollment = get_object_or_404(CourseEnrollment, id=enrollment_id, user=request.user, course=course, status='approved')

    # Check if evaluation already exists
    existing_evaluation = CourseEvaluation.objects.filter(user=request.user, course=course).first()
    if existing_evaluation:
        messages.info(request, 'You have already submitted an evaluation for this course.')
        return redirect('certificate', course_id=course.id, evaluation_id=existing_evaluation.id)

    if request.method == 'POST':
        form = CourseEvaluationForm(request.POST)
        if form.is_valid():
            evaluation = form.save(commit=False)
            evaluation.user = request.user
            evaluation.course = course
            evaluation.enrollment = enrollment
            # Generate unique validation code (64 characters)
            validation_string = f"{request.user.id}-{course.id}-{timezone.now().timestamp()}-{secrets.token_hex(16)}"
            evaluation.validation_code = hashlib.sha256(validation_string.encode()).hexdigest()
            evaluation.save()

            messages.success(request, 'Thank you for your feedback! Your evaluation has been submitted.')
            return redirect('certificate', course_id=course.id, evaluation_id=evaluation.id)
    else:
        form = CourseEvaluationForm()

    context = {
        'form': form,
        'course': course,
        'enrollment': enrollment,
    }
    return render(request, 'demo/course_evaluation.html', context)


@login_required
def certificate_view(request, course_id, evaluation_id):
    """
    Display the course completion certificate
    """
    course = get_object_or_404(Course.objects.prefetch_related('collaborating_institutions'), id=course_id)
    evaluation = get_object_or_404(CourseEvaluation, id=evaluation_id, user=request.user, course=course)
    site_config = SiteConfiguration.objects.first()

    # Generate QR code with verification URL
    verification_url = request.build_absolute_uri(reverse('verify_certificate', kwargs={'validation_code': evaluation.validation_code}))
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)

    # Create QR code image
    img = qr.make_image(fill_color="black", back_color="white")

    # Convert to base64 for embedding in HTML
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
    qr_code_data_url = f"data:image/png;base64,{qr_code_base64}"

    context = {
        'course': course,
        'evaluation': evaluation,
        'site_config': site_config,
        'qr_code_data_url': qr_code_data_url,
    }
    return render(request, 'demo/certificate.html', context)


@login_required
def quiz_view(request, module_id):
    """
    View and take a quiz for a module
    """
    module = get_object_or_404(Module, id=module_id)
    course = module.course

    # Check if user has access to this course
    if not has_free_access(request.user) and not is_course_instructor(request.user, course):
        if not course.is_free:
            enrollment = CourseEnrollment.objects.filter(user=request.user, course=course, status='approved').first()
            if not enrollment:
                messages.error(request, 'You need to purchase this course to take the quiz.')
                return redirect('course_detail', course_id=course.id)

    # Get or create the quiz
    quiz = getattr(module, 'quiz', None)
    if not quiz:
        messages.error(request, 'No quiz is available for this module.')
        return redirect('course_detail', course_id=course.id)

    # Check if user has already passed this quiz
    passed_attempt = QuizAttempt.objects.filter(user=request.user, quiz=quiz, passed=True).first()
    if passed_attempt:
        messages.info(request, f'You have already passed this quiz with a score of {passed_attempt.score}%.')
        return redirect('course_detail', course_id=course.id)

    if request.method == 'POST':
        return submit_quiz(request, quiz, module, course)

    # Get all questions with their answers
    questions = quiz.questions.prefetch_related('answers').all()

    context = {
        'quiz': quiz,
        'module': module,
        'course': course,
        'questions': questions,
    }
    return render(request, 'demo/quiz.html', context)


@login_required
def quiz_history(request):
    """
    View all quiz attempts for the current user
    """
    quiz_attempts = QuizAttempt.objects.filter(
        user=request.user
    ).select_related(
        'quiz__module__course'
    ).order_by('-attempted_at')

    # Group by course and calculate best score
    from collections import defaultdict
    attempts_with_best = []
    for attempt in quiz_attempts:
        attempts_with_best.append({
            'attempt': attempt,
            'best_score': None  # Will be calculated per course
        })

    # Group by course
    course_data = defaultdict(lambda: {'attempts': [], 'best_score': None})
    for attempt in quiz_attempts:
        course = attempt.quiz.module.course
        course_data[course]['attempts'].append(attempt)
        if attempt.passed:
            if course_data[course]['best_score'] is None or attempt.score > course_data[course]['best_score']:
                course_data[course]['best_score'] = attempt.score

    context = {
        'quiz_attempts': quiz_attempts,
        'course_data': dict(course_data),
    }
    return render(request, 'demo/quiz_history.html', context)


@login_required
@require_POST
def submit_quiz(request, quiz, module, course):
    """
    Submit quiz answers and calculate score
    Returns JSON response for popup display
    """
    questions = quiz.questions.prefetch_related('answers').all()
    correct_count = 0
    total_count = questions.count()
    incorrect_questions = []

    for question in questions:
        answer_id = request.POST.get(f'question_{question.id}')
        if answer_id:
            try:
                answer = Answer.objects.get(id=answer_id, question=question)
                if answer.is_correct:
                    correct_count += 1
                else:
                    incorrect_questions.append({
                        'question': question.question_text,
                        'your_answer': answer.answer_text,
                        'correct_answer': question.answers.filter(is_correct=True).first().answer_text if question.answers.filter(is_correct=True).exists() else 'N/A'
                    })
            except Answer.DoesNotExist:
                incorrect_questions.append({
                    'question': question.question_text,
                    'your_answer': 'No answer selected',
                    'correct_answer': question.answers.filter(is_correct=True).first().answer_text if question.answers.filter(is_correct=True).exists() else 'N/A'
                })

    # Calculate percentage
    score_percentage = (correct_count / total_count * 100) if total_count > 0 else 0

    # Check if passed
    passed = score_percentage >= quiz.pass_percentage

    # Create quiz attempt
    QuizAttempt.objects.create(
        user=request.user,
        quiz=quiz,
        score=score_percentage,
        passed=passed
    )

    # Generate improvement suggestions
    improvement_tips = []
    if not passed:
        if score_percentage < quiz.pass_percentage:
            improvement_tips.append(f"Review the module content and try again. You need {quiz.pass_percentage}% to pass.")
        if incorrect_questions:
            improvement_tips.append(f"Focus on the {len(incorrect_questions)} questions you missed.")
    else:
        improvement_tips.append("Great job! You can now proceed to the next module.")

    # Check if there's a next module and get its first lesson
    next_module = Module.objects.filter(course=course, order__gt=module.order).order_by('order').first()
    can_continue = passed and next_module is not None
    next_lesson_id = None
    if can_continue:
        first_lesson = next_module.lessons.first()
        if first_lesson:
            next_lesson_id = first_lesson.id

    return JsonResponse({
        'success': True,
        'score': round(score_percentage, 1),
        'passed': passed,
        'pass_percentage': quiz.pass_percentage,
        'correct_count': correct_count,
        'total_count': total_count,
        'improvement_tips': improvement_tips,
        'can_continue': can_continue,
        'next_lesson_id': next_lesson_id,
        'next_module_title': next_module.title if next_module else None,
        'incorrect_questions': incorrect_questions[:5]  # Limit to first 5 for display
    })


@login_required
@login_required
def send_certificate_email(request):
    """
    Send certificate via email with selected format (PDF, PNG, or both)
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)

    try:
        course_id = request.POST.get('course_id')
        evaluation_id = request.POST.get('evaluation_id')

        if not all([course_id, evaluation_id]):
            return JsonResponse({'success': False, 'error': 'Missing required fields'}, status=400)

        course = get_object_or_404(Course, id=course_id)
        evaluation = get_object_or_404(CourseEvaluation, id=evaluation_id, user=request.user, course=course)
        site_config = SiteConfiguration.objects.first()

        # Use the logged-in user's email
        email = request.user.email

        # Prepare email
        subject = f"Certificate of Completion - {course.title}"
        from_email = site_config.company_contact_email if site_config and site_config.company_contact_email else settings.DEFAULT_FROM_EMAIL

        # HTML email body
        html_message = f"""
        <html>
        <head></head>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                <h2 style="color: #16a34a;">Congratulations!</h2>
                <p>Dear {evaluation.certificate_name},</p>
                <p>We are pleased to present your Certificate of Completion for the course:</p>
                <h3 style="color: #16a34a;">{course.title}</h3>
                <p>You have successfully completed this course on {evaluation.submitted_at.strftime('%B %d, %Y')}.</p>
                <p>Your certificate is attached to this email in the format(s) you selected.</p>
                <p>Validation Code: <strong>{evaluation.validation_code}</strong></p>
                <p>You can verify the authenticity of this certificate by scanning the QR code or using the validation code on our platform.</p>
                <hr style="margin: 20px 0; border: none; border-top: 1px solid #ddd;">
                <p style="font-size: 12px; color: #666;">
                    {site_config.company_name if site_config else 'E-Learning Platform'}<br>
                    <a href="mailto:{from_email}" style="color: #0066cc; text-decoration: none;">{from_email}</a>
                </p>
            </div>
        </body>
        </html>
        """

        # Create email
        email_message = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=from_email,
            to=[email],
        )
        email_message.content_subtype = 'html'

        # Attach files based on selection
        if 'pdf' in request.FILES:
            pdf_file = request.FILES['pdf']
            pdf_data = pdf_file.read()
            print(f"DEBUG: PDF file size: {len(pdf_data)} bytes")
            email_message.attach(f'Certificate_{evaluation.certificate_name}.pdf', pdf_data, 'application/pdf')

        if 'png' in request.FILES:
            png_file = request.FILES['png']
            png_data = png_file.read()
            print(f"DEBUG: PNG file size: {len(png_data)} bytes")
            email_message.attach(f'Certificate_{evaluation.certificate_name}.png', png_data, 'image/png')

        # Debug: Log email details
        print(f"DEBUG: Sending email to: {email}")
        print(f"DEBUG: From: {from_email}")
        print(f"DEBUG: Subject: {subject}")
        print(f"DEBUG: Has PDF: {'pdf' in request.FILES}")
        print(f"DEBUG: Has PNG: {'png' in request.FILES}")
        print(f"DEBUG: Email backend: {settings.EMAIL_BACKEND}")
        print(f"DEBUG: Email host: {settings.EMAIL_HOST}")
        print(f"DEBUG: Email port: {settings.EMAIL_PORT}")

        # Send email with detailed error handling
        try:
            result = email_message.send()
            print(f"DEBUG: Email send result: {result}")
            if result == 0:
                return JsonResponse({'success': False, 'error': 'Email backend returned 0 (no recipients accepted)'}, status=500)
        except Exception as e:
            print(f"DEBUG: Email send exception: {str(e)}")
            import traceback
            traceback.print_exc()
            return JsonResponse({'success': False, 'error': f'Email send failed: {str(e)}'}, status=500)

        return JsonResponse({'success': True, 'email': email})

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"DEBUG: General exception: {str(e)}")
        print(f"DEBUG: Traceback: {error_details}")
        return JsonResponse({'success': False, 'error': f'{str(e)} - Details: {error_details}'}, status=500)


def verify_certificate_view(request, validation_code):
    """
    Verify certificate by validation code (public endpoint for QR code scanning)
    """
    evaluation = CourseEvaluation.objects.filter(validation_code=validation_code).first()

    if evaluation:
        context = {
            'valid': True,
            'student_name': evaluation.certificate_name,
            'course_title': evaluation.course.title,
            'completion_date': evaluation.submitted_at.strftime('%B %d, %Y'),
            'validation_code': validation_code,
        }
    else:
        context = {
            'valid': False,
            'validation_code': validation_code,
        }

    return render(request, 'demo/verify_certificate.html', context)


@login_required
def manage_courses(request):
    """
    Manage courses - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    courses = Course.objects.all()
    
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Course created successfully!')
            return redirect('manage_courses')
    else:
        form = CourseForm()
    
    context = {
        'courses': courses,
        'form': form,
    }
    return render(request, 'demo/manage_courses.html', context)


@login_required
def edit_course(request, course_id):
    """
    Edit a course - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    course = get_object_or_404(Course, id=course_id)
    
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, 'Course updated successfully!')
            return redirect('manage_courses')
    else:
        form = CourseForm(instance=course)
    
    context = {
        'form': form,
        'course': course,
    }
    return render(request, 'demo/edit_course.html', context)


@login_required
def delete_course(request, course_id):
    """
    Delete a course - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    course = get_object_or_404(Course, id=course_id)
    course.delete()
    messages.success(request, 'Course deleted successfully!')
    return redirect('manage_courses')


@login_required
def manage_modules(request, course_id):
    """
    Manage modules for a course - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    course = get_object_or_404(Course, id=course_id)
    modules = course.modules.all()
    
    if request.method == 'POST':
        form = ModuleForm(request.POST)
        if form.is_valid():
            module = form.save(commit=False)
            module.course = course
            module.save()
            messages.success(request, 'Module created successfully!')
            return redirect('manage_modules', course_id=course.id)
    else:
        form = ModuleForm()
    
    context = {
        'course': course,
        'modules': modules,
        'form': form,
    }
    return render(request, 'demo/manage_modules.html', context)


@login_required
def edit_module(request, module_id):
    """
    Edit a module - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    module = get_object_or_404(Module, id=module_id)

    if request.method == 'POST':
        form = ModuleForm(request.POST, instance=module)
        if form.is_valid():
            saved_module = form.save(commit=False)
            # Preserve the course from the original module
            saved_module.course_id = module.course_id
            saved_module.save()
            messages.success(request, 'Module updated successfully!')
            return redirect('manage_modules', course_id=module.course_id)
    else:
        form = ModuleForm(instance=module)

    context = {
        'form': form,
        'module': module,
    }
    return render(request, 'demo/edit_module.html', context)


@login_required
def delete_module(request, module_id):
    """
    Delete a module - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    module = get_object_or_404(Module, id=module_id)
    course_id = module.course.id
    module.delete()
    messages.success(request, 'Module deleted successfully!')
    return redirect('manage_modules', course_id=course_id)


@login_required
def manage_lessons(request, module_id):
    """
    Manage lessons for a module - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    module = get_object_or_404(Module, id=module_id)
    lessons = module.lessons.all()
    
    if request.method == 'POST':
        form = LessonForm(request.POST)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.module = module
            lesson.save()
            messages.success(request, 'Lesson created successfully!')
            return redirect('manage_lessons', module_id=module.id)
    else:
        form = LessonForm()
    
    context = {
        'module': module,
        'lessons': lessons,
        'form': form,
    }
    return render(request, 'demo/manage_lessons.html', context)


@login_required
def edit_lesson(request, lesson_id):
    """
    Edit a lesson - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    lesson = get_object_or_404(Lesson, id=lesson_id)
    
    if request.method == 'POST':
        form = LessonForm(request.POST, instance=lesson)
        if form.is_valid():
            form.save()
            messages.success(request, 'Lesson updated successfully!')
            return redirect('manage_lessons', module_id=lesson.module.id)
    else:
        form = LessonForm(instance=lesson)
    
    context = {
        'form': form,
        'lesson': lesson,
    }
    return render(request, 'demo/edit_lesson.html', context)


@login_required
def delete_lesson(request, lesson_id):
    """
    Delete a lesson - for developers and superusers (owner)
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    lesson = get_object_or_404(Lesson, id=lesson_id)
    module_id = lesson.module.id
    lesson.delete()
    messages.success(request, 'Lesson deleted successfully!')
    return redirect('manage_lessons', module_id=module_id)


@login_required
def manage_materials(request, material_type, object_id):
    """
    Manage materials for a module or lesson
    material_type: 'module' or 'lesson'
    object_id: module_id or lesson_id
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    if material_type == 'module':
        parent = get_object_or_404(Module, id=object_id)
        materials = parent.materials.all()
        back_url = reverse('manage_modules', kwargs={'course_id': parent.course.id})
        parent_name = f"Module: {parent.title}"
    elif material_type == 'lesson':
        parent = get_object_or_404(Lesson, id=object_id)
        materials = parent.materials.all()
        back_url = reverse('manage_lessons', kwargs={'module_id': parent.module.id})
        parent_name = f"Lesson: {parent.title}"
    else:
        messages.error(request, 'Invalid material type.')
        return redirect('dashboard')

    context = {
        'parent': parent,
        'materials': materials,
        'material_type': material_type,
        'parent_name': parent_name,
        'back_url': back_url,
    }
    return render(request, 'demo/manage_materials.html', context)


@login_required
def add_material(request, material_type, object_id):
    """
    Add a new material to a module or lesson
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    if material_type == 'module':
        parent = get_object_or_404(Module, id=object_id)
        back_url = reverse('manage_materials', kwargs={'material_type': 'module', 'object_id': object_id})
    elif material_type == 'lesson':
        parent = get_object_or_404(Lesson, id=object_id)
        back_url = reverse('manage_materials', kwargs={'material_type': 'lesson', 'object_id': object_id})
    else:
        messages.error(request, 'Invalid material type.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = CourseMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            if material_type == 'module':
                material.module = parent
            else:
                material.lesson = parent
            material.save()
            messages.success(request, 'Material added successfully!')
            return redirect('manage_materials', material_type=material_type, object_id=object_id)
    else:
        form = CourseMaterialForm()

    context = {
        'form': form,
        'parent': parent,
        'material_type': material_type,
        'back_url': back_url,
    }
    return render(request, 'demo/add_material.html', context)


@login_required
def edit_material(request, material_id):
    """
    Edit an existing material
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    material = get_object_or_404(CourseMaterial, id=material_id)

    if material.module:
        material_type = 'module'
        object_id = material.module.id
        back_url = reverse('manage_materials', kwargs={'material_type': 'module', 'object_id': object_id})
    else:
        material_type = 'lesson'
        object_id = material.lesson.id
        back_url = reverse('manage_materials', kwargs={'material_type': 'lesson', 'object_id': object_id})

    if request.method == 'POST':
        form = CourseMaterialForm(request.POST, request.FILES, instance=material)
        if form.is_valid():
            form.save()
            messages.success(request, 'Material updated successfully!')
            return redirect('manage_materials', material_type=material_type, object_id=object_id)
    else:
        form = CourseMaterialForm(instance=material)

    context = {
        'form': form,
        'material': material,
        'back_url': back_url,
    }
    return render(request, 'demo/edit_material.html', context)


@login_required
def delete_material(request, material_id):
    """
    Delete a material
    """
    if not is_developer(request.user) and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    material = get_object_or_404(CourseMaterial, id=material_id)

    if material.module:
        material_type = 'module'
        object_id = material.module.id
    else:
        material_type = 'lesson'
        object_id = material.lesson.id

    material.delete()
    messages.success(request, 'Material deleted successfully!')
    return redirect('manage_materials', material_type=material_type, object_id=object_id)


# Instructor Request and Earnings Views

def instructor_request_submit(request):
    """
    Public form for independent instructors to apply to join the platform
    """
    if request.method == 'POST':
        form = InstructorRequestForm(request.POST)
        if form.is_valid():
            request_obj = form.save()

            # Send confirmation email
            site_config = SiteConfiguration.objects.first()
            site_name = site_config.site_name if site_config else 'E-Learning Platform'
            subject = f"Application Received - {site_name}"
            message = f"""
Dear {request_obj.full_name},

Thank you for your interest in becoming an instructor at {site_name}!

We have received your application and it is currently under review. Our team will evaluate your qualifications and get back to you within 3-5 business days.

Application Details:
- Name: {request_obj.full_name}
- Email: {request_obj.email}
- Expertise Areas: {request_obj.expertise_areas}
- Requested Profit Share: {request_obj.profit_share_request}%

We appreciate your interest in joining our teaching community and look forward to reviewing your application.

Best regards,
The {site_name} Team
"""
            try:
                from_email = settings.DEFAULT_FROM_EMAIL
                print(f"DEBUG: Sending instructor request email to: {request_obj.email}")
                print(f"DEBUG: From: {from_email}")
                print(f"DEBUG: Subject: {subject}")
                result = send_mail(
                    subject,
                    message,
                    from_email,
                    [request_obj.email],
                    fail_silently=False,
                )
                print(f"DEBUG: Instructor request email sent successfully. Result: {result}")
            except Exception as e:
                print(f"DEBUG: Failed to send confirmation email: {e}")
                import traceback
                traceback.print_exc()

            messages.success(request, 'Your application has been submitted! We will review it and get back to you soon.')
            return redirect('landing_page')
    else:
        form = InstructorRequestForm()

    context = {
        'form': form,
    }
    return render(request, 'demo/instructor_request.html', context)


@login_required
def instructor_request_list(request):
    """
    Admin view to manage instructor requests
    """
    if not request.user.is_superuser and not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    requests = InstructorRequest.objects.all().order_by('-created_at')

    # Calculate platform share percentage for each request
    for req in requests:
        req.platform_share_percentage = 100 - req.profit_share_request

    context = {
        'requests': requests,
    }
    return render(request, 'demo/instructor_request_list.html', context)


@login_required
def instructor_request_detail(request, request_id):
    """
    Admin view to review individual instructor request
    """
    if not request.user.is_superuser and not is_developer(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    request_obj = get_object_or_404(InstructorRequest, id=request_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        site_config = SiteConfiguration.objects.first()
        site_name = site_config.site_name if site_config else 'E-Learning Platform'

        if action == 'approve':
            request_obj.status = 'approved'
            request_obj.reviewed_by = request.user
            request_obj.reviewed_at = timezone.now()
            request_obj.save()

            try:
                with transaction.atomic():
                    user = User.objects.filter(email__iexact=request_obj.email).order_by('id').first()
                    existing_account = user is not None
                    temp_password = None

                    if existing_account:
                        username = user.username
                    else:
                        base_username = request_obj.email.split('@')[0]
                        username = base_username
                        counter = 1
                        while User.objects.filter(username__iexact=username).exists():
                            username = f"{base_username}{counter}"
                            counter += 1
                        temp_password = secrets.token_urlsafe(12)
                        user = User.objects.create_user(
                            username=username,
                            email=request_obj.email,
                            password=temp_password,
                            first_name=request_obj.full_name.split()[0] if request_obj.full_name else '',
                            last_name=' '.join(request_obj.full_name.split()[1:]) if request_obj.full_name else '',
                        )

                    # Create or upgrade instructor profile (existing account keeps its password and data)
                    Instructor.objects.update_or_create(
                        user=user,
                        defaults=dict(
                            full_name=request_obj.full_name,
                            title=request_obj.title,
                            bio=request_obj.bio,
                            expertise_areas=request_obj.expertise_areas,
                            profit_share_percentage=request_obj.profit_share_request,
                            is_independent=True,
                            is_approved=True,
                        ),
                    )

                if existing_account:
                    subject = f"Instructor Application Approved - {site_name}"
                    credentials = f"""Your email is already registered on our platform, so we have upgraded your existing account to an instructor account. No new account was created.

Please log in with your existing credentials:

Username: {username}
Email: {request_obj.email}
Password: your current password (use "Forgot password" if you don't remember it)"""
                    tips = "- Your instructor features are now available on your existing account"
                else:
                    subject = f"Account Created - {site_name}"
                    credentials = f"""Your instructor account has been created automatically. Here are your login credentials:

Username: {username}
Email: {request_obj.email}
Temporary Password: {temp_password}"""
                    tips = "- Change your password immediately after logging in"

                message = f"""
Dear {request_obj.full_name},

Congratulations! Your application to become an instructor at {site_name} has been approved.

{credentials}

Please log in at: {request.build_absolute_uri('/')}

Important:
{tips}
- Your profit share percentage is: {request_obj.profit_share_request}%
- You can access your earnings dashboard from your profile

We're excited to have you join our teaching community! If you have any questions, please don't hesitate to contact us.

Best regards,
The {site_name} Team
"""
                try:
                    from_email = settings.DEFAULT_FROM_EMAIL
                    print(f"DEBUG: Sending instructor approval email to: {request_obj.email}")
                    print(f"DEBUG: From: {from_email}")
                    print(f"DEBUG: Subject: {subject}")
                    result = send_mail(
                        subject,
                        message,
                        from_email,
                        [request_obj.email],
                        fail_silently=False,
                    )
                    print(f"DEBUG: Instructor approval email sent successfully. Result: {result}")
                except Exception as e:
                    print(f"DEBUG: Failed to send approval email: {e}")
                    import traceback
                    traceback.print_exc()

                if existing_account:
                    messages.success(request, f'Instructor request approved! Existing account "{username}" was upgraded to instructor; the applicant was told to use their registered account.')
                else:
                    messages.success(request, f'Instructor request approved! Account created for {username} with temporary password sent via email.')

            except IntegrityError:
                # User with this email already exists
                messages.error(request, f'A user with email {request_obj.email} already exists. Please create the instructor profile manually.')

        elif action == 'reject':
            rejection_reason = request.POST.get('rejection_reason', '')
            request_obj.status = 'rejected'
            request_obj.rejection_reason = rejection_reason
            request_obj.reviewed_by = request.user
            request_obj.reviewed_at = timezone.now()
            request_obj.save()

            # Send rejection email
            subject = f"Application Update - {site_name}"
            message = f"""
Dear {request_obj.full_name},

Thank you for your interest in becoming an instructor at {site_name}.

After careful review of your application, we regret to inform you that we are unable to approve your application at this time.

{f"Reason: {rejection_reason}" if rejection_reason else ""}

We appreciate the time you took to apply and encourage you to continue developing your skills. You are welcome to apply again in the future when you have additional experience or qualifications.

Best regards,
The {site_name} Team
"""
            try:
                from_email = settings.DEFAULT_FROM_EMAIL
                print(f"DEBUG: Sending instructor rejection email to: {request_obj.email}")
                print(f"DEBUG: From: {from_email}")
                print(f"DEBUG: Subject: {subject}")
                result = send_mail(
                    subject,
                    message,
                    from_email,
                    [request_obj.email],
                    fail_silently=False,
                )
                print(f"DEBUG: Instructor rejection email sent successfully. Result: {result}")
            except Exception as e:
                print(f"DEBUG: Failed to send rejection email: {e}")
                import traceback
                traceback.print_exc()

            messages.success(request, 'Instructor request rejected.')

        return redirect('instructor_request_list')

    # Calculate platform share percentage
    platform_share_percentage = 100 - request_obj.profit_share_request

    context = {
        'request_obj': request_obj,
        'platform_share_percentage': platform_share_percentage,
    }
    return render(request, 'demo/instructor_request_detail.html', context)


@login_required
def instructor_earnings(request):
    """
    Instructor earnings dashboard - shows transparent revenue tracking
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor:
        messages.error(request, 'You are not registered as an instructor.')
        return redirect('dashboard')

    if not instructor.is_approved:
        messages.error(request, 'Your instructor account is not yet approved.')
        return redirect('dashboard')

    # Get all courses taught by this instructor
    courses = instructor.courses_taught.all()

    # Calculate platform share percentage
    platform_share_percentage = 100 - instructor.profit_share_percentage

    # Calculate earnings for each course
    course_earnings = []
    for course in courses:
        enrollments = course.enrollments.filter(status='approved')
        enrollment_count = enrollments.count()
        total_sales = enrollment_count * course.price
        instructor_share = total_sales * (instructor.profit_share_percentage / 100)
        platform_share = total_sales - instructor_share

        course_earnings.append({
            'course': course,
            'total_enrollments': enrollment_count,
            'total_sales': total_sales,
            'instructor_share': instructor_share,
            'platform_share': platform_share,
        })

    # Calculate totals
    total_revenue = sum(item['total_sales'] for item in course_earnings)
    total_earnings = sum(item['instructor_share'] for item in course_earnings)
    total_enrollments = sum(item['total_enrollments'] for item in course_earnings)

    context = {
        'instructor': instructor,
        'course_earnings': course_earnings,
        'total_revenue': total_revenue,
        'total_earnings': total_earnings,
        'total_enrollments': total_enrollments,
        'platform_share_percentage': platform_share_percentage,
    }
    return render(request, 'demo/instructor_earnings.html', context)


# Instructor Course Management Views

@login_required
def instructor_courses(request):
    """
    Instructor can view and manage their own courses
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    courses = Course.objects.filter(instructor=instructor).prefetch_related('modules').annotate(
        module_count=Count('modules', distinct=True),
        lesson_count=Count('modules__lessons', distinct=True)
    )

    context = {
        'courses': courses,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_courses.html', context)


@login_required
def instructor_course_create(request):
    """
    Instructor can create a new course
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = InstructorCourseForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = instructor
            course.save()
            form.save_m2m()  # Save many-to-many relationships
            messages.success(request, 'Course created successfully!')
            return redirect('instructor_courses')
    else:
        form = InstructorCourseForm()

    context = {
        'form': form,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_course_form.html', context)


@login_required
def instructor_course_edit(request, course_id):
    """
    Instructor can edit their own course
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    course = get_object_or_404(Course, id=course_id, instructor=instructor)

    if request.method == 'POST':
        form = InstructorCourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, 'Course updated successfully!')
            return redirect('instructor_courses')
    else:
        form = InstructorCourseForm(instance=course)

    context = {
        'form': form,
        'course': course,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_course_form.html', context)


@login_required
def instructor_course_delete(request, course_id):
    """
    Instructor can delete their own course
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    course = get_object_or_404(Course, id=course_id, instructor=instructor)
    course.delete()
    messages.success(request, 'Course deleted successfully!')
    return redirect('instructor_courses')


@login_required
def instructor_modules(request, course_id):
    """
    Instructor can manage modules for their course
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    course = get_object_or_404(Course, id=course_id, instructor=instructor)
    modules = course.modules.all()

    if request.method == 'POST':
        form = InstructorModuleForm(request.POST)
        if form.is_valid():
            module = form.save(commit=False)
            module.course = course
            module.save()
            messages.success(request, 'Module created successfully!')
            return redirect('instructor_modules', course_id=course.id)
    else:
        form = InstructorModuleForm()

    context = {
        'course': course,
        'modules': modules,
        'form': form,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_modules.html', context)


@login_required
def instructor_module_edit(request, module_id):
    """
    Instructor can edit their module
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    module = get_object_or_404(Module, id=module_id, course__instructor=instructor)

    if request.method == 'POST':
        form = InstructorModuleForm(request.POST, instance=module)
        if form.is_valid():
            form.save()
            messages.success(request, 'Module updated successfully!')
            return redirect('instructor_modules', course_id=module.course.id)
    else:
        form = InstructorModuleForm(instance=module)

    context = {
        'form': form,
        'module': module,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_module_form.html', context)


@login_required
def instructor_module_delete(request, module_id):
    """
    Instructor can delete their module
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    module = get_object_or_404(Module, id=module_id, course__instructor=instructor)
    course_id = module.course.id
    module.delete()
    messages.success(request, 'Module deleted successfully!')
    return redirect('instructor_modules', course_id=course_id)


@login_required
def instructor_lessons(request, module_id):
    """
    Instructor can manage lessons for their module
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    module = get_object_or_404(Module, id=module_id, course__instructor=instructor)
    lessons = module.lessons.all()

    if request.method == 'POST':
        form = InstructorLessonForm(request.POST, request.FILES)
        if form.is_valid():
            lesson = form.save(commit=False)
            lesson.module = module
            lesson.save()
            messages.success(request, 'Lesson created successfully!')
            return redirect('instructor_lessons', module_id=module.id)
    else:
        form = InstructorLessonForm()

    context = {
        'module': module,
        'lessons': lessons,
        'form': form,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_lessons.html', context)


@login_required
def instructor_lesson_edit(request, lesson_id):
    """
    Instructor can edit their lesson
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    lesson = get_object_or_404(Lesson, id=lesson_id, module__course__instructor=instructor)

    if request.method == 'POST':
        form = InstructorLessonForm(request.POST, request.FILES, instance=lesson)
        if form.is_valid():
            form.save()
            messages.success(request, 'Lesson updated successfully!')
            return redirect('instructor_lessons', module_id=lesson.module.id)
    else:
        form = InstructorLessonForm(instance=lesson)

    context = {
        'form': form,
        'lesson': lesson,
        'instructor': instructor,
    }
    return render(request, 'demo/instructor_lesson_form.html', context)


@login_required
def instructor_lesson_delete(request, lesson_id):
    """
    Instructor can delete their lesson
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    lesson = get_object_or_404(Lesson, id=lesson_id, module__course__instructor=instructor)
    module_id = lesson.module.id
    lesson.delete()
    messages.success(request, 'Lesson deleted successfully!')
    return redirect('instructor_lessons', module_id=module_id)


@login_required
def instructor_materials(request, material_type, object_id):
    """
    Instructor can manage materials for their courses/modules/lessons
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    if material_type == 'module':
        module = get_object_or_404(Module, id=object_id, course__instructor=instructor)
        materials = module.materials.all()
        back_url = reverse('instructor_modules', kwargs={'course_id': module.course.id})
    elif material_type == 'lesson':
        lesson = get_object_or_404(Lesson, id=object_id, module__course__instructor=instructor)
        materials = lesson.materials.all()
        back_url = reverse('instructor_lessons', kwargs={'module_id': lesson.module.id})
    else:
        messages.error(request, 'Invalid material type.')
        return redirect('instructor_courses')

    if request.method == 'POST':
        form = CourseMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            if material_type == 'module':
                material.module = module
            else:
                material.lesson = lesson
            material.save()
            messages.success(request, 'Material added successfully!')
            return redirect('instructor_materials', material_type=material_type, object_id=object_id)


@login_required
def instructor_material_delete(request, material_id):
    """
    Instructor can delete their material
    """
    instructor = Instructor.objects.filter(user=request.user).first()

    if not instructor or not instructor.is_approved:
        messages.error(request, 'You are not an approved instructor.')
        return redirect('dashboard')

    material = get_object_or_404(CourseMaterial, id=material_id)

    # Check ownership
    if material.module:
        if material.module.course.instructor != instructor:
            messages.error(request, 'You do not have permission to delete this material.')
            return redirect('instructor_courses')
        material_type = 'module'
        object_id = material.module.id
        back_url = reverse('instructor_modules', kwargs={'course_id': material.module.course.id})
    else:
        if material.lesson.module.course.instructor != instructor:
            messages.error(request, 'You do not have permission to delete this material.')
            return redirect('instructor_courses')
        material_type = 'lesson'
        object_id = material.lesson.id
        back_url = reverse('instructor_lessons', kwargs={'module_id': material.lesson.module.id})

    material.delete()
    messages.success(request, 'Material deleted successfully!')
    return redirect('instructor_materials', material_type=material_type, object_id=object_id)


def test_email(request):
    """
    Test email sending - for debugging
    """
    try:
        from django.core.mail import send_mail
        from django.conf import settings

        subject = "Test Email"
        message = "This is a test email from the e-learning platform."
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient = "mohamedcismaan122@gmail.com"

        print(f"Attempting to send test email...")
        print(f"From: {from_email}")
        print(f"To: {recipient}")
        print(f"Email Backend: {settings.EMAIL_BACKEND}")
        print(f"Email Host: {settings.EMAIL_HOST}")
        print(f"Email Port: {settings.EMAIL_PORT}")
        print(f"Use SSL: {getattr(settings, 'EMAIL_USE_SSL', False)}")
        print(f"Use TLS: {getattr(settings, 'EMAIL_USE_TLS', False)}")

        result = send_mail(
            subject,
            message,
            from_email,
            [recipient],
            fail_silently=False,
        )

        print(f"Email sent successfully! Result: {result}")
        return HttpResponse(f"Test email sent successfully! Result: {result}")

    except Exception as e:
        print(f"Failed to send test email: {e}")
        import traceback
        traceback.print_exc()
        return HttpResponse(f"Failed to send test email: {str(e)}")


@login_required
def purchase_course(request, course_id):
    """
    Purchase request view - user fills personal information to request course access
    """
    course = get_object_or_404(Course, id=course_id, is_published=True)

    # Admin, developer, staff, and course instructor get full access without purchase
    if has_free_access(request.user) or is_course_instructor(request.user, course):
        # Check if already enrolled
        existing_enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()
        if not existing_enrollment or existing_enrollment.status != 'approved':
            # Auto-enroll
            CourseEnrollment.objects.update_or_create(
                user=request.user,
                course=course,
                defaults={
                    'status': 'approved',
                    'full_name': request.user.username,
                    'phone_number': 'N/A',
                    'country': '',
                    'city': 'N/A',
                    'payment_method': 'instructor_access' if is_course_instructor(request.user, course) else 'admin_access',
                    'approved_at': timezone.now(),
                    'approved_by': request.user
                }
            )
            if is_course_instructor(request.user, course):
                messages.success(request, 'As the course instructor, you have full access to this course.')
            else:
                messages.success(request, f'As {user_role(request.user).lower()}, you have been granted full access to this course.')
        else:
            messages.info(request, 'You already have access to this course.')
        return redirect('course_learning', course_id=course.id)

    # Free courses - auto-enroll without purchase
    if course.is_free:
        existing_enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()
        if not existing_enrollment or existing_enrollment.status != 'approved':
            CourseEnrollment.objects.update_or_create(
                user=request.user,
                course=course,
                defaults={
                    'status': 'approved',
                    'full_name': request.user.username,
                    'phone_number': 'N/A',
                    'country': '',
                    'city': 'N/A',
                    'payment_method': 'free_course',
                    'approved_at': timezone.now(),
                    'approved_by': request.user
                }
            )
            messages.success(request, 'You have been enrolled in this free course!')
        else:
            messages.info(request, 'You are already enrolled in this course.')
        return redirect('course_learning', course_id=course.id)

    # Check if user already has an enrollment (pending or approved)
    existing_enrollment = CourseEnrollment.objects.filter(user=request.user, course=course).first()
    if existing_enrollment:
        if existing_enrollment.status == 'approved':
            messages.info(request, 'You are already enrolled in this course.')
            return redirect('course_detail', course_id=course.id)
        elif existing_enrollment.status == 'pending':
            messages.info(request, 'Your purchase request is already pending approval.')
            return redirect('course_detail', course_id=course.id)
        else:  # rejected
            messages.info(request, 'Your previous request was rejected. Please submit a new request.')
    
    # Get user profile for pre-filling
    try:
        user_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        user_profile = None
    
    if request.method == 'POST':
        form = PurchaseRequestForm(request.POST, user_profile=user_profile)
        if form.is_valid():
            enrollment = form.save(commit=False)
            enrollment.user = request.user
            enrollment.course = course
            enrollment.status = 'pending'
            enrollment.save()
            
            # Update user profile with the provided information
            if user_profile:
                user_profile.full_name = enrollment.full_name
                user_profile.phone_number = enrollment.phone_number
                user_profile.city = enrollment.city
                user_profile.save()
            else:
                UserProfile.objects.create(
                    user=request.user,
                    full_name=enrollment.full_name,
                    phone_number=enrollment.phone_number,
                    city=enrollment.city
                )
            
            send_payment_received_email(request, enrollment)
            
            messages.success(request, 'Your purchase request has been submitted! We will review it and approve it once payment is verified.')
            return redirect('purchase_success', enrollment_id=enrollment.id)
    else:
        form = PurchaseRequestForm(user_profile=user_profile)
    
    context = {
        'form': form,
        'course': course,
        'user_profile': user_profile,
    }
    return render(request, 'demo/purchase_course.html', context)


@login_required
def purchase_success(request, enrollment_id):
    """
    Confirmation page shown after a purchase request, with a WhatsApp "Notify" button
    """
    enrollment = get_object_or_404(CourseEnrollment.objects.select_related('course'), id=enrollment_id, user=request.user)
    context = {
        'enrollment': enrollment,
        'course': enrollment.course,
        'notify_whatsapp_url': get_notify_whatsapp_url(enrollment),
    }
    return render(request, 'demo/purchase_success.html', context)


def get_site_name():
    site_config = SiteConfiguration.objects.first()
    return site_config.site_name if site_config and site_config.site_name else 'E-Learning Platform'


def get_notify_whatsapp_url(enrollment):
    """
    Build the wa.me link the customer uses to notify the admin about their payment.
    Uses the developer-configured WhatsApp number, falling back to the contact number.
    """
    site_config = SiteConfiguration.objects.first()
    number = (site_config.whatsapp_number or site_config.contact_number) if site_config else ''
    digits = ''.join(ch for ch in (number or '') if ch.isdigit())
    if digits.startswith('00'):
        digits = digits[2:]
    if not digits:
        return None
    
    message = (
        f"Hello, I have purchased the course '{enrollment.course.title}' for ${enrollment.course.price}. "
        f"Please check and approve my payment."
    )
    return f"https://wa.me/{digits}?text={quote(message)}"


def _send_customer_email(subject, message, enrollment):
    """Send an email to the customer without breaking the request if email isn't configured"""
    if not enrollment.user.email:
        return False
    try:
        return EmailVerificationOTP.send_email(subject=subject, message=message, recipient_email=enrollment.user.email)
    except Exception as e:
        print(f"Failed to send email '{subject}' to {enrollment.user.email}: {e}")
        return False


def send_payment_received_email(request, enrollment):
    course = enrollment.course
    site_name = get_site_name()
    message = (
        f"Hi {enrollment.full_name or enrollment.user.username},\n\n"
        f"We have received your payment for \"{course.title}\".\n\n"
        f"Amount: ${course.price}\n"
        f"Payment method: {enrollment.payment_method.replace('_', ' ').title()}\n\n"
        f"Your transaction is currently under review. Once it has been verified, your enrollment will be approved "
        f"and you will receive another email with access to the course.\n\n"
        f"You can check the status anytime here: {request.build_absolute_uri(reverse('course_detail', args=[course.id]))}\n\n"
        f"Best regards,\nThe {site_name} Team"
    )
    return _send_customer_email('Payment Received – We are checking your transaction', message, enrollment)


def send_payment_approved_email(request, enrollment):
    course = enrollment.course
    site_name = get_site_name()
    message = (
        f"Hi {enrollment.full_name or enrollment.user.username},\n\n"
        f"Good news! Your payment for \"{course.title}\" has been verified and approved.\n\n"
        f"How to start learning:\n"
        f"1. Log in to your account: {request.build_absolute_uri(reverse('login'))}\n"
        f"2. Open the course: {request.build_absolute_uri(reverse('course_learning', args=[course.id]))}\n"
        f"3. Your course and progress are always available on your dashboard: {request.build_absolute_uri(reverse('dashboard'))}\n\n"
        f"Happy learning!\n\n"
        f"Best regards,\nThe {site_name} Team"
    )
    return _send_customer_email(f'Payment Approved! Access to {course.title}', message, enrollment)


@login_required
def manage_enrollments(request):
    """
    Payment requests - admins and staff review, approve and reject course purchases
    """
    if not can_review_payments(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    
    # Free team access is not a purchase request
    requests_qs = CourseEnrollment.objects.exclude(payment_method='admin_access').select_related('user', 'course', 'approved_by')
    counts = dict(requests_qs.values_list('status').annotate(n=Count('id')))
    counts['all'] = sum(counts.values())
    
    status = request.GET.get('status', 'pending')
    status = status if status in ('pending', 'approved', 'rejected', 'all') else 'pending'
    enrollments = requests_qs if status == 'all' else requests_qs.filter(status=status)
    
    query = request.GET.get('q', '').strip()
    if query:
        enrollments = enrollments.filter(
            Q(user__username__icontains=query) | Q(user__email__icontains=query) | Q(full_name__icontains=query)
            | Q(phone_number__icontains=query) | Q(course__title__icontains=query) | Q(payment_reference__icontains=query)
        )
    # Oldest first for the pending queue, newest first otherwise
    enrollments = enrollments.order_by('created_at' if status == 'pending' else '-created_at')
    
    today_start = timezone.make_aware(timezone.datetime.combine(timezone.localdate(), timezone.datetime.min.time()))
    context = {
        'enrollments': enrollments[:200],
        'status': status,
        'query': query,
        'counts': {key: counts.get(key, 0) for key in ('pending', 'approved', 'rejected', 'all')},
        'pending_value': requests_qs.filter(status='pending').aggregate(total=Sum('course__price'))['total'] or 0,
        'my_approvals_today': requests_qs.filter(approved_by=request.user, approved_at__gte=today_start).count(),
    }
    return render(request, 'demo/manage_enrollments.html', context)


def _back_to_requests(request):
    """Return to the payment requests list, keeping the current tab/search when it's a safe local URL"""
    from django.utils.http import url_has_allowed_host_and_scheme
    next_url = request.POST.get('next', '')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(next_url)
    return redirect('manage_enrollments')


@login_required
@require_POST
def approve_enrollment(request, enrollment_id):
    """
    Approve a pending course purchase request (admin or staff)
    """
    if not can_review_payments(request.user):
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('dashboard')
    
    enrollment = get_object_or_404(CourseEnrollment.objects.select_related('user', 'course'), id=enrollment_id)
    if enrollment.status != 'pending':
        messages.info(request, f'This request was already {enrollment.status}.')
        return _back_to_requests(request)
    
    enrollment.status = 'approved'
    enrollment.approved_at = timezone.now()
    enrollment.approved_by = request.user
    enrollment.save()
    if send_payment_approved_email(request, enrollment):
        messages.success(request, f'Enrollment for {enrollment.user.username} has been approved and an approval email was sent.')
    else:
        messages.warning(request, f'Enrollment for {enrollment.user.username} has been approved, but the approval email could not be sent. Check the email settings in the developer panel.')
    return _back_to_requests(request)


@login_required
@require_POST
def reject_enrollment(request, enrollment_id):
    """
    Reject a pending course purchase request (admin or staff)
    """
    if not can_review_payments(request.user):
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('dashboard')
    
    enrollment = get_object_or_404(CourseEnrollment.objects.select_related('user'), id=enrollment_id)
    if enrollment.status != 'pending':
        messages.info(request, f'This request was already {enrollment.status}.')
        return _back_to_requests(request)
    
    enrollment.status = 'rejected'
    enrollment.approved_by = request.user  # records who reviewed it
    enrollment.approved_at = None
    enrollment.save()
    messages.success(request, f'Enrollment for {enrollment.user.username} has been rejected.')
    return _back_to_requests(request)


def page_not_found(request, exception=None):
    """Friendly 404 page. Used both by Django's handler404 and by the catch-all
    route in core/urls.py (so it also shows while DEBUG is on)."""
    return render(request, '404.html', status=404)