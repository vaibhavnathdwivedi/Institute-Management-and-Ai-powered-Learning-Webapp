from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from school_mgmt import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("schools/", include("schools.urls")),
    path("assessment/", include("assessment.urls")),
    path("practicehub/", include("practicehub.urls")),
    path("competitionhub/", include("competitionhub.urls")),
    path("forum/", include("forum.urls")),
    path("api/notifications/", include("notifications.urls")),
    path("", views.homepage, name="homepage"),
    
    # Favicon
    path('favicon.ico', views.favicon, name='favicon'),
    path('favicon.ico/', views.favicon),  # Handle with or without trailing slash
    
    # PWA pieces exposed at the web root
    path("manifest.json", views.pwa_manifest, name="pwa-manifest"),
    path("serviceworker.js", views.service_worker, name="pwa-service-worker"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
