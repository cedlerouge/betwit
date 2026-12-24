from django.urls import path

from . import views

urlpatterns = [
    path("circles/", views.CircleListView.as_view()),
    path("circles/<int:pk>/", views.CircleDetailView.as_view()),
    path("circles/<int:pk>/invite-code/", views.InviteCodeView.as_view()),
    path("circles/<int:pk>/members/<int:user_id>/", views.MemberView.as_view()),
    path("circles/<int:pk>/requests/", views.JoinRequestListView.as_view()),
    path("circles/<int:pk>/requests/<int:request_id>/", views.JoinRequestView.as_view()),
    path("invitations/<str:code>/", views.InvitationView.as_view()),
]
