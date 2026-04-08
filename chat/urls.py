from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.home, name='home'),
    path('subject/<int:subject_id>/', views.subject_teachers, name='subject_teachers'),
    path('start/<int:user_id>/<int:subject_id>/', views.start_conversation, name='start_conversation'),
    path('room/<int:conversation_id>/', views.room, name='room'),
    path('admin/list/', views.admin_chat_view, name='admin_chat_view'),
]
