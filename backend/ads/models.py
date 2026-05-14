from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class AdJob(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('generating_script', 'Generating Script'),
        ('generating_visuals', 'Generating Visuals'),
        ('synthesizing_audio', 'Synthesizing Audio'),
        ('compositing_video', 'Compositing Video'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    PLATFORM_CHOICES = [
        ('tiktok', 'TikTok'),
        ('instagram', 'Instagram Reels'),
        ('youtube', 'YouTube Shorts'),
    ]
    
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ad_jobs')
    product_name = models.CharField(max_length=200)
    product_description = models.TextField()
    target_culture = models.CharField(max_length=100)  # e.g., 'Indian', 'Japanese', 'American'
    target_platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    progress_percentage = models.IntegerField(default=0)
    
    # Generated content
    script_json = models.JSONField(null=True, blank=True)
    video_file_path = models.CharField(max_length=500, null=True, blank=True)
    error_message = models.TextField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.product_name} - {self.target_platform} - {self.status}"
    
    def mark_completed(self):
        self.status = 'completed'
        self.progress_percentage = 100
        self.completed_at = timezone.now()
        self.save()
    
    def mark_failed(self, error_message):
        self.status = 'failed'
        self.error_message = error_message
        self.save()
