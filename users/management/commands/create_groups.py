from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Создает группу Managers с необходимыми правами"

    def handle(self, *args, **options):
        group, created = Group.objects.get_or_create(name="Managers")
        permissions = Permission.objects.filter(
            codename__in=["can_block_user", "can_disable_mailing"]
        )
        group.permissions.set(permissions)
        self.stdout.write(self.style.SUCCESS("Группа Managers успешно создана и настроена."))
