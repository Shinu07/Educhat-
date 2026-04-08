from django.urls import path
from . import views

app_name = 'subjects'

urlpatterns = [
    path('', views.subject_list, name='subject_list'),
    path('create/', views.subject_create, name='subject_create'),
    path('<int:subject_id>/delete/', views.subject_delete, name='subject_delete'),
    path('assign/', views.assign_subject, name='assign_subject'),
    path('remove/<int:user_id>/<int:subject_id>/', views.remove_subject_from_user, name='remove_subject_from_user'),
]
