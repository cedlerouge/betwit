# API Betwit v2

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    export DJANGO_DEBUG=1
    .venv/bin/python manage.py migrate
    .venv/bin/python manage.py createsuperuser
    .venv/bin/python manage.py runserver
    .venv/bin/python manage.py test

En développement, la base est SQLite. Définir `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` et `POSTGRES_PORT` pour PostgreSQL. Hors développement, `POSTGRES_DB`, `DJANGO_SECRET_KEY` et `DJANGO_ALLOWED_HOSTS` sont nécessaires.

- `scoring/` : règles de calcul, sans Django.
- `accounts/`, `competitions/`, `bets/`, `circles/` : comptes, matchs, paris, équipes d'amis.
- `bets/services.py` : enregistrement des paris, calcul des points, classements.

Les résultats se saisissent dans `/admin/` : enregistrer un match recalcule les points.
