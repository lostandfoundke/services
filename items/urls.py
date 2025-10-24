from django.urls import path
from . import views

app_name = 'items'

urlpatterns = [
    path('lost/', views.LostItemListView.as_view(), name='lost_items'),
    path('found/', views.FoundItemListView.as_view(), name='found_items'),
    path('lost/<int:pk>/', views.LostItemDetailView.as_view(), name='lost_item_detail'),
    path('found/<int:pk>/', views.FoundItemDetailView.as_view(), name='found_item_detail'),
    path('post-lost/', views.PostLostItemView.as_view(), name='post_lost'),
    path('post-found/', views.PostFoundItemView.as_view(), name='post_found'),
    path('my-items/', views.MyItemsView.as_view(), name='my_items'),
    path('unlock-contact/<int:pk>/', views.UnlockContactView.as_view(), name='unlock_contact'),
    path('api/search/', views.search_items, name='api_search'),
    path('api/check-payment/<int:payment_id>/', views.check_payment_status, name='check_payment'),
]