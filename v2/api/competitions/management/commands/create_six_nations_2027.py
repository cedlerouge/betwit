"""Crée le Tournoi des 6 nations 2027 : nations et 15 matchs.

Source : https://www.irishrugby.ie/2026/03/09/guinness-mens-six-nations-fixtures-confirmed-for-2027
"""

from datetime import UTC, datetime

from django.core.management.base import BaseCommand
from django.db import transaction

from competitions.models import Competition, Match, Nation

NATIONS = {
    "Angleterre": "gb-eng",
    "Écosse": "gb-sct",
    "France": "fr",
    "Galles": "gb-wls",
    "Irlande": "ie",
    "Italie": "it",
}

# Journée, coup d'envoi GMT (= UTC en février et mars), domicile, extérieur
MATCHES = [
    (1, "2027-02-05 20:10", "Irlande", "Angleterre"),
    (1, "2027-02-06 14:10", "Écosse", "Italie"),
    (1, "2027-02-06 16:40", "France", "Galles"),
    (2, "2027-02-13 14:10", "Italie", "Irlande"),
    (2, "2027-02-13 16:40", "Écosse", "Galles"),
    (2, "2027-02-14 15:10", "Angleterre", "France"),
    (3, "2027-02-20 14:10", "Galles", "Irlande"),
    (3, "2027-02-20 16:40", "Angleterre", "Italie"),
    (3, "2027-02-21 15:10", "France", "Écosse"),
    (4, "2027-03-05 20:10", "Écosse", "Irlande"),
    (4, "2027-03-06 14:10", "Italie", "France"),
    (4, "2027-03-06 16:40", "Galles", "Angleterre"),
    (5, "2027-03-13 14:10", "Italie", "Galles"),
    (5, "2027-03-13 16:40", "Angleterre", "Écosse"),
    (5, "2027-03-13 20:10", "Irlande", "France"),
]


class Command(BaseCommand):
    help = "Crée le 6 nations 2027. Ne modifie jamais un match déjà présent."

    @transaction.atomic
    def handle(self, *args, **options):
        nations = {
            name: Nation.objects.get_or_create(name=name, defaults={"flag_code": code})[0]
            for name, code in NATIONS.items()
        }
        competition, _ = Competition.objects.get_or_create(name="6 nations", year=2027)

        created = 0
        for day, kickoff, home, away in MATCHES:
            _, is_new = Match.objects.get_or_create(
                competition=competition,
                home=nations[home],
                away=nations[away],
                defaults={
                    "stage": f"Journée {day}",
                    "kickoff": datetime.fromisoformat(kickoff).replace(tzinfo=UTC),
                },
            )
            created += is_new
        self.stdout.write(f"{created} matchs créés, {len(MATCHES) - created} déjà présents.")
