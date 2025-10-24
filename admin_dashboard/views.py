from django.shortcuts import render, redirect
from django.views.generic import TemplateView
from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import JsonResponse, HttpResponse
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
from items.models import LostItem, FoundItem, MatchRecord, Reward
from payments.models import Payment, PaymentSettings
from core.models import UserProfile, AuditLog, SiteSettings
from django.core.mail import send_mail
import csv
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet


class AdminRequiredMixin(UserPassesTestMixin):
    """Mixin to ensure only admin can access views"""
    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.email.lower() == settings.ADMIN_EMAIL


class AdminDashboardView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Date range for statistics
        days = int(self.request.GET.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Statistics
        stats = {
            'total_users': UserProfile.objects.count(),
            'total_lost': LostItem.objects.count(),
            'total_found': FoundItem.objects.count(),
            'pending_payments': LostItem.objects.filter(status='pending').count(),
            'successful_matches': MatchRecord.objects.filter(status='completed').count(),
            'total_revenue': Payment.objects.filter(status='completed').aggregate(
                total=Sum('amount')
            )['total'] or 0,
            'recent_revenue': Payment.objects.filter(
                status='completed',
                created_at__gte=start_date
            ).aggregate(total=Sum('amount'))['total'] or 0,
        }
        
        # Recent activity
        recent_activity = AuditLog.objects.filter(
            timestamp__gte=start_date
        ).order_by('-timestamp')[:20]
        
        # Pending items
        pending_lost = LostItem.objects.filter(status='pending').order_by('-created_at')[:10]
        pending_matches = MatchRecord.objects.filter(status='notified').order_by('-created_at')[:10]
        
        # Chart data
        chart_data = self.get_chart_data(days)
        
        context.update({
            'stats': stats,
            'recent_activity': recent_activity,
            'pending_lost': pending_lost,
            'pending_matches': pending_matches,
            'chart_data': chart_data,
            'days': days,
        })
        
        return context
    
    def get_chart_data(self, days):
        """Get data for charts"""
        start_date = timezone.now() - timedelta(days=days)
        
        # Daily registrations
        daily_registrations = []
        for i in range(days):
            date = start_date + timedelta(days=i)
            next_date = date + timedelta(days=1)
            count = UserProfile.objects.filter(
                created_at__gte=date,
                created_at__lt=next_date
            ).count()
            daily_registrations.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })
        
        # Daily payments
        daily_payments = []
        for i in range(days):
            date = start_date + timedelta(days=i)
            next_date = date + timedelta(days=1)
            payments = Payment.objects.filter(
                status='completed',
                verified_at__gte=date,
                verified_at__lt=next_date
            ).aggregate(total=Sum('amount'))['total'] or 0
            daily_payments.append({
                'date': date.strftime('%Y-%m-%d'),
                'amount': float(payments)
            })
        
        return {
            'registrations': daily_registrations,
            'payments': daily_payments,
        }


class UsersView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/users.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        users = UserProfile.objects.select_related('user').order_by('-created_at')
        
        # Search and filter
        search = self.request.GET.get('search', '')
        if search:
            users = users.filter(
                Q(user__username__icontains=search) |
                Q(user__email__icontains=search) |
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(phone__icontains=search)
            )
        
        context['users'] = users
        context['search'] = search
        
        return context


class ItemsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/items.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        item_type = self.request.GET.get('type', 'all')
        status = self.request.GET.get('status', 'all')
        
        lost_items = LostItem.objects.select_related('owner', 'category', 'payment')
        found_items = FoundItem.objects.select_related('finder', 'category')
        
        # Filter by status
        if status != 'all':
            if item_type in ['all', 'lost']:
                lost_items = lost_items.filter(status=status)
            if item_type in ['all', 'found']:
                found_items = found_items.filter(status=status)
        
        # Combine items
        items = []
        if item_type in ['all', 'lost']:
            for item in lost_items.order_by('-created_at'):
                items.append({'type': 'lost', 'item': item, 'created_at': item.created_at})
        
        if item_type in ['all', 'found']:
            for item in found_items.order_by('-created_at'):
                items.append({'type': 'found', 'item': item, 'created_at': item.created_at})
        
        items.sort(key=lambda x: x['created_at'], reverse=True)
        
        context.update({
            'items': items,
            'item_type': item_type,
            'status': status,
        })
        
        return context


