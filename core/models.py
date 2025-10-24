from django.db import models
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from phonenumber_field.modelfields import PhoneNumberField
from django.utils import timezone


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('user', _('Regular User')),
        ('finder', _('Item Finder')),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = PhoneNumberField(_('Phone Number'), region='KE')
    is_verified = models.BooleanField(_('Is Verified'), default=False)
    role = models.CharField(_('Role'), max_length=20, choices=ROLE_CHOICES, default='user')
    language_pref = models.CharField(_('Language Preference'), max_length=5, choices=[('en', 'English'), ('sw', 'Swahili')], default='en')
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('User Profile')
        verbose_name_plural = _('User Profiles')
    
    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.phone}"


class Category(models.Model):
    name_en = models.CharField(_('Name (English)'), max_length=100)
    name_sw = models.CharField(_('Name (Swahili)'), max_length=100)
    icon = models.CharField(_('Icon Class'), max_length=50, blank=True, help_text=_('Font Awesome icon class'))
    is_active = models.BooleanField(_('Is Active'), default=True)
    order = models.PositiveIntegerField(_('Order'), default=0)
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    
    class Meta:
        verbose_name = _('Category')
        verbose_name_plural = _('Categories')
        ordering = ['order', 'name_en']
    
    def __str__(self):
        return self.name_en
    
    def get_localized_name(self, language_code=None):
        if language_code == 'sw':
            return self.name_sw
        return self.name_en


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('create', _('Create')),
        ('update', _('Update')),
        ('delete', _('Delete')),
        ('view', _('View')),
        ('payment', _('Payment')),
        ('match', _('Match')),
        ('unlock', _('Unlock')),
    ]
    
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action_type = models.CharField(_('Action Type'), max_length=20, choices=ACTION_CHOICES)
    object_type = models.CharField(_('Object Type'), max_length=50)
    object_id = models.CharField(_('Object ID'), max_length=100, blank=True)
    details = models.TextField(_('Details'), blank=True)
    ip_address = models.GenericIPAddressField(_('IP Address'), null=True, blank=True)
    user_agent = models.TextField(_('User Agent'), blank=True)
    timestamp = models.DateTimeField(_('Timestamp'), auto_now_add=True)
    
    class Meta:
        verbose_name = _('Audit Log')
        verbose_name_plural = _('Audit Logs')
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.action_type} - {self.object_type} at {self.timestamp}"


class SiteSettings(models.Model):
    key = models.CharField(_('Key'), max_length=100, unique=True)
    value = models.TextField(_('Value'))
    description = models.TextField(_('Description'), blank=True)
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Site Setting')
        verbose_name_plural = _('Site Settings')
    
    def __str__(self):
        return self.key
    
    @classmethod
    def get_setting(cls, key, default=None):
        try:
            return cls.objects.get(key=key).value
        except cls.DoesNotExist:
            return default