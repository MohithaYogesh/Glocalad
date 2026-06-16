import os
import shutil
import logging

from celery import shared_task

from django.conf import settings
from django.utils import timezone

from .models import AdJob

from .llm import ScriptGenerator
from .visuals import VisualGenerator
from .audio import AudioSynthesizer
from .video import VideoCompositor

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def generate_ad_chain(self, job_id):

    """
    Main AI advertisement generation pipeline
    """

    try:

        # GET JOB

        job = AdJob.objects.get(id=job_id)

        logger.info(
            f"Starting AI ad generation for job {job_id}"
        )

        # CREATE JOB DIRECTORY

        job_dir = os.path.join(
            settings.MEDIA_ROOT,
            f'jobs/{job_id}'
        )

        os.makedirs(
            job_dir,
            exist_ok=True
        )

        # =====================================================
        # STEP 1 — GENERATE SCRIPT
        # =====================================================

        job.update_progress(
            'generating_script',
            10
        )

        script_generator = ScriptGenerator()

        script_data = script_generator.generate_script(
            job.product_name,
            job.product_description,
            job.target_culture,
            job.target_platform
        )

        if not script_data:
            raise Exception(
                "Script generation failed"
            )

        job.script_json = script_data

        job.save()

        logger.info(
            f"Script generated for job {job_id}"
        )

        # =====================================================
        # STEP 2 — GENERATE VISUALS
        # =====================================================

        job.update_progress(
            'generating_visuals',
            30
        )

        logger.info("Starting visual generation...")

        visual_generator = VisualGenerator()

        image_prompts = script_data.get(
            'image_prompts',
            []
        )

        if not image_prompts:
            raise Exception(
                "No image prompts generated"
            )

        logger.info(f"Found {len(image_prompts)} image prompts to generate")

        # USE PRODUCT IMAGE IF AVAILABLE

        uploaded_image = None

        if (
            job.product_image
            and
            os.path.exists(job.product_image.path)
        ):

            uploaded_image = job.product_image.path

            logger.info(
                f"Using uploaded image: {uploaded_image}"
            )

        # GENERATE SCENE IMAGES

        logger.info("Loading Stable Diffusion model (first run will download ~4GB)...")
        scene_images = visual_generator.generate_scene_images(
            image_prompts=image_prompts,
            target_platform=job.target_platform,
            output_dir=job_dir,
            uploaded_image=uploaded_image
        )

        if not scene_images:
            raise Exception(
                "Visual generation failed"
            )

        job.generated_images = scene_images

        job.save()

        logger.info(
            f"Successfully generated {len(scene_images)} images"
        )

        # =====================================================
        # STEP 3 — SYNTHESIZE AUDIO
        # =====================================================

        job.update_progress(
            'synthesizing_audio',
            60
        )

        audio_synthesizer = AudioSynthesizer()

        voiceover_text = script_data.get(
            'voiceover_text',
            ''
        )

        if not voiceover_text:
            raise Exception(
                "No voiceover text generated"
            )

        audio_path = os.path.join(
            job_dir,
            'voiceover.mp3'
        )

        audio_synthesizer.synthesize_voiceover_sync(
            voiceover_text,
            job.target_culture,
            audio_path
        )

        if not os.path.exists(audio_path):
            raise Exception(
                "Audio synthesis failed"
            )

        job.audio_file_path = audio_path

        job.save()

        logger.info(
            f"Audio generated for job {job_id}"
        )

        # =====================================================
        # STEP 4 — CREATE VIDEO
        # =====================================================

        job.update_progress(
            'compositing_video',
            80
        )

        video_compositor = VideoCompositor()

        safe_product_name = (
            job.product_name.replace(' ', '_')
        )

        video_filename = (
            f"{safe_product_name}_"
            f"{job.target_platform}.mp4"
        )

        video_path = os.path.join(
            job_dir,
            video_filename
        )

        video_compositor.create_video(
            scene_images=scene_images,
            audio_path=audio_path,
            script_data=script_data,
            output_path=video_path,
            target_platform=job.target_platform
        )

        if not os.path.exists(video_path):
            raise Exception(
                "Video creation failed"
            )

        # OPTIONAL OPTIMIZATION

        optimized_path = video_path

        try:

            optimized_output = video_path.replace(
                '.mp4',
                '_optimized.mp4'
            )

            optimized_path = (
                video_compositor.optimize_video_size(
                    video_path,
                    optimized_output,
                    target_size_mb=30
                )
            )

        except Exception as optimize_error:

            logger.warning(
                f"Video optimization skipped: "
                f"{str(optimize_error)}"
            )

        # =====================================================
        # FINALIZE JOB
        # =====================================================

        job.video_file_path = optimized_path

        job.mark_completed()

        logger.info(
            f"AI video created successfully: "
            f"{optimized_path}"
        )

        return {
            'status': 'completed',
            'job_id': job_id,
            'video_path': optimized_path
        }

    except AdJob.DoesNotExist:

        logger.error(
            f"Job {job_id} not found"
        )

        return {
            'error': 'Job not found'
        }

    except Exception as e:

        logger.error(
            f"Ad generation failed for job "
            f"{job_id}: {str(e)}"
        )

        try:

            job = AdJob.objects.get(id=job_id)

            job.mark_failed(
                f"Failed to generate ad: {str(e)}"
            )

        except:
            pass

        return {
            'error': str(e)
        }


@shared_task(bind=True)
def test_task(self):

    """
    Test Celery worker
    """

    logger.info(
        "Celery worker test successful"
    )

    return {
        "status": "success",
        "message": "Celery working correctly"
    }


@shared_task
def cleanup_old_jobs():

    """
    Cleanup jobs older than 30 days
    """

    try:

        cutoff_date = (
            timezone.now()
            -
            timezone.timedelta(days=30)
        )

        old_jobs = AdJob.objects.filter(
            created_at__lt=cutoff_date
        )

        deleted_count = 0

        for job in old_jobs:

            try:

                job_dir = os.path.join(
                    settings.MEDIA_ROOT,
                    f'jobs/{job.id}'
                )

                if os.path.exists(job_dir):

                    shutil.rmtree(job_dir)

                    logger.info(
                        f"Deleted files for job {job.id}"
                    )

                job.delete()

                deleted_count += 1

            except Exception as cleanup_error:

                logger.warning(
                    f"Cleanup failed for job "
                    f"{job.id}: "
                    f"{str(cleanup_error)}"
                )

        logger.info(
            f"Cleaned {deleted_count} old jobs"
        )

    except Exception as e:

        logger.error(
            f"Cleanup task failed: {str(e)}"
        )


@shared_task
def update_job_progress(
    job_id,
    progress_percentage,
    status=None
):

    """
    Update job progress helper
    """

    try:

        job = AdJob.objects.get(
            id=job_id
        )

        job.progress_percentage = (
            progress_percentage
        )

        if status:
            job.status = status

        job.save()

        logger.info(
            f"Updated job {job_id} "
            f"to {progress_percentage}%"
        )

    except AdJob.DoesNotExist:

        logger.error(
            f"Job {job_id} not found"
        )

    except Exception as e:

        logger.error(
            f"Progress update failed: {str(e)}"
        )