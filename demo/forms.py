from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.utils import timezone
from .models import SiteConfiguration, EmailVerificationOTP, Instructor, Course, Module, Lesson, UserProfile, CourseEnrollment, Expense, CourseEvaluation, CourseMaterial, CollaboratingInstitution, InstructorRequest


class CustomUserCreationForm(UserCreationForm):
    """
    Custom user registration form - only for students
    Instructors and admins are created by developers through admin panel
    """
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'w-full pl-12 pr-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'your@email.com'
        })
    )
    
    phone_number = forms.CharField(
        required=True,
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-12 pr-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': '+252XXXXXX or 063XXXXXX or 63XXXXXXX'
        })
    )
    
    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        # Usernames are treated case-insensitively at login ("Yusuf" == "yusuf"), so they must be unique that way
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken. Please choose a different one.')
        # A username that is someone's email would make email login ambiguous
        if User.objects.filter(email__iexact=username).exists():
            raise forms.ValidationError('This username is not available. Please choose a different one.')
        return username

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('This email is already registered. Please use a different email or login.')
        return email
    
    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')

        # Remove spaces and special characters for validation
        phone_clean = phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')

        # Validate format: should start with + or 0, followed by digits
        # Total must be at least 9 digits (including prefix like 63, 063, etc.)
        if not phone_clean:
            raise forms.ValidationError('Phone number is required.')

        # Check if it matches expected formats: +252XXXXXXXX, 063XXXXXX, or 63XXXXXXX
        if not (phone_clean.startswith('+') or phone_clean.startswith('0') or phone_clean.isdigit()):
            raise forms.ValidationError('Phone number must start with + (country code) or 0 (local format).')

        # Remove the + sign if present for digit counting
        if phone_clean.startswith('+'):
            phone_digits = phone_clean[1:]
        else:
            phone_digits = phone_clean

        # Validate that all characters are digits
        if not phone_digits.isdigit():
            raise forms.ValidationError('Phone number must contain only digits (after the + sign).')

        # Total must be at least 9 digits including the prefix
        if len(phone_digits) < 9:
            raise forms.ValidationError('Phone number must be at least 9 digits (including prefix like 63, 063, etc.).')

        return phone
    
    class Meta:
        model = User
        fields = ('username', 'email', 'phone_number', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'w-full pl-12 pr-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'johndoe'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'w-full pl-12 pr-12 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': '•••••••••'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'w-full pl-12 pr-12 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': '•••••••••'
        })
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        # All signups default to student role
        # Developer can change roles through admin panel
        if commit:
            user.save()
        return user


class CustomAuthenticationForm(AuthenticationForm):
    """
    Custom login form with modern styling
    """
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'w-full pl-12 pr-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'Username or Email',
            'autofocus': True
        })
    )
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'w-full pl-12 pr-12 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': '•••••••••'
        })
    )
    
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'w-4 h-4 text-primary-500 rounded focus:ring-primary-500'
        })
    )

    def get_invalid_login_error(self):
        # Correct password but locked/unverified account -> say so instead of "wrong password"
        from .backends import inactive_account_message
        message = inactive_account_message(self.cleaned_data.get('username'), self.cleaned_data.get('password'))
        if message:
            return forms.ValidationError(message, code='inactive')
        return super().get_invalid_login_error()


class InstructorForm(forms.ModelForm):
    """
    Form for creating/editing instructors
    """
    class Meta:
        model = Instructor
        fields = ['full_name', 'profile_image', 'signature', 'title']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Instructor Full Name'
            }),
            'profile_image': forms.FileInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            }),
            'signature': forms.FileInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Instructor Title (e.g., Professor, Senior Instructor)'
            }),
        }


class CollaboratingInstitutionForm(forms.ModelForm):
    """
    Form for creating/editing collaborating institutions
    """
    class Meta:
        model = CollaboratingInstitution
        fields = ['name', 'logo', 'signature', 'signatory_name', 'signatory_title']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Institution Name'
            }),
            'signatory_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Signatory Name (e.g., John Doe)'
            }),
            'signatory_title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Signatory Title (e.g., Executive Director, CEO, Dean)'
            }),
        }


class InstructorRequestForm(forms.ModelForm):
    """
    Form for independent instructors to apply to join the platform
    """
    class Meta:
        model = InstructorRequest
        fields = ['full_name', 'email', 'phone_number', 'title', 'bio', 'expertise_areas', 'proposed_courses', 'sample_video_url', 'profit_share_request']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Your Full Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'your@email.com'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': '+252XXXXXXXX'
            }),
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Professional Title (e.g., Senior Instructor, Professor)'
            }),
            'bio': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'rows': 5,
                'placeholder': 'Tell us about your teaching experience and background...'
            }),
            'expertise_areas': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'e.g., Python, Web Development, Data Science (comma-separated)'
            }),
            'proposed_courses': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'rows': 4,
                'placeholder': 'Describe the courses you plan to offer on the platform...'
            }),
            'sample_video_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'https://youtube.com/watch?v=...'
            }),
            'profit_share_request': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'step': '1',
                'placeholder': '70'
            }),
        }


