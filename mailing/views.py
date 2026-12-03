from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from .forms import MailingForm, MessageForm, RecipientForm
from .models import Mailing, MailingAttempt, Message, Recipient
from .services import get_cached_recipients_count, send_mailing


class OwnerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        return self.get_object().owner == self.request.user


class ManagerOrOwnerQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.has_perm("users.can_disable_mailing") or user.is_superuser:
            return queryset
        return queryset.filter(owner=user)


class SetOwnerMixin(LoginRequiredMixin):
    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


# --- Главная страница ---
class HomeView(TemplateView):
    template_name = "mailing/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        context["total_mailings"] = Mailing.objects.count()
        context["active_mailings_count"] = Mailing.objects.filter(
            is_active=True, start_time__lte=now, end_time__gte=now
        ).count()
        context["unique_recipients_count"] = get_cached_recipients_count()
        return context


# --- Получатели ---
class RecipientListView(ManagerOrOwnerQuerysetMixin, ListView):
    model = Recipient


class RecipientCreateView(SetOwnerMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "form.html"
    success_url = reverse_lazy("mailing:recipient_list")
    extra_context = {"title": "Добавить получателя"}


class RecipientUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "form.html"
    success_url = reverse_lazy("mailing:recipient_list")
    extra_context = {"title": "Редактировать получателя"}


class RecipientDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Recipient
    template_name = "mailing/confirm_delete.html"
    success_url = reverse_lazy("mailing:recipient_list")


# --- Сообщения ---
class MessageListView(ManagerOrOwnerQuerysetMixin, ListView):
    model = Message


class MessageCreateView(SetOwnerMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "form.html"
    success_url = reverse_lazy("mailing:message_list")
    extra_context = {"title": "Создать сообщение"}


class MessageUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "form.html"
    success_url = reverse_lazy("mailing:message_list")
    extra_context = {"title": "Редактировать сообщение"}


class MessageDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Message
    template_name = "mailing/confirm_delete.html"
    success_url = reverse_lazy("mailing:message_list")


# --- Рассылки ---
class MailingListView(ManagerOrOwnerQuerysetMixin, ListView):
    model = Mailing


class MailingDetailView(ManagerOrOwnerQuerysetMixin, DetailView):
    model = Mailing


class MailingCreateView(SetOwnerMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "form.html"
    success_url = reverse_lazy("mailing:mailing_list")
    extra_context = {"title": "Создать рассылку"}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class MailingUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "form.html"
    success_url = reverse_lazy("mailing:mailing_list")
    extra_context = {"title": "Редактировать рассылку"}

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class MailingDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Mailing
    template_name = "mailing/confirm_delete.html"
    success_url = reverse_lazy("mailing:mailing_list")


class MailingSendNowView(LoginRequiredMixin, OwnerRequiredMixin, DetailView):
    model = Mailing

    def post(self, request, *args, **kwargs):
        mailing = self.get_object()
        success, msg = send_mailing(mailing)
        if success:
            messages.success(request, msg)
        else:
            messages.error(request, msg)
        return redirect("mailing:mailing_detail", pk=mailing.pk)


class DisableMailingView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "users.can_disable_mailing"

    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        mailing.is_active = False
        mailing.save()
        messages.warning(request, f"Рассылка #{mailing.pk} отключена менеджером.")
        return redirect("mailing:mailing_list")


# --- Статистика ---
class UserStatisticsView(LoginRequiredMixin, TemplateView):
    template_name = "mailing/statistics.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        attempts = MailingAttempt.objects.filter(mailing__owner=self.request.user)
        success_count = attempts.filter(status=MailingAttempt.STATUS_SUCCESS).count()
        failed_count = attempts.filter(status=MailingAttempt.STATUS_FAILED).count()

        context["successful_attempts"] = success_count
        context["failed_attempts"] = failed_count
        context["total_sent_messages"] = success_count
        return context
