from django.shortcuts import render, redirect
from django.views.generic import TemplateView
from django.utils.translation import gettext_lazy as _, activate, get_language
from django.http import JsonResponse
from django.conf import settings
from items.models import LostItem, FoundItem
from items.forms import LostItemForm, FoundItemForm
from django.contrib import messages
from django.db.models import Q
from datetime import datetime, timedelta


class HomeView(TemplateView):
    template_name = 'core/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get recent items
        recent_lost = LostItem.objects.filter(is_published=True).order_by('-created_at')[:6]
        recent_found = FoundItem.objects.filter(is_published=True).order_by('-created_at')[:6]
        
        # Get statistics
        total_lost = LostItem.objects.filter(is_published=True).count()
        total_found = FoundItem.objects.filter(is_published=True).count()
        recent_matches = LostItem.objects.filter(status='found').count()
        
        context.update({
            'recent_lost': recent_lost,
            'recent_found': recent_found,
            'total_lost': total_lost,
            'total_found': total_found,
            'recent_matches': recent_matches,
            'lost_form': LostItemForm(),
            'found_form': FoundItemForm(),
        })
        
        return context


class AboutView(TemplateView):
    template_name = 'core/about.html'


class HowItWorksView(TemplateView):
    template_name = 'core/how_it_works.html'


class ContactView(TemplateView):
    template_name = 'core/contact.html'


class PrivacyPolicyView(TemplateView):
    template_name = 'core/privacy_policy.html'


class TermsView(TemplateView):
    template_name = 'core/terms.html'


class SearchView(TemplateView):
    template_name = 'core/search.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '')
        item_type = self.request.GET.get('type', 'all')
        category = self.request.GET.get('category', '')
        
        lost_items = LostItem.objects.filter(is_published=True)
        found_items = FoundItem.objects.filter(is_published=True)
        
        if query:
            lost_items = lost_items.filter(
                Q(name_or_id__icontains=query) |
                Q(description__icontains=query) |
                Q(location_lost__icontains=query)
            )
            found_items = found_items.filter(
                Q(name_or_id__icontains=query) |
                Q(description__icontains=query) |
                Q(location_found__icontains=query)
            )
        
        if category:
            lost_items = lost_items.filter(category_id=category)
            found_items = found_items.filter(category_id=category)
        
        if item_type == 'lost':
            found_items = found_items.none()
        elif item_type == 'found':
            lost_items = lost_items.none()
        
        context.update({
            'query': query,
            'item_type': item_type,
            'selected_category': category,
            'lost_items': lost_items[:20],
            'found_items': found_items[:20],
            'total_results': lost_items.count() + found_items.count(),
        })
        
        return context


def set_language_view(request):
    """Set language preference"""
    if request.method == 'POST':
        language = request.POST.get('language', 'en')
        if language in dict(settings.LANGUAGES):
            activate(language)
            if request.user.is_authenticated:
                request.user.profile.language_pref = language
                request.user.profile.save()
            response = JsonResponse({'success': True, 'language': language})
            response.set_cookie(settings.LANGUAGE_COOKIE_NAME, language)
            return response
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})


def dashboard_data(request):
    """API endpoint for dashboard data"""
    if not request.user.is_authenticated or request.user.email.lower() != settings.ADMIN_EMAIL:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    # Get date range
    days = int(request.GET.get('days', 30))
    start_date = datetime.now() - timedelta(days=days)
    
    # Statistics
    stats = {
        'total_lost': LostItem.objects.count(),
        'total_found': FoundItem.objects.count(),
        'pending_payments': LostItem.objects.filter(status='pending').count(),
        'successful_matches': LostItem.objects.filter(status='found').count(),
        'recent_lost': LostItem.objects.filter(created_at__gte=start_date).count(),
        'recent_found': FoundItem.objects.filter(created_at__gte=start_date).count(),
    }
    
    # Recent activity
    recent_activity = []
    for item in LostItem.objects.filter(created_at__gte=start_date).order_by('-created_at')[:10]:
        recent_activity.append({
            'type': 'lost',
            'id': item.id,
            'title': str(item),
            'date': item.created_at.isoformat(),
            'status': item.status,
        })
    
    for item in FoundItem.objects.filter(created_at__gte=start_date).order_by('-created_at')[:10]:
        recent_activity.append({
            'type': 'found',
            'id': item.id,
            'title': str(item),
            'date': item.created_at.isoformat(),
            'status': item.status,
        })
    
    recent_activity.sort(key=lambda x: x['date'], reverse=True)
    
    return JsonResponse({
        'stats': stats,
        'recent_activity': recent_activity[:10],
    })