class SiteConfigurationForm(forms.ModelForm):
    """
    Form for developers to configure site settings
    """
    class Meta:
        model = SiteConfiguration
        fields = [
            'site_name', 'site_logo', 'site_address', 'contact_number', 'contact_email', 'whatsapp_number',
            'executive_director_name', 'executive_director_title', 'executive_director_signature', 'company_stamp',
            'company_name', 'company_cnpj', 'company_contact_email',
            'facebook_url', 'twitter_url', 'linkedin_url', 'instagram_url',
            'maintenance_mode', 'allow_registration', 'max_users'
        ]
        widgets = {
            'site_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'site_address': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'rows': 3
            }),
            'contact_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'contact_email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'whatsapp_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': '+252XXXXXXXX'
            }),
            'executive_director_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Executive Director Name'
            }),
            'executive_director_title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Executive Director'
            }),
            'company_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Company Name'
            }),
            'company_cnpj': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'CNPJ or Registration Number'
            }),
            'company_contact_email': forms.EmailInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'company@example.com'
            }),
            'facebook_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'twitter_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'linkedin_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'instagram_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'max_users': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }


class EmailVerificationForm(forms.Form):
    """
    Form for verifying email with OTP
    """
    otp_code = forms.CharField(
        max_length=6,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all text-center text-2xl tracking-widest',
            'placeholder': '000000'
        })
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.email = kwargs.pop('email', None)
        super().__init__(*args, **kwargs)
    
    def clean_otp_code(self):
        otp_code = self.cleaned_data.get('otp_code')
        
        if not self.user or not self.email:
            raise forms.ValidationError('Invalid verification request.')
        
        from .models import EmailVerificationOTP
        
        self.otp, error = EmailVerificationOTP.check_code(self.user, self.email, otp_code)
        # A repeated submit of an already-verified code is handled by the view, not reported as an error
        if error and not (self.otp and self.otp.is_used and self.otp.otp_code == otp_code.strip()):
            raise forms.ValidationError(error)
        
        return otp_code.strip()


TITLE_CASE_ATTRS = {
    'autocapitalize': 'words',
    'oninput': "var p=this.selectionStart;this.value=this.value.replace(/(^|\\s)(\\S)/g,function(m,s,c){return s+c.toUpperCase();});this.setSelectionRange(p,p);",
}


def capitalize_words(value):
    """Capitalize the first letter of each word, keeping the rest as typed (e.g. 'HTML' stays 'HTML')"""
    return ' '.join(word[:1].upper() + word[1:] for word in value.split())


class CourseForm(forms.ModelForm):
    """
    Form for creating/editing courses (for admins/developers)
    """
    thumbnail = forms.ImageField(required=False)

    class Meta:
        model = Course
        fields = ['title', 'description', 'instructor', 'category', 'thumbnail', 'thumbnail_url', 'price', 'original_price', 'is_free', 'is_published', 'is_collaborated', 'collaborating_institutions']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                **TITLE_CASE_ATTRS,
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'rows': 4
            }),
            'instructor': forms.Select(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'category': forms.Select(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'thumbnail_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'https://example.com/image.jpg'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'original_price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'step': '0.01',
                'placeholder': '0.00 (optional)'
            }),
            'is_free': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 text-primary-500 rounded focus:ring-primary-500'
            }),
            'is_collaborated': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 text-primary-500 rounded focus:ring-primary-500'
            }),
            'collaborating_institutions': forms.CheckboxSelectMultiple(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        thumbnail = cleaned_data.get('thumbnail')
        thumbnail_url = cleaned_data.get('thumbnail_url')
        is_collaborated = cleaned_data.get('is_collaborated')
        collaborating_institutions = cleaned_data.get('collaborating_institutions')

        # Ensure at least one thumbnail source is provided
        if not thumbnail and not thumbnail_url:
            raise forms.ValidationError('Please provide either a thumbnail image or a thumbnail URL.')

        # If course is marked as collaborated, at least one institution must be selected
        if is_collaborated and not collaborating_institutions:
            raise forms.ValidationError('Please select at least one collaborating institution when marking the course as collaborated.')

        # Keep only one thumbnail source: the one the user just provided wins
        if 'thumbnail' in self.changed_data and thumbnail:
            cleaned_data['thumbnail_url'] = None
        elif 'thumbnail_url' in self.changed_data and thumbnail_url:
            cleaned_data['thumbnail'] = None

        return cleaned_data

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])


