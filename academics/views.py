# academics/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import StudyMaterial, Mark, StudentProfile, BroadcastMessage, BroadcastReadStatus
from subjects.models import Subject
from accounts.models import User, Batch

# --- Materials ---
@login_required
def teacher_manage_materials(request):
    if not request.user.is_teacher:
        return redirect('accounts:redirect_user')

    teacher = request.user.teacher_profile
    subjects = teacher.subjects.all()
    batches = Batch.objects.filter(is_active=True)
    materials = StudyMaterial.objects.filter(uploaded_by=teacher).select_related('batch').order_by('-uploaded_at')

    if request.method == "POST":
        subject_id = request.POST.get('subject')
        batch_id = request.POST.get('batch')
        title = request.POST.get('title')
        desc = request.POST.get('description')
        file = request.FILES.get('file')

        if subject_id and batch_id and title and file:
            sub = get_object_or_404(Subject, id=subject_id)
            batch = get_object_or_404(Batch, id=batch_id)
            StudyMaterial.objects.create(
                subject=sub, uploaded_by=teacher, batch=batch,
                title=title, description=desc, file=file
            )
            messages.success(request, f"Material uploaded for {batch.name}.")
            return redirect('academics:teacher_manage_materials')
        else:
            messages.error(request, "All fields including batch are required.")

    return render(request, 'academics/materials_manage.html', {
        'subjects': subjects, 'materials': materials, 'batches': batches
    })

@login_required
def student_materials_view(request):
    if not request.user.is_student:
        return redirect('accounts:redirect_user')

    student = request.user.student_profile
    # Students see materials for their subjects AND their batch
    materials = StudyMaterial.objects.filter(
        subject__in=student.subjects.all(),
        batch=request.user.batch
    ).order_by('-uploaded_at')
    return render(request, 'academics/materials_student.html', {'materials': materials})

# --- Marks ---
@login_required
def teacher_manage_marks(request):
    if not request.user.is_teacher:
        return redirect('accounts:redirect_user')

    teacher = request.user.teacher_profile
    subjects = teacher.subjects.all()
    batches = Batch.objects.filter(is_active=True)
    selected_subject = None
    selected_batch = None
    students = []
    existing_marks = {}
    total_marks_for_test = ''
    weightage_for_test = ''
    selected_test_name = request.GET.get('test_name', '')

    if 'subject' in request.GET and 'batch' in request.GET:
        sub_id = request.GET.get('subject')
        batch_id = request.GET.get('batch')
        if sub_id and batch_id:
            selected_subject = get_object_or_404(Subject, id=sub_id)
            selected_batch = get_object_or_404(Batch, id=batch_id)
            # Verify teacher teaches this subject
            if selected_subject in subjects:
                # Only students in the selected batch
                students = selected_subject.students.filter(user__batch=selected_batch)

                # If a test name is provided in GET (for editing), fetch existing marks
                if selected_test_name:
                    marks_qs = Mark.objects.filter(subject=selected_subject, test_name=selected_test_name)
                    for m in marks_qs:
                        existing_marks[m.student.id] = m

                    # Get total marks and weightage from first mark for pre-filling
                    if marks_qs.exists():
                        first_mark = marks_qs.first()
                        total_marks_for_test = first_mark.total_marks
                        weightage_for_test = first_mark.weightage

    if request.method == "POST" and selected_subject:
        test_name = request.POST.get('test_name')
        total = float(request.POST.get('total_marks', 0))
        weight = float(request.POST.get('weightage', 1.0))

        if total <= 0:
            messages.error(request, "Total marks must be greater than 0.")
        else:
            saved_count = 0
            for student in students:
                score_str = request.POST.get(f'marks_{student.id}')
                if score_str:
                    try:
                        score = float(score_str)
                        if score < 0 or score > total:
                            messages.warning(request, f"Invalid score for {student.user.username}: {score}. Skipped.")
                            continue

                        # Update or Create
                        Mark.objects.update_or_create(
                            student=student,
                            subject=selected_subject,
                            test_name=test_name,
                            defaults={
                                'marks_obtained': score,
                                'total_marks': total,
                                'weightage': weight
                            }
                        )
                        saved_count += 1
                    except ValueError:
                        continue

            if saved_count > 0:
                messages.success(request, f"Marks recorded for {saved_count} students.")
            else:
                messages.info(request, "No valid marks were entered.")

        return redirect(f"{request.path}?subject={selected_subject.id}&batch={selected_batch.id}&test_name={test_name}")

    # Build students_with_marks list for easy template access
    students_with_marks = []
    for student in students:
        students_with_marks.append({
            'profile': student,
            'mark': existing_marks.get(student.id),
        })

    return render(request, 'academics/mark_manage.html', {
        'subjects': subjects,
        'batches': batches,
        'selected_subject': selected_subject,
        'selected_batch': selected_batch,
        'students_with_marks': students_with_marks,
        'selected_test_name': selected_test_name,
        'total_marks_for_test': total_marks_for_test,
        'weightage_for_test': weightage_for_test
    })

