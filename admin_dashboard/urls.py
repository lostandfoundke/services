from django.urls import path
from . import views

app_name = 'admin_dashboard'

urlpatterns = [
    path('', views.AdminDashboardView.as_view(), name='index'),
    path('users/', views.UsersView.as_view(), name='users'),
    path('items/', views.ItemsView.as_view(), name='items'),
    path('matches/', views.MatchesView.as_view(), name='matches'),
    path('payments/', views.PaymentsView.as_view(), name='payments'),
    path('settings/', views.SettingsView.as_view(), name='settings'),
    path('reports/', views.ReportsView.as_view(), name='reports'),
]