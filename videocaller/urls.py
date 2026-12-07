from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('call/<str:room_name>/', views.call_room, name="call_room"),
    path('api/turn-credentials/', views.turn_credentials, name='turn_credentials'),
    path('create/', views.create_meeting, name='create_meeting'),
    path('login/', auth_views.LoginView.as_view(template_name='videocaller/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.register, name='register'),
    path('schedule/', views.schedule_meeting, name='schedule_meeting'),
    path('calendar/', views.calendar_view, name='calendar_view'),
    path('join-with-id/', views.join_with_id, name='join_with_id'),
    path('delete/<int:meeting_id>/', views.delete_meeting, name='delete_meeting'),
]