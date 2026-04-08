from chat.models import Message
from django.db.models import Q


def unread_messages_count(request):
    """Provide unread chat and broadcast counts for the current user."""
    if not request.user.is_authenticated:
        return {'unread_messages_count': 0, 'unread_broadcasts_count': 0}

    user = request.user

    # Unread chat messages
    chat_count = Message.objects.filter(
        Q(conversation__teacher=user) | Q(conversation__student=user),
        is_read=False,
    ).exclude(sender=user).count()

    # Unread broadcasts (students only, scoped by batch on broadcast)
    broadcast_count = 0
    if user.is_student and user.batch:
        try:
            from academics.models import BroadcastMessage, BroadcastReadStatus
            student_profile = user.student_profile
            broadcast_qs = BroadcastMessage.objects.filter(
                subject__in=student_profile.subjects.all(),
                batch=user.batch
            )
            total_broadcasts = broadcast_qs.count()
            read_broadcasts = BroadcastReadStatus.objects.filter(
                student=user,
                broadcast__in=broadcast_qs
            ).count()
            broadcast_count = total_broadcasts - read_broadcasts
        except Exception:
            pass

    return {
        'unread_messages_count': chat_count,
        'unread_broadcasts_count': broadcast_count,
    }
