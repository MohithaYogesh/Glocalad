import logging
from .models import AdJob
from .llm import ScriptGenerator
from .visuals import VisualGenerator
from .audio import AudioSynthesizer
from .video import VideoCompositor

logger = logging.getLogger(__name__)

def generate_ad_pipeline(job_id):
    """
    Complete ad generation pipeline
    """
    try:
        job = AdJob.objects.get(id=job_id)
        
        # Step 1: Generate script
        logger.info(f"Generating script for job {job_id}")
        script_result = _generate_script(job_id)
        if isinstance(script_result, dict) and 'error' in script_result:
            raise Exception(f"Script generation failed: {script_result['error']}")
        
        # Step 2: Generate visuals
        logger.info(f"Generating visuals for job {job_id}")
        visuals_result = _generate_visuals(script_result)
        if isinstance(visuals_result, dict) and 'error' in visuals_result:
            raise Exception(f"Visual generation failed: {visuals_result['error']}")
        
        # Step 3: Synthesize audio
        logger.info(f"Synthesizing audio for job {job_id}")
        audio_result = _synthesize_audio(visuals_result)
        if isinstance(audio_result, dict) and 'error' in audio_result:
            raise Exception(f"Audio synthesis failed: {audio_result['error']}")
        
        # Step 4: Composite video
        logger.info(f"Compositing video for job {job_id}")
        video_result = _composite_video(audio_result)
        if isinstance(video_result, dict) and 'error' in video_result:
            raise Exception(f"Video compositing failed: {video_result['error']}")
        
        return {'status': 'completed', 'job_id': job_id}
        
    except Exception as e:
        logger.error(f"Pipeline failed for job {job_id}: {str(e)}")
        job = AdJob.objects.get(id=job_id)
        job.mark_failed(f"Pipeline failed: {str(e)}")
        return {'error': str(e)}

def _generate_script(job_id):
    """Generate script for the ad"""
    try:
        job = AdJob.objects.get(id=job_id)
        job.status = 'generating_script'
        job.progress_percentage = 10
        job.save()
        
        script_generator = ScriptGenerator()
        
        try:
            script_data = script_generator.generate_script(
                job.product_name,
                job.product_description,
                job.target_culture,
                job.target_platform
            )
        except Exception as e:
            logger.warning(f"LLM script generation failed: {e}, using fallback script")
            # Create a simple fallback script
            script_data = {
                "hook": f"Introducing {job.product_name}!",
                "main_content": f"{job.product_description} This amazing product is perfect for you.",
                "cta": "Get yours today!",
                "scenes": [
                    {
                        "scene_number": 1,
                        "visual_description": f"Product showcase of {job.product_name}",
                        "duration": 3.0,
                        "text_overlay": job.product_name
                    },
                    {
                        "scene_number": 2,
                        "visual_description": f"Lifestyle shot with {job.product_name}",
                        "duration": 3.0,
                        "text_overlay": "Perfect for you"
                    },
                    {
                        "scene_number": 3,
                        "visual_description": f"Call to action for {job.product_name}",
                        "duration": 3.0,
                        "text_overlay": "Get yours now!"
                    }
                ],
                "voiceover_script": f"Introducing {job.product_name}! {job.product_description} This amazing product is perfect for you. Get yours today!"
            }
        
        job.script_json = script_data
        job.status = 'processing'
        job.progress_percentage = 25
        job.save()
        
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