class InstructorCourseForm(forms.ModelForm):
    """
    Form for instructors to create/edit their own courses (instructor field is auto-set)
    """
    thumbnail = forms.ImageField(required=False)

    class Meta:
        model = Course
        fields = ['title', 'description', 'category', 'thumbnail', 'thumbnail_url', 'price', 'original_price', 'is_free', 'is_published', 'is_collaborated', 'collaborating_institutions']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                **TITLE_CASE_ATTRS,
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'rows': 4
            }),
            'category': forms.Select(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'thumbnail_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'https://example.com/image.jpg'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'original_price': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'step': '0.01',
                'placeholder': '0.00 (optional)'
            }),
            'is_free': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 text-primary-500 rounded focus:ring-primary-500'
            }),
            'is_collaborated': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 text-primary-500 rounded focus:ring-primary-500'
            }),
            'collaborating_institutions': forms.CheckboxSelectMultiple(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        thumbnail = cleaned_data.get('thumbnail')
        thumbnail_url = cleaned_data.get('thumbnail_url')
        is_collaborated = cleaned_data.get('is_collaborated')
        collaborating_institutions = cleaned_data.get('collaborating_institutions')

        # Ensure at least one thumbnail source is provided
        if not thumbnail and not thumbnail_url:
            raise forms.ValidationError('Please provide either a thumbnail image or a thumbnail URL.')

        # If course is marked as collaborated, at least one institution must be selected
        if is_collaborated and not collaborating_institutions:
            raise forms.ValidationError('Please select at least one collaborating institution when marking the course as collaborated.')

        # Keep only one thumbnail source: the one the user just provided wins
        if 'thumbnail' in self.changed_data and thumbnail:
            cleaned_data['thumbnail_url'] = None
        elif 'thumbnail_url' in self.changed_data and thumbnail_url:
            cleaned_data['thumbnail'] = None

        return cleaned_data

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])


class ModuleForm(forms.ModelForm):
    """
    Form for creating/editing modules (for admins/developers)
    """
    course = forms.ModelChoiceField(queryset=Course.objects.all(), required=False, widget=forms.Select(attrs={
        'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
    }))
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
        'rows': 3,
        'placeholder': 'Module description (optional)'
    }))

    class Meta:
        model = Module
        fields = ['course', 'title', 'order']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                **TITLE_CASE_ATTRS,
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If editing (instance exists), remove the course field from the form
        if self.instance and self.instance.pk:
            self.fields.pop('course', None)

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])


class InstructorModuleForm(forms.ModelForm):
    """
    Form for instructors to create/edit modules (course field is auto-set)
    """
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
        'rows': 3,
        'placeholder': 'Module description (optional)'
    }))

    class Meta:
        model = Module
        fields = ['title', 'order']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                **TITLE_CASE_ATTRS,
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])


class LessonForm(forms.ModelForm):
    """
    Form for creating/editing lessons (for admins/developers)
    """
    module = forms.ModelChoiceField(queryset=Module.objects.all(), required=False, widget=forms.Select(attrs={
        'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
    }))
    youtube_url = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'YouTube URL (e.g., https://www.youtube.com/watch?v=dQw4w9WgXcQ)'
        })
    )
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
        'rows': 3,
        'placeholder': 'Lesson description (optional)'
    }))

    class Meta:
        model = Lesson
        fields = ['module', 'title', 'order', 'is_free']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                **TITLE_CASE_ATTRS,
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'is_free': forms.CheckboxInput(attrs={
                'class': 'w-5 h-5 text-primary-500 rounded focus:ring-primary-500'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If editing (instance exists), hide the module field
        if self.instance and self.instance.pk:
            self.fields['module'].widget = forms.HiddenInput()
            self.fields['module'].required = False
        if self.instance and self.instance.youtube_video_id:
            self.fields['youtube_url'].initial = f"https://www.youtube.com/watch?v={self.instance.youtube_video_id}"

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])

    def clean_youtube_url(self):
        url = self.cleaned_data.get('youtube_url')
        import re

        # Extract video ID from various YouTube URL formats
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})'
        ]

        video_id = None
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                video_id = match.group(1)
                break

        if not video_id:
            raise forms.ValidationError('Invalid YouTube URL. Please enter a valid YouTube video URL.')

        return video_id

    def save(self, commit=True):
        lesson = super().save(commit=False)
        video_id = self.cleaned_data.get('youtube_url')
        if video_id:
            lesson.youtube_video_id = video_id
        if commit:
            lesson.save()
        return lesson


class InstructorLessonForm(forms.ModelForm):
    """
    Form for instructors to create/edit lessons (module field is auto-set)
    """
    youtube_url = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'YouTube URL (e.g., https://www.youtube.com/watch?v=dQw4w9WgXcQ)'
        })
    )
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={
        'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
        'rows': 3,
        'placeholder': 'Lesson description (optional)'
    }))

    class Meta:
        model = Lesson
        fields = ['title', 'order']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                **TITLE_CASE_ATTRS,
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.youtube_video_id:
            self.fields['youtube_url'].initial = f"https://www.youtube.com/watch?v={self.instance.youtube_video_id}"

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])

    def clean_youtube_url(self):
        url = self.cleaned_data.get('youtube_url')
        import re

        # Extract video ID from various YouTube URL formats
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/shorts\/([a-zA-Z0-9_-]{11})'
        ]

        video_id = None
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                video_id = match.group(1)
                break

        if not video_id:
            raise forms.ValidationError('Invalid YouTube URL. Please enter a valid YouTube video URL.')

        return video_id

    def save(self, commit=True):
        lesson = super().save(commit=False)
        video_id = self.cleaned_data.get('youtube_url')
        if video_id:
            lesson.youtube_video_id = video_id
        if commit:
            lesson.save()
        return lesson


