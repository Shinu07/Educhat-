from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Subject
from accounts.models import User
from academics.models import StudentProfile, TeacherProfile


@login_required
def subject_list(request):
    if not request.user.is_admin_role:
        return redirect('accounts:redirect_user')
    subjects = Subject.objects.all().order_by('name')
    return render(request, 'subjects/subject_list.html', {'subjects': subjects})


@login_required
def subject_create(request):
    if not request.user.is_admin_role:
        return redirect('accounts:redirect_user')
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip()
        if name and code:
            if Subject.objects.filter(code=code).exists():
                messages.error(request, f"Subject code '{code}' already exists.")
            else:
                Subject.objects.create(name=name, code=code)
                messages.success(request, f"Subject '{name}' created.")
        else:
            messages.error(request, "Name and code are required.")
        return redirect('subjects:subject_list')
    return render(request, 'subjects/subject_list.html', {'subjects': Subject.objects.all()})


@login_required
def subject_delete(request, subject_id):
    if not request.user.is_admin_role:
        return redirect('accounts:redirect_user')
    subject = get_object_or_404(Subject, id=subject_id)
    subject.delete()
    messages.success(request, f"Subject '{subject.name}' deleted.")
    return redirect('subjects:subject_list')


@login_required
def assign_subject(request):
    """Admin assigns a subject to a teacher or student profile."""
    if not request.user.is_admin_role:
        return redirect('accounts:redirect_user')

    subjects = Subject.objects.all().order_by('name')
    teachers = User.objects.filter(role='teacher', is_approved=True)
    students = User.objects.filter(role='student', is_approved=True)

    if request.method == 'POST':
        subject_id = request.POST.get('subject_id')
        user_id = request.POST.get('user_id')
        subject = get_object_or_404(Subject, id=subject_id)
        target_user = get_object_or_404(User, id=user_id)

        if target_user.is_teacher:
            profile, _ = TeacherProfile.objects.get_or_create(user=target_user)
            profile.subjects.add(subject)
            messages.success(request, f"Subject '{subject.name}' assigned to teacher {target_user.username}.")
        elif target_user.is_student:
            profile, _ = StudentProfile.objects.get_or_create(user=target_user)
            profile.subjects.add(subject)
            messages.success(request, f"Subject '{subject.name}' assigned to student {target_user.username}.")
        else:
            messages.error(request, "Invalid user role.")

        return redirect('subjects:assign_subject')

    return render(request, 'subjects/assign_subject.html', {
        'subjects': subjects,
        'teachers': teachers,
        'students': students,
    })


@login_required
def remove_subject_from_user(request, user_id, subject_id):
    """Admin removes a subject from a teacher or student profile."""
    if not request.user.is_admin_role:
        return redirect('accounts:redirect_user')

    target_user = get_object_or_404(User, id=user_id)
    subject = get_object_or_404(Subject, id=subject_id)

    if target_user.is_teacher and hasattr(target_user, 'teacher_profile'):
        target_user.teacher_profile.subjects.remove(subject)
        messages.success(request, f"Subject removed from {target_user.username}.")
    elif target_user.is_student and hasattr(target_user, 'student_profile'):
        target_user.student_profile.subjects.remove(subject)
        messages.success(request, f"Subject removed from {target_user.username}.")

    return redirect('subjects:assign_subject')
