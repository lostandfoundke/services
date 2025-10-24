from django.shortcuts import render
from django.views.generic import View
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from .models import Payment
from .mpesa import MpesaClient
import json


@method_decorator(csrf_exempt, name='dispatch')
class MpesaCallbackView(View):
    """Handle M-Pesa payment callbacks"""
    
    def post(self, request, *args, **kwargs):
        try:
            callback_data = json.loads(request.body)
            
            # Process callback
            mpesa_client = MpesaClient()
            response = mpesa_client.process_callback(callback_data)
            
            return JsonResponse(response)
            
        except json.JSONDecodeError:
            return JsonResponse({
                'ResultCode': '1',
                'ResultDesc': 'Invalid JSON data'
            })
        except Exception as e:
            return JsonResponse({
                'ResultCode': '1',
                'ResultDesc': str(e)
            })


class PaymentStatusView(View):
    """Check payment status"""
    
    def get(self, request, payment_id, *args, **kwargs):
        try:
            payment = Payment.objects.get(id=payment_id, user=request.user)
            
            return JsonResponse({
                'id': payment.id,
                'status': payment.status,
                'amount': float(payment.amount),
                'purpose': payment.get_purpose_display(),
                'transaction_id': payment.mpesa_transaction_id,
                'receipt_number': payment.mpesa_receipt_number,
                'created_at': payment.created_at.isoformat(),
                'verified_at': payment.verified_at.isoformat() if payment.verified_at else None
            })
            
        except Payment.DoesNotExist:
            return JsonResponse({
                'error': _('Payment not found')
            }, status=404)


class PaymentHistoryView(View):
    """View payment history"""
    
    def get(self, request, *args, **kwargs):
        payments = Payment.objects.filter(user=request.user).order_by('-created_at')
        
        payment_list = []
        for payment in payments:
            payment_list.append({
                'id': payment.id,
                'amount': float(payment.amount),
                'purpose': payment.get_purpose_display(),
                'status': payment.get_status_display(),
                'transaction_id': payment.mpesa_transaction_id,
                'receipt_number': payment.mpesa_receipt_number,
                'created_at': payment.created_at.strftime('%Y-%m-%d %H:%M'),
                'verified_at': payment.verified_at.strftime('%Y-%m-%d %H:%M') if payment.verified_at else None
            })
        
        return JsonResponse({
            'payments': payment_list,
            'total': payments.count()
        })


def test_mpesa_connection(request):
    """Test M-Pesa connection (admin only)"""
    if not request.user.is_authenticated or request.user.email.lower() != settings.ADMIN_EMAIL:
        return JsonResponse({'error': 'Unauthorized'}, status=401)
    
    try:
        mpesa_client = MpesaClient()
        access_token = mpesa_client.get_access_token()
        
        if access_token:
            return JsonResponse({
                'success': True,
                'message': 'M-Pesa connection successful',
                'environment': mpesa_client.environment
            })
        else:
            return JsonResponse({
                'success': False,
                'message': 'Failed to get access token',
                'environment': mpesa_client.environment
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })