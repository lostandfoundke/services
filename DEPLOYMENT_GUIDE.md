# Lost & Found Kenya - Deployment Guide

This guide provides step-by-step instructions for deploying the Lost & Found Kenya platform.

## Quick Start

### Option 1: Local Development
```bash
# Clone the repository
git clone https://github.com/yourusername/lostfound-kenya.git
cd lostfound-kenya

# Set up environment
cp .env.example .env
# Edit .env with your configuration

# Run deployment script
./deploy.sh

# Run tests
python test_setup.py

# Start development server
python manage.py runserver
```

### Option 2: Docker
```bash
# Build and run
docker-compose up --build

# Access application
# Main site: http://localhost:8000
# Admin: http://localhost:8000/admin
```

### Option 3: Production Server
```bash
# Clone repository
git clone https://github.com/yourusername/lostfound-kenya.git
cd lostfound-kenya

# Run deployment
./deploy.sh

# Configure Nginx
sudo cp nginx.conf /etc/nginx/sites-available/lostfound
sudo ln -s /etc/nginx/sites-available/lostfound /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Start service
sudo systemctl start lostfound
sudo systemctl enable lostfound
```

## Production Checklist

### 1. Environment Configuration
- [ ] Copy `.env.example` to `.env`
- [ ] Set `DEBUG=False`
- [ ] Generate secure `SECRET_KEY`
- [ ] Configure `ALLOWED_HOSTS`
- [ ] Set up database connection
- [ ] Configure email settings
- [ ] Set M-Pesa API credentials

### 2. Database Setup
- [ ] Install PostgreSQL
- [ ] Create database and user
- [ ] Run migrations
- [ ] Load initial data
- [ ] Set up backups

### 3. Web Server
- [ ] Install Nginx
- [ ] Configure SSL certificate (Let's Encrypt)
- [ ] Set up reverse proxy
- [ ] Configure security headers
- [ ] Optimize for performance

### 4. Application Server
- [ ] Install Gunicorn
- [ ] Create systemd service
- [ ] Configure workers and threads
- [ ] Set up logging
- [ ] Enable auto-restart

### 5. Security
- [ ] Configure firewall
- [ ] Set up fail2ban
- [ ] Regular security updates
- [ ] Monitor logs
- [ ] Backup strategy

### 6. M-Pesa Integration
- [ ] Get Daraja API credentials
- [ ] Configure callback URL
- [ ] Test in sandbox
- [ ] Switch to production
- [ ] Monitor transactions

### 7. Monitoring
- [ ] Set up error logging
- [ ] Monitor disk space
- [ ] Track application performance
- [ ] Set up alerts
- [ ] Regular health checks

## Environment Variables

### Required Variables
```bash
# Django
DEBUG=False
SECRET_KEY=your-256-bit-secret-key
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/lostfound

# M-Pesa
MPESA_ENVIRONMENT=production
MPESA_CONSUMER_KEY=your-consumer-key
MPESA_CONSUMER_SECRET=your-consumer-secret
MPESA_SHORTCODE=your-shortcode
MPESA_PASSKEY=your-passkey
MPESA_CALLBACK_URL=https://yourdomain.com/payments/mpesa/callback/

# Email
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Admin (DO NOT CHANGE)
ADMIN_EMAIL=moneymaker9767@gmail.com
```

## M-Pesa Setup

### 1. Get Daraja API Access
1. Visit [Safaricom Developer Portal](https://developer.safaricom.co.ke)
2. Create an account
3. Create a new app
4. Get Consumer Key and Secret
5. Get Shortcode and Passkey

### 2. Configure Callback URL
Your callback URL must be publicly accessible:
```
https://yourdomain.com/payments/mpesa/callback/
```

### 3. Test Integration
```bash
# Test M-Pesa connection
python manage.py shell
>>> from payments.mpesa import MpesaClient
>>> client = MpesaClient()
>>> client.get_access_token()
```

## SSL Certificate

### Using Let's Encrypt
```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx

# Get certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Test renewal
sudo certbot renew --dry-run
```

## Database Backup

### Automatic Backups
```bash
# Create backup script
cat > /home/ubuntu/backup-lostfound.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/home/ubuntu/backups"
mkdir -p $BACKUP_DIR
pg_dump $DATABASE_URL > $BACKUP_DIR/lostfound_backup_$DATE.sql
gzip $BACKUP_DIR/lostfound_backup_$DATE.sql
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete
EOF

chmod +x /home/ubuntu/backup-lostfound.sh

# Add to crontab
echo "0 2 * * * /home/ubuntu/backup-lostfound.sh" | crontab -
```

## Monitoring

### System Monitoring
```bash
# Install monitoring tools
sudo apt install htop iotop nethogs

# Disk usage
watch -n 60 'df -h'

# Memory usage
watch -n 60 'free -h'

# Process monitoring
htop
```

### Application Monitoring
```bash
# Check service status
sudo systemctl status lostfound

# View logs
sudo journalctl -u lostfound -f

# Check nginx logs
sudo tail -f /var/log/nginx/lostfound_error.log
```

## Troubleshooting

### Common Issues

1. **M-Pesa Callback Not Working**
   - Check callback URL is publicly accessible
   - Verify SSL certificate is valid
   - Check firewall settings
   - Review M-Pesa logs

2. **Database Connection Issues**
   - Verify database is running
   - Check connection string
   - Ensure user has correct permissions
   - Check firewall rules

3. **Static Files Not Loading**
   - Run `collectstatic` command
   - Check Nginx configuration
   - Verify file permissions
   - Check static URL configuration

4. **Admin Access Issues**
   - Verify admin email is correct
   - Check user has staff/superuser flags
   - Review middleware configuration

### Debug Commands
```bash
# Check Django configuration
python manage.py check

# Test database connection
python manage.py dbshell

# Show URLs
python manage.py show_urls

# Shell access
python manage.py shell

# Database migrations
python manage.py makemigrations
python manage.py migrate
```

## Performance Optimization

### Database
- Use connection pooling
- Add database indexes
- Optimize queries
- Regular maintenance

### Static Files
- Use CDN for media files
- Enable gzip compression
- Set proper cache headers
- Minify CSS/JS

### Application
- Use Redis for caching
- Optimize Django settings
- Use async views where possible
- Monitor memory usage

## Security Checklist

- [ ] Change default passwords
- [ ] Disable debug mode
- [ ] Use HTTPS everywhere
- [ ] Configure firewall
- [ ] Regular security updates
- [ ] Monitor access logs
- [ ] Backup encryption
- [ ] Secure M-Pesa credentials

## Support

For deployment support:
- Check logs first
- Review configuration
- Test in development
- Contact support team

## Updates

### Updating the Application
```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Restart service
sudo systemctl restart lostfound
```

Remember to always backup before updating!