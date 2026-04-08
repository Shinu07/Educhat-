from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import LoginForm, UserRegistrationForm, ProfileUpdateForm
from .models import User, Batch
from academics.models import StudentProfile
from chat.models import Message
from django.utils import timezone

# --- Authentication Views ---


def root_redirect_view(request):
    return redirect("accounts:login")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:redirect_user")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_approved:
                return render(request, "accounts/approval_pending.html", {"pending_user": user})
            if user.is_blocked:
                return render(request, "accounts/account_blocked.html", {"blocked_user": user})
            login(request, user)
            return redirect("accounts:redirect_user")
    else:
        form = LoginForm()
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("accounts:login")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:redirect_user")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registration successful. Await admin approval before logging in.")
            return redirect("accounts:login")
    else:
        form = UserRegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


@login_required
def redirect_user(request):
    user = request.user
    if user.is_blocked:
        logout(request)
        return render(request, "accounts/account_blocked.html", {"blocked_user": user})

    if user.role == "admin":
        return redirect("accounts:admin_dashboard")
    elif user.role == "teacher":
        return redirect("accounts:teacher_dashboard")
    elif user.role == "student":
        return redirect("accounts:student_dashboard")
    else:
        return redirect("accounts:login")


# --- Dashboard Views ---


@login_required
def admin_dashboard(request):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    total_students = User.objects.filter(role="student").count()
    total_teachers = User.objects.filter(role="teacher").count()
    blocked_users = User.objects.filter(is_blocked=True).count()

    # Calculate active users today
    today = timezone.now().date()
    active_users_today = User.objects.filter(last_login__date=today).count()

    pending_users = User.objects.filter(is_approved=False).exclude(is_superuser=True)

    context = {
        "total_students": total_students,
        "total_teachers": total_teachers,
        "blocked_users": blocked_users,
        "active_users_today": active_users_today,
        "pending_users": pending_users,
    }
    return render(request, "accounts/admin_dashboard.html", context)


@login_required
def teacher_dashboard(request):
    if not request.user.is_teacher:
        return redirect("accounts:redirect_user")

    context = {}
    try:
        # Check if user has a teacher profile
        if hasattr(request.user, "teacher_profile"):
            teacher_profile = request.user.teacher_profile
            # Active students: unique students enrolled in teacher's subjects
            active_students_count = (
                StudentProfile.objects.filter(
                    subjects__in=teacher_profile.subjects.all()
                )
                .distinct()
                .count()
            )
        else:
            active_students_count = 0

        # Recent message sender
        recent_msg = (
            Message.objects.filter(conversation__teacher=request.user)
            .exclude(sender=request.user)
            .order_by("-timestamp")
            .first()
        )

        recent_sender = (
            recent_msg.sender.get_full_name() or recent_msg.sender.username
            if recent_msg
            else "No messages"
        )

        context = {
            "active_students_count": active_students_count,
            "recent_sender": recent_sender,
        }
    except Exception as e:
        # Fallback for any errors
        context = {
            "active_students_count": 0,
            "recent_sender": "Error loading data",
        }
        print(f"Error in teacher dashboard: {e}")

    return render(request, "accounts/teacher_dashboard.html", context)


@login_required
def student_dashboard(request):
    if not request.user.is_student:
        return redirect("accounts:redirect_user")
    return render(request, "accounts/student_dashboard.html")


# --- User Management Views ---


@login_required
def profile_settings(request):
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile_settings")
    else:
        form = ProfileUpdateForm(instance=request.user)
    context = {"form": form}

    # Add role-specific profile data
    if request.user.is_teacher and hasattr(request.user, "teacher_profile"):
        context["teacher_profile"] = request.user.teacher_profile
    elif request.user.is_student and hasattr(request.user, "student_profile"):
        context["student_profile"] = request.user.student_profile

    return render(request, "accounts/profile_settings.html", context)


