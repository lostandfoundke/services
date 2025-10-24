from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.http import HttpResponseForbidden
from django.urls import reverse
from django.utils.html import format_html

# Import all models
from core.models import UserProfile, Category, AuditLog, SiteSettings
from items.models import LostItem, FoundItem, MatchRecord, Reward
from payments.models import Payment, PaymentSettings


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = _('User Profiles')
    fields = ('phone', 'is_verified', 'role', 'language_pref')
    readonly_fields = ('created_at', 'updated_at')


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    
    def get_readonly_fields(self, request, obj=None):
        if obj and obj.email.lower() == settings.ADMIN_EMAIL:
            return []
        return ['is_staff', 'is_superuser']
    
    def has_delete_permission(self, request, obj=None):
        if obj and obj.email.lower() == settings.ADMIN_EMAIL:
            return False
        return super().has_delete_permission(request, obj)
    
    def save_model(self, request, obj, form, change):
        # Prevent non-admin users from becoming staff/superuser
        if obj.email.lower() != settings.ADMIN_EMAIL:
            obj.is_staff = False
            obj.is_superuser = False
        super().save_model(request, obj, form, change)


# Unregister the default UserAdmin and register our custom one
admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'name_sw', 'icon', 'is_active', 'order', 'item_count')
    list_filter = ('is_active',)
    search_fields = ('name_en', 'name_sw')
    ordering = ('order', 'name_en')
    fields = ('name_en', 'name_sw', 'icon', 'is_active', 'order')
    
    def item_count(self, obj):
        lost_count = obj.lost_items.count()
        found_count = obj.found_items.count()
        return f"{lost_count} lost, {found_count} found"
    item_count.short_description = _('Items')