def _generate_visuals(script_result):
    """Generate visual scenes"""
    try:
        job_id = script_result.get('job_id')
        job = AdJob.objects.get(id=job_id)
        job.status = 'generating_visuals'
        job.progress_percentage = 30
        job.save()
        
        import os
        # Ensure job directory exists
        job_dir = f"media/jobs/{job_id}"
        os.makedirs(job_dir, exist_ok=True)
        
        visual_generator = VisualGenerator()
        script_data = script_result.get('script_data', {})
        
        # Generate scene images
        scene_images = []
        scenes = script_data.get('scenes', [])
        
        for i, scene in enumerate(scenes, 1):
            try:
                image_path = visual_generator.generate_scene_image(
                    scene.get('visual_description', ''),
                    job.target_platform,
                    f"{job_dir}/scene_{i}.png"
                )
                scene_images.append(image_path)
            except Exception as e:
                logger.warning(f"Failed to generate scene {i}: {str(e)}")
                # Create simple fallback image
                try:
                    from PIL import Image, ImageDraw, ImageFont
                    width, height = 720, 1280
                    img = Image.new('RGB', (width, height), color='lightblue')
                    draw = ImageDraw.Draw(img)
                    
                    # Add text
                    try:
                        font = ImageFont.truetype("arial.ttf", 40)
                    except:
                        font = ImageFont.load_default()
                    
                    text = f"Scene {i}: {scene['text_overlay']}"
                    bbox = draw.textbbox((0, 0), text, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                    x = (width - text_width) // 2
                    y = (height - text_height) // 2
                    draw.text((x, y), text, fill='white', font=font)
                    
                    fallback_path = f'{job_dir}/scene_{i}_fallback.png'
                    img.save(fallback_path, 'PNG')
                except Exception as e:
                    print(f'Fallback image creation failed: {e}')
                    continue
                visual_generator.create_fallback_image(fallback_path)
                scene_images.append(fallback_path)
        
        job.status = 'processing'
        job.progress_percentage = 55
        job.save()
        
        return {
            'job_id': job_id,
            'scene_images': scene_images,
            'status': 'visuals_completed'
        }
        
    except Exception as e:
        logger.error(f"Visual generation failed: {str(e)}")
        return {'error': str(e)}

def _synthesize_audio(visuals_result):
    """Synthesize audio"""
    try:
        job_id = visuals_result.get('job_id')
        job = AdJob.objects.get(id=job_id)
        job.status = 'synthesizing_audio'
        job.progress_percentage = 60
        job.save()
        
        audio_synthesizer = AudioSynthesizer()
        
        # Get script from job
        script_data = job.script_json
        if not script_data:
            raise Exception("No script data found")
        
        # Generate voiceover
        voiceover_text = script_data.get('voiceover_script', '')
        if not voiceover_text:
            voiceover_text = script_data.get('hook', '') + ' ' + script_data.get('cta', '')
        
        import asyncio
        import os
        # Ensure job directory exists
        job_dir = f"media/jobs/{job_id}"
        os.makedirs(job_dir, exist_ok=True)
        
        try:
            audio_path = asyncio.run(audio_synthesizer.synthesize_voiceover(
                voiceover_text,
                job.target_culture,
                f"{job_dir}/voiceover.mp3"
            ))
        except Exception as e:
            logger.warning(f"Edge-TTS failed: {e}, creating fallback audio")
            # Create a simple silent audio file as fallback
            audio_path = f"{job_dir}/voiceover.mp3"
            import wave
            import numpy as np
            
            # Create a 1-second silent audio file
            sample_rate = 44100
            duration = 1.0  # 1 second
            samples = int(sample_rate * duration)
            silent_audio = np.zeros(samples, dtype=np.int16)
            
            with wave.open(audio_path, 'w') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(silent_audio.tobytes())
            
            logger.info(f"Created fallback audio: {audio_path}")
        
        job.status = 'processing'
        job.progress_percentage = 80
        job.save()
        
        return {
            'job_id': job_id,
            'audio_path': audio_path,
            'status': 'audio_completed'
        }
        
    except Exception as e:
        logger.error(f"Audio synthesis failed: {str(e)}")
        return {'error': str(e)}

def _composite_video(audio_result):
    """Composite final video"""
    try:
        job_id = audio_result.get('job_id')
        job = AdJob.objects.get(id=job_id)
        job.status = 'compositing_video'
        job.progress_percentage = 85
        job.save()
        
        video_compositor = VideoCompositor()
        
        # Get scene images from job directory
        import os
        job_dir = f"media/jobs/{job_id}"
        scene_images = []
        for i in range(1, 10):  # Check for up to 10 scenes
            scene_path = f"{job_dir}/scene_{i}.png"
            if os.path.exists(scene_path):
                scene_images.append(scene_path)
            elif os.path.exists(f"{job_dir}/scene_{i}_fallback.png"):
                scene_images.append(f"{job_dir}/scene_{i}_fallback.png")
        
        if not scene_images:
            raise Exception("No scene images found")
        
        # Get audio path
        audio_path = audio_result.get('audio_path', f"{job_dir}/voiceover.mp3")
        
        # Generate video
        video_path = video_compositor.create_video(
            scene_images,
            audio_path,
            job.script_json,
            f"{job_dir}/{job.product_name}_{job.target_platform}.mp4",
            job.target_platform
        )
        
        # Update job
        job.video_file_path = video_path
        job.status = 'completed'
        job.progress_percentage = 100
        job.mark_completed()
        
        return {
            'job_id': job_id,
            'video_path': video_path,
            'status': 'completed'
        }
        
    except Exception as e:
        logger.error(f"Video compositing failed: {str(e)}")
        return {'error': str(e)}
