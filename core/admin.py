from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from .models import UserProfile, Category, AuditLog, SiteSettings


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = _('User Profiles')


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_active', 'date_joined')
    
    def get_readonly_fields(self, request, obj=None):
        if obj and obj.email.lower() == 'moneymaker9767@gmail.com':
            return []
        return ['is_staff', 'is_superuser']
    
    def has_delete_permission(self, request, obj=None):
        if obj and obj.email.lower() == 'moneymaker9767@gmail.com':
            return False
        return super().has_delete_permission(request, obj)


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name_en', 'name_sw', 'icon', 'is_active', 'order')
    list_filter = ('is_active',)
    search_fields = ('name_en', 'name_sw')
    ordering = ('order', 'name_en')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('action_type', 'object_type', 'actor', 'timestamp', 'ip_address')
    list_filter = ('action_type', 'object_type', 'timestamp')
    search_fields = ('object_type', 'object_id', 'details')
    readonly_fields = ('actor', 'action_type', 'object_type', 'object_id', 'details', 'ip_address', 'user_agent', 'timestamp')
    date_hierarchy = 'timestamp'


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ('key', 'value', 'description', 'updated_at')
    search_fields = ('key', 'description')
    readonly_fields = ('created_at', 'updated_at')