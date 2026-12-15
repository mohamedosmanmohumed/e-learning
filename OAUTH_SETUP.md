# OAuth Social Login Setup Guide

To make the Google and GitHub social login buttons fully functional, you need to configure OAuth applications in both Google Cloud Console and GitHub Developer Settings.

## Google OAuth Setup

### 1. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable Google+ API (if not already enabled)

### 2. Create OAuth 2.0 Credentials

1. Navigate to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth client ID**
3. Configure the consent screen if prompted:
   - Application type: Web application
   - App name: Your E-Learning Platform
   - User support email: your-email@example.com
4. For the OAuth client ID:
   - Application type: Web application
   - Name: E-Learning Platform
   - Authorized redirect URIs:
     - `http://127.0.0.1:8000/accounts/google/login/callback/` (for development)
     - `http://localhost:8000/accounts/google/login/callback/` (for development)
     - `https://yourdomain.com/accounts/google/login/callback/` (for production)

### 3. Get Your Credentials

After creating the OAuth client, you'll receive:
- **Client ID**: Copy this
- **Client Secret**: Copy this (you can only see this once, so save it!)

## GitHub OAuth Setup

### 1. Create GitHub OAuth App

1. Go to [GitHub Developer Settings](https://github.com/settings/developers)
2. Click **New OAuth App**
3. Fill in the application details:
   - Application name: E-Learning Platform
   - Homepage URL: `http://127.0.0.1:8000` (development) or your production URL
   - Application description: E-Learning Platform
   - Authorization callback URL: `http://127.0.0.1:8000/accounts/github/login/callback/` (development) or `https://yourdomain.com/accounts/github/login/callback/` (production)

### 2. Get Your Credentials

After creating the OAuth app, you'll receive:
- **Client ID**: Copy this
- **Client Secret**: Click "Generate a new client secret" and copy it

## Configure Django Settings

Add the following to your `core/settings.py` file (replace with your actual credentials):

```python
# Google OAuth
SOCIAL_AUTH_GOOGLE_OAUTH2_KEY = 'your-google-client-id'
SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET = 'your-google-client-secret'

# GitHub OAuth
SOCIAL_AUTH_GITHUB_KEY = 'your-github-client-id'
SOCIAL_AUTH_GITHUB_SECRET = 'your-github-client-secret'
```

Or add them as environment variables for better security:

```bash
# In your .env file or environment
GOOGLE_OAUTH2_KEY=your-google-client-id
GOOGLE_OAUTH2_SECRET=your-google-client-secret
GITHUB_KEY=your-github-client-id
GITHUB_SECRET=your-github-client-secret
```

Then update settings.py to read from environment:

```python
import os

SOCIAL_AUTH_GOOGLE_OAUTH2_KEY = os.environ.get('GOOGLE_OAUTH2_KEY')
SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET = os.environ.get('GOOGLE_OAUTH2_SECRET')
SOCIAL_AUTH_GITHUB_KEY = os.environ.get('GITHUB_KEY')
SOCIAL_AUTH_GITHUB_SECRET = os.environ.get('GITHUB_SECRET')
```

## Configure Django Admin

1. Run the development server: `python manage.py runserver`
2. Create a superuser: `python manage.py createsuperuser`
3. Go to `http://127.0.0.1:8000/admin/`
4. Navigate to **Sites** and change the default site to:
   - Domain: `127.0.0.1:8000` (development) or your production domain
   - Name: Your E-Learning Platform
5. Navigate to **Social Applications** and add:
   - **For Google**:
     - Provider: Google
     - Name: Google
     - Client ID: Your Google Client ID
     - Secret Key: Your Google Client Secret
     - Sites: Select your site
   - **For GitHub**:
     - Provider: GitHub
     - Name: GitHub
     - Client ID: Your GitHub Client ID
     - Secret Key: Your GitHub Client Secret
     - Sites: Select your site

## Test the Social Login

1. Restart your development server
2. Go to `http://127.0.0.1:8000/login/`
3. Click the Google or GitHub button
4. You should be redirected to the OAuth provider's login page
5. After authentication, you'll be redirected back to your application
6. A new user account will be created automatically with your social account details

## Important Notes

- **Development vs Production**: Update the redirect URLs when deploying to production
- **Security**: Never commit your OAuth secrets to version control. Use environment variables.
- **HTTPS**: Most OAuth providers require HTTPS for production applications
- **User Experience**: The first time a user logs in with a social account, they'll need to complete their profile if required fields are missing

## Troubleshooting

### "Invalid redirect_uri" Error
- Make sure the redirect URI in your OAuth app settings exactly matches what Django is using
- Check for trailing slashes and http vs https

### "No matching social application found" Error
- Make sure you've added the social application in Django admin
- Verify the site is correctly configured

### Email Not Being Captured
- Make sure you have the correct scopes configured in settings.py
- For Google: `'profile', 'email'`
- For GitHub: `'user:email'`

## Production Deployment

For production deployment:

1. Use environment variables for all sensitive credentials
2. Update redirect URIs to use HTTPS
3. Configure ALLOWED_HOSTS in settings.py
4. Set DEBUG = False
5. Use a production-ready WSGI server (like Gunicorn)
6. Consider using a secrets manager like AWS Secrets Manager or Azure Key Vault