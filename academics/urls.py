from django.urls import path
from . import views

app_name = 'academics'

urlpatterns = [
    path('materials/manage/', views.teacher_manage_materials, name='teacher_manage_materials'),
    path('materials/student/', views.student_materials_view, name='student_materials_view'),
    path('marks/manage/', views.teacher_manage_marks, name='teacher_manage_marks'),
    path('marks/my-summary/', views.student_marks_summary, name='student_marks_summary'),
    path('broadcast/', views.broadcast_message, name='broadcast_message'),
    path('broadcast/student/', views.student_broadcast_list, name='student_broadcast_list'),
]
