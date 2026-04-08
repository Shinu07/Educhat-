from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User

from django.contrib.auth.forms import AuthenticationForm

# 🔹 COMMON STYLES (reuse everywhere)
INPUT_CLASSES = (
    "block w-full pl-11 pr-4 py-4 "
    "bg-gray-100 border border-transparent rounded-lg "
    "text-gray-800 placeholder-gray-400 "
    "focus:ring-2 focus:ring-indigo-500 focus:bg-white outline-none"
)



class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": "block w-full pl-11 pr-4 py-4 bg-gray-100 border border-transparent rounded-lg text-gray-800 placeholder-gray-400 focus:ring-2 focus:ring-indigo-500 focus:bg-white outline-none",
            "placeholder": "Enter your username"
        })
    )

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            "class": "block w-full pl-11 pr-12 py-4 bg-gray-100 border border-transparent rounded-lg text-gray-800 placeholder-gray-400 focus:ring-2 focus:ring-indigo-500 focus:bg-white outline-none",
            "placeholder": "••••••••"
        })
    )


# 📝 REGISTER FORM
class UserRegistrationForm(UserCreationForm):
    ROLE_CHOICES = (
        ('teacher', 'Teacher'),
        ('student', 'Student'),
    )

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={
            "class": "w-full px-4 py-3 bg-gray-100 rounded-lg focus:ring-2 focus:ring-indigo-500 outline-none"
        })
    )

    first_name = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "First name"
        })
    )

    last_name = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "Last name"
        })
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "Email"
        })
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'role', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={
                "class": INPUT_CLASSES,
                "placeholder": "Username"
            }),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        user.is_approved = False
        if commit:
            user.save()
        return user


# 👤 PROFILE UPDATE FORM
class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
        widgets = {
            'first_name': forms.TextInput(attrs={"class": INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={"class": INPUT_CLASSES}),
            'email': forms.EmailInput(attrs={"class": INPUT_CLASSES}),
        }