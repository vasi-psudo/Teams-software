from django.db import models
from django.contrib.auth.models import User
import uuid

class Meeting(models.Model):
    room_name = models.CharField(max_length=100, unique=True, default=uuid.uuid4)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meetings')
    title = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Scheduling fields
    is_scheduled = models.BooleanField(default=False)
    scheduled_start = models.DateTimeField(null=True, blank=True)
    scheduled_end = models.DateTimeField(null=True, blank=True)
    meeting_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    reminder_sent = models.BooleanField(default=False)
    
    def __str__(self):
        return self.title or self.room_name
    
    def generate_meeting_id(self):
        import random
        import string
        meeting_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        self.meeting_id = meeting_id
        self.save()
        return meeting_id

class Team(models.Model):
    name = models.CharField(max_length=100)
    members = models.ManyToManyField(User, related_name='teams')
    created_at = models.DateTimeField(auto_now_add=True)

class Channel(models.Model):
    name = models.CharField(max_length=100)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='channels')

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)