from django.db import models
from django.contrib.auth.models import AbstractUser, Group
from django.contrib.sessions.models import Session
from django.core.mail import send_mail
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone
from django.db.models import Sum
import random
from datetime import timedelta
import re


class SiteConfiguration(models.Model):
    """
    Site configuration managed by developers
    """
    site_name = models.CharField(max_length=200, default='E-Learning Platform')
    site_logo = models.ImageField(upload_to='site_config/', blank=True, null=True)
    site_address = models.TextField(blank=True, null=True)
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    contact_email = models.EmailField(default='contact@example.com')
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True, help_text='Admin WhatsApp number for purchase notifications')
    executive_director_name = models.CharField(max_length=200, blank=True, null=True, help_text='Executive Director name for certificates')
    executive_director_title = models.CharField(max_length=200, default='Executive Director', blank=True, null=True, help_text='Executive Director title')
    executive_director_signature = models.ImageField(upload_to='site_config/signatures/', blank=True, null=True, help_text='Executive Director signature image for certificates')
    company_stamp = models.ImageField(upload_to='site_config/stamps/', blank=True, null=True, help_text='Company stamp/seal image for certificates')
    company_name = models.CharField(max_length=200, blank=True, null=True, help_text='Company name for certificates')
    company_cnpj = models.CharField(max_length=30, blank=True, null=True, help_text='Company CNPJ or registration number')
    company_contact_email = models.EmailField(blank=True, null=True, help_text='Company contact email for certificates')

    # Email configuration
    email_host = models.CharField(max_length=200, default='smtp.gmail.com', help_text='SMTP server hostname (e.g., smtp.gmail.com, mail.drbile.com)')
    email_port = models.IntegerField(default=587, help_text='SMTP server port (e.g., 587 for TLS, 465 for SSL)')
    email_use_tls = models.BooleanField(default=True, help_text='Use TLS encryption (for port 587)')
    email_use_ssl = models.BooleanField(default=False, help_text='Use SSL encryption (for port 465)')
    email_host_user = models.EmailField(blank=True, null=True, help_text='Email address for authentication')
    email_host_password = models.CharField(max_length=200, blank=True, null=True, help_text='Email password or app password')

    # Social media links
    facebook_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    instagram_url = models.URLField(blank=True, null=True)

    # Other settings
    maintenance_mode = models.BooleanField(default=False)
    allow_registration = models.BooleanField(default=True)
    max_users = models.IntegerField(default=1000, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site Configuration'
        verbose_name_plural = 'Site Configurations'

    def __str__(self):
        return self.site_name


class EmailVerificationOTP(models.Model):
    """
    Store OTP codes for email verification
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='otp_codes')
    email = models.EmailField()
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'Email Verification OTP'
        verbose_name_plural = 'Email Verification OTPs'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.email} - {self.otp_code}"
    
    def is_valid(self):
        """Check if OTP is still valid"""
        return not self.is_used and timezone.now() < self.expires_at
    
    def mark_used(self):
        """Atomically mark this code as used. Returns False if another request already used it."""
        return type(self).objects.filter(pk=self.pk, is_used=False).update(is_used=True) == 1
    
    @classmethod
    def check_code(cls, user, email, code):
        """
        Validate a code against the most recent OTP for this user/email.
        Returns (otp, error_message); error_message is None when the code is usable.
        """
        otp = cls.objects.filter(user=user, email=email).order_by('-created_at').first()
        if not otp:
            return None, 'No verification code found. Please request a new one.'
        if otp.otp_code != (code or '').strip():
            return otp, 'Invalid verification code. Please check the latest code we emailed you.'
        if otp.is_used:
            return otp, 'This verification code has already been used.'
        if timezone.now() >= otp.expires_at:
            return otp, 'This verification code has expired. Please request a new one.'
        return otp, None
    
    @classmethod
    def generate_otp(cls, user, email):
        """Generate a new OTP for the user"""
        # Generate 6-digit random code
        otp_code = ''.join([str(random.randint(0, 9)) for _ in range(6)])
        
        # Set expiration to 10 minutes from now
        expires_at = timezone.now() + timedelta(minutes=10)
        
        # Invalidate any previous unused codes so only the newest one works
        cls.objects.filter(user=user, is_used=False).update(is_used=True)
        
        # Create OTP record
        otp = cls.objects.create(
            user=user,
            email=email,
            otp_code=otp_code,
            expires_at=expires_at
        )
        
        return otp
    
    def send_otp_email(self):
        """Send the OTP via email using settings.py configuration"""
        site_config = SiteConfiguration.objects.first()

        print(f"DEBUG: Sending OTP email to: {self.email}")
        print(f"DEBUG: From: {settings.DEFAULT_FROM_EMAIL}")
        print(f"DEBUG: Email backend: {settings.EMAIL_BACKEND}")
        print(f"DEBUG: Email host: {settings.EMAIL_HOST}")
        print(f"DEBUG: Email port: {settings.EMAIL_PORT}")

        try:
            result = send_mail(
                subject=f'Verify Your Email - {site_config.site_name if site_config else "E-Learning Platform"}',
                message=f'Your verification code is: {self.otp_code}\n\nThis code will expire in 10 minutes.\n\nIf you did not request this code, please ignore this email.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.email],
                fail_silently=False,
            )
            print(f"DEBUG: OTP email sent successfully! Result: {result}")
            return True
        except Exception as e:
            print(f"DEBUG: OTP email failed: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    @staticmethod
    def send_email(subject, message, recipient_email):
        """Send an email using settings.py configuration"""
        print(f"DEBUG: Sending email to: {recipient_email}")
        print(f"DEBUG: From: {settings.DEFAULT_FROM_EMAIL}")
        print(f"DEBUG: Subject: {subject}")

        try:
            result = send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient_email],
                fail_silently=False,
            )
            print(f"DEBUG: Email sent successfully! Result: {result}")
            return True
        except Exception as e:
            print(f"DEBUG: Email failed: {e}")
            import traceback
            traceback.print_exc()
            raise


class Instructor(models.Model):
    """
    Instructor model - teachers who can be assigned to courses
    """
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='instructor_profile', blank=True, null=True, help_text='Linked user account for independent instructors')
    full_name = models.CharField(max_length=200, help_text='Full name of the instructor')
    profile_image = models.ImageField(upload_to='instructor_profiles/', blank=True, null=True, help_text='Instructor profile picture')
    signature = models.ImageField(upload_to='instructor_signatures/', blank=True, null=True, help_text='Instructor signature image for certificates')
    title = models.CharField(max_length=200, blank=True, null=True, help_text='Instructor title (e.g., Professor, Senior Instructor)')
    profit_share_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=70.00, help_text='Profit share percentage (e.g., 70 for 70%)')
    bio = models.TextField(blank=True, null=True, help_text='Instructor biography')
    expertise_areas = models.CharField(max_length=500, blank=True, null=True, help_text='Areas of expertise (comma-separated)')
    is_independent = models.BooleanField(default=False, help_text='True if this is an independent instructor with profit sharing')
    is_approved = models.BooleanField(default=True, help_text='Whether the instructor is approved to create courses')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Instructor'
        verbose_name_plural = 'Instructors'
        ordering = ['full_name']

    def __str__(self):
        return self.full_name

    @property
    def total_revenue(self):
        """Calculate total revenue from all courses"""
        total = 0
        for course in self.courses_taught.all():
            total += course.total_revenue
        return total

    @property
    def total_earnings(self):
        """Calculate total earnings based on profit share"""
        return self.total_revenue * (self.profit_share_percentage / 100)


class InstructorRequest(models.Model):
    """
    Instructor application/request to join the platform
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    full_name = models.CharField(max_length=200, help_text='Full name')
    email = models.EmailField(help_text='Contact email')
    phone_number = models.CharField(max_length=20, blank=True, null=True, help_text='Phone number')
    title = models.CharField(max_length=200, blank=True, null=True, help_text='Professional title')
    bio = models.TextField(help_text='Professional biography and experience')
    expertise_areas = models.CharField(max_length=500, help_text='Areas of expertise (comma-separated)')
    proposed_courses = models.TextField(help_text='Describe the courses you plan to offer')
    sample_video_url = models.URLField(max_length=500, blank=True, null=True, help_text='Link to sample teaching video')
    profit_share_request = models.DecimalField(max_digits=5, decimal_places=2, default=70.00, help_text='Requested profit share percentage')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    rejection_reason = models.TextField(blank=True, null=True, help_text='Reason for rejection (if rejected)')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_instructor_requests')
    reviewed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Instructor Request'
        verbose_name_plural = 'Instructor Requests'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} - {self.status}"