class PurchaseRequestForm(forms.ModelForm):
    """
    Form for course purchase request with personal information
    """
    COUNTRIES = [
        ('', 'Select Country'),
        ('AF', 'Afghanistan'),
        ('AL', 'Albania'),
        ('DZ', 'Algeria'),
        ('AD', 'Andorra'),
        ('AO', 'Angola'),
        ('AG', 'Antigua and Barbuda'),
        ('AR', 'Argentina'),
        ('AM', 'Armenia'),
        ('AU', 'Australia'),
        ('AT', 'Austria'),
        ('AZ', 'Azerbaijan'),
        ('BS', 'Bahamas'),
        ('BH', 'Bahrain'),
        ('BD', 'Bangladesh'),
        ('BB', 'Barbados'),
        ('BY', 'Belarus'),
        ('BE', 'Belgium'),
        ('BZ', 'Belize'),
        ('BJ', 'Benin'),
        ('BT', 'Bhutan'),
        ('BO', 'Bolivia'),
        ('BA', 'Bosnia and Herzegovina'),
        ('BW', 'Botswana'),
        ('BR', 'Brazil'),
        ('BN', 'Brunei'),
        ('BG', 'Bulgaria'),
        ('BF', 'Burkina Faso'),
        ('BI', 'Burundi'),
        ('KH', 'Cambodia'),
        ('CM', 'Cameroon'),
        ('CA', 'Canada'),
        ('CV', 'Cape Verde'),
        ('CF', 'Central African Republic'),
        ('TD', 'Chad'),
        ('CL', 'Chile'),
        ('CN', 'China'),
        ('CO', 'Colombia'),
        ('KM', 'Comoros'),
        ('CG', 'Congo'),
        ('CR', 'Costa Rica'),
        ('HR', 'Croatia'),
        ('CU', 'Cuba'),
        ('CY', 'Cyprus'),
        ('CZ', 'Czech Republic'),
        ('DK', 'Denmark'),
        ('DJ', 'Djibouti'),
        ('DM', 'Dominica'),
        ('DO', 'Dominican Republic'),
        ('EC', 'Ecuador'),
        ('EG', 'Egypt'),
        ('SV', 'El Salvador'),
        ('GQ', 'Equatorial Guinea'),
        ('ER', 'Eritrea'),
        ('EE', 'Estonia'),
        ('ET', 'Ethiopia'),
        ('FJ', 'Fiji'),
        ('FI', 'Finland'),
        ('FR', 'France'),
        ('GA', 'Gabon'),
        ('GM', 'Gambia'),
        ('GE', 'Georgia'),
        ('DE', 'Germany'),
        ('GH', 'Ghana'),
        ('GR', 'Greece'),
        ('GT', 'Guatemala'),
        ('GN', 'Guinea'),
        ('GW', 'Guinea-Bissau'),
        ('GY', 'Guyana'),
        ('HT', 'Haiti'),
        ('HN', 'Honduras'),
        ('HU', 'Hungary'),
        ('IS', 'Iceland'),
        ('IN', 'India'),
        ('ID', 'Indonesia'),
        ('IR', 'Iran'),
        ('IQ', 'Iraq'),
        ('IE', 'Ireland'),
        ('IL', 'Israel'),
        ('IT', 'Italy'),
        ('JM', 'Jamaica'),
        ('JP', 'Japan'),
        ('JO', 'Jordan'),
        ('KZ', 'Kazakhstan'),
        ('KE', 'Kenya'),
        ('KI', 'Kiribati'),
        ('KW', 'Kuwait'),
        ('KG', 'Kyrgyzstan'),
        ('LA', 'Laos'),
        ('LV', 'Latvia'),
        ('LB', 'Lebanon'),
        ('LS', 'Lesotho'),
        ('LR', 'Liberia'),
        ('LY', 'Libya'),
        ('LI', 'Liechtenstein'),
        ('LT', 'Lithuania'),
        ('LU', 'Luxembourg'),
        ('MG', 'Madagascar'),
        ('MW', 'Malawi'),
        ('MY', 'Malaysia'),
        ('MV', 'Maldives'),
        ('ML', 'Mali'),
        ('MT', 'Malta'),
        ('MR', 'Mauritania'),
        ('MU', 'Mauritius'),
        ('MX', 'Mexico'),
        ('MD', 'Moldova'),
        ('MC', 'Monaco'),
        ('MN', 'Mongolia'),
        ('ME', 'Montenegro'),
        ('MA', 'Morocco'),
        ('MZ', 'Mozambique'),
        ('MM', 'Myanmar'),
        ('NA', 'Namibia'),
        ('NP', 'Nepal'),
        ('NL', 'Netherlands'),
        ('NZ', 'New Zealand'),
        ('NI', 'Nicaragua'),
        ('NE', 'Niger'),
        ('NG', 'Nigeria'),
        ('KP', 'North Korea'),
        ('MK', 'North Macedonia'),
        ('NO', 'Norway'),
        ('OM', 'Oman'),
        ('PK', 'Pakistan'),
        ('PA', 'Panama'),
        ('PG', 'Papua New Guinea'),
        ('PY', 'Paraguay'),
        ('PE', 'Peru'),
        ('PH', 'Philippines'),
        ('PL', 'Poland'),
        ('PT', 'Portugal'),
        ('QA', 'Qatar'),
        ('RO', 'Romania'),
        ('RU', 'Russia'),
        ('RW', 'Rwanda'),
        ('SA', 'Saudi Arabia'),
        ('SN', 'Senegal'),
        ('RS', 'Serbia'),
        ('SL', 'Sierra Leone'),
        ('SG', 'Singapore'),
        ('SK', 'Slovakia'),
        ('SI', 'Slovenia'),
        ('SO', 'Somalia'),
        ('SML', 'Somaliland'),
        ('ZA', 'South Africa'),
        ('KR', 'South Korea'),
        ('SS', 'South Sudan'),
        ('ES', 'Spain'),
        ('LK', 'Sri Lanka'),
        ('SD', 'Sudan'),
        ('SR', 'Suriname'),
        ('SE', 'Sweden'),
        ('CH', 'Switzerland'),
        ('SY', 'Syria'),
        ('TW', 'Taiwan'),
        ('TJ', 'Tajikistan'),
        ('TZ', 'Tanzania'),
        ('TH', 'Thailand'),
        ('TG', 'Togo'),
        ('TO', 'Tonga'),
        ('TT', 'Trinidad and Tobago'),
        ('TN', 'Tunisia'),
        ('TR', 'Turkey'),
        ('TM', 'Turkmenistan'),
        ('UG', 'Uganda'),
        ('UA', 'Ukraine'),
        ('AE', 'United Arab Emirates'),
        ('GB', 'United Kingdom'),
        ('US', 'United States'),
        ('UY', 'Uruguay'),
        ('UZ', 'Uzbekistan'),
        ('VA', 'Vatican City'),
        ('VE', 'Venezuela'),
        ('VN', 'Vietnam'),
        ('YE', 'Yemen'),
        ('ZM', 'Zambia'),
        ('ZW', 'Zimbabwe'),
    ]
    
    payment_method = forms.ChoiceField(
        choices=[
            ('', 'Select payment method'),
            ('zaad', 'Zaad'),
            ('edahab', 'Edahab'),
        ],
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
        })
    )
    
    country = forms.ChoiceField(
        choices=COUNTRIES,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
        })
    )
    
    class Meta:
        model = CourseEnrollment
        fields = ['full_name', 'phone_number', 'city', 'payment_method']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Your full name'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': '+252XXXXXX or 063XXXXXX'
            }),
            'city': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'City'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user_profile = kwargs.pop('user_profile', None)
        super().__init__(*args, **kwargs)
        
        # Pre-fill fields from user profile if available
        if self.user_profile:
            if self.user_profile.full_name:
                self.fields['full_name'].initial = self.user_profile.full_name
                self.fields['full_name'].required = False
                self.fields['full_name'].widget.attrs['readonly'] = True
                self.fields['full_name'].widget.attrs['class'] += ' bg-gray-100 dark:bg-gray-800'
            
            if self.user_profile.phone_number:
                self.fields['phone_number'].initial = self.user_profile.phone_number
                self.fields['phone_number'].required = False
                self.fields['phone_number'].widget.attrs['readonly'] = True
                self.fields['phone_number'].widget.attrs['class'] += ' bg-gray-100 dark:bg-gray-800'
            
            if self.user_profile.city:
                self.fields['city'].initial = self.user_profile.city
                self.fields['city'].required = False
                self.fields['city'].widget.attrs['readonly'] = True
                self.fields['city'].widget.attrs['class'] += ' bg-gray-100 dark:bg-gray-800'


