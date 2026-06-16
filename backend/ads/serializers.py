from rest_framework import serializers
from django.contrib.auth.models import User
from .models import AdJob

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']

class AdJobSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = AdJob
        fields = [
            'id', 'user', 'product_name', 'product_description', 
            'target_culture', 'target_platform', 'status', 
            'progress_percentage', 'script_json', 'video_file_path',
            'error_message', 'created_at', 'updated_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'user', 'status', 'progress_percentage', 
            'script_json', 'video_file_path', 'error_message',
            'created_at', 'updated_at', 'completed_at'
        ]

class AdJobCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdJob
        fields = [
            'product_name', 'product_description', 
            'target_culture', 'target_platform'
        ]
    
    def create(self, validated_data):
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            user = request.user
        else:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("User context not found in request")
        ad_job = AdJob.objects.create(user=user, **validated_data)
        return ad_job

class AdJobStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdJob
        fields = [
            'id', 'status', 'progress_percentage', 
            'error_message', 'video_file_path', 'completed_at'
        ]
        read_only_fields = fields