@login_required
def student_marks_summary(request):
    if not request.user.is_student:
        return redirect('accounts:redirect_user')

    student = request.user.student_profile
    marks = Mark.objects.filter(student=student).select_related('subject').order_by('subject__name', 'test_name')

    # Calculate summary per subject
    subject_summary = {}
    overall_total_obtained = 0
    overall_total_max = 0

    for mark in marks:
        sub_name = mark.subject.name
        if sub_name not in subject_summary:
            subject_summary[sub_name] = {
                'total_obtained': 0,
                'total_max': 0,
                'tests': []
            }

        subject_summary[sub_name]['total_obtained'] += mark.marks_obtained
        subject_summary[sub_name]['total_max'] += mark.total_marks
        subject_summary[sub_name]['tests'].append(mark)

        overall_total_obtained += mark.marks_obtained
        overall_total_max += mark.total_marks

    # Calculate percentages
    for sub in subject_summary.values():
        if sub['total_max'] > 0:
            sub['percentage'] = (sub['total_obtained'] / sub['total_max']) * 100
        else:
            sub['percentage'] = 0

    overall_percentage = 0
    if overall_total_max > 0:
        overall_percentage = (overall_total_obtained / overall_total_max) * 100

    return render(request, 'academics/marks_summary.html', {
        'subject_summary': subject_summary,
        'overall_percentage': overall_percentage,
        'overall_total_obtained': overall_total_obtained,
        'overall_total_max': overall_total_max
    })

# --- Broadcast ---
@login_required
def broadcast_message(request):
    if not request.user.is_teacher:
        return redirect('accounts:redirect_user')

    teacher = request.user.teacher_profile
    subjects = teacher.subjects.all()
    batches = Batch.objects.filter(is_active=True)

    if request.method == "POST":
        subject_id = request.POST.get('subject')
        batch_id = request.POST.get('batch')
        title = request.POST.get('title')
        message_content = request.POST.get('message')

        if subject_id and batch_id and title and message_content:
            sub = get_object_or_404(Subject, id=subject_id)
            batch = get_object_or_404(Batch, id=batch_id)
            # Verify teacher teaches this subject
            if sub in subjects:
                BroadcastMessage.objects.create(
                    subject=sub,
                    sender=teacher,
                    batch=batch,
                    title=title,
                    message=message_content
                )
                messages.success(request, f"Broadcast sent to {batch.name}.")
            else:
                messages.error(request, "You are not authorized to broadcast for this subject.")
        else:
            messages.error(request, "All fields including batch are required.")

        return redirect('academics:broadcast_message')

    return render(request, 'academics/broadcast.html', {
        'subjects': subjects, 'batches': batches
    })

@login_required
def student_broadcast_list(request):
    if not request.user.is_student:
        return redirect('accounts:redirect_user')

    student = request.user.student_profile
    # Students see broadcasts for their subjects AND their batch
    broadcasts = BroadcastMessage.objects.filter(
        subject__in=student.subjects.all(),
        batch=request.user.batch
    ).select_related('subject', 'sender', 'sender__user').order_by('-created_at')

    # Mark all as read
    for broadcast in broadcasts:
        BroadcastReadStatus.objects.get_or_create(
            broadcast=broadcast, student=request.user
        )

    return render(request, 'academics/broadcast_student.html', {'broadcasts': broadcasts})
