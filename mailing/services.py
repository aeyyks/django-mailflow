import smtplib
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils import timezone
from .models import Mailing, MailingAttempt, Recipient


def send_mailing(mailing: Mailing) -> tuple[bool, str]:
    """Выполняет отправку писем по требованию и пакетно (batch) записывает попытки в БД."""
    now = timezone.now()

    if not mailing.is_active:
        return False, "Отправка невозможна: рассылка отключена менеджером."

    if not (mailing.start_time <= now <= mailing.end_time):
        return False, f"Отправка невозможна: текущий статус рассылки — «{mailing.status}»."

    recipients = mailing.recipients.all()
    if not recipients.exists():
        return False, "В рассылке не выбраны получатели."

    attempts_batch = []

    for recipient in recipients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            attempts_batch.append(
                MailingAttempt(
                    mailing=mailing,
                    status=MailingAttempt.STATUS_SUCCESS,
                    server_response=f"Письмо успешно отправлено на {recipient.email}",
                )
            )
        except (smtplib.SMTPException, Exception) as error:
            attempts_batch.append(
                MailingAttempt(
                    mailing=mailing,
                    status=MailingAttempt.STATUS_FAILED,
                    server_response=str(error),
                )
            )

    # Пакетное (batch) сохранение всех попыток одним SQL-запросом
    MailingAttempt.objects.bulk_create(attempts_batch)

    return True, "Рассылка успешно выполнена! Подробности в истории попыток."



def get_cached_recipients_count() -> int:
    """Низкоуровневое кеширование общего числа получателей для главной страницы."""
    if not settings.CACHE_ENABLED:
        return Recipient.objects.count()

    key = "unique_recipients_count"
    count = cache.get(key)
    if count is None:
        count = Recipient.objects.count()
        cache.set(key, count, 60 * 5)
    return count