class CollaboratingInstitution(models.Model):
    """
    Collaborating institutions for joint/co-branded certificates
    """
    name = models.CharField(max_length=200, help_text='Name of the collaborating institution')
    logo = models.ImageField(upload_to='institution_logos/', blank=True, null=True, help_text='Institution logo for certificates')
    signature = models.ImageField(upload_to='institution_signatures/', blank=True, null=True, help_text='Signatory signature image for certificates')
    signatory_name = models.CharField(max_length=200, blank=True, null=True, help_text='Name of the person signing on behalf of the institution')
    signatory_title = models.CharField(max_length=200, blank=True, null=True, help_text='Title of the signatory (e.g., Executive Director, CEO, Dean)')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Collaborating Institution'
        verbose_name_plural = 'Collaborating Institutions'
        ordering = ['name']

    def __str__(self):
        return self.name


class Course(models.Model):
    """
    Course model - created by admins
    """
    CATEGORY_CHOICES = [
        ('programming', 'Programming'),
        ('design', 'Design'),
        ('business', 'Business'),
        ('marketing', 'Marketing'),
        ('data_science', 'Data Science'),
        ('languages', 'Languages'),
        ('other', 'Other'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    thumbnail = models.ImageField(upload_to='course_thumbnails/', blank=True, null=True)
    thumbnail_url = models.URLField(max_length=500, blank=True, null=True, help_text='Image link (used when no thumbnail is uploaded)')
    instructor = models.ForeignKey(Instructor, on_delete=models.CASCADE, related_name='courses_taught')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other', help_text='Course category')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text='Current price of the course')
    original_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text='Original price (optional - if set, shows discount)')
    is_free = models.BooleanField(default=False, help_text='Free courses can be accessed without enrollment')
    is_published = models.BooleanField(default=False)
    is_collaborated = models.BooleanField(default=False, help_text='If true, instructor signature is hidden and collaborating institutions signatures appear on certificate')
    collaborating_institutions = models.ManyToManyField(CollaboratingInstitution, blank=True, related_name='courses', help_text='Select collaborating institutions for joint/co-branded certificates')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def thumbnail_src(self):
        """Uploaded thumbnail if present, otherwise the thumbnail URL"""
        return self.thumbnail.url if self.thumbnail else (self.thumbnail_url or '')

    def discount_percentage(self):
        """
        Calculate discount percentage if original_price is set
        """
        if self.original_price and self.original_price > self.price:
            discount = ((self.original_price - self.price) / self.original_price) * 100
            return round(discount, 1)
        return None

    @property
    def total_revenue(self):
        """Calculate total revenue from all approved enrollments"""
        return self.enrollments.filter(status='approved').aggregate(
            total=Sum('course__price')
        )['total'] or 0

    @property
    def total_enrollments(self):
        """Count total approved enrollments"""
        return self.enrollments.filter(status='approved').count()


class Module(models.Model):
    """
    Module model - belongs to a course
    """
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='modules')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Module'
        verbose_name_plural = 'Modules'
        ordering = ['order', 'created_at']
    
    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Lesson(models.Model):
    """
    Lesson model - belongs to a module, contains YouTube video
    """
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='lessons')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    youtube_video_id = models.CharField(max_length=20, help_text='YouTube video ID (e.g., dQw4w9WgXcQ)')
    order = models.IntegerField(default=0)
    is_free = models.BooleanField(default=False, help_text='Free lessons can be viewed without enrollment')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Lesson'
        verbose_name_plural = 'Lessons'
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"{self.module.title} - {self.title}"

    def get_youtube_embed_url(self):
        """
        Returns secure YouTube embed URL with IFrame API enabled and required parameters
        for custom video player implementation
        """
        return f"https://www.youtube.com/embed/{self.youtube_video_id}?enablejsapi=1&controls=0&modestbranding=1&rel=0&disablekb=1&iv_load_policy=3&fs=0&showinfo=0&cc_load_policy=0&playsinline=1&widget_referrer=document.location&hl=en&color=white&nologo=1&share=0&origin=document.location"

    def clean(self):
        """Validate YouTube video ID format"""
        if self.youtube_video_id:
            # Basic validation for YouTube video ID (11 characters, alphanumeric, -, _)
            if not re.match(r'^[a-zA-Z0-9_-]{11}$', self.youtube_video_id):
                raise ValidationError({'youtube_video_id': 'Invalid YouTube video ID format. It should be 11 characters (alphanumeric, -, _)'})


