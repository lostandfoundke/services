from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.conf import settings
from .models import UserProfile, AuditLog, SiteSettings
from core.models import Category


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create user profile when user is created"""
    if created:
        UserProfile.objects.create(user=instance)
        
        # Create audit log
        AuditLog.objects.create(
            actor=instance,
            action_type='create',
            object_type='User',
            object_id=str(instance.id),
            details=f'User {instance.username} created'
        )


@receiver(pre_save, sender=User)
def restrict_admin_creation(sender, instance, **kwargs):
    """Prevent creation of admin users other than the specified email"""
    if instance.is_staff or instance.is_superuser:
        if instance.email.lower() != settings.ADMIN_EMAIL:
            instance.is_staff = False
            instance.is_superuser = False


@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Log user login"""
    AuditLog.objects.create(
        actor=user,
        action_type='login',
        object_type='User',
        object_id=str(user.id),
        details=f'User {user.username} logged in',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')
    )


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Log user logout"""
    if user:
        AuditLog.objects.create(
            actor=user,
            action_type='logout',
            object_type='User',
            object_id=str(user.id),
            details=f'User {user.username} logged out',
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


@receiver(post_save, sender=SiteSettings)
def log_settings_change(sender, instance, created, **kwargs):
    """Log settings changes"""
    action = 'create' if created else 'update'
    AuditLog.objects.create(
        action_type=action,
        object_type='SiteSettings',
        object_id=instance.key,
        details=f'Setting {instance.key} {action}d'
    )