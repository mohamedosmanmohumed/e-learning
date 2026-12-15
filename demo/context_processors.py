from .middleware import AUTO_LOGOUT_SECONDS, auto_logout_enabled
from .models import SiteConfiguration, CourseEnrollment, can_review_payments

def site_config(request):
    """
    Context processor to make site configuration available in all templates
    """
    user = getattr(request, 'user', None)
    return {
        'site_config': SiteConfiguration.objects.first(),
        # Shown as a badge on the "Payment Requests" nav link for admins and staff
        'pending_requests_count': CourseEnrollment.objects.filter(status='pending').count()
        if user is not None and can_review_payments(user) else 0,
        # Seconds of inactivity before automatic logout (0 = Auto-Logout off)
        'auto_logout_seconds': AUTO_LOGOUT_SECONDS if user is not None and auto_logout_enabled(user) else 0,
    }
