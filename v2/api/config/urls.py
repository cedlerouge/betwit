from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("api/health/", views.health),
    path("api/legal/", views.legal),
    path("admin/login/", views.admin_login),
    path("admin/", admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/", include("circles.urls")),
    path("api/", include("bets.urls")),
]
