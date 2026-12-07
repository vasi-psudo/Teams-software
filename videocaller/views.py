from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime
import calendar
import time
import hashlib
import base64
import uuid
import random
import string
from django.shortcuts import get_object_or_404
from django.http import HttpResponseRedirect
from .models import Meeting
from .forms import ScheduleMeetingForm

@login_required
def delete_meeting(request, meeting_id):
    meeting = get_object_or_404(Meeting, id=meeting_id, creator=request.user)
    meeting.delete()
    return HttpResponseRedirect(reverse('home'))

# Modify the home view to include scheduled meetings
@login_required
def home(request):
    meetings = Meeting.objects.filter(creator=request.user).order_by('-created_at')
    for meeting in meetings:
        meeting.full_url = request.build_absolute_uri(
            reverse('call_room', args=[meeting.room_name])
        )
    
    # Get upcoming scheduled meetings (future start time)
    upcoming = Meeting.objects.filter(
        creator=request.user,
        is_scheduled=True,
        scheduled_start__gt=timezone.now()
    ).order_by('scheduled_start')
    
    return render(request, 'videocaller/home.html', {
        'meetings': meetings,
        'upcoming': upcoming
    })
def call_room(request, room_name):
    host = request.get_host()
    if 'ngrok' in host:
        base_url = f'https://{host}'
    else:
        base_url = request.build_absolute_uri('/').rstrip('/')
    
    meeting_url = f'{base_url}{request.path}'
    
    context = {
        'room_name': room_name,
        'meeting_url': meeting_url,
        # ... other context
    }
    return render(request, 'videocaller/call.html', context)

def turn_credentials(request):
    secret = settings.TURN_SHARED_SECRET
    expiry = int(time.time()) + 3600
    username = str(expiry)
    password = base64.b64encode(
        hashlib.sha1(f"{username}:{secret}".encode()).digest()
    ).decode()
    return JsonResponse({
        'uris': ['turn:your-turn-server.com:3478'],
        'username': username,
        'password': password,
    })

@login_required
def create_meeting(request):
    room_name = str(uuid.uuid4())[:8]
    meeting = Meeting.objects.create(
        room_name=room_name,
        creator=request.user,
        title=f"Meeting with {request.user.username}"
    )
    return redirect('call_room', room_name=meeting.room_name)

def register(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']
        
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'videocaller/register.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
            return render(request, 'videocaller/register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'videocaller/register.html')
        
        user = User.objects.create_user(username=username, email=email, password=password)
        user.save()
        messages.success(request, 'Registration successful. You can now log in.')
        return redirect('login')
    
    return render(request, 'videocaller/register.html')

@login_required
def schedule_meeting(request):
    if request.method == 'POST':
        form = ScheduleMeetingForm(request.POST)
        if form.is_valid():
            meeting = form.save(commit=False)
            meeting.creator = request.user
            meeting.is_scheduled = True
            meeting.room_name = str(uuid.uuid4())[:8]
            meeting.meeting_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
            meeting.save()
            
            messages.success(request, f'Meeting scheduled! Meeting ID: {meeting.meeting_id}')
            return redirect('calendar_view')
    else:
        form = ScheduleMeetingForm()
    
    return render(request, 'videocaller/schedule_meeting.html', {'form': form})

@login_required
def calendar_view(request):
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))

    # Define month start and end
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)

    meetings = Meeting.objects.filter(
        creator=request.user,
        is_scheduled=True,
        scheduled_start__gte=start_date,
        scheduled_start__lt=end_date
    ).order_by('scheduled_start')

    # Group meetings by day
    meetings_by_day = {}
    for meeting in meetings:
        day = meeting.scheduled_start.day
        meetings_by_day.setdefault(day, []).append(meeting)

    # Build calendar matrix with meeting data per day
    cal = calendar.monthcalendar(year, month)
    month_days = []
    for week in cal:
        week_data = []
        for day in week:
            week_data.append({
                'day': day,
                'meetings': meetings_by_day.get(day, []) if day != 0 else []
            })
        month_days.append(week_data)

    context = {
        'month_days': month_days,
        'year': year,
        'month': month,
        'month_name': calendar.month_name[month],
        'prev_month': month - 1 if month > 1 else 12,
        'prev_year': year if month > 1 else year - 1,
        'next_month': month + 1 if month < 12 else 1,
        'next_year': year if month < 12 else year + 1,
    }
    return render(request, 'videocaller/calendar.html', context)

@login_required
def join_with_id(request):
    if request.method == 'POST':
        meeting_id = request.POST.get('meeting_id', '').strip().upper()
        try:
            meeting = Meeting.objects.get(meeting_id=meeting_id)
            if meeting.is_scheduled and meeting.scheduled_start > timezone.now():
                messages.warning(request, 'This meeting hasn\'t started yet!')
                return redirect('calendar_view')
            return redirect('call_room', room_name=meeting.room_name)
        except Meeting.DoesNotExist:
            messages.error(request, 'Invalid Meeting ID')
    
    return render(request, 'videocaller/join_with_id.html')