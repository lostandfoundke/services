from django.http import HttpResponseForbidden
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class AdminEmailRestrictionMiddleware:
    """
    Middleware to restrict admin access to only the specified admin email.
    This ensures only moneymaker9767@gmail.com can access admin interfaces.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if the request is for admin areas
        admin_paths = ['/admin/', '/admin-dashboard/']
        
        for path in admin_paths:
            if request.path.startswith(path):
                # Check if user is authenticated
                if not request.user.is_authenticated:
                    return HttpResponseForbidden(_("Admin access is restricted. Please login."))
                
                # Check if user has the admin email
                if request.user.email.lower() != settings.ADMIN_EMAIL:
                    return HttpResponseForbidden(_("Admin access is restricted to authorized personnel only."))
                
                # Additional check: ensure user is staff and superuser
                if not (request.user.is_staff and request.user.is_superuser):
                    return HttpResponseForbidden(_("Admin access is restricted. Insufficient privileges."))
                
                break
        
        response = self.get_response(request)
        return response