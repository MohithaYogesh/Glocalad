import os
import json
import logging
from celery import chain, group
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
    Main task for generating a complete ad
    """
    try:
        job = AdJob.objects.get(id=job_id)
        job.status = 'processing'
        job.progress_percentage = 5
        job.save()
        
        logger.info(f"Starting ad generation for job {job_id}")
        
        # Create simple fallback script data
        test_script = {
            'hook': f'Introducing {job.product_name}!',
            'main_content': f'{job.product_description} This amazing product is perfect for you.',
            'cta': 'Get yours today!',
            'scenes': [
                {
                    'scene_number': 1,
                    'visual_description': f'Product showcase of {job.product_name}',
                    'duration': 3.0,
                    'text_overlay': job.product_name
                },
                {
                    'scene_number': 2,
                    'visual_description': f'Lifestyle shot with {job.product_name}',
                    'duration': 3.0,
                    'text_overlay': 'Perfect for you'
                },
                {
                    'scene_number': 3,
                    'visual_description': f'Call to action for {job.product_name}',
                    'duration': 3.0,
                    'text_overlay': 'Get yours now!'
                }
            ],
            'voiceover_script': f'Introducing {job.product_name}! {job.product_description} This amazing product is perfect for you. Get yours today!'
        }
        
        job.script_json = test_script
        job.status = 'generating_visuals'
        job.progress_percentage = 30
        job.save()
        
        # Generate visuals
        import os
        job_dir = f'media/jobs/{job_id}'
        os.makedirs(job_dir, exist_ok=True)
        
        from PIL import Image, ImageDraw, ImageFont
        scene_images = []
        for i, scene in enumerate(test_script['scenes'], 1):
            try:
                width, height = 720, 1280
                img = Image.new('RGB', (width, height), color='lightblue')
                draw = ImageDraw.Draw(img)
                
                try:
                    font = ImageFont.truetype('arial.ttf', 40)
                except:
                    font = ImageFont.load_default()
                
                text = f'Scene {i}: {scene["text_overlay"]}'
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                x = (width - text_width) // 2
                y = (height - text_height) // 2
                draw.text((x, y), text, fill='white', font=font)
                
                fallback_path = f'{job_dir}/scene_{i}_fallback.png'
                img.save(fallback_path, 'PNG')
                scene_images.append(fallback_path)
                logger.info(f'Created scene {i} image: {fallback_path}')
            except Exception as e:
                logger.error(f'Failed to create scene {i}: {e}')
        
        job.status = 'synthesizing_audio'
        job.progress_percentage = 60
        job.save()
        
        # Create audio
        try:
            import wave, numpy as np
            audio_path = f'{job_dir}/voiceover.mp3'
            sample_rate = 44100
            duration = 1.0
            samples = int(sample_rate * duration)
            silent_audio = np.zeros(samples, dtype=np.int16)
            with wave.open(audio_path, 'w') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(silent_audio.tobytes())
            logger.info(f'Created audio: {audio_path}')
        except Exception as e:
            logger.error(f'Audio creation failed: {e}')
        
        job.status = 'compositing_video'
        job.progress_percentage = 85
        job.save()
        
        # Create video
        if scene_images:
            try:
                from .video import VideoCompositor
                video_compositor = VideoCompositor()
                video_path = video_compositor.create_video(
                    scene_images,
                    f'{job_dir}/voiceover.mp3',
                    test_script,
                    f'{job_dir}/{job.product_name}_{job.target_platform}.mp4',
                    job.target_platform
                )
                
                job.video_file_path = video_path
                job.status = 'completed'
                job.progress_percentage = 100
                job.mark_completed()
                logger.info(f'Video created successfully: {video_path}')
                
                return {'status': 'completed', 'job_id': job_id, 'video_path': video_path}
                
            except Exception as e:
                logger.error(f'Video creation failed: {e}')
                job.mark_failed(f'Video creation failed: {str(e)}')
                return {'error': f'Video creation failed: {str(e)}'}
        else:
            job.mark_failed('No scene images created')
            return {'error': 'No scene images created'}
        
    except AdJob.DoesNotExist:
        logger.error(f'Job {job_id} not found')
        return {'error': 'Job not found'}
    except Exception as e:
        logger.error(f'Failed to generate ad: {str(e)}')
        try:
            job = AdJob.objects.get(id=job_id)
            job.mark_failed(f"Failed to generate ad: {str(e)}")
        except AdJob.DoesNotExist:
            pass
        return {'error': str(e)}

def generate_script(job_id):
    """
    Generate the ad script using LLM
    """
    try:
        job = AdJob.objects.get(id=job_id)
        job.status = 'generating_script'
        job.progress_percentage = 10
        job.save()
        
        logger.info(f"Generating script for job {job_id}")
        
        # Initialize script generator
        script_generator = ScriptGenerator()
        
        # Generate script
        script_data = script_generator.generate_script(
            job.product_name,
            job.product_description,
            job.target_culture,
            job.target_platform
        )
        
        # Save script to job
        job.script_json = script_data
        job.status = 'processing'
        job.progress_percentage = 25
        job.save()
        
        logger.info(f"Script generated successfully for job {job_id}")
        
        return {
            'job_id': job_id,
            'script_data': script_data,
            'status': 'script_completed'
        }
        
    except Exception as e:
        logger.error(f"Script generation failed for job {job_id}: {str(e)}")
        job = AdJob.objects.get(id=job_id)
        job.mark_failed(f"Script generation failed: {str(e)}")
        return {'error': str(e)}

def generate_visuals(script_result):
    """
    Generate visual scenes using Stable Diffusion
    """
    try:
        # Handle different input formats
        if isinstance(script_result, dict):
            job_id = script_result.get('job_id')
        else:
            # If script_result is not a dict, it might be the job_id directly
            job_id = script_result
            
        if not job_id:
            raise ValueError("No job_id found in script_result")
            
        job = AdJob.objects.get(id=job_id)
        job.status = 'generating_visuals'
        job.progress_percentage = 30
        job.save()
        
        logger.info(f"Generating visuals for job {job_id}")
        
        # Create output directory for this job
        output_dir = os.path.join(settings.MEDIA_ROOT, f'jobs/{job_id}')
        os.makedirs(output_dir, exist_ok=True)
        
        # Initialize visual generator
        visual_generator = VisualGenerator()
        
        # Get image prompts from script
        script_data = script_result.get('script_data')
        if not script_data:
            # Fallback to job's script_json
            script_data = job.script_json
            
        image_prompts = script_data.get('image_prompts', [])
        
        if not image_prompts:
            raise ValueError("No image prompts found in script")
        
        # Generate scene images
        scene_images = visual_generator.generate_scene_images(
            image_prompts,
            job.target_platform,
            output_dir
        )
        
        # Update job with visual generation info
        job.status = 'processing'
        job.progress_percentage = 50
        job.save()
        
        logger.info(f"Visuals generated successfully for job {job_id}: {len(scene_images)} scenes")
        
        return {
            'job_id': job_id,
            'scene_images': scene_images,
            'script_data': script_data,
            'status': 'visuals_completed'
        }
        
    except Exception as e:
        logger.error(f"Visual generation failed for job {job_id}: {str(e)}")
        try:
            job = AdJob.objects.get(id=job_id)
            job.mark_failed(f"Visual generation failed: {str(e)}")
        except:
            pass
        return {'error': str(e)}

def synthesize_audio(visuals_result):
    """
    Synthesize voiceover audio using Edge-TTS
    """
    try:
        # Handle different input formats
        if isinstance(visuals_result, dict):
            job_id = visuals_result.get('job_id')
        else:
            # If visuals_result is not a dict, it might be the job_id directly
            job_id = visuals_result
            
        if not job_id:
            raise ValueError("No job_id found in visuals_result")
            
        job = AdJob.objects.get(id=job_id)
        job.status = 'synthesizing_audio'
        job.progress_percentage = 60
        job.save()
        
        logger.info(f"Synthesizing audio for job {job_id}")
        
        # Initialize audio synthesizer
        audio_synthesizer = AudioSynthesizer()
        
        # Get script data
        script_data = visuals_result.get('script_data')
        if not script_data:
            script_data = job.script_json
            
        voiceover_text = script_data.get('voiceover_text', '')
        
        if not voiceover_text:
            raise ValueError("No voiceover text found in script")
        
        # Create output directory for this job
        output_dir = os.path.join(settings.MEDIA_ROOT, f'jobs/{job_id}')
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate audio file
        audio_path = os.path.join(output_dir, 'voiceover.mp3')
        
        # Optimize text for speech
        optimized_text = audio_synthesizer.optimize_text_for_speech(voiceover_text)
        
        # Synthesize audio
        audio_synthesizer.synthesize_voiceover_sync(
            optimized_text,
            job.target_culture,
            audio_path
        )
        
        # Update job
        job.status = 'processing'
        job.progress_percentage = 75
        job.save()
        
        logger.info(f"Audio synthesized successfully for job {job_id}")
        
        return {
            'job_id': job_id,
            'audio_path': audio_path,
            'scene_images': visuals_result.get('scene_images', []),
            'script_data': script_data,
            'status': 'audio_completed'
        }
        
    except Exception as e:
        logger.error(f"Audio synthesis failed for job {job_id}: {str(e)}")
        try:
            job = AdJob.objects.get(id=job_id)
            job.mark_failed(f"Audio synthesis failed: {str(e)}")
        except:
            pass
        return {'error': str(e)}

def composite_video(audio_result):
    """
    Composite final video from all assets
    """
    try:
        # Handle different input formats
        if isinstance(audio_result, dict):
            job_id = audio_result.get('job_id')
        else:
            # If audio_result is not a dict, it might be the job_id directly
            job_id = audio_result
            
        if not job_id:
            raise ValueError("No job_id found in audio_result")
            
        job = AdJob.objects.get(id=job_id)
        job.status = 'compositing_video'
        job.progress_percentage = 85
        job.save()
        
        logger.info(f"Compositing video for job {job_id}")
        
        # Initialize video compositor
        video_compositor = VideoCompositor()
        
        # Get all assets
        scene_images = audio_result.get('scene_images', [])
        audio_path = audio_result.get('audio_path')
        script_data = audio_result.get('script_data')
        if not script_data:
            script_data = job.script_json
        
        # Create output directory for this job
        output_dir = os.path.join(settings.MEDIA_ROOT, f'jobs/{job_id}')
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate final video
        video_filename = f"{job.product_name.replace(' ', '_')}_{job.target_platform}.mp4"
        video_path = os.path.join(output_dir, video_filename)
        
        video_compositor.create_video(
            scene_images,
            audio_path,
            script_data,
            video_path,
            job.target_platform
        )
        
        # Optimize video size if needed
        optimized_path = video_compositor.optimize_video_size(
            video_path,
            video_path.replace('.mp4', '_optimized.mp4'),
            target_size_mb=30
        )
        
        # Update job with completion
        job.video_file_path = optimized_path
        job.mark_completed()
        
        logger.info(f"Video compositing completed successfully for job {job_id}")
        
        return {
            'job_id': job_id,
            'video_path': optimized_path,
            'status': 'completed'
        }
        
    except Exception as e:
        logger.error(f"Video compositing failed for job {job_id}: {str(e)}")
        try:
            job = AdJob.objects.get(id=job_id)
            job.mark_failed(f"Video compositing failed: {str(e)}")
        except:
            pass
        return {'error': str(e)}

@shared_task(bind=True)
def test_task(self):
    """
    Simple test task to verify Celery is working
    """
    logger.info("Test task executed successfully!")
    return {"status": "success", "message": "Celery is working!"}

@shared_task
def cleanup_old_jobs():
    """
    Cleanup task to remove old jobs and their files
    """
    try:
        # Delete jobs older than 30 days
        cutoff_date = timezone.now() - timezone.timedelta(days=30)
        old_jobs = AdJob.objects.filter(created_at__lt=cutoff_date)
        
        for job in old_jobs:
            # Delete associated files
            job_dir = os.path.join(settings.MEDIA_ROOT, f'jobs/{job.id}')
            if os.path.exists(job_dir):
                import shutil
                shutil.rmtree(job_dir)
                logger.info(f"Deleted files for old job {job.id}")
            
            job.delete()
        
        logger.info(f"Cleaned up {old_jobs.count()} old jobs")
        
    except Exception as e:
        logger.error(f"Job cleanup failed: {str(e)}")

@shared_task
def update_job_progress(job_id, progress_percentage, status=None):
    """
    Update job progress and status
    """
    try:
        job = AdJob.objects.get(id=job_id)
        job.progress_percentage = progress_percentage
        if status:
            job.status = status
        job.save()
        
        logger.info(f"Updated job {job_id} progress: {progress_percentage}%")
        
    except AdJob.DoesNotExist:
        logger.error(f"Job {job_id} not found for progress update")
    except Exception as e:
        logger.error(f"Failed to update job progress: {str(e)}")
