from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from .tasks import test_task, generate_ad_chain
from .models import AdJob

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_celery(request):
    """Test if Celery is working"""
    try:
        result = test_task.delay()
        return JsonResponse({
            'status': 'success',
            'task_id': result.id,
            'message': 'Test task queued successfully'
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def debug_jobs(request):
    """Debug view to see all jobs and their status"""
    try:
        jobs = AdJob.objects.filter(user=request.user).values(
            'id', 'product_name', 'status', 'progress_percentage', 
            'created_at', 'error_message', 'script_json'
        )
        return JsonResponse({
            'status': 'success',
            'jobs': list(jobs)
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_simple_job(request):
    """Create a simple test job"""
    try:
        job = AdJob.objects.create(
            user=request.user,
            product_name='Test Product',
            product_description='Test description for debugging',
            target_culture='American',
            target_platform='tiktok'
        )
        
        # Start the generation chain
        generate_ad_chain.delay(job.id)
        
        return JsonResponse({
            'status': 'success',
            'job_id': job.id,
            'message': 'Test job created and generation started'
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)
