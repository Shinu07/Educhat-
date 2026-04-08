import json
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Q, Count
from .models import conversation, Message
from accounts.models import User
from academics.models import StudentProfile, TeacherProfile
from subjects.models import Subject


@login_required
def home(request):
    """Chat home — role-dependent display."""
    user = request.user

    if user.is_student:
        # Students see all teachers for their enrolled subjects (teachers are common)
        subjects_with_teachers = []
        try:
            student_profile = user.student_profile
            for subject in student_profile.subjects.all():
                teacher_profiles = subject.teacher_profiles.select_related('user').all()
                subjects_with_teachers.append({
                    'subject': subject,
                    'teacher_profiles': teacher_profiles,
                })
        except StudentProfile.DoesNotExist:
            pass
        return render(request, 'chat/home.html', {
            'subjects_with_teachers': subjects_with_teachers,
            'is_student': True,
        })

    elif user.is_teacher:
        # Teachers see all their conversations
        conversations = conversation.objects.filter(
            teacher=user
        ).annotate(
            unread_count=Count(
                'messages',
                filter=Q(messages__is_read=False) & ~Q(messages__sender=user)
            )
        ).select_related('student', 'Subject').order_by('-created_at')
        return render(request, 'chat/home.html', {
            'conversations': conversations,
            'is_teacher': True,
        })

    elif user.is_admin_role:
        # Admin sees all conversations
        conversations = conversation.objects.all().select_related(
            'teacher', 'student', 'Subject'
        ).order_by('-created_at')
        return render(request, 'chat/home.html', {
            'conversations': conversations,
            'is_admin': True,
        })

    return redirect('accounts:redirect_user')


@login_required
def subject_teachers(request, subject_id):
    """Student selects a subject → see list of teachers for that subject."""
    if not request.user.is_student:
        return redirect('chat:home')

    subject = get_object_or_404(Subject, id=subject_id)
    teacher_profiles = subject.teacher_profiles.select_related('user').all()

    return render(request, 'chat/subject_teachers.html', {
        'subject': subject,
        'teacher_profiles': teacher_profiles,
    })


@login_required
def start_conversation(request, user_id, subject_id):
    """Create or get a conversation between current user and target user for a subject."""
    user = request.user
    other_user = get_object_or_404(User, id=user_id)
    subject = get_object_or_404(Subject, id=subject_id)

    if user.is_student:
        student = user
        teacher = other_user
    elif user.is_teacher:
        teacher = user
        student = other_user
    else:
        return redirect('chat:home')

    convo, created = conversation.objects.get_or_create(
        student=student,
        teacher=teacher,
        Subject=subject,
    )

    return redirect('chat:room', conversation_id=convo.id)


@login_required
def room(request, conversation_id):
    """Chat room with WebSocket support."""
    user = request.user
    convo = get_object_or_404(conversation, id=conversation_id)

    # Security: only participants or admin
    allowed_ids = [convo.teacher_id, convo.student_id]
    if user.id not in allowed_ids and not user.is_admin_role:
        return render(request, '403.html', status=403)

    # Mark unread messages as read
    convo.messages.filter(is_read=False).exclude(sender=user).update(is_read=True)

    chat_messages = convo.messages.all().select_related('sender').order_by('timestamp')

    # Determine the other participant
    other_user = convo.student if user == convo.teacher else convo.teacher

    return render(request, 'chat/room.html', {
        'convo': convo,
        'chat_messages': chat_messages,
        'other_user': other_user,
        'current_user': user,
    })


@login_required
def admin_chat_view(request):
    """Admin view — list all conversations."""
    if not request.user.is_admin_role:
        return redirect('accounts:redirect_user')

    conversations = conversation.objects.all().select_related(
        'teacher', 'student', 'Subject'
    ).order_by('-created_at')

    return render(request, 'chat/chat_view.html', {
        'conversations': conversations,
    })
