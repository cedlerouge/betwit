from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone

from accounts.services import delete_inactive_users, warn_inactive_users


class Command(BaseCommand):
    help = "Efface sessions, adresses IP et comptes inactifs. À lancer chaque jour."

    def handle(self, *args, **options):
        call_command("clearsessions")
        table = connection.ops.quote_name(settings.CACHES["default"]["LOCATION"])
        now = connection.ops.adapt_datetimefield_value(timezone.now().replace(microsecond=0))
        with connection.cursor() as cursor:
            # Le nom de table vient des réglages.
            cursor.execute(f"DELETE FROM {table} WHERE expires < %s", [now])  # noqa: S608
        deleted, warned = delete_inactive_users(), warn_inactive_users()
        self.stdout.write(f"Comptes inactifs : {deleted} supprimés, {warned} prévenus.")
