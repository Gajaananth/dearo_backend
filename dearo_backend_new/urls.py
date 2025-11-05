from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse

# Simple homepage view
def home(request):
    return HttpResponse("Hello, Dearo App is running!")

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),  # your API URLs
    path('', home),  # root URL
]

# Serve media files in development
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
