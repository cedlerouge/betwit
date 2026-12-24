"""Importe les éditions passées du 6 nations, qui alimentent les statistiques."""

import csv
from datetime import UTC, datetime
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from competitions.models import Competition, Match, Nation

from .create_six_nations_2027 import NATIONS

SOURCE = Path(__file__).resolve().parents[2] / "data" / "six_nations.csv"


class Command(BaseCommand):
    help = "Importe le 6 nations de 2017 à 2026. Ne modifie jamais un match déjà présent."

    @transaction.atomic
    def handle(self, *args, **options):
        nations = {
            name: Nation.objects.get_or_create(name=name, defaults={"flag_code": code})[0]
            for name, code in NATIONS.items()
        }
        with SOURCE.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        competitions = {
            year: Competition.objects.get_or_create(
                name="6 nations", year=year, defaults={"state": Competition.State.ARCHIVED}
            )[0]
            for year in sorted({row["year"] for row in rows})
        }
        created = 0
        for row in rows:
            _, is_new = Match.objects.get_or_create(
                competition=competitions[row["year"]],
                home=nations[row["home"]],
                away=nations[row["away"]],
                defaults={
                    "stage": f"Journée {row['day']}",
                    "kickoff": datetime.fromisoformat(row["kickoff_utc"]).replace(tzinfo=UTC),
                    "status": Match.Status.FINISHED,
                    **{
                        field: int(row[field])
                        for field in ("home_score", "away_score", "home_tries", "away_tries")
                    },
                },
            )
            created += is_new
        self.stdout.write(f"{created} matchs importés, {len(rows) - created} déjà présents.")