class ProfileEditForm(forms.ModelForm):
    """
    Form for editing user profile
    """
    COUNTRIES = [
        ('', 'Select Country'),
        ('AF', 'Afghanistan'),
        ('AL', 'Albania'),
        ('DZ', 'Algeria'),
        ('AD', 'Andorra'),
        ('AO', 'Angola'),
        ('AG', 'Antigua and Barbuda'),
        ('AR', 'Argentina'),
        ('AM', 'Armenia'),
        ('AU', 'Australia'),
        ('AT', 'Austria'),
        ('AZ', 'Azerbaijan'),
        ('BS', 'Bahamas'),
        ('BH', 'Bahrain'),
        ('BD', 'Bangladesh'),
        ('BB', 'Barbados'),
        ('BY', 'Belarus'),
        ('BE', 'Belgium'),
        ('BZ', 'Belize'),
        ('BJ', 'Benin'),
        ('BT', 'Bhutan'),
        ('BO', 'Bolivia'),
        ('BA', 'Bosnia and Herzegovina'),
        ('BW', 'Botswana'),
        ('BR', 'Brazil'),
        ('BN', 'Brunei'),
        ('BG', 'Bulgaria'),
        ('BF', 'Burkina Faso'),
        ('BI', 'Burundi'),
        ('KH', 'Cambodia'),
        ('CM', 'Cameroon'),
        ('CA', 'Canada'),
        ('CV', 'Cape Verde'),
        ('CF', 'Central African Republic'),
        ('TD', 'Chad'),
        ('CL', 'Chile'),
        ('CN', 'China'),
        ('CO', 'Colombia'),
        ('KM', 'Comoros'),
        ('CG', 'Congo'),
        ('CR', 'Costa Rica'),
        ('HR', 'Croatia'),
        ('CU', 'Cuba'),
        ('CY', 'Cyprus'),
        ('CZ', 'Czech Republic'),
        ('DK', 'Denmark'),
        ('DJ', 'Djibouti'),
        ('DM', 'Dominica'),
        ('DO', 'Dominican Republic'),
        ('EC', 'Ecuador'),
        ('EG', 'Egypt'),
        ('SV', 'El Salvador'),
        ('GQ', 'Equatorial Guinea'),
        ('ER', 'Eritrea'),
        ('EE', 'Estonia'),
        ('ET', 'Ethiopia'),
        ('FJ', 'Fiji'),
        ('FI', 'Finland'),
        ('FR', 'France'),
        ('GA', 'Gabon'),
        ('GM', 'Gambia'),
        ('GE', 'Georgia'),
        ('DE', 'Germany'),
        ('GH', 'Ghana'),
        ('GR', 'Greece'),
        ('GT', 'Guatemala'),
        ('GN', 'Guinea'),
        ('GW', 'Guinea-Bissau'),
        ('GY', 'Guyana'),
        ('HT', 'Haiti'),
        ('HN', 'Honduras'),
        ('HU', 'Hungary'),
        ('IS', 'Iceland'),
        ('IN', 'India'),
        ('ID', 'Indonesia'),
        ('IR', 'Iran'),
        ('IQ', 'Iraq'),
        ('IE', 'Ireland'),
        ('IL', 'Israel'),
        ('IT', 'Italy'),
        ('JM', 'Jamaica'),
        ('JP', 'Japan'),
        ('JO', 'Jordan'),
        ('KZ', 'Kazakhstan'),
        ('KE', 'Kenya'),
        ('KI', 'Kiribati'),
        ('KW', 'Kuwait'),
        ('KG', 'Kyrgyzstan'),
        ('LA', 'Laos'),
        ('LV', 'Latvia'),
        ('LB', 'Lebanon'),
        ('LS', 'Lesotho'),
        ('LR', 'Liberia'),
        ('LY', 'Libya'),
        ('LI', 'Liechtenstein'),
        ('LT', 'Lithuania'),
        ('LU', 'Luxembourg'),
        ('MG', 'Madagascar'),
        ('MW', 'Malawi'),
        ('MY', 'Malaysia'),
        ('MV', 'Maldives'),
        ('ML', 'Mali'),
        ('MT', 'Malta'),
        ('MR', 'Mauritania'),
        ('MU', 'Mauritius'),
        ('MX', 'Mexico'),
        ('MD', 'Moldova'),
        ('MC', 'Monaco'),
        ('MN', 'Mongolia'),
        ('ME', 'Montenegro'),
        ('MA', 'Morocco'),
        ('MZ', 'Mozambique'),
        ('MM', 'Myanmar'),
        ('NA', 'Namibia'),
        ('NP', 'Nepal'),
        ('NL', 'Netherlands'),
        ('NZ', 'New Zealand'),
        ('NI', 'Nicaragua'),
        ('NE', 'Niger'),
        ('NG', 'Nigeria'),
        ('KP', 'North Korea'),
        ('MK', 'North Macedonia'),
        ('NO', 'Norway'),
        ('OM', 'Oman'),
        ('PK', 'Pakistan'),
        ('PA', 'Panama'),
        ('PG', 'Papua New Guinea'),
        ('PY', 'Paraguay'),
        ('PE', 'Peru'),
        ('PH', 'Philippines'),
        ('PL', 'Poland'),
        ('PT', 'Portugal'),
        ('QA', 'Qatar'),
        ('RO', 'Romania'),
        ('RU', 'Russia'),
        ('RW', 'Rwanda'),
        ('SA', 'Saudi Arabia'),
        ('SN', 'Senegal'),
        ('RS', 'Serbia'),
        ('SL', 'Sierra Leone'),
        ('SG', 'Singapore'),
        ('SK', 'Slovakia'),
        ('SI', 'Slovenia'),
        ('SO', 'Somalia'),
        ('SML', 'Somaliland'),
        ('ZA', 'South Africa'),
        ('KR', 'South Korea'),
        ('SS', 'South Sudan'),
        ('ES', 'Spain'),
        ('LK', 'Sri Lanka'),
        ('SD', 'Sudan'),
        ('SR', 'Suriname'),
        ('SE', 'Sweden'),
        ('CH', 'Switzerland'),
        ('SY', 'Syria'),
        ('TW', 'Taiwan'),
        ('TJ', 'Tajikistan'),
        ('TZ', 'Tanzania'),
        ('TH', 'Thailand'),
        ('TG', 'Togo'),
        ('TO', 'Tonga'),
        ('TT', 'Trinidad and Tobago'),
        ('TN', 'Tunisia'),
        ('TR', 'Turkey'),
        ('TM', 'Turkmenistan'),
        ('UG', 'Uganda'),
        ('UA', 'Ukraine'),
        ('AE', 'United Arab Emirates'),
        ('GB', 'United Kingdom'),
        ('US', 'United States'),
        ('UY', 'Uruguay'),
        ('UZ', 'Uzbekistan'),
        ('VA', 'Vatican City'),
        ('VE', 'Venezuela'),
        ('VN', 'Vietnam'),
        ('YE', 'Yemen'),
        ('ZM', 'Zambia'),
        ('ZW', 'Zimbabwe'),
    ]
    
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'your@email.com'
        })
    )
    
    full_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'Your full name'
        })
    )
    
    country = forms.ChoiceField(
        choices=COUNTRIES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
        })
    )
    
    city = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'City'
        })
    )
    
    class Meta:
        model = UserProfile
        fields = ['phone_number', 'profile_picture']
        widgets = {
            'phone_number': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': '+252XXXXXX or 063XXXXXX'
            }),
            'profile_picture': forms.FileInput(attrs={
                'accept': 'image/*',
                'class': 'w-full text-sm text-gray-700 dark:text-gray-300 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:bg-primary-500 file:text-white hover:file:bg-primary-600'
            }),
        }

    def clean_profile_picture(self):
        picture = self.cleaned_data.get('profile_picture')
        if picture and hasattr(picture, 'size') and picture.size > 5 * 1024 * 1024:
            raise forms.ValidationError('Image must be 5MB or smaller.')
        return picture
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Pre-fill fields from profile if available
        if self.instance and hasattr(self.instance, 'full_name'):
            self.fields['full_name'].initial = self.instance.full_name
        if self.instance and hasattr(self.instance, 'country'):
            self.fields['country'].initial = self.instance.country
        if self.instance and hasattr(self.instance, 'city'):
            self.fields['city'].initial = self.instance.city
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        # EmailField already validates format, but we add additional checks
        if not email:
            raise forms.ValidationError('Email is required.')
        
        # Check if email is already used by another user
        if User.objects.filter(email__iexact=email).exclude(id=self.user.id).exists():
            raise forms.ValidationError('This email already exists.')
        
        return email
    
    def save(self, commit=True):
        profile = super().save(commit=False)
        
        # Save the additional fields to profile
        profile.full_name = self.cleaned_data.get('full_name')
        profile.country = self.cleaned_data.get('country')
        profile.city = self.cleaned_data.get('city')
        
        if commit:
            profile.save()
        return profile


