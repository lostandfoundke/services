from django.db import models
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from core.models import Category, UserProfile
from payments.models import Payment
import os
import uuid


def item_image_upload_path(instance, filename):
    """Generate upload path for item images"""
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    return os.path.join('items', str(instance.__class__.__name__.lower()), filename)


class LostItem(models.Model):
    STATUS_CHOICES = [
        ('pending', _('Pending Payment')),
        ('published', _('Published')),
        ('matched', _('Matched')),
        ('found', _('Found')),
        ('closed', _('Closed')),
    ]
    
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='lost_items', verbose_name=_('Owner'))
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='lost_items', verbose_name=_('Category'))
    name_or_id = models.CharField(_('Name or ID Number'), max_length=200, help_text=_('Name on ID card or item identifier'))
    description = models.TextField(_('Description'), help_text=_('Detailed description of the lost item'))
    location_lost = models.CharField(_('Location Lost'), max_length=200, help_text=_('Where the item was lost'))
    date_lost = models.DateField(_('Date Lost'))
    images = models.ImageField(_('Images'), upload_to=item_image_upload_path, blank=True, null=True)
    contact_phone = PhoneNumberField(_('Contact Phone'), region='KE', help_text=_('For verification only, not public'))
    contact_email = models.EmailField(_('Contact Email'), help_text=_('For verification only, not public'))
    
    # Payment and status
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, null=True, blank=True, related_name='lost_item', verbose_name=_('Payment'))
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='pending')
    is_published = models.BooleanField(_('Is Published'), default=False)
    
    # Metadata
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Lost Item')
        verbose_name_plural = _('Lost Items')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['name_or_id', 'category']),
            models.Index(fields=['status', 'is_published']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.category.name_en} - {self.name_or_id}"
    
    def save(self, *args, **kwargs):
        if self.payment and self.payment.status == 'completed':
            self.is_published = True
            if self.status == 'pending':
                self.status = 'published'
        super().save(*args, **kwargs)


class FoundItem(models.Model):
    STATUS_CHOICES = [
        ('published', _('Published')),
        ('matched', _('Matched')),
        ('claimed', _('Claimed')),
        ('closed', _('Closed')),
    ]
    
    finder = models.ForeignKey(User, on_delete=models.CASCADE, related_name='found_items', verbose_name=_('Finder'))
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='found_items', verbose_name=_('Category'))
    name_or_id = models.CharField(_('Name or ID Number'), max_length=200, blank=True, help_text=_('Name on ID card or item identifier if available'))
    description = models.TextField(_('Description'), help_text=_('Detailed description of the found item'))
    location_found = models.CharField(_('Location Found'), max_length=200, help_text=_('Where the item was found'))
    date_found = models.DateField(_('Date Found'))
    images = models.ImageField(_('Images'), upload_to=item_image_upload_path, blank=True, null=True)
    
    # Contact information (hidden until unlocked)
    contact_phone = PhoneNumberField(_('Contact Phone'), region='KE')
    contact_email = models.EmailField(_('Contact Email'))
    contact_visible_to = models.ManyToManyField(User, blank=True, related_name='visible_found_items', verbose_name=_('Contact Visible To'))
    
    # Status
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='published')
    is_published = models.BooleanField(_('Is Published'), default=True)
    
    # Metadata
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Found Item')
        verbose_name_plural = _('Found Items')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['name_or_id', 'category']),
            models.Index(fields=['status', 'is_published']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.category.name_en} - {self.name_or_id or 'Unknown'}"
    
    def is_contact_visible_to(self, user):
        """Check if contact details are visible to the given user"""
        return self.contact_visible_to.filter(id=user.id).exists()


class MatchRecord(models.Model):
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('notified', _('Notified')),
        ('unlocked', _('Contact Unlocked')),
        ('contacted', _('Contacted')),
        ('completed', _('Completed')),
        ('rejected', _('Rejected')),
    ]
    
    lost_item = models.ForeignKey(LostItem, on_delete=models.CASCADE, related_name='matches', verbose_name=_('Lost Item'))
    found_item = models.ForeignKey(FoundItem, on_delete=models.CASCADE, related_name='matches', verbose_name=_('Found Item'))
    
    # Matching details
    confidence_score = models.FloatField(_('Confidence Score'), default=0.0, help_text=_('Matching confidence (0-1)'))
    matched_fields = models.JSONField(_('Matched Fields'), default=dict, help_text=_('Fields that matched'))
    
    # Notification and unlock
    notified_at = models.DateTimeField(_('Notified At'), null=True, blank=True)
    unlock_payment = models.OneToOneField(Payment, on_delete=models.CASCADE, null=True, blank=True, related_name='match_unlock', verbose_name=_('Unlock Payment'))
    
    # Status
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Admin notes
    admin_notes = models.TextField(_('Admin Notes'), blank=True)
    
    # Metadata
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Match Record')
        verbose_name_plural = _('Match Records')
        ordering = ['-created_at']
        unique_together = ['lost_item', 'found_item']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['confidence_score']),
        ]
    
    def __str__(self):
        return f"Match: {self.lost_item} ↔ {self.found_item} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if self.unlock_payment and self.unlock_payment.status == 'completed':
            self.status = 'unlocked'
        super().save(*args, **kwargs)


class Reward(models.Model):
    STATUS_CHOICES = [
        ('pending', _('Pending')),
        ('approved', _('Approved')),
        ('paid', _('Paid')),
        ('cancelled', _('Cancelled')),
    ]
    
    match_record = models.OneToOneField(MatchRecord, on_delete=models.CASCADE, related_name='reward', verbose_name=_('Match Record'))
    amount = models.DecimalField(_('Reward Amount'), max_digits=10, decimal_places=2, default=10.00)
    status = models.CharField(_('Status'), max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Payment details
    payment_method = models.CharField(_('Payment Method'), max_length=50, default='M-Pesa')
    payment_reference = models.CharField(_('Payment Reference'), max_length=100, blank=True)
    paid_at = models.DateTimeField(_('Paid At'), null=True, blank=True)
    
    # Admin notes
    admin_notes = models.TextField(_('Admin Notes'), blank=True)
    
    # Metadata
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    updated_at = models.DateTimeField(_('Updated At'), auto_now=True)
    
    class Meta:
        verbose_name = _('Reward')
        verbose_name_plural = _('Rewards')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Reward: {self.amount} KES for {self.match_record} ({self.get_status_display()})"
    
    def save(self, *args, **kwargs):
        if self.status == 'paid' and not self.paid_at:
            self.paid_at = timezone.now()
        super().save(*args, **kwargs)