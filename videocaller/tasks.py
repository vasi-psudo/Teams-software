from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone
from datetime import timedelta
from .models import Meeting

@shared_task
def send_meeting_reminder(meeting_id):
    """Send reminder email for a scheduled meeting"""
    try:
        meeting = Meeting.objects.get(id=meeting_id)
        if not meeting.reminder_sent:
            # Send email to meeting creator
            subject = f'Reminder: {meeting.title} starts soon!'
            message = f"""
            Your meeting "{meeting.title}" is scheduled for:
            {meeting.scheduled_start.strftime('%B %d, %Y at %I:%M %p')}
            
            Join link: {meeting.full_url}
            Meeting ID: {meeting.meeting_id}
            
            Click the link to join when the meeting starts.
            """
            
            send_mail(
                subject,
                message,
                'noreply@meetclone.com',
                [meeting.creator.email],
                fail_silently=False,
            )
            
            meeting.reminder_sent = True
            meeting.save()
            return f"Reminder sent for meeting {meeting.id}"
    except Meeting.DoesNotExist:
        return f"Meeting {meeting_id} not found"

@shared_task
def check_meeting_reminders():
    """Check for meetings that need reminders (30 minutes before)"""
    now = timezone.now()
    reminder_time = now + timedelta(minutes=30)
    
    # Find meetings starting in about 30 minutes that haven't had reminders
    meetings = Meeting.objects.filter(
        is_scheduled=True,
        scheduled_start__gte=now,
        scheduled_start__lte=reminder_time,
        reminder_sent=False
    )
    
    for meeting in meetings:
        send_meeting_reminder.delay(meeting.id)
    
    return f"Checked reminders for {meetings.count()} meetings"