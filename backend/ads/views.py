import os

from django.http import Http404
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.db import transaction

from rest_framework import generics
from rest_framework import status

from rest_framework.decorators import api_view
from rest_framework.decorators import permission_classes

from rest_framework.permissions import IsAuthenticated

from rest_framework.response import Response

from .models import AdJob

from .serializers import (
    AdJobSerializer,
    AdJobCreateSerializer,
    AdJobStatusSerializer
)

from .tasks import generate_ad_chain


class AdJobListCreateView(generics.ListCreateAPIView):

    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        return AdJob.objects.filter(
            user=self.request.user
        )

    def get_serializer_class(self):

        if self.request.method == 'POST':
            return AdJobCreateSerializer

        return AdJobSerializer

    def create(self, request, *args, **kwargs):

        try:

            # MULTIPART FORM DATA SUPPORT

            data = request.data.copy()

            serializer = self.get_serializer(
                data=data
            )

            serializer.is_valid(
                raise_exception=True
            )

            ad_job = serializer.save()

            # PRODUCT IMAGE SUPPORT

            uploaded_images = request.FILES.getlist(
                'images'
            )

            if uploaded_images:

                # MAIN IMAGE

                ad_job.product_image = uploaded_images[0]

                additional_paths = []

                # SAVE ADDITIONAL IMAGES

                for image in uploaded_images[1:]:

                    additional_paths.append(
                        image.name
                    )

                ad_job.additional_images = additional_paths

                ad_job.save()

            # START CELERY TASK AFTER DB COMMIT

            transaction.on_commit(
                lambda: generate_ad_chain.delay(ad_job.id)
            )

            response_serializer = AdJobSerializer(
                ad_job
            )

            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        except Exception as e:

            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class AdJobDetailView(generics.RetrieveAPIView):

    serializer_class = AdJobSerializer

    permission_classes = [IsAuthenticated]

    def get_queryset(self):

        return AdJob.objects.filter(
            user=self.request.user
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def job_status(request, job_id):

    """
    Get real-time job progress
    """

    ad_job = get_object_or_404(
        AdJob,
        id=job_id,
        user=request.user
    )

    serializer = AdJobStatusSerializer(
        ad_job
    )

    return Response(
        serializer.data
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_video(request, job_id):

    """
    Download generated video
    """

    ad_job = get_object_or_404(
        AdJob,
        id=job_id,
        user=request.user
    )

    if (
        ad_job.status != 'completed'
        or
        not ad_job.video_file_path
    ):

        raise Http404(
            "Video not available"
        )

    video_path = ad_job.video_file_path

    if not os.path.exists(video_path):

        raise Http404(
            "Video file not found"
        )

    try:

        with open(video_path, 'rb') as video_file:

            response = HttpResponse(
                video_file.read(),
                content_type='video/mp4'
            )

            safe_name = (
                f"{ad_job.product_name}_"
                f"{ad_job.target_platform}.mp4"
            ).replace(" ", "_")

            response[
                'Content-Disposition'
            ] = (
                f'attachment; filename="{safe_name}"'
            )

            return response

    except Exception as e:

        return Response(
            {
                "error": str(e)
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def retry_failed_job(request, job_id):

    """
    Retry failed advertisement generation
    """

    ad_job = get_object_or_404(
        AdJob,
        id=job_id,
        user=request.user
    )

    ad_job.status = 'pending'

    ad_job.progress_percentage = 0

    ad_job.error_message = None

    ad_job.save()

    transaction.on_commit(
        lambda: generate_ad_chain.delay(ad_job.id)
    )

    return Response(
        {
            "message": "Job restarted successfully",
            "job_id": ad_job.id
        }
    )


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_job(request, job_id):

    """
    Delete advertisement job
    """

    ad_job = get_object_or_404(
        AdJob,
        id=job_id,
        user=request.user
    )

    # DELETE VIDEO FILE

    if (
        ad_job.video_file_path
        and
        os.path.exists(ad_job.video_file_path)
    ):

        try:
            os.remove(ad_job.video_file_path)
        except:
            pass

    # DELETE PRODUCT IMAGE

    if ad_job.product_image:

        try:

            if os.path.exists(
                ad_job.product_image.path
            ):
                os.remove(
                    ad_job.product_image.path
                )

        except:
            pass

    ad_job.delete()

    return Response(
        {
            "message": "Job deleted successfully"
        },
        status=status.HTTP_200_OK
    )