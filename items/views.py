from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.urls import reverse_lazy
from django.db.models import Q
from django.http import JsonResponse
from django.conf import settings
from .models import LostItem, FoundItem, MatchRecord
from .forms import LostItemForm, FoundItemForm
from payments.models import Payment, PaymentSettings
from payments.mpesa import MpesaClient
import datetime


class LostItemListView(ListView):
    model = LostItem
    template_name = 'items/lost_items.html'
    context_object_name = 'items'
    paginate_by = 20
    
    def get_queryset(self):
        return LostItem.objects.filter(is_published=True).order_by('-created_at')


class FoundItemListView(ListView):
    model = FoundItem
    template_name = 'items/found_items.html'
    context_object_name = 'items'
    paginate_by = 20
    
    def get_queryset(self):
        return FoundItem.objects.filter(is_published=True).order_by('-created_at')


class LostItemDetailView(DetailView):
    model = LostItem
    template_name = 'items/lost_item_detail.html'
    context_object_name = 'item'
    
    def get_queryset(self):
        return LostItem.objects.filter(is_published=True)


class FoundItemDetailView(DetailView):
    model = FoundItem
    template_name = 'items/found_item_detail.html'
    context_object_name = 'item'
    
    def get_queryset(self):
        return FoundItem.objects.filter(is_published=True)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        item = self.get_object()
        
        # Check if user can view contact details
        can_view_contact = False
        if self.request.user.is_authenticated:
            can_view_contact = item.is_contact_visible_to(self.request.user)
        
        context['can_view_contact'] = can_view_contact
        return context


class PostLostItemView(LoginRequiredMixin, CreateView):
    model = LostItem
    form_class = LostItemForm
    template_name = 'items/post_lost.html'
    success_url = reverse_lazy('items:my_items')
    
    def form_valid(self, form):
        form.instance.owner = self.request.user
        
        # Create payment record
        payment_settings = PaymentSettings.get_active_settings()
        if not payment_settings:
            messages.error(self.request, _('Payment system is currently unavailable. Please try again later.'))
            return self.form_invalid(form)
        
        payment = Payment.objects.create(
            user=self.request.user,
            amount=payment_settings.lost_post_fee,
            purpose='lost_post_fee'
        )
        
        form.instance.payment = payment
        response = super().form_valid(form)
        
        # Trigger M-Pesa payment
        mpesa_client = MpesaClient()
        phone_number = form.cleaned_data.get('contact_phone')
        
        if phone_number:
            payment_response = mpesa_client.initiate_stk_push(
                phone_number=str(phone_number),
                amount=float(payment_settings.lost_post_fee),
                account_reference=f"LOST_{form.instance.id}",
                transaction_desc="Lost item posting fee"
            )
            
            if payment_response.get('ResponseCode') == '0':
                payment.mpesa_checkout_request_id = payment_response.get('CheckoutRequestID')
                payment.status = 'processing'
                payment.save()
                
                messages.success(self.request, _(
                    'Lost item posted successfully! Please complete the Ksh. %(amount)s payment on your phone to publish your item.'
                ) % {'amount': payment_settings.lost_post_fee})
            else:
                messages.warning(self.request, _(
                    'Item saved but payment initiation failed. Please check your phone number and try again.'
                ))
        
        return response


class PostFoundItemView(LoginRequiredMixin, CreateView):
    model = FoundItem
    form_class = FoundItemForm
    template_name = 'items/post_found.html'
    success_url = reverse_lazy('items:my_items')
    
    def form_valid(self, form):
        form.instance.finder = self.request.user
        form.instance.is_published = True
        messages.success(self.request, _('Found item posted successfully!'))
        return super().form_valid(form)


class MyItemsView(LoginRequiredMixin, ListView):
    template_name = 'items/my_items.html'
    context_object_name = 'items'
    paginate_by = 20
    
    def get_queryset(self):
        lost_items = LostItem.objects.filter(owner=self.request.user)
        found_items = FoundItem.objects.filter(finder=self.request.user)
        
        # Combine and sort by creation date
        all_items = []
        for item in lost_items:
            all_items.append({
                'type': 'lost',
                'item': item,
                'created_at': item.created_at
            })
        
        for item in found_items:
            all_items.append({
                'type': 'found',
                'item': item,
                'created_at': item.created_at
            })
        
        return sorted(all_items, key=lambda x: x['created_at'], reverse=True)


