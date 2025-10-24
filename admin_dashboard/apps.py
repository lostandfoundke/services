from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class AdminDashboardConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'admin_dashboard'
    verbose_name = _('Admin Dashboard')