@login_required
def admin_user_management(request):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    pending_users = User.objects.filter(is_approved=False).exclude(is_superuser=True)
    teachers = User.objects.filter(role="teacher", is_approved=True).exclude(
        is_superuser=True
    )
    students = User.objects.filter(role="student", is_approved=True).exclude(
        is_superuser=True
    )

    return render(
        request,
        "accounts/admin_user_management.html",
        {"pending_users": pending_users, "teachers": teachers, "students": students},
    )


@login_required
def approve_user(request, user_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    user = get_object_or_404(User, id=user_id)
    user.is_approved = True
    user.save()
    messages.success(request, f"User {user.username} approved.")
    return redirect("accounts:admin_user_management")


@login_required
def toggle_block_user(request, user_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    user_to_toggle = get_object_or_404(User, id=user_id)
    # Prevent blocking self
    if user_to_toggle == request.user:
        messages.error(request, "You cannot block yourself.")
        return redirect("accounts:admin_user_management")

    user_to_toggle.is_blocked = not user_to_toggle.is_blocked
    user_to_toggle.save()
    status = "blocked" if user_to_toggle.is_blocked else "unblocked"
    messages.success(request, f"User {user_to_toggle.username} has been {status}.")

    # Redirect back to the list
    return redirect("accounts:admin_user_management")


@login_required
def delete_user(request, user_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    user_to_delete = get_object_or_404(User, id=user_id)
    if user_to_delete == request.user:
        messages.error(request, "You cannot delete yourself.")
    else:
        user_to_delete.delete()
        messages.success(request, "User deleted.")

    return redirect("accounts:admin_user_management")


# --- Batch Management Views ---


@login_required
def batch_list(request):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    batches = Batch.objects.all().order_by('-created_at')

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        if name:
            batch = Batch.objects.create(name=name)
            messages.success(request, f"Batch '{batch.name}' created with code {batch.code}.")
        else:
            messages.error(request, "Batch name is required.")
        return redirect("accounts:batch_list")

    return render(request, "accounts/batch_list.html", {"batches": batches})


@login_required
def batch_detail(request, batch_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    batch = get_object_or_404(Batch, id=batch_id)
    # Teachers are common to all batches
    all_teachers = User.objects.filter(role="teacher", is_approved=True).exclude(is_superuser=True)
    # Students in this batch
    batch_students = User.objects.filter(batch=batch, role="student", is_approved=True)
    # Students not in any batch (available to assign)
    unassigned_students = User.objects.filter(batch__isnull=True, role="student", is_approved=True)

    return render(request, "accounts/batch_detail.html", {
        "batch": batch,
        "all_teachers": all_teachers,
        "batch_students": batch_students,
        "unassigned_students": unassigned_students,
    })


@login_required
def batch_assign_user(request, batch_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    batch = get_object_or_404(Batch, id=batch_id)
    if request.method == "POST":
        user_ids = request.POST.getlist("user_ids")
        if user_ids:
            count = User.objects.filter(
                id__in=user_ids, role="student", is_approved=True, batch__isnull=True
            ).update(batch=batch)
            messages.success(request, f"{count} student(s) added to {batch.name}.")
        else:
            messages.error(request, "No students selected.")
    return redirect("accounts:batch_detail", batch_id=batch.id)


@login_required
def batch_remove_user(request, batch_id, user_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    batch = get_object_or_404(Batch, id=batch_id)
    target_user = get_object_or_404(User, id=user_id, batch=batch)
    target_user.batch = None
    target_user.save()
    messages.success(request, f"{target_user.username} removed from {batch.name}.")
    return redirect("accounts:batch_detail", batch_id=batch.id)


@login_required
def batch_toggle_active(request, batch_id):
    if not request.user.is_admin_role:
        return redirect("accounts:redirect_user")

    batch = get_object_or_404(Batch, id=batch_id)
    batch.is_active = not batch.is_active
    batch.save()
    status = "activated" if batch.is_active else "deactivated"
    messages.success(request, f"Batch '{batch.name}' {status}.")
    return redirect("accounts:batch_list")