class CourseMaterial(models.Model):
    """
    Course materials/resources that can be attached to modules or lessons
    Supports PDFs, documents, images, and other file types
    """
    MATERIAL_TYPE_CHOICES = [
        ('document', 'Document'),
        ('pdf', 'PDF'),
        ('image', 'Image'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('archive', 'Archive'),
        ('other', 'Other'),
    ]

    # Attach to either a module or a lesson (one must be null)
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name='materials', blank=True, null=True)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='materials', blank=True, null=True)

    title = models.CharField(max_length=200, help_text='Display name for the material')
    description = models.TextField(blank=True, null=True, help_text='Optional description of the material')
    file = models.FileField(upload_to='course_materials/%Y/%m/', blank=True, null=True, help_text='Upload a file (PDF, document, image, etc.)')
    file_url = models.URLField(max_length=500, blank=True, null=True, help_text='External file URL (optional, used when no file is uploaded)')
    material_type = models.CharField(max_length=20, choices=MATERIAL_TYPE_CHOICES, default='document', help_text='Type of material')
    order = models.IntegerField(default=0, help_text='Display order for materials')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Course Material'
        verbose_name_plural = 'Course Materials'
        ordering = ['order', 'created_at']

    def __str__(self):
        location = self.module.title if self.module else self.lesson.title if self.lesson else 'Unknown'
        return f"{location} - {self.title}"