class DeveloperUserCreationForm(forms.Form):
    """
    Form for developers to create users (initial password = username+123) and role selection
    """
    ROLE_CHOICES = [
        ('', 'Select Role'),
        ('staff', 'Staff'),
        ('admin', 'Admin'),
    ]
    
    username = forms.CharField(
        required=True,
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'Enter username (e.g., john)'
        })
    )
    
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        required=True,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
        })
    )
    
    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(f'The username "{username}" is already taken. Please choose a different name.')
        return username
    
    def save(self):
        username = self.cleaned_data.get('username')
        role = self.cleaned_data.get('role')

        # Username is kept as entered; the initial password is username+123
        password = f"{username}123"

        # Create user
        user = User.objects.create_user(
            username=username,
            password=password,
            is_staff=(role == 'staff'),
            is_superuser=(role == 'admin'),
            is_active=True
        )
        # The default password must be replaced on first login
        UserProfile.objects.update_or_create(user=user, defaults={'must_change_password': True})

        return user, password


class CourseMaterialForm(forms.ModelForm):
    """
    Form for creating/editing course materials
    """
    class Meta:
        model = CourseMaterial
        fields = ['title', 'description', 'file', 'file_url', 'material_type', 'order']
        exclude = ['module', 'lesson']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'Material Title',
                **TITLE_CASE_ATTRS,
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'rows': 3,
                'placeholder': 'Optional description'
            }),
            'file': forms.FileInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'file_url': forms.URLInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
                'placeholder': 'https://example.com/document.pdf (optional)'
            }),
            'material_type': forms.Select(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'
            }),
        }

    def clean_title(self):
        return capitalize_words(self.cleaned_data['title'])

    def clean(self):
        """Ensure either file or file_url is provided, not both"""
        cleaned_data = super().clean()
        file = cleaned_data.get('file')
        file_url = cleaned_data.get('file_url')

        if not file and not file_url:
            raise forms.ValidationError('Please either upload a file or provide a file URL.')
        if file and file_url:
            raise forms.ValidationError('Please provide either a file upload OR a file URL, not both.')

        return cleaned_data