@admin.register(LostItem)
class LostItemAdmin(admin.ModelAdmin):
    list_display = ('name_or_id', 'category', 'owner', 'status', 'date_lost', 'is_published', 'created_at')
    list_filter = ('status', 'is_published', 'category', 'date_lost', 'created_at')
    search_fields = ('name_or_id', 'description', 'location_lost', 'owner__username', 'owner__email')
    readonly_fields = ('created_at', 'updated_at', 'payment_link')
    date_hierarchy = 'date_lost'
    
    fieldsets = (
        (_('Item Information'), {
            'fields': ('category', 'name_or_id', 'description', 'location_lost', 'date_lost', 'images')
        }),
        (_('Contact Information'), {
            'fields': ('contact_phone', 'contact_email'),
            'classes': ('collapse',)
        }),
        (_('Status & Payment'), {
            'fields': ('status', 'is_published', 'payment', 'payment_link')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def payment_link(self, obj):
        if obj.payment:
            url = reverse('admin:payments_payment_change', args=[obj.payment.id])
            return format_html('<a href="{}">View Payment</a>', url)
        return _('No payment')
    payment_link.short_description = _('Payment')


@admin.register(FoundItem)
class FoundItemAdmin(admin.ModelAdmin):
    list_display = ('name_or_id', 'category', 'finder', 'status', 'date_found', 'is_published', 'created_at')
    list_filter = ('status', 'is_published', 'category', 'date_found', 'created_at')
    search_fields = ('name_or_id', 'description', 'location_found', 'finder__username', 'finder__email')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'date_found'
    
    fieldsets = (
        (_('Item Information'), {
            'fields': ('category', 'name_or_id', 'description', 'location_found', 'date_found', 'images')
        }),
        (_('Contact Information'), {
            'fields': ('contact_phone', 'contact_email'),
            'classes': ('collapse',)
        }),
        (_('Status'), {
            'fields': ('status', 'is_published')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(MatchRecord)
class MatchRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'lost_item', 'found_item', 'confidence_score', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('lost_item__name_or_id', 'found_item__name_or_id', 'lost_item__owner__username', 'found_item__finder__username')
    readonly_fields = ('created_at', 'updated_at', 'matched_fields_display')
    
    fieldsets = (
        (_('Match Information'), {
            'fields': ('lost_item', 'found_item', 'confidence_score', 'matched_fields_display')
        }),
        (_('Status & Tracking'), {
            'fields': ('status', 'notified_at', 'unlock_payment')
        }),
        (_('Admin Notes'), {
            'fields': ('admin_notes',),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def matched_fields_display(self, obj):
        if obj.matched_fields:
            return ', '.join(f"{k}: {v}" for k, v in obj.matched_fields.items())
        return _('No matched fields')
    matched_fields_display.short_description = _('Matched Fields')


@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = ('id', 'match_record', 'amount', 'status', 'paid_at', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('match_record__lost_item__name_or_id', 'match_record__found_item__name_or_id')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (_('Reward Information'), {
            'fields': ('match_record', 'amount', 'status')
        }),
        (_('Payment Details'), {
            'fields': ('payment_method', 'payment_reference', 'paid_at')
        }),
        (_('Admin Notes'), {
            'fields': ('admin_notes',),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'amount', 'purpose', 'status', 'mpesa_transaction_id', 'created_at', 'verified_at')
    list_filter = ('purpose', 'status', 'created_at', 'verified_at')
    search_fields = ('user__username', 'user__email', 'mpesa_transaction_id', 'mpesa_receipt_number')
    readonly_fields = ('created_at', 'updated_at', 'callback_payload_display')
    date_hierarchy = 'created_at'
    
    fieldsets = (
        (_('Payment Information'), {
            'fields': ('user', 'amount', 'purpose', 'status')
        }),
        (_('M-Pesa Details'), {
            'fields': ('mpesa_transaction_id', 'mpesa_checkout_request_id', 'mpesa_receipt_number', 'mpesa_phone_number'),
            'classes': ('collapse',)
        }),
        (_('Callback Data'), {
            'fields': ('callback_payload_display',),
            'classes': ('collapse',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at', 'verified_at'),
            'classes': ('collapse',)
        })
    )
    
    def callback_payload_display(self, obj):
        import json
        if obj.callback_payload:
            return format_html('<pre>{}</pre>', json.dumps(obj.callback_payload, indent=2))
        return _('No callback data')
    callback_payload_display.short_description = _('Callback Payload')


@admin.register(PaymentSettings)
class PaymentSettingsAdmin(admin.ModelAdmin):
    list_display = ('business_name', 'environment', 'shortcode', 'is_active', 'lost_post_fee', 'unlock_fee', 'updated_at')
    list_filter = ('environment', 'is_active')
    search_fields = ('business_name', 'shortcode')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (_('Business Information'), {
            'fields': ('business_name', 'account_reference', 'transaction_desc')
        }),
        (_('Environment & Credentials'), {
            'fields': ('environment', 'consumer_key', 'consumer_secret', 'shortcode', 'passkey')
        }),
        (_('URLs'), {
            'fields': ('callback_url',)
        }),
        (_('Fee Settings'), {
            'fields': ('lost_post_fee', 'unlock_fee')
        }),
        (_('Status'), {
            'fields': ('is_active',)
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action_type', 'object_type', 'actor', 'timestamp', 'ip_address', 'details_short')
    list_filter = ('action_type', 'object_type', 'timestamp')
    search_fields = ('object_type', 'object_id', 'details', 'actor__username')
    readonly_fields = ('actor', 'action_type', 'object_type', 'object_id', 'details', 'ip_address', 'user_agent', 'timestamp')
    date_hierarchy = 'timestamp'
    
    def details_short(self, obj):
        return obj.details[:50] + '...' if len(obj.details) > 50 else obj.details
    details_short.short_description = _('Details')
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return request.user.email.lower() == settings.ADMIN_EMAIL


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('key', 'value_short', 'description_short', 'updated_at')
    search_fields = ('key', 'description')
    readonly_fields = ('created_at', 'updated_at')
    
    def value_short(self, obj):
        return obj.value[:50] + '...' if len(obj.value) > 50 else obj.value
    value_short.short_description = _('Value')
    
    def description_short(self, obj):
        return obj.description[:50] + '...' if len(obj.description) > 50 else obj.description
    description_short.short_description = _('Description')


# Custom admin site configuration
admin.site.site_header = _('Lost & Found Kenya - Admin')
admin.site.site_title = _('Lost & Found Kenya')
admin.site.index_title = _('Admin Dashboard')

# Override admin login to check for admin email
def admin_login_view(request, **kwargs):
    """Custom admin login view that checks for admin email"""
    if request.user.is_authenticated:
        if request.user.email.lower() != settings.ADMIN_EMAIL:
            return HttpResponseForbidden(_('Admin access is restricted.'))
    return admin.site.login(request, **kwargs)

# Override the admin login
admin.site.login = admin_login_view