class MatchesView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/matches.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        status = self.request.GET.get('status', 'all')
        
        matches = MatchRecord.objects.select_related(
            'lost_item', 'found_item', 'lost_item__owner', 'found_item__finder'
        ).order_by('-created_at')
        
        if status != 'all':
            matches = matches.filter(status=status)
        
        context.update({
            'matches': matches,
            'status': status,
        })
        
        return context


class PaymentsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/payments.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        status = self.request.GET.get('status', 'all')
        purpose = self.request.GET.get('purpose', 'all')
        
        payments = Payment.objects.select_related('user').order_by('-created_at')
        
        if status != 'all':
            payments = payments.filter(status=status)
        
        if purpose != 'all':
            payments = payments.filter(purpose=purpose)
        
        # Calculate totals
        total_amount = payments.filter(status='completed').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        context.update({
            'payments': payments,
            'status': status,
            'purpose': purpose,
            'total_amount': total_amount,
        })
        
        return context


class SettingsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/settings.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        payment_settings = PaymentSettings.get_active_settings()
        site_settings = SiteSettings.objects.all()
        
        context.update({
            'payment_settings': payment_settings,
            'site_settings': site_settings,
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        # Update settings
        setting_type = request.POST.get('setting_type')
        
        if setting_type == 'payment':
            # Update payment settings
            PaymentSettings.objects.update_or_create(
                id=request.POST.get('setting_id', 1),
                defaults={
                    'consumer_key': request.POST.get('consumer_key'),
                    'consumer_secret': request.POST.get('consumer_secret'),
                    'shortcode': request.POST.get('shortcode'),
                    'passkey': request.POST.get('passkey'),
                    'callback_url': request.POST.get('callback_url'),
                    'lost_post_fee': request.POST.get('lost_post_fee', 10),
                    'unlock_fee': request.POST.get('unlock_fee', 20),
                }
            )
            messages.success(request, _('Payment settings updated successfully.'))
        
        elif setting_type == 'site':
            # Update site settings
            for key, value in request.POST.items():
                if key.startswith('site_'):
                    setting_key = key.replace('site_', '')
                    SiteSettings.objects.update_or_create(
                        key=setting_key,
                        defaults={'value': value}
                    )
            messages.success(request, _('Site settings updated successfully.'))
        
        return redirect('admin_dashboard:settings')


class ReportsView(AdminRequiredMixin, TemplateView):
    template_name = 'admin_dashboard/reports.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        report_type = self.request.GET.get('type', 'overview')
        date_from = self.request.GET.get('from', (timezone.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
        date_to = self.request.GET.get('to', timezone.now().strftime('%Y-%m-%d'))
        
        context.update({
            'report_type': report_type,
            'date_from': date_from,
            'date_to': date_to,
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        report_type = request.POST.get('report_type')
        format_type = request.POST.get('format', 'csv')
        date_from = request.POST.get('date_from')
        date_to = request.POST.get('date_to')
        
        # Parse dates
        try:
            start_date = datetime.strptime(date_from, '%Y-%m-%d')
            end_date = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
        except ValueError:
            messages.error(request, _('Invalid date format.'))
            return redirect('admin_dashboard:reports')
        
        # Generate report data
        if report_type == 'payments':
            data = self.generate_payments_report(start_date, end_date)
            filename = f'payments_report_{date_from}_{date_to}'
        elif report_type == 'items':
            data = self.generate_items_report(start_date, end_date)
            filename = f'items_report_{date_from}_{date_to}'
        elif report_type == 'matches':
            data = self.generate_matches_report(start_date, end_date)
            filename = f'matches_report_{date_from}_{date_to}'
        else:
            messages.error(request, _('Invalid report type.'))
            return redirect('admin_dashboard:reports')
        
        # Generate file
        if format_type == 'csv':
            return self.generate_csv_response(data, filename)
        elif format_type == 'pdf':
            return self.generate_pdf_response(data, filename, report_type)
        else:
            messages.error(request, _('Invalid format type.'))
            return redirect('admin_dashboard:reports')
    
    def generate_payments_report(self, start_date, end_date):
        payments = Payment.objects.filter(
            created_at__gte=start_date,
            created_at__lt=end_date
        ).select_related('user')
        
        return {
            'headers': ['ID', 'Date', 'User', 'Amount', 'Purpose', 'Status', 'Transaction ID', 'Receipt Number'],
            'rows': [
                [
                    str(p.id),
                    p.created_at.strftime('%Y-%m-%d %H:%M'),
                    p.user.get_full_name() or p.user.username,
                    str(p.amount),
                    p.get_purpose_display(),
                    p.get_status_display(),
                    p.mpesa_transaction_id or '',
                    p.mpesa_receipt_number or ''
                ] for p in payments
            ]
        }
    
    def generate_items_report(self, start_date, end_date):
        lost_items = LostItem.objects.filter(
            created_at__gte=start_date,
            created_at__lt=end_date
        ).select_related('owner', 'category')
        
        found_items = FoundItem.objects.filter(
            created_at__gte=start_date,
            created_at__lt=end_date
        ).select_related('finder', 'category')
        
        # Combine items
        all_items = []
        for item in lost_items:
            all_items.append({
                'type': 'Lost',
                'id': item.id,
                'date': item.created_at,
                'user': item.owner.get_full_name() or item.owner.username,
                'category': item.category.name_en,
                'name': item.name_or_id,
                'status': item.get_status_display()
            })
        
        for item in found_items:
            all_items.append({
                'type': 'Found',
                'id': item.id,
                'date': item.created_at,
                'user': item.finder.get_full_name() or item.finder.username,
                'category': item.category.name_en,
                'name': item.name_or_id or 'Unknown',
                'status': item.get_status_display()
            })
        
        all_items.sort(key=lambda x: x['date'])
        
        return {
            'headers': ['Type', 'ID', 'Date', 'User', 'Category', 'Name/ID', 'Status'],
            'rows': [
                [
                    item['type'],
                    str(item['id']),
                    item['date'].strftime('%Y-%m-%d %H:%M'),
                    item['user'],
                    item['category'],
                    item['name'],
                    item['status']
                ] for item in all_items
            ]
        }
    
    def generate_matches_report(self, start_date, end_date):
        matches = MatchRecord.objects.filter(
            created_at__gte=start_date,
            created_at__lt=end_date
        ).select_related('lost_item', 'found_item')
        
        return {
            'headers': ['ID', 'Date', 'Lost Item', 'Found Item', 'Confidence', 'Status'],
            'rows': [
                [
                    str(m.id),
                    m.created_at.strftime('%Y-%m-%d %H:%M'),
                    f"{m.lost_item.name_or_id} ({m.lost_item.owner.username})",
                    f"{m.found_item.name_or_id or 'Unknown'} ({m.found_item.finder.username})",
                    f"{m.confidence_score:.2f}",
                    m.get_status_display()
                ] for m in matches
            ]
        }
    
    def generate_csv_response(self, data, filename):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(data['headers'])
        writer.writerows(data['rows'])
        
        return response
    
    def generate_pdf_response(self, data, filename, report_type):
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'
        
        doc = SimpleDocTemplate(response, pagesize=letter)
        elements = []
        
        # Title
        styles = getSampleStyleSheet()
        title = Paragraph(f"Lost & Found Kenya - {report_type.title()} Report", styles['Title'])
        elements.append(title)
        
        # Table
        table_data = [data['headers']] + data['rows']
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        doc.build(elements)
        
        return response