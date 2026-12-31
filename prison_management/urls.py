from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('django-admin/', admin.site.urls),          # Django's built-in admin (for testing data)
    path('', include('core.urls')),                   # dashboard
    path('', include('accounts.urls')),               # login / logout
    path('prisoners/', include('prisoners.urls')),
    path('visits/', include('visits.urls')),
    path('medical/', include('medical.urls')),
    path('complaints/', include('complaints.urls')),
    path('duties/', include('duties.urls')),
]

# While developing, Django serves uploaded photos from MEDIA_ROOT itself.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = 'core.views.permission_denied'
