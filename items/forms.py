from django import forms
from django.utils.translation import gettext_lazy as _
from .models import LostItem, FoundItem
from core.models import Category
from phonenumber_field.formfields import PhoneNumberField


class LostItemForm(forms.ModelForm):
    contact_phone = PhoneNumberField(
        region='KE',
        widget=forms.TextInput(attrs={
            'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'placeholder': _('e.g., +254712345678')
        })
    )
    
    class Meta:
        model = LostItem
        fields = ['category', 'name_or_id', 'description', 'location_lost', 'date_lost', 'images', 'contact_phone', 'contact_email']
        widgets = {
            'category': forms.Select(attrs={
                'class': 'form-select w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
            }),
            'name_or_id': forms.TextInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': _('Name on ID card or item identifier')
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'rows': 4,
                'placeholder': _('Describe the item, where and when you lost it, any distinguishing features...')
            }),
            'location_lost': forms.TextInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': _('e.g., Nairobi CBD, Kenyatta University, etc.')
            }),
            'date_lost': forms.DateInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'type': 'date'
            }),
            'images': forms.FileInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'accept': 'image/*'
            }),
            'contact_email': forms.EmailInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': _('your.email@example.com')
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = _('Select category')
        self.fields['category'].queryset = Category.objects.filter(is_active=True)
    
    def clean_date_lost(self):
        date_lost = self.cleaned_data.get('date_lost')
        if date_lost and date_lost > datetime.date.today():
            raise forms.ValidationError(_('Date lost cannot be in the future.'))
        return date_lost


class FoundItemForm(forms.ModelForm):
    contact_phone = PhoneNumberField(
        region='KE',
        widget=forms.TextInput(attrs={
            'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'placeholder': _('e.g., +254712345678')
        })
    )
    
    class Meta:
        model = FoundItem
        fields = ['category', 'name_or_id', 'description', 'location_found', 'date_found', 'images', 'contact_phone', 'contact_email']
        widgets = {
            'category': forms.Select(attrs={
                'class': 'form-select w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
            }),
            'name_or_id': forms.TextInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': _('Name on ID card or item identifier (if available)')
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'rows': 4,
                'placeholder': _('Describe the item, where and when you found it, any distinguishing features...')
            }),
            'location_found': forms.TextInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': _('e.g., Nairobi CBD, Kenyatta University, etc.')
            }),
            'date_found': forms.DateInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'type': 'date'
            }),
            'images': forms.FileInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'accept': 'image/*'
            }),
            'contact_email': forms.EmailInput(attrs={
                'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
                'placeholder': _('your.email@example.com')
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = _('Select category')
        self.fields['category'].queryset = Category.objects.filter(is_active=True)
        self.fields['name_or_id'].required = False
    
    def clean_date_found(self):
        date_found = self.cleaned_data.get('date_found')
        if date_found and date_found > datetime.date.today():
            raise forms.ValidationError(_('Date found cannot be in the future.'))
        return date_found


class SearchForm(forms.Form):
    query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-input w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500',
            'placeholder': _('Search by name, ID number, or description...')
        })
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True),
        required=False,
        empty_label=_('All Categories'),
        widget=forms.Select(attrs={
            'class': 'form-select w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
        })
    )
    item_type = forms.ChoiceField(
        choices=[
            ('all', _('All Items')),
            ('lost', _('Lost Items Only')),
            ('found', _('Found Items Only'))
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500'
        })
    )