class CourseEvaluationForm(forms.ModelForm):
    """
    End-of-Course Evaluation Survey - simplified and mandatory for certificate
    """
    # Dimension 1: Course Content
    material_clarity = forms.ChoiceField(
        choices=CourseEvaluation.CONTENT_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    learning_goals_achieved = forms.ChoiceField(
        choices=CourseEvaluation.GOAL_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    
    # Dimension 2: Teacher & Video Delivery
    instructor_effectiveness = forms.ChoiceField(
        choices=CourseEvaluation.TEACHER_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    video_audio_quality = forms.ChoiceField(
        choices=CourseEvaluation.VIDEO_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    pricing_value = forms.ChoiceField(
        choices=CourseEvaluation.PRICING_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    
    # Dimension 3: Platform & User Experience
    platform_experience = forms.ChoiceField(
        choices=CourseEvaluation.PLATFORM_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    
    # Dimension 4: Overall Satisfaction
    recommend_rating = forms.ChoiceField(
        choices=CourseEvaluation.RECOMMEND_CHOICES,
        required=True,
        widget=forms.RadioSelect(attrs={'class': 'mr-2'})
    )
    
    # Open-ended feedback
    what_liked_most = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'rows': 3,
            'placeholder': 'What did you like MOST about this course?'
        })
    )
    what_to_improve = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'rows': 3,
            'placeholder': 'What is ONE thing we can improve to make this course better?'
        })
    )
    
    # Certificate
    certificate_name = forms.CharField(
        required=True,
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'Enter your full name as it should appear on the certificate'
        })
    )
    
    class Meta:
        model = CourseEvaluation
        fields = [
            'material_clarity', 'learning_goals_achieved',
            'instructor_effectiveness', 'video_audio_quality', 'pricing_value',
            'platform_experience',
            'recommend_rating',
            'what_liked_most', 'what_to_improve',
            'certificate_name'
        ]


