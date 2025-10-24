from django.db import models
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from django.utils import timezone


class Payment(models.Model):
    PURPOSE_CHOICES = [
        ('lost_post_fee', _('Lost Item Post Fee')),
        ('unlock_fee', _('Contact Unlock Fee')),
        ('reward', _('Reward Payment')),
    ]
    
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('processing', _('Processing')),
        ('completed', _('Completed')),
        ('failed', _('Failed')),
        ('cancelled', _('Cancelled')),
        ('refunded', _('Refunded')),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments', verbose_name=_('User'))
    amount = models.DecimalField(_('Amount'), max_digits=10, decimal_places=2)
    purpose = models.CharField(_('Purpose'), max_length=20, choices=PURPOSE_CHOICES)
    
    # M-Pesa specific fields
    mpesa_transaction_id = models.CharField(_('M-Pesa Transaction ID'), max_length=100, blank=True, unique=True)
    mpesa_checkout_request_id = models.CharField(_('M-Pesa Checkout Request ID'), max_length=100, blank=True)
    mpesa_receipt_number = models.CharField(_('M-Pesa Receipt Number'), max_length=100, blank=True)
    mpesa_phone_number = models.CharField(_('M-Pesa Phone Number'), max_length=20, blank=True)
    
    # Payment status
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Callback data
    callback_payload = models.JSONField(_('Callback Payload'), default=dict, blank=True)
    verified_at = models.DateTimeField(_('Verified At'), null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Payment')
        verbose_name_plural = _('Payments')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['mpesa_transaction_id']),
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['purpose', 'status']),
        ]
    
    def __str__(self):
        return f"{self.get_purpose_display()} - {self.amount} KES ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if self.status == 'completed' and not self.verified_at:
            self.verified_at = timezone.now()
        super().save(*args, **kwargs)
    
    def mark_completed(self, transaction_id, receipt_number=None, phone_number=None):
        """Mark payment as completed with M-Pesa details"""
        self.status = 'completed'
        self.mpesa_transaction_id = transaction_id
        if receipt_number:
            self.mpesa_receipt_number = receipt_number
        if phone_number:
            self.mpesa_phone_number = phone_number
        self.verified_at = timezone.now()
        self.save()
    
    def mark_failed(self, error_message=""):
        """Mark payment as failed"""
        self.status = 'failed'
        if error_message:
            self.callback_payload['error_message'] = error_message
        self.save()


class PaymentSettings(models.Model):
    ENVIRONMENT_CHOICES = [
        ('sandbox', _('Sandbox')),
        ('production', _('Production')),
    ]
    
    environment = models.CharField(_('Environment'), max_length=20, choices=ENVIRONMENT_CHOICES, default='sandbox')
    consumer_key = models.CharField(_('Consumer Key'), max_length=200)
    consumer_secret = models.CharField(_('Consumer Secret'), max_length=200)
    shortcode = models.CharField(_('Shortcode'), max_length=20)
    passkey = models.CharField(_('Passkey'), max_length=200)
    callback_url = models.URLField(_('Callback URL'))
    
    # Business settings
    business_name = models.CharField(_('Business Name'), max_length=100, default='Lost & Found Kenya')
    account_reference = models.CharField(_('Account Reference'), max_length=50, default='LOSTFOUND')
    transaction_desc = models.CharField(_('Transaction Description'), max_length=100, default='Payment for Lost & Found services')
    
    # Fee settings
    lost_post_fee = models.DecimalField(_('Lost Item Post Fee'), max_digits=10, decimal_places=2, default=10.00)
    unlock_fee = models.DecimalField(_('Contact Unlock Fee'), max_digits=10, decimal_places=2, default=20.00)
    
    # Status
    is_active = models.BooleanField(_('Is Active'), default=True)
    
    # Metadata
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Payment Settings')
        verbose_name_plural = _('Payment Settings')
    
    def __str__(self):
        return f"{self.business_name} - {self.get_environment_display()}"
    
    def save(self, *args, **kwargs):
        # Ensure only one active setting
        if self.is_active:
            PaymentSettings.objects.filter(is_active=True).update(is_active=False)
        super().save(*args, **kwargs)
    
    @classmethod
    def get_active_settings(cls):
        """Get the active payment settings"""
        try:
            return cls.objects.get(is_active=True)
        except cls.DoesNotExist:
            return None