class UserProfile(models.Model):
    """
    Extended user profile information
    """
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    full_name = models.CharField(max_length=200, blank=True, null=True)
    country = models.CharField(max_length=2, blank=True, null=True, help_text='Country code (ISO 3166-1 alpha-2)')
    city = models.CharField(max_length=100, blank=True, null=True)
    profile_picture = models.ImageField(upload_to='user_profiles/', blank=True, null=True)
    is_email_verified = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False, help_text='User is still on the default password (username+123) and must set a new one before using the site')
    # Security settings (Account & Security Settings page)
    two_factor_enabled = models.BooleanField(default=False, help_text='Require a code sent by email after the password at login')
    login_notifications = models.BooleanField(default=False, help_text='Email the user every time someone logs into the account')
    auto_logout = models.BooleanField(default=False, help_text='Log out automatically after 30 minutes of inactivity')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
    
    def __str__(self):
        return f"{self.user.username}'s Profile"


class UserSession(models.Model):
    """
    Track user sessions for single-device enforcement
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sessions')
    session_key = models.CharField(max_length=40, unique=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    device_type = models.CharField(max_length=50, blank=True)  # desktop, mobile, tablet
    browser = models.CharField(max_length=100, blank=True)
    os = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Session'
        verbose_name_plural = 'User Sessions'
        ordering = ['-last_activity']
    
    def __str__(self):
        return f"{self.user.username} - {self.device_type} ({self.ip_address})"
    
    def revoke(self):
        """Revoke this session"""
        self.is_active = False
        self.save()
        # Also delete the actual Django session
        try:
            Session.objects.filter(session_key=self.session_key).delete()
        except:
            pass
    
    @classmethod
    def revoke_all_other_sessions(cls, user, current_session_key):
        """Revoke all active sessions except the current one"""
        cls.objects.filter(
            user=user,
            is_active=True
        ).exclude(session_key=current_session_key).update(is_active=False)
        
        # Also delete the actual Django sessions
        other_sessions = cls.objects.filter(
            user=user,
            is_active=False
        ).exclude(session_key=current_session_key)
        
        for session in other_sessions:
            try:
                Session.objects.filter(session_key=session.session_key).delete()
            except:
                pass
    
    @classmethod
    def get_device_info(cls, request):
        """Extract device information from request"""
        user_agent_string = request.META.get('HTTP_USER_AGENT', '')
        ip_address = cls.get_client_ip(request)
        
        # Use django-user-agents if available through request
        if hasattr(request, 'user_agent'):
            ua = request.user_agent
            device_type = 'desktop'
            if ua.is_mobile:
                device_type = 'mobile'
            elif ua.is_tablet:
                device_type = 'tablet'
            
            browser = ua.browser.family if ua.browser else 'Unknown'
            os = f"{ua.os.family} {ua.os.version_string}" if ua.os else 'Unknown'
        else:
            # Fallback to basic parsing
            device_type = 'desktop'
            browser = 'Unknown'
            os = 'Unknown'
            
            # Simple detection
            if 'Mobile' in user_agent_string or 'Android' in user_agent_string or 'iPhone' in user_agent_string:
                device_type = 'mobile'
            elif 'iPad' in user_agent_string or 'Tablet' in user_agent_string:
                device_type = 'tablet'
            
            # Basic browser detection
            if 'Chrome' in user_agent_string:
                browser = 'Chrome'
            elif 'Firefox' in user_agent_string:
                browser = 'Firefox'
            elif 'Safari' in user_agent_string:
                browser = 'Safari'
            elif 'Edge' in user_agent_string:
                browser = 'Edge'
            
            # Basic OS detection
            if 'Windows' in user_agent_string:
                os = 'Windows'
            elif 'Mac' in user_agent_string:
                os = 'macOS'
            elif 'Linux' in user_agent_string:
                os = 'Linux'
            elif 'Android' in user_agent_string:
                os = 'Android'
            elif 'iOS' in user_agent_string or 'iPhone' in user_agent_string or 'iPad' in user_agent_string:
                os = 'iOS'
        
        # Try to get location (simplified - in production you'd use a GeoIP service)
        location = 'Unknown'
        
        return {
            'ip_address': ip_address,
            'user_agent': user_agent_string,
            'device_type': device_type,
            'browser': browser,
            'os': os,
            'location': location
        }
    
    @staticmethod
    def get_client_ip(request):
        """Get client IP address from request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class CourseEnrollment(models.Model):
    """
    Track course enrollments with approval status
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='enrollments')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Personal information for checkout
    full_name = models.CharField(max_length=200)
    phone_number = models.CharField(max_length=20)
    country = models.CharField(max_length=2, blank=True, null=True, help_text='Country code (ISO 3166-1 alpha-2)')
    city = models.CharField(max_length=100)
    payment_method = models.CharField(max_length=50, default='bank_transfer')
    payment_reference = models.CharField(max_length=200, blank=True, null=True, help_text='Transaction ID or reference number')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_enrollments')
    
    class Meta:
        verbose_name = 'Course Enrollment'
        verbose_name_plural = 'Course Enrollments'
        ordering = ['-created_at']
        unique_together = ['user', 'course']
    
    def __str__(self):
        return f"{self.user.username} - {self.course.title} ({self.status})"


class CourseRevenue(models.Model):
    """
    Track revenue and earnings for each course
    """
    course = models.OneToOneField(Course, on_delete=models.CASCADE, related_name='revenue')
    instructor = models.ForeignKey(Instructor, on_delete=models.CASCADE, related_name='course_revenues')
    total_sales = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text='Total sales amount')
    platform_share = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text='Platform share (100 - instructor profit share)')
    instructor_share = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text='Instructor earnings')
    total_enrollments = models.IntegerField(default=0, help_text='Total number of enrollments')
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Course Revenue'
        verbose_name_plural = 'Course Revenues'

    def __str__(self):
        return f"{self.course.title} - ${self.instructor_share}"

    def update_revenue(self):
        """Update revenue calculations based on current enrollments"""
        enrollments = self.course.enrollments.filter(status='approved')
        self.total_sales = enrollments.aggregate(total=Sum('course__price'))['total'] or 0
        self.total_enrollments = enrollments.count()
        profit_share = self.instructor.profit_share_percentage / 100
        self.instructor_share = self.total_sales * profit_share
        self.platform_share = self.total_sales - self.instructor_share
        self.save()


class Expense(models.Model):
    """
    Daily expenses entered by admins and staff. Staff can only add; admins can edit and delete.
    """
    name = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='expenses_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses_updated')
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Expense'
        verbose_name_plural = 'Expenses'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.date} - {self.name}: {self.amount}"


class AccountRecoveryLog(models.Model):
    """
    Audit trail of account recoveries done by admins/staff (e.g. a client reports their password was changed)
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recovery_logs')
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='recoveries_performed')
    actions = models.TextField(help_text='What was done, one action per line')
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Account Recovery Log'
        verbose_name_plural = 'Account Recovery Logs'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} recovered by {self.performed_by.username if self.performed_by else '?'} on {self.created_at:%Y-%m-%d}"

    def action_list(self):
        return [a for a in self.actions.splitlines() if a.strip()]


