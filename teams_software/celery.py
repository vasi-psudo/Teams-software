import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'teams_software.settings')

app = Celery('teams_software')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')

# Schedule periodic tasks
app.conf.beat_schedule = {
    'check-meeting-reminders': {
        'task': 'videocaller.tasks.check_meeting_reminders',
        'schedule': 60.0,  # Check every minute
    },
}