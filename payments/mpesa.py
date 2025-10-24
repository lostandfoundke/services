import requests
import base64
import json
from datetime import datetime
from django.conf import settings
from django.utils import timezone
from .models import Payment, PaymentSettings


class MpesaClient:
    def __init__(self):
        self.settings = PaymentSettings.get_active_settings()
        if not self.settings:
            raise Exception("No active payment settings found")
        
        self.environment = self.settings.environment
        self.consumer_key = self.settings.consumer_key
        self.consumer_secret = self.settings.consumer_secret
        self.shortcode = self.settings.shortcode
        self.passkey = self.settings.passkey
        self.callback_url = self.settings.callback_url
        
        # Set base URLs based on environment
        if self.environment == 'production':
            self.base_url = 'https://api.safaricom.co.ke'
        else:
            self.base_url = 'https://sandbox.safaricom.co.ke'
    
    def get_access_token(self):
        """Get M-Pesa access token"""
        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        credentials = base64.b64encode(f"{self.consumer_key}:{self.consumer_secret}".encode()).decode()
        
        headers = {
            'Authorization': f'Basic {credentials}',
            'Content-Type': 'application/json'
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json().get('access_token')
        except Exception as e:
            print(f"Error getting access token: {e}")
            return None
    
    def initiate_stk_push(self, phone_number, amount, account_reference, transaction_desc):
        """Initiate STK Push payment"""
        access_token = self.get_access_token()
        if not access_token:
            return {'ResponseCode': '1', 'ResponseDescription': 'Failed to get access token'}
        
        # Clean phone number (remove + and spaces)
        phone_number = str(phone_number).replace('+', '').replace(' ', '')
        if phone_number.startswith('0'):
            phone_number = '254' + phone_number[1:]
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = base64.b64encode(f"{self.shortcode}{self.passkey}{timestamp}".encode()).decode()
        
        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': amount,
            'PartyA': phone_number,
            'PartyB': self.shortcode,
            'PhoneNumber': phone_number,
            'CallBackURL': self.callback_url,
            'AccountReference': account_reference,
            'TransactionDesc': transaction_desc
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error initiating STK push: {e}")
            return {'ResponseCode': '1', 'ResponseDescription': str(e)}
    
    def process_callback(self, callback_data):
        """Process M-Pesa callback"""
        try:
            body = callback_data.get('Body', {})
            stk_callback = body.get('stkCallback', {})
            
            result_code = stk_callback.get('ResultCode')
            result_desc = stk_callback.get('ResultDesc')
            checkout_request_id = stk_callback.get('CheckoutRequestID')
            
            # Find payment by checkout request ID
            try:
                payment = Payment.objects.get(mpesa_checkout_request_id=checkout_request_id)
            except Payment.DoesNotExist:
                print(f"Payment not found for checkout request ID: {checkout_request_id}")
                return {'ResultCode': '1', 'ResultDesc': 'Payment not found'}
            
            # Store callback data
            payment.callback_payload = callback_data
            payment.save()
            
            if result_code == 0:  # Success
                # Extract transaction details
                callback_metadata = stk_callback.get('CallbackMetadata', {})
                items = callback_metadata.get('Item', [])
                
                transaction_id = None
                receipt_number = None
                phone_number = None
                amount = None
                
                for item in items:
                    if item.get('Name') == 'MpesaReceiptNumber':
                        receipt_number = item.get('Value')
                    elif item.get('Name') == 'TransactionDate':
                        transaction_date = item.get('Value')
                    elif item.get('Name') == 'PhoneNumber':
                        phone_number = item.get('Value')
                    elif item.get('Name') == 'Amount':
                        amount = item.get('Value')
                
                # Update payment
                payment.mark_completed(
                    transaction_id=checkout_request_id,
                    receipt_number=receipt_number,
                    phone_number=phone_number
                )
                
                # Handle payment completion logic
                self.handle_payment_completion(payment)
                
                return {'ResultCode': '0', 'ResultDesc': 'Success'}
            else:
                # Payment failed
                payment.mark_failed(result_desc)
                return {'ResultCode': '1', 'ResultDesc': result_desc}
                
        except Exception as e:
            print(f"Error processing callback: {e}")
            return {'ResultCode': '1', 'ResultDesc': str(e)}
    
    def handle_payment_completion(self, payment):
        """Handle logic when payment is completed"""
        if payment.purpose == 'lost_post_fee':
            # Publish the lost item
            try:
                from items.models import LostItem
                lost_item = LostItem.objects.get(payment=payment)
                lost_item.is_published = True
                lost_item.status = 'published'
                lost_item.save()
                
                # Trigger matching
                self.trigger_matching(lost_item)
                
            except LostItem.DoesNotExist:
                print(f"Lost item not found for payment {payment.id}")
        
        elif payment.purpose == 'unlock_fee':
            # Grant access to contact details
            try:
                from items.models import MatchRecord
                match_record = MatchRecord.objects.filter(unlock_payment=payment).first()
                if match_record:
                    match_record.found_item.contact_visible_to.add(payment.user)
                    match_record.status = 'unlocked'
                    match_record.save()
            except Exception as e:
                print(f"Error granting contact access: {e}")
    
    def trigger_matching(self, lost_item):
        """Trigger matching process for a new lost item"""
        try:
            from items.models import FoundItem, MatchRecord
            
            # Find potential matches
            potential_matches = FoundItem.objects.filter(
                category=lost_item.category,
                is_published=True,
                status='published'
            )
            
            # Simple matching logic (can be enhanced)
            for found_item in potential_matches:
                confidence_score = 0.0
                matched_fields = {}
                
                # Check name/ID match
                if lost_item.name_or_id and found_item.name_or_id:
                    if lost_item.name_or_id.lower() == found_item.name_or_id.lower():
                        confidence_score += 0.6
                        matched_fields['name_or_id'] = True
                
                # Check location match
                if lost_item.location_lost and found_item.location_found:
                    if lost_item.location_lost.lower() in found_item.location_found.lower() or \
                       found_item.location_found.lower() in lost_item.location_lost.lower():
                        confidence_score += 0.3
                        matched_fields['location'] = True
                
                # Check date proximity (within 7 days)
                if lost_item.date_lost and found_item.date_found:
                    date_diff = abs((lost_item.date_lost - found_item.date_found).days)
                    if date_diff <= 7:
                        confidence_score += 0.1
                        matched_fields['date_proximity'] = True
                
                # Create match record if confidence is high enough
                if confidence_score >= 0.5:
                    match_record, created = MatchRecord.objects.get_or_create(
                        lost_item=lost_item,
                        found_item=found_item,
                        defaults={
                            'confidence_score': confidence_score,
                            'matched_fields': matched_fields
                        }
                    )
                    
                    if created:
                        # Send notifications (implement notification logic)
                        self.send_match_notifications(match_record)
        
        except Exception as e:
            print(f"Error triggering matching: {e}")
    
    def send_match_notifications(self, match_record):
        """Send notifications for a new match"""
        try:
            # Send email notifications
            from django.core.mail import send_mail
            from django.conf import settings
            
            # Email to lost item owner
            send_mail(
                subject='Potential Match Found for Your Lost Item',
                message=f'A potential match has been found for your lost item: {match_record.lost_item.name_or_id}. '
                       f'Please check your dashboard for details.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[match_record.lost_item.owner.email],
                fail_silently=True
            )
            
            # Email to found item owner
            send_mail(
                subject='Potential Match Found for Your Found Item',
                message=f'A potential match has been found for your found item: {match_record.found_item.name_or_id}. '
                       f'Please check your dashboard for details.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[match_record.found_item.finder.email],
                fail_silently=True
            )
            
            # Update match record
            match_record.notified_at = timezone.now()
            match_record.status = 'notified'
            match_record.save()
            
        except Exception as e:
            print(f"Error sending notifications: {e}")