class LessonProgress(models.Model):
    """
    Track each user's progress on individual lessons
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesson_progress')
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='progress')
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(blank=True, null=True)
    first_viewed_at = models.DateTimeField(auto_now_add=True)
    last_viewed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = 'Lesson Progress'
        verbose_name_plural = 'Lesson Progress'
        ordering = ['-last_viewed_at']
        unique_together = ['user', 'lesson']

    def __str__(self):
        return f"{self.user.username} - {self.lesson.title} ({'completed' if self.completed else 'viewed'})"


class LearningActivity(models.Model):
    """
    One row per user per day with learning activity (used for streaks)
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='learning_activity')
    date = models.DateField()

    class Meta:
        verbose_name = 'Learning Activity'
        verbose_name_plural = 'Learning Activity'
        ordering = ['-date']
        unique_together = ['user', 'date']

    def __str__(self):
        return f"{self.user.username} - {self.date}"

    @classmethod
    def log(cls, user):
        cls.objects.get_or_create(user=user, date=timezone.localdate())

    @classmethod
    def current_streak(cls, user):
        """Consecutive days of activity ending today (or yesterday if not active yet today)"""
        dates = set(cls.objects.filter(user=user).values_list('date', flat=True))
        day = timezone.localdate()
        if day not in dates:
            day -= timedelta(days=1)
        streak = 0
        while day in dates:
            streak += 1
            day -= timedelta(days=1)
        return streak


