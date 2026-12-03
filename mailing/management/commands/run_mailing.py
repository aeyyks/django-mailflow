from django.core.management.base import BaseCommand, CommandError
from mailing.models import Mailing
from mailing.services import send_mailing


class Command(BaseCommand):
    help = "Ручной запуск рассылки по ID"

    def add_arguments(self, parser):
        parser.add_argument("mailing_id", type=int, help="ID рассылки")

    def handle(self, *args, **options):
        mailing_id = options["mailing_id"]
        try:
            mailing = Mailing.objects.get(pk=mailing_id)
        except Mailing.DoesNotExist:
            raise CommandError(f"Рассылка #{mailing_id} не найдена.")

        success, msg = send_mailing(mailing)
        if success:
            self.stdout.write(self.style.SUCCESS(msg))
        else:
            self.stdout.write(self.style.ERROR(msg))
