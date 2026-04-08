from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('', views.root_redirect_view, name='root'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('redirect/', views.redirect_user, name='redirect_user'),
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('dashboard/student/', views.student_dashboard, name='student_dashboard'),
    path('profile/', views.profile_settings, name='profile_settings'),
    path('manage/users/', views.admin_user_management, name='admin_user_management'),
    path('manage/users/<int:user_id>/approve/', views.approve_user, name='approve_user'),
    path('manage/users/<int:user_id>/toggle-block/', views.toggle_block_user, name='toggle_block_user'),
    path('manage/users/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    path('manage/batches/', views.batch_list, name='batch_list'),
    path('manage/batches/<int:batch_id>/', views.batch_detail, name='batch_detail'),
    path('manage/batches/<int:batch_id>/assign/', views.batch_assign_user, name='batch_assign_user'),
    path('manage/batches/<int:batch_id>/remove/<int:user_id>/', views.batch_remove_user, name='batch_remove_user'),
    path('manage/batches/<int:batch_id>/toggle/', views.batch_toggle_active, name='batch_toggle_active'),
]