def is_developer(user):
    """
    Check if user has developer role
    Note: Admin (owner) is NOT a developer by default - separate roles
    """
    return user.is_authenticated and user.groups.filter(name='Developers').exists()


def is_default_password(user, raw_password):
    """
    Default passwords given out by the developer panel: username+123
    (and the older scheme where the password equalled the generated username)
    """
    return raw_password in (f'{user.username}123', user.username)


def must_change_password(user):
    """True while the user still has to replace their default password"""
    if not user.is_authenticated:
        return False
    profile = getattr(user, 'profile', None)  # None when the user has no profile yet
    return bool(profile and profile.must_change_password)


def can_recover_account(actor, target):
    """
    Admins can recover any account except their own and other admins'.
    Staff can recover student accounts only.
    """
    if not actor.is_authenticated or actor.pk == target.pk or target.is_superuser:
        return False
    if actor.is_superuser:
        return True
    return is_staff_member(actor) and user_role(target) == 'Student'


def is_staff_member(user):
    """Staff role: reviews payment requests. Less privileged than admin, not a developer."""
    return user.is_authenticated and user.is_staff and not user.is_superuser and not is_developer(user)


def can_review_payments(user):
    """Admins and staff can approve/reject purchase requests"""
    return user.is_authenticated and (user.is_superuser or is_staff_member(user))


def has_free_access(user):
    """Team members (admin, developer, staff) can open every course without buying it"""
    return user.is_authenticated and (user.is_superuser or user.is_staff or is_developer(user))


def is_course_instructor(user, course):
    """Check if user is the instructor of the course"""
    if not user.is_authenticated:
        return False
    instructor = Instructor.objects.filter(user=user).first()
    if instructor and course.instructor == instructor:
        return True
    return False