class ExpenseForm(forms.ModelForm):
    """Daily expense entry"""
    INPUT_CLASS = 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'

    class Meta:
        model = Expense
        fields = ['name', 'date', 'amount']
        labels = {'name': 'Expense name', 'date': 'Date', 'amount': 'Amount ($)'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Internet bill, Office supplies, Transport'}),
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': '0.00', 'inputmode': 'decimal'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate().isoformat()
        for field in self.fields.values():
            field.widget.attrs['class'] = self.INPUT_CLASS
        self.fields['date'].widget.attrs['max'] = today

    def clean_name(self):
        name = (self.cleaned_data.get('name') or '').strip()
        if not name:
            raise forms.ValidationError('Please enter the expense name.')
        return name

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount is None or amount <= 0:
            raise forms.ValidationError('The amount must be greater than zero.')
        return amount

    def clean_date(self):
        date = self.cleaned_data.get('date')
        if date and date > timezone.localdate():
            raise forms.ValidationError('The date cannot be in the future.')
        return date


class ChangePasswordForm(forms.Form):
    """
    Change password (used for the forced first-login change from the default username+123)
    """
    INPUT_CLASS = 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all'

    current_password = forms.CharField(
        label='Current password',
        widget=forms.PasswordInput(attrs={'class': INPUT_CLASS, 'autocomplete': 'current-password', 'autofocus': True}),
    )
    new_password = forms.CharField(
        label='New password',
        widget=forms.PasswordInput(attrs={'class': INPUT_CLASS, 'autocomplete': 'new-password'}),
    )
    confirm_password = forms.CharField(
        label='Confirm new password',
        widget=forms.PasswordInput(attrs={'class': INPUT_CLASS, 'autocomplete': 'new-password'}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        current = self.cleaned_data.get('current_password')
        if not self.user.check_password(current):
            raise forms.ValidationError('Your current password is incorrect.')
        return current

    def clean_new_password(self):
        from django.contrib.auth.password_validation import validate_password
        from .models import is_default_password
        new = self.cleaned_data.get('new_password')
        if is_default_password(self.user, new):
            raise forms.ValidationError('You cannot use the default password. Please choose a new one.')
        validate_password(new, self.user)
        return new

    def clean(self):
        cleaned_data = super().clean()
        new, confirm, current = cleaned_data.get('new_password'), cleaned_data.get('confirm_password'), cleaned_data.get('current_password')
        if new and confirm and new != confirm:
            self.add_error('confirm_password', 'The two passwords do not match.')
        if new and current and new == current:
            self.add_error('new_password', 'Your new password must be different from your current password.')
        return cleaned_data

    def save(self):
        self.user.set_password(self.cleaned_data['new_password'])
        self.user.save()
        UserProfile.objects.update_or_create(user=self.user, defaults={'must_change_password': False})
        return self.user


class ForgotPasswordForm(forms.Form):
    """
    Form for forgot password - user enters email
    """
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'your@email.com'
        })
    )


class ResetPasswordForm(forms.Form):
    """
    Form for resetting password with OTP
    """
    otp_code = forms.CharField(
        required=True,
        max_length=6,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'Enter 6-digit code'
        })
    )
    
    new_password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'New password'
        })
    )
    
    confirm_password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'w-full px-4 py-3 rounded-xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent transition-all',
            'placeholder': 'Confirm new password'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')
        
        if new_password and confirm_password:
            if new_password != confirm_password:
                raise forms.ValidationError('Passwords do not match.')
        
        return cleaned_data