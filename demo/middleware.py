from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from .models import UserSession, must_change_password


class UserAgentMiddleware:
    """
    Middleware to add user agent information to request object
    """
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        user_agent_string = request.META.get('HTTP_USER_AGENT', '')
        
        # Create a simple user agent object
        class SimpleUserAgent:
            def __init__(self, ua_string):
                self.ua_string = ua_string
                self.is_mobile = 'Mobile' in ua_string or 'Android' in ua_string or 'iPhone' in ua_string
                self.is_tablet = 'iPad' in ua_string or 'Tablet' in ua_string
                self.is_pc = not (self.is_mobile or self.is_tablet)
                
                # Browser detection
                self.browser = None
                if 'Chrome' in ua_string:
                    self.browser = type('Browser', (), {'family': 'Chrome'})
                elif 'Firefox' in ua_string:
                    self.browser = type('Browser', (), {'family': 'Firefox'})
                elif 'Safari' in ua_string:
                    self.browser = type('Browser', (), {'family': 'Safari'})
                elif 'Edge' in ua_string:
                    self.browser = type('Browser', (), {'family': 'Edge'})
                else:
                    self.browser = type('Browser', (), {'family': 'Unknown'})
                
                # OS detection
                self.os = None
                if 'Windows' in ua_string:
                    self.os = type('OS', (), {'family': 'Windows', 'version_string': ''})
                elif 'Mac' in ua_string:
                    self.os = type('OS', (), {'family': 'macOS', 'version_string': ''})
                elif 'Linux' in ua_string:
                    self.os = type('OS', (), {'family': 'Linux', 'version_string': ''})
                elif 'Android' in ua_string:
                    self.os = type('OS', (), {'family': 'Android', 'version_string': ''})
                elif 'iOS' in ua_string or 'iPhone' in ua_string or 'iPad' in ua_string:
                    self.os = type('OS', (), {'family': 'iOS', 'version_string': ''})
                else:
                    self.os = type('OS', (), {'family': 'Unknown', 'version_string': ''})
        
        request.user_agent = SimpleUserAgent(user_agent_string)
        
        response = self.get_response(request)
        return response


class SingleSessionMiddleware:
    """
    Middleware to enforce single-device session per user
    Checks if the current session is still active and valid
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if request.user.is_authenticated:
            session_key = request.session.session_key
            
            if session_key:
                try:
                    user_session = UserSession.objects.get(
                        session_key=session_key,
                        user=request.user
                    )
                    
                    # Update last activity
                    user_session.last_activity = timezone.now()
                    user_session.save()
                    
                    # Check if session is still active
                    if not user_session.is_active:
                        logout(request)
                        # Delete the session
                        request.session.flush()
                except UserSession.DoesNotExist:
                    # Session record doesn't exist, log out user
                    logout(request)
                    request.session.flush()
        
        response = self.get_response(request)
        return response


AUTO_LOGOUT_SECONDS = 30 * 60


def auto_logout_enabled(user):
    if not user.is_authenticated:
        return False
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.auto_logout)


class AutoLogoutMiddleware:
    """
    For users with Auto-Logout turned on: log out after 30 minutes without activity.
    Every request (including the page's background activity ping) counts as activity.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if auto_logout_enabled(request.user):
            now = timezone.now().timestamp()
            last = request.session.get('last_activity')
            if last and now - last > AUTO_LOGOUT_SECONDS:
                UserSession.objects.filter(session_key=request.session.session_key, user=request.user).update(is_active=False)
                logout(request)
                messages.info(request, 'You were logged out after 30 minutes of inactivity.')
                return redirect('login')
            request.session['last_activity'] = now
        return self.get_response(request)


class ForcePasswordChangeMiddleware:
    """
    Users still on their default password (username+123) can't use any page
    until they set a new one. Only the change-password page, logout and static/media files are allowed.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if must_change_password(request.user):
            allowed = {reverse('change_password'), reverse('logout')}
            asset_prefixes = tuple(p for p in (settings.STATIC_URL, settings.MEDIA_URL) if p)
            if request.path not in allowed and not request.path.startswith(asset_prefixes) and request.path != '/favicon.ico':
                return redirect('change_password')
        return self.get_response(request)