def team_member_q(prefix=''):
    """Q() matching team accounts (admin, developer, staff); prefix e.g. 'user__' for related lookups"""
    return (models.Q(**{f'{prefix}is_superuser': True}) | models.Q(**{f'{prefix}is_staff': True})
            | models.Q(**{f'{prefix}groups__name': 'Developers'}))


class CourseEvaluation(models.Model):
    """
    End-of-Course Evaluation Survey - simplified and mandatory for certificate
    """
    # Dimension 1: Course Content
    CONTENT_CHOICES = [
        (1, 'Very Clear & Structured'),
        (2, 'Mostly Clear'),
        (3, 'Somewhat Confusing'),
        (4, 'Needs Major Improvement'),
    ]

    GOAL_CHOICES = [
        (1, 'Exceeded Expectations'),
        (2, 'Met Expectations'),
        (3, 'Partially Met'),
        (4, 'Did Not Meet'),
    ]
    
    # Dimension 2: Teacher & Video Delivery
    TEACHER_CHOICES = [
        (1, 'Excellent'),
        (2, 'Good'),
        (3, 'Fair'),
        (4, 'Poor'),
    ]
    
    VIDEO_CHOICES = [
        (1, 'Excellent (Crisp & engaging)'),
        (2, 'Good (Clear enough)'),
        (3, 'Needs Improvement (Audio/video issues or too slow/fast)'),
    ]
    
    PRICING_CHOICES = [
        (1, 'Very Affordable'),
        (2, 'Affordable'),
        (3, 'Fair'),
        (4, 'Expensive'),
        (5, 'Very Expensive'),
    ]
    
    # Dimension 3: Platform & User Experience
    PLATFORM_CHOICES = [
        (1, 'Very Smooth & Fast'),
        (2, 'Good / No major issues'),
        (3, 'Glitchy or slow at times'),
    ]
    
    # Dimension 4: Overall Satisfaction
    RECOMMEND_CHOICES = [
        (1, '1'),
        (2, '2'),
        (3, '3'),
        (4, '4'),
        (5, '5'),
        (6, '6'),
        (7, '7'),
        (8, '8'),
        (9, '9'),
        (10, '10'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='course_evaluations')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='evaluations')
    enrollment = models.ForeignKey(CourseEnrollment, on_delete=models.CASCADE, related_name='evaluation')
    
    # Dimension 1: Course Content
    material_clarity = models.IntegerField(choices=CONTENT_CHOICES, help_text='How clear and well-structured was the course material?')
    learning_goals_achieved = models.IntegerField(choices=GOAL_CHOICES, help_text='Did this course achieve your personal or professional learning goals?')
    
    # Dimension 2: Teacher & Video Delivery
    instructor_effectiveness = models.IntegerField(choices=TEACHER_CHOICES, help_text='How effective was the instructor at explaining complex concepts?')
    video_audio_quality = models.IntegerField(choices=VIDEO_CHOICES, help_text='How would you rate the quality of the video and audio?')
    pricing_value = models.IntegerField(choices=PRICING_CHOICES, help_text='How would you rate the price of this course in relation to its value?')
    
    # Dimension 3: Platform & User Experience
    platform_experience = models.IntegerField(choices=PLATFORM_CHOICES, help_text='How smooth was your experience using the website?')
    
    # Dimension 4: Overall Satisfaction & Feedback
    recommend_rating = models.IntegerField(choices=RECOMMEND_CHOICES, help_text='How likely are you to recommend this course? (1-10)')
    
    # Open-ended feedback
    what_liked_most = models.TextField(blank=True, null=True, help_text='What did you like MOST about this course?')
    what_to_improve = models.TextField(blank=True, null=True, help_text='What is ONE thing we can improve to make this course better?')
    
    # Certificate
    certificate_name = models.CharField(max_length=200, default='', help_text='Name to display on the certificate')
    validation_code = models.CharField(max_length=64, blank=True, null=True, help_text='Unique validation code for certificate authenticity')

    submitted_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Course Evaluation'
        verbose_name_plural = 'Course Evaluations'
        ordering = ['-submitted_at']
        unique_together = ['user', 'course']
    
    def __str__(self):
        return f"{self.user.username} - {self.course.title} evaluation"


