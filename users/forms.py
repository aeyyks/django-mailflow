from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm, UserCreationForm
from .models import User


class StyleFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control"


class UserRegisterForm(StyleFormMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "avatar", "phone", "country", "password1", "password2")


class UserLoginForm(StyleFormMixin, AuthenticationForm):
    pass


class UserPasswordResetForm(StyleFormMixin, PasswordResetForm):
    pass


class UserSetPasswordForm(StyleFormMixin, SetPasswordForm):
    pass
