import secrets
import string

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .models import (
    AccountRecoveryLog, CourseEnrollment, EmailVerificationOTP, LessonProgress, UserProfile, UserSession,
    can_recover_account, can_review_payments, team_member_q, user_role,
)


def _generate_temporary_password():
    """Readable one-time password, e.g. 'Kp7m-Qx2w-9Tzb'. The user must replace it at next login."""
    alphabet = ''.join(c for c in string.ascii_letters + string.digits if c not in 'O0Il1')
    return '-'.join(''.join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3))


def _recoverable_users(actor):
    """Accounts this admin/staff member may look up"""
    users = User.objects.exclude(pk=actor.pk).exclude(is_superuser=True)
    if not actor.is_superuser:
        users = users.exclude(team_member_q())  # staff: students only
    return users


@login_required
def account_search(request):
    """Find a client's account by username, email, name or phone"""
    if not can_review_payments(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')

    query = request.GET.get('q', '').strip()
    results = []
    if query:
        results = (
            _recoverable_users(request.user)
            .filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(profile__full_name__icontains=query)
                    | Q(profile__phone_number__icontains=query) | Q(enrollments__phone_number__icontains=query))
            .select_related('profile').annotate(paid_courses=Count('enrollments', filter=Q(enrollments__status='approved'), distinct=True))
            .distinct().order_by('username')[:50]
        )
    context = {
        'query': query,
        'results': results,
        'recent_logs': AccountRecoveryLog.objects.filter(user__in=_recoverable_users(request.user))
        .select_related('user', 'performed_by')[:10],
    }
    return render(request, 'demo/account_search.html', context)


@login_required
def account_detail(request, user_id):
    """Review a client's account and recover it without losing any data"""
    if not can_review_payments(request.user):
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('dashboard')
    target = get_object_or_404(User, pk=user_id)
    if not can_recover_account(request.user, target):
        messages.error(request, 'You are not allowed to manage this account.')
        return redirect('account_search')

    profile, _ = UserProfile.objects.get_or_create(user=target)
    temp_password = None

    if request.method == 'POST':
        result = _recover(request, target, profile)
        if result is None:
            return redirect('account_detail', user_id=target.pk)
        temp_password = result
        profile.refresh_from_db()
        target.refresh_from_db()

    enrollments = CourseEnrollment.objects.filter(user=target).select_related('course', 'approved_by').order_by('-created_at')
    completed = dict(
        LessonProgress.objects.filter(user=target, completed=True)
        .values('lesson__module__course_id').annotate(n=Count('id')).values_list('lesson__module__course_id', 'n')
    )
    lesson_totals = dict(
        CourseEnrollment.objects.filter(user=target).values('course_id')
        .annotate(n=Count('course__modules__lessons', distinct=True)).values_list('course_id', 'n')
    )
    enrollment_rows = [{
        'enrollment': e,
        'completed': completed.get(e.course_id, 0),
        'total': lesson_totals.get(e.course_id, 0),
    } for e in enrollments]

    context = {
        'target': target,
        'target_role': user_role(target),
        'profile': profile,
        'enrollment_rows': enrollment_rows,
        'active_sessions': UserSession.objects.filter(user=target, is_active=True).order_by('-last_activity'),
        'logs': AccountRecoveryLog.objects.filter(user=target).select_related('performed_by'),
        'temp_password': temp_password,
    }
    return render(request, 'demo/account_detail.html', context)


