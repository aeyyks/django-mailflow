import secrets
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.views import (
    LoginView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView

from .forms import (
    UserLoginForm,
    UserPasswordResetForm,
    UserRegisterForm,
    UserSetPasswordForm,
)
from .models import User


class UserRegisterView(CreateView):
    model = User
    form_class = UserRegisterForm
    template_name = "form.html"
    success_url = reverse_lazy("users:login")
    extra_context = {"title": "Регистрация"}

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_active = False
        token = secrets.token_hex(16)
        user.token = token
        user.save()

        host = self.request.get_host()
        url = f"http://{host}{reverse('users:email_confirm', args=[token])}"
        send_mail(
            subject="Подтверждение регистрации в MailFlow",
            message=f"Здравствуйте! Для активации аккаунта перейдите по ссылке: {url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
        )
        messages.info(
            self.request,
            "Регистрация прошла успешно! Проверьте почту (или консоль) для подтверждения email.",
        )
        return super().form_valid(form)


def email_verification(request, token):
    user = get_object_or_404(User, token=token)
    user.is_active = True
    user.token = None
    user.save()
    messages.success(request, "Email успешно подтвержден! Теперь вы можете войти.")
    return redirect(reverse("users:login"))


class CustomLoginView(LoginView):
    form_class = UserLoginForm
    template_name = "users/login.html"


class CustomPasswordResetView(PasswordResetView):
    form_class = UserPasswordResetForm
    template_name = "form.html"
    email_template_name = "users/password_reset_email.html"
    success_url = reverse_lazy("users:password_reset_done")
    extra_context = {"title": "Восстановление пароля"}


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = "users/password_reset_done.html"


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = UserSetPasswordForm
    template_name = "form.html"
    success_url = reverse_lazy("users:password_reset_complete")
    extra_context = {"title": "Введите новый пароль"}


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "users/password_reset_complete.html"


# --- Функционал Менеджера ---
class UserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = User
    template_name = "users/user_list.html"
    permission_required = "users.can_block_user"


class ToggleUserActiveView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "users.can_block_user"

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if not user.is_superuser:
            user.is_active = not user.is_active
            user.save()
            status_text = "разблокирован" if user.is_active else "заблокирован"
            messages.success(request, f"Пользователь {user.email} {status_text}.")
        return redirect("users:user_list")
