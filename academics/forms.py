from django import forms
from .models import StudyMaterial, Mark


class StudyMaterialForm(forms.ModelForm):
    class Meta:
        model = StudyMaterial
        fields = ['subject', 'title', 'description', 'file']


class MarkForm(forms.ModelForm):
    class Meta:
        model = Mark
        fields = ['student', 'subject', 'test_name', 'marks_obtained', 'total_marks', 'weightage']