class Quiz(models.Model):
    """
    Quiz model - belongs to a module, with pass percentage requirement
    """
    module = models.OneToOneField(Module, on_delete=models.CASCADE, related_name='quiz')
    title = models.CharField(max_length=200, default='Module Quiz')
    description = models.TextField(blank=True, null=True)
    pass_percentage = models.IntegerField(default=50, help_text='Minimum percentage to pass (e.g., 50 for 50%)')
    time_limit_minutes = models.IntegerField(blank=True, null=True, help_text='Optional time limit in minutes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Quiz'
        verbose_name_plural = 'Quizzes'

    def __str__(self):
        return f"{self.module.title} - {self.title}"


class Question(models.Model):
    """
    Question model - belongs to a quiz
    """
    QUESTION_TYPE_CHOICES = [
        ('multiple_choice', 'Multiple Choice'),
        ('fill_blank', 'Fill in the Blank'),
        ('word_choice', 'Choose the Best Word'),
    ]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES, default='multiple_choice')
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'
        ordering = ['order', 'created_at']

    def __str__(self):
        return f"{self.quiz.title} - Q{self.order}: {self.question_text[:50]}"


class Answer(models.Model):
    """
    Answer model - belongs to a question
    """
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    answer_text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'Answer'
        verbose_name_plural = 'Answers'
        ordering = ['order']

    def __str__(self):
        return f"{self.question.question_text[:30]} - {self.answer_text[:30]} ({'Correct' if self.is_correct else 'Wrong'})"


class QuizAttempt(models.Model):
    """
    Track user's quiz attempts with score
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='quiz_attempts')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    score = models.DecimalField(max_digits=5, decimal_places=2, help_text='Percentage score (e.g., 75.5 for 75.5%)')
    passed = models.BooleanField(default=False)
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Quiz Attempt'
        verbose_name_plural = 'Quiz Attempts'
        ordering = ['-attempted_at']

    def __str__(self):
        return f"{self.user.username} - {self.quiz.title} ({self.score}% - {'Passed' if self.passed else 'Failed'})"


class EnglishLevelTest(models.Model):
    """
    Standalone English level test for public access (no login required)
    """
    TEST_MODE_CHOICES = [
        ('quick', 'Quick Check'),
        ('standard', 'Standard (Recommended)'),
        ('full', 'Full Test'),
    ]

    title = models.CharField(max_length=200, default='English Level Test')
    description = models.TextField(blank=True, null=True)
    test_mode = models.CharField(max_length=20, choices=TEST_MODE_CHOICES, default='standard')
    total_questions = models.IntegerField(default=30, help_text='Number of questions to show per test')
    time_limit_minutes = models.IntegerField(default=25, help_text='Time limit in minutes (0 for no limit)')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'English Level Test'
        verbose_name_plural = 'English Level Tests'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.get_test_mode_display()}"


class AnonymousQuizAttempt(models.Model):
    """
    Track quiz attempts for anonymous users (no login required)
    Prevents cheating by tracking session and showing non-repetitive questions
    """
    session_key = models.CharField(max_length=40, db_index=True, help_text='Django session key to identify anonymous user')
    test = models.ForeignKey(EnglishLevelTest, on_delete=models.CASCADE, related_name='attempts', null=True, blank=True)
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='anonymous_attempts', null=True, blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, help_text='Percentage score (e.g., 75.5 for 75.5%)')
    passed = models.BooleanField(default=False)
    questions_asked = models.JSONField(default=list, help_text='List of question IDs already shown to this session')
    time_taken_seconds = models.IntegerField(default=0, help_text='Time taken to complete the test in seconds')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Anonymous Quiz Attempt'
        verbose_name_plural = 'Anonymous Quiz Attempts'
        ordering = ['-attempted_at']
        indexes = [
            models.Index(fields=['session_key', 'attempted_at']),
        ]

    def __str__(self):
        test_name = self.test.title if self.test else (self.quiz.title if self.quiz else 'Unknown')
        return f"Session {self.session_key[:8]}... - {test_name} ({self.score}%)"


def user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'Admin'
    if is_developer(user):
        return 'Developer'
    if user.is_staff:
        return 'Staff'
    return 'Student'