class UnlockContactView(LoginRequiredMixin, DetailView):
    model = FoundItem
    template_name = 'items/unlock_contact.html'
    context_object_name = 'item'
    
    def get_queryset(self):
        return FoundItem.objects.filter(is_published=True)
    
    def post(self, request, *args, **kwargs):
        item = self.get_object()
        
        # Check if already unlocked
        if item.is_contact_visible_to(request.user):
            messages.info(request, _('Contact details are already visible to you.'))
            return redirect('items:found_item_detail', pk=item.pk)
        
        # Create payment record
        payment_settings = PaymentSettings.get_active_settings()
        if not payment_settings:
            messages.error(request, _('Payment system is currently unavailable. Please try again later.'))
            return redirect('items:found_item_detail', pk=item.pk)
        
        # Check for existing payment
        existing_payment = Payment.objects.filter(
            user=request.user,
            purpose='unlock_fee',
            status='completed'
        ).first()
        
        if existing_payment:
            # Grant access
            item.contact_visible_to.add(request.user)
            messages.success(request, _('Contact details unlocked successfully!'))
            return redirect('items:found_item_detail', pk=item.pk)
        
        # Create new payment
        payment = Payment.objects.create(
            user=request.user,
            amount=payment_settings.unlock_fee,
            purpose='unlock_fee'
        )
        
        # Trigger M-Pesa payment
        mpesa_client = MpesaClient()
        phone_number = request.user.profile.phone if hasattr(request.user, 'profile') else None
        
        if phone_number:
            payment_response = mpesa_client.initiate_stk_push(
                phone_number=str(phone_number),
                amount=float(payment_settings.unlock_fee),
                account_reference=f"UNLOCK_{item.id}",
                transaction_desc="Contact unlock fee"
            )
            
            if payment_response.get('ResponseCode') == '0':
                payment.mpesa_checkout_request_id = payment_response.get('CheckoutRequestID')
                payment.status = 'processing'
                payment.save()
                
                messages.success(request, _(
                    'Payment request sent! Please complete the Ksh. %(amount)s payment on your phone to unlock contact details.'
                ) % {'amount': payment_settings.unlock_fee})
            else:
                messages.warning(request, _(
                    'Payment initiation failed. Please check your phone number and try again.'
                ))
        else:
            messages.error(request, _('Please add a phone number to your profile to make payments.'))
        
        return redirect('items:found_item_detail', pk=item.pk)


def search_items(request):
    """AJAX search endpoint"""
    query = request.GET.get('q', '')
    item_type = request.GET.get('type', 'all')
    category = request.GET.get('category', '')
    
    results = {
        'lost': [],
        'found': []
    }
    
    if len(query) >= 3:  # Minimum search length
        # Search lost items
        if item_type in ['all', 'lost']:
            lost_items = LostItem.objects.filter(is_published=True)
            if query:
                lost_items = lost_items.filter(
                    Q(name_or_id__icontains=query) |
                    Q(description__icontains=query)
                )
            if category:
                lost_items = lost_items.filter(category_id=category)
            
            for item in lost_items[:5]:
                results['lost'].append({
                    'id': item.id,
                    'name': item.name_or_id,
                    'description': item.description[:100] + '...',
                    'category': item.category.name_en,
                    'date': item.date_lost.strftime('%Y-%m-%d'),
                    'url': item.get_absolute_url()
                })
        
        # Search found items
        if item_type in ['all', 'found']:
            found_items = FoundItem.objects.filter(is_published=True)
            if query:
                found_items = found_items.filter(
                    Q(name_or_id__icontains=query) |
                    Q(description__icontains=query)
                )
            if category:
                found_items = found_items.filter(category_id=category)
            
            for item in found_items[:5]:
                results['found'].append({
                    'id': item.id,
                    'name': item.name_or_id or 'Unknown Item',
                    'description': item.description[:100] + '...',
                    'category': item.category.name_en,
                    'date': item.date_found.strftime('%Y-%m-%d'),
                    'url': item.get_absolute_url()
                })
    
    return JsonResponse(results)


def check_payment_status(request, payment_id):
    """Check payment status"""
    try:
        payment = Payment.objects.get(id=payment_id, user=request.user)
        return JsonResponse({
            'status': payment.status,
            'transaction_id': payment.mpesa_transaction_id,
            'receipt_number': payment.mpesa_receipt_number
        })
    except Payment.DoesNotExist:
        return JsonResponse({'error': 'Payment not found'}, status=404)