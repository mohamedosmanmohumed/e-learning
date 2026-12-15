"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static

from demo import views as demo_views

handler404 = 'demo.views.page_not_found'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('demo.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Catch-all LAST: any URL that matched nothing above gets the friendly 404 page.
# This makes the custom page show even while DEBUG is on (where Django would
# normally show the yellow technical "Page not found" debug screen).
urlpatterns += [re_path(r'^', demo_views.page_not_found)]
