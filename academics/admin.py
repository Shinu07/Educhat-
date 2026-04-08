from django.contrib import admin
from .models import StudentProfile, TeacherProfile, StudyMaterial, Assignment, Mark, BroadcastMessage

admin.site.register(StudentProfile)
admin.site.register(TeacherProfile)
admin.site.register(StudyMaterial)
admin.site.register(Assignment)
admin.site.register(Mark)
admin.site.register(BroadcastMessage)