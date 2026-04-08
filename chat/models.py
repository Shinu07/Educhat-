from django.db import models
from accounts.models import User
from subjects.models import Subject

# Create your models here.


class conversation(models.Model):
    teacher = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="teacher_conversations")
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="student_conversations")
    Subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    is_blocked_by_teacher = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class Message(models.Model):
    conversation = models.ForeignKey(conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)
