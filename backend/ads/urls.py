from django.urls import path
from . import views
from . import debug_views
from .views import delete_job

urlpatterns = [
    path('', views.AdJobListCreateView.as_view(), name='adjob-list-create'),
    path('<int:pk>/', views.AdJobDetailView.as_view(), name='adjob-detail'),
    path('<int:job_id>/status/', views.job_status, name='job-status'),
    path('<int:job_id>/download/', views.download_video, name='download-video'),
    path('<int:job_id>/delete/', delete_job),
    # Debug endpoints
    path('debug/test-celery/', debug_views.test_celery, name='test-celery'),
    path('debug/jobs/', debug_views.debug_jobs, name='debug-jobs'),
    path('debug/test-job/', debug_views.test_simple_job, name='test-simple-job'),
]
