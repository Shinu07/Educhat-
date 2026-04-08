from django.db import models
from accounts.models import User, Batch
from subjects.models import Subject


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    subjects = models.ManyToManyField(Subject, related_name='students', blank=True)

    def __str__(self):
        return self.user.username


class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='teacher_profile')
    employee_id = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    subjects = models.ManyToManyField(Subject, related_name='teacher_profiles', blank=True)

    def save(self, *args, **kwargs):
        if not self.employee_id:
            # Auto-generate: EMP0001, EMP0002, ...
            last = TeacherProfile.objects.order_by('-id').first()
            next_num = (last.id + 1) if last else 1
            self.employee_id = f"EMP{next_num:04d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} ({self.employee_id})"


class StudyMaterial(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    uploaded_by = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, null=True, blank=True, related_name='materials')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='materials/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Assignment(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    teacher = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    due_date = models.DateTimeField()

    def __str__(self):
        return self.title


class Mark(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    test_name = models.CharField(max_length=100)
    marks_obtained = models.FloatField()
    total_marks = models.FloatField()
    weightage = models.FloatField(default=1.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['student', 'subject', 'test_name']

    def __str__(self):
        return f"{self.student.user.username} - {self.test_name} ({self.marks_obtained}/{self.total_marks})"

    @property
    def percentage(self):
        if self.total_marks > 0:
            return (self.marks_obtained / self.total_marks) * 100
        return 0.0


class BroadcastMessage(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    sender = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, null=True, blank=True, related_name='broadcasts')
    title = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.subject.name}"


class BroadcastReadStatus(models.Model):
    broadcast = models.ForeignKey(BroadcastMessage, on_delete=models.CASCADE, related_name='read_statuses')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='read_broadcasts')
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['broadcast', 'student']
