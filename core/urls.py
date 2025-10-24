from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('how-it-works/', views.HowItWorksView.as_view(), name='how_it_works'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    path('privacy-policy/', views.PrivacyPolicyView.as_view(), name='privacy_policy'),
    path('terms/', views.TermsView.as_view(), name='terms'),
    path('search/', views.SearchView.as_view(), name='search'),
    path('set-language/', views.set_language_view, name='set_language'),
    path('api/dashboard-data/', views.dashboard_data, name='dashboard_data'),
]