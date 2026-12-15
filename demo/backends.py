from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class UsernameOrEmailBackend(ModelBackend):
    """
    Log in with the username (any letter case: "Yusuf" == "yusuf") or the email address.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        login = (username if username is not None else kwargs.get(User.USERNAME_FIELD)) or ''
        login = login.strip()
        if not login or password is None:
            return None

        candidates = list(User.objects.filter(Q(username__iexact=login) | Q(email__iexact=login)))
        if not candidates:
            # Run the hasher anyway so response time doesn't reveal whether the account exists
            User().set_password(password)
            return None

        # Prefer an exact username match, then a case-insensitive username match, then email
        candidates.sort(key=lambda u: (u.username != login, u.username.lower() != login.lower()))
        for user in candidates:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None


def inactive_account_message(login, password):
    """
    When the username/email AND password are correct but the account is inactive, explain why
    (instead of a misleading "wrong password"). Returns None if the credentials are simply wrong.
    """
    from .models import UserProfile
    login = (login or '').strip()
    if not login or not password:
        return None
    User = get_user_model()
    for user in User.objects.filter(Q(username__iexact=login) | Q(email__iexact=login), is_active=False):
        if user.check_password(password):
            profile = UserProfile.objects.filter(user=user).first()
            if profile and not profile.is_email_verified and not user.last_login:
                return 'Your email address is not verified yet. Please sign up again or verify your email to activate your account.'
            return 'This account is locked. Please contact support to unlock it.'
    return None
