from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone


class Command(BaseCommand):
    help = "Efface les sessions et les compteurs de tentatives (adresses IP) expirés."

    def handle(self, *args, **options):
        call_command("clearsessions")
        table = connection.ops.quote_name(settings.CACHES["default"]["LOCATION"])
        now = connection.ops.adapt_datetimefield_value(timezone.now().replace(microsecond=0))
        with connection.cursor() as cursor:
            # Le nom de table vient des réglages.
            cursor.execute(f"DELETE FROM {table} WHERE expires < %s", [now])  # noqa: S608
