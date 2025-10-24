#!/bin/bash

# Lost & Found Kenya Deployment Script

set -e

echo "🚀 Starting Lost & Found Kenya deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root"
   exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    print_warning ".env file not found. Creating from .env.example..."
    cp .env.example .env
    print_warning "Please edit .env file with your configuration before running again"
    exit 1
fi

# Create necessary directories
print_status "Creating necessary directories..."
mkdir -p logs media static staticfiles

# Set permissions
chmod +x manage.py deploy.sh

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    print_status "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
print_status "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
print_status "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run migrations
print_status "Running database migrations..."
python manage.py migrate --noinput

# Collect static files
print_status "Collecting static files..."
python manage.py collectstatic --noinput

# Load fixtures
print_status "Loading initial data..."
python manage.py loaddata categories

# Create admin user
print_status "Creating admin user..."
python manage.py create_admin --noinput

# Compile translations
print_status "Compiling translations..."
python manage.py compilemessages

# Set proper permissions
print_status "Setting file permissions..."
chmod -R 755 media static staticfiles
chmod 755 manage.py

# Create systemd service file
print_status "Creating systemd service..."
cat > /tmp/lostfound.service << EOF
[Unit]
Description=Lost & Found Kenya Django App
After=network.target

[Service]
User=$USER
Group=$USER
WorkingDirectory=$PWD
Environment=PATH=$PWD/venv/bin
ExecStart=$PWD/venv/bin/gunicorn --access-logfile - --workers 3 --bind unix:$PWD/gunicorn.sock lostfound.wsgi:application
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

sudo mv /tmp/lostfound.service /etc/systemd/system/
sudo systemctl daemon-reload

print_status "✅ Deployment completed successfully!"
print_status "Next steps:"
print_status "1. Configure your web server (Nginx/Apache)"
print_status "2. Set up SSL certificate (Let's Encrypt)"
print_status "3. Configure M-Pesa Daraja API credentials"
print_status "4. Start the service: sudo systemctl start lostfound"
print_status "5. Enable auto-start: sudo systemctl enable lostfound"

print_warning "Remember to:"
print_warning "- Update your .env file with production settings"
print_warning "- Configure your database connection"
print_warning "- Set up your M-Pesa API credentials"
print_warning "- Configure email settings"
print_warning "- Set up SSL certificate for HTTPS"