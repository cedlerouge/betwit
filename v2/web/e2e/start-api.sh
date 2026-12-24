#!/bin/sh
# Prépare une base vide avec le calendrier, puis lance l'API.
set -e
rm -rf "$SQLITE_PATH" "$EMAIL_DIR"
mkdir -p "$EMAIL_DIR"
"$PYTHON" manage.py migrate -v0
"$PYTHON" manage.py createcachetable
"$PYTHON" manage.py create_six_nations_2027
"$PYTHON" manage.py import_six_nations_history
exec "$PYTHON" manage.py runserver "$PORT" --noreload
