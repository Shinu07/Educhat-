from django.db import migrations, models


def populate_employee_ids(apps, schema_editor):
    TeacherProfile = apps.get_model('academics', 'TeacherProfile')
    for i, tp in enumerate(TeacherProfile.objects.filter(
        models.Q(employee_id__isnull=True) | models.Q(employee_id='')
    ).order_by('id'), start=1):
        tp.employee_id = f"EMP{i:04d}"
        tp.save(update_fields=['employee_id'])


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0003_alter_teacherprofile_employee_id'),
    ]

    operations = [
        # Step 1: Fill in any NULL/empty employee_ids
        migrations.RunPython(populate_employee_ids, migrations.RunPython.noop),
        # Step 2: Make the field non-nullable with blank=True (save() auto-generates)
        migrations.AlterField(
            model_name='teacherprofile',
            name='employee_id',
            field=models.CharField(blank=True, editable=False, max_length=20, unique=True),
        ),
    ]
