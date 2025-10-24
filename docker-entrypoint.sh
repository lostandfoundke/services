#!/bin/bash

# Wait for database
if [ "$DATABASE_URL" ]; then
    echo "Waiting for database..."
    while ! nc -z $DB_HOST $DB_PORT; do
        sleep 1
    done
    echo "Database is ready!"
fi

# Apply migrations
echo "Applying migrations..."
python manage.py migrate --noinput

# Load fixtures
echo "Loading fixtures..."
python manage.py loaddata categories

# Create admin user if it doesn't exist
python manage.py create_admin --noinput

# Start server
echo "Starting server..."
exec "$@"