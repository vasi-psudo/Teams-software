from django import forms
from .models import Meeting
from django.utils import timezone

class ScheduleMeetingForm(forms.ModelForm):
    class Meta:
        model = Meeting
        fields = ['title', 'scheduled_start', 'scheduled_end']
        widgets = {
            'scheduled_start': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'scheduled_end': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Meeting title'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('scheduled_start')
        end = cleaned_data.get('scheduled_end')
        
        if start and end and start >= end:
            raise forms.ValidationError("End time must be after start time")
        
        if start and start < timezone.now():
            raise forms.ValidationError("Start time must be in the future")
        
        return cleaned_data