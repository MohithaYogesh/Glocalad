from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404
from django.db import transaction
import os

from .models import AdJob
from .serializers import AdJobSerializer, AdJobCreateSerializer, AdJobStatusSerializer
from .tasks import generate_ad_chain


class AdJobListCreateView(generics.ListCreateAPIView):
    serializer_class = AdJobSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AdJob.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AdJobCreateSerializer
        return AdJobSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ad_job = serializer.save()

        # ✅ IMPORTANT: run Celery AFTER DB commit
        transaction.on_commit(lambda: generate_ad_chain.delay(ad_job.id))
        
        response_serializer = AdJobSerializer(ad_job)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class AdJobDetailView(generics.RetrieveAPIView):
    serializer_class = AdJobSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return AdJob.objects.filter(user=self.request.user)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_status(request, job_id):
    """Get job progress"""
    ad_job = get_object_or_404(AdJob, id=job_id, user=request.user)
    serializer = AdJobStatusSerializer(ad_job)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_video(request, job_id):
    """Download generated video"""
    ad_job = get_object_or_404(AdJob, id=job_id, user=request.user)
    
    if ad_job.status != 'completed' or not ad_job.video_file_path:
        raise Http404("Video not available")
    
    video_path = ad_job.video_file_path
    if not os.path.exists(video_path):
        raise Http404("Video file not found")
    
    with open(video_path, 'rb') as video_file:
        response = HttpResponse(video_file.read(), content_type='video/mp4')
        response['Content-Disposition'] = (
            f'attachment; filename="{ad_job.product_name}_{ad_job.target_platform}.mp4"'
        )
        return response