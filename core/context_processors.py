from django.conf import settings
from django.utils.translation import get_language
from .models import SiteSettings


def site_settings(request):
    """Context processor to make site settings available in all templates"""
    return {
        'SITE_NAME': 'Lost & Found Kenya',
        'SITE_TAGLINE': 'Connecting lost items with their owners',
        'ADMIN_EMAIL': settings.ADMIN_EMAIL,
        'CURRENT_LANGUAGE': get_language(),
        'LANGUAGES': settings.LANGUAGES,
        'CONTACT_EMAIL': SiteSettings.get_setting('contact_email', 'info@lostfound.co.ke'),
        'CONTACT_PHONE': SiteSettings.get_setting('contact_phone', '+254 700 000 000'),
        'WHATSAPP_NUMBER': SiteSettings.get_setting('whatsapp_number', '+254 700 000 000'),
        'FACEBOOK_URL': SiteSettings.get_setting('facebook_url', 'https://facebook.com/lostfoundkenya'),
        'TWITTER_URL': SiteSettings.get_setting('twitter_url', 'https://twitter.com/lostfoundkenya'),
        'INSTAGRAM_URL': SiteSettings.get_setting('instagram_url', 'https://instagram.com/lostfoundkenya'),
    }