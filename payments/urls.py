from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('mpesa/callback/', views.MpesaCallbackView.as_view(), name='mpesa_callback'),
    path('status/<int:payment_id>/', views.PaymentStatusView.as_view(), name='payment_status'),
    path('history/', views.PaymentHistoryView.as_view(), name='payment_history'),
    path('test-connection/', views.test_mpesa_connection, name='test_mpesa_connection'),
]