from django import forms
from .models import Profile,SwapOffer

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['first_name', 'last_name', 'mobile_number', 'aadhaar_number', 'address']

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['first_name', 'last_name', 'mobile_number', 'aadhaar_number', 'address']