def _recover(request, target, profile):
    """
    Apply the selected recovery actions. Purchases, progress and profile data are never touched.
    Returns the temporary password (or '' if none was set) on success, None if nothing was done.
    """
    post = request.POST
    reason = post.get('reason', '').strip()
    reset_password = post.get('reset_password') == 'on'
    sign_out = post.get('sign_out') == 'on'
    disable_2fa = post.get('disable_2fa') == 'on'
    new_email = post.get('new_email', '').strip()
    mark_verified = post.get('mark_email_verified') == 'on'
    lock = post.get('account_status')  # 'lock', 'unlock' or ''

    if not reason:
        messages.error(request, 'Please write the reason for this recovery (e.g. "Client called: password was changed by someone else").')
        return None
    if new_email:
        try:
            validate_email(new_email)
        except ValidationError:
            messages.error(request, 'The new email address is not valid.')
            return None
        if User.objects.filter(email__iexact=new_email).exclude(pk=target.pk).exists():
            messages.error(request, 'That email address is already used by another account.')
            return None
    if not any([reset_password, sign_out, disable_2fa, new_email, mark_verified, lock in ('lock', 'unlock')]):
        messages.error(request, 'Select at least one recovery action.')
        return None
    if reset_password and lock == 'lock':
        messages.error(request, 'You cannot give the client a temporary password and lock the account at the same time: '
                                'a locked account cannot log in. Choose one.')
        return None

    actions, temp_password = [], ''
    with transaction.atomic():
        if new_email and new_email.lower() != (target.email or '').lower():
            actions.append(f'Email changed from "{target.email or "(none)"}" to "{new_email}"')
            target.email = new_email
            profile.is_email_verified = False
        if mark_verified and target.email and not profile.is_email_verified:
            profile.is_email_verified = True
            actions.append('Email marked as verified (identity confirmed by staff)')
        if reset_password:
            temp_password = _generate_temporary_password()
            target.set_password(temp_password)
            profile.must_change_password = True
            actions.append('Temporary password set; client must choose a new password at next login')
            # A temporary password is meant to give access back, so a locked account is unlocked
            if not target.is_active:
                target.is_active = True
                actions.append('Account unlocked so the client can log in with the temporary password')
        if disable_2fa and profile.two_factor_enabled:
            profile.two_factor_enabled = False
            actions.append('Two-Factor Authentication turned off')
        if lock == 'lock' and target.is_active:
            target.is_active = False
            actions.append('Account locked (client cannot log in)')
        elif lock == 'unlock' and not target.is_active:
            target.is_active = True
            actions.append('Account unlocked')
        target.save()
        profile.save()

        # Signing out is required after a password reset so whoever changed it loses access immediately
        if sign_out or reset_password or lock == 'lock':
            sessions = list(UserSession.objects.filter(user=target, is_active=True))
            for s in sessions:
                s.revoke()
            actions.append(f'Signed out of all devices ({len(sessions)} active session{"s" if len(sessions) != 1 else ""})')

        if not actions:
            messages.info(request, 'Nothing needed to change: the account already matches the selected options.')
            return None
        AccountRecoveryLog.objects.create(user=target, performed_by=request.user, actions='\n'.join(actions), reason=reason)

    _notify_client(request, target, profile, reset_password)
    messages.success(request, f'Account "{target.username}" recovered. All courses, payments and progress were kept.')
    return temp_password


def _notify_client(request, user, profile, password_reset):
    """Tell the client (verified email only) that support recovered their account. Never includes the password."""
    if not (user.email and profile.is_email_verified):
        return
    from .views import get_site_name
    site_name = get_site_name()
    lines = [
        f'Hi {user.username},',
        '',
        f'Our support team has secured your {site_name} account at your request '
        f'({timezone.localtime():%b %d, %Y at %H:%M}).',
        '',
        'All your purchased courses and learning progress are safe and unchanged.',
    ]
    if password_reset:
        lines += ['', 'A temporary password was given to you by our team. When you log in, you will be asked to choose a new password.']
    lines += [
        '', f'Log in here: {request.build_absolute_uri(reverse("login"))}',
        '', 'If you did not contact us, reply to this email or contact support immediately.',
        '', f'The {site_name} Team',
    ]
    try:
        EmailVerificationOTP.send_email(subject=f'Your {site_name} account has been secured', message='\n'.join(lines), recipient_email=user.email)
    except Exception as e:
        print(f"Failed to send recovery email to {user.email}: {e}")
