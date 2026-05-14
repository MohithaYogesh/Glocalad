import os
import numpy as np

# Fix PIL ANTIALIAS compatibility issue
from PIL import Image
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.LANCZOS
if not hasattr(Image, 'LANCZOS'):
    Image.LANCZOS = Image.Resampling.LANCZOS

try:
    from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips, ImageClip, TextClip
    from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
    MOVIEPY_AVAILABLE = True
    print("MoviePy imported successfully")
except ImportError:
    try:
        # Fallback for different MoviePy versions
        import moviepy
        from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips, ImageClip, TextClip
        from moviepy.video.io.ffmpeg_tools import ffmpeg_extract_subclip
        MOVIEPY_AVAILABLE = True
        print("MoviePy imported successfully (alternative)")
    except ImportError:
        MOVIEPY_AVAILABLE = False
        print("Warning: moviepy not available, video generation will not work")

from PIL import ImageDraw, ImageFont
import logging

logger = logging.getLogger(__name__)

class VideoCompositor:
    def __init__(self):
        self.supported_formats = ['.mp4', '.avi', '.mov']
    
    def create_video(self, scene_images, audio_path, script_data, output_path, target_platform):
        """
        Composite final video from scenes, audio, and text overlays
        """
        if not MOVIEPY_AVAILABLE:
            raise Exception("MoviePy is not available. Cannot create video.")
            
        try:
            logger.info(f"Starting video compositing for {target_platform}")
            
            # Get platform-specific settings
            video_settings = self._get_platform_settings(target_platform)
            
            # Process scene images
            video_clips = self._process_scene_images(scene_images, video_settings)
            
            # Create video from image clips
            if not video_clips:
                raise Exception("No valid video clips created from scenes")
            
            # Concatenate clips
            final_video = concatenate_videoclips(video_clips, method="compose")
            
            # Add audio
            if audio_path and os.path.exists(audio_path):
                audio = AudioFileClip(audio_path)
                final_video = final_video.set_audio(audio)
                logger.info(f"Audio duration: {audio.duration}s, Video duration: {final_video.duration}s")
            else:
                logger.warning("No audio file found, creating silent video")
            
            # Add text overlays
            final_video = self._add_text_overlays(final_video, script_data, video_settings)
            
            # Write final video
            final_video.write_videofile(
                output_path,
                fps=video_settings['fps'],
                codec='libx264',
                audio_codec='aac',
                temp_audiofile='temp-audio.m4a',
                remove_temp=True
            )
            
            # Clean up
            final_video.close()
            for clip in video_clips:
                clip.close()
            
            logger.info(f"Video successfully created: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Video compositing failed: {str(e)}")
            raise Exception(f"Failed to create video: {str(e)}")
    
    def _get_platform_settings(self, target_platform):
        """Get platform-specific video settings"""
        settings = {
            'tiktok': {
                'resolution': (720, 1280),  # 9:16 vertical - matches scene images
                'fps': 30,
                'duration_per_scene': 3.0,
                'font_size': 48,
                'position': 'center',
                'font_color': 'white',
                'stroke_color': 'black',
                'stroke_width': 2
            },
            'instagram': {
                'resolution': (720, 1280),  # 9:16 vertical - matches scene images
                'fps': 30,
                'duration_per_scene': 4.0,
                'font_size': 44,
                'position': 'center',
                'font_color': 'white',
                'stroke_color': 'black',
                'stroke_width': 2
            },
            'youtube': {
                'resolution': (720, 1280),  # 9:16 vertical (Shorts) - matches scene images
                'fps': 30,
                'duration_per_scene': 5.0,
                'font_size': 40,
                'position': 'bottom',
                'font_color': 'white',
                'stroke_color': 'black',
                'stroke_width': 3
            }
        }
        
        return settings.get(target_platform, settings['tiktok'])
    
    def _process_scene_images(self, scene_images, video_settings):
        """Process scene images into video clips"""
        video_clips = []
        duration_per_scene = video_settings.get('duration_per_scene', 3.0)
        
        for i, image_path in enumerate(scene_images):
            try:
                if not os.path.exists(image_path):
                    logger.warning(f"Scene image not found: {image_path}")
                    continue
                
                # Create image clip
                clip = ImageClip(image_path, duration=duration_per_scene)
                
                # Handle RGBA to RGB conversion by converting the image first
                img = Image.open(image_path)
                if img.mode == 'RGBA':
                    # Create a white background and composite
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1])
                    # Save the converted image temporarily
                    temp_path = image_path.replace('.png', '_temp.jpg')
                    background.save(temp_path, 'JPEG')
                    clip = ImageClip(temp_path, duration=duration_per_scene)
                
                # Resize to match video settings
                clip = clip.resize(video_settings['resolution'])
                
                video_clips.append(clip)
                logger.info(f"Processed scene {i+1}: {image_path}")
                
            except Exception as e:
                logger.error(f"Failed to process scene {i+1}: {str(e)}")
                continue
        
        return video_clips
    
    def _add_text_overlays(self, video_clip, script_data, video_settings):
        """Add text overlays to the video"""
        try:
            # Create text clips for hook and CTA
            text_clips = []
            
            # Add hook text at the beginning
            if 'on_screen_text' in script_data and 'hook_text' in script_data['on_screen_text']:
                hook_text = script_data['on_screen_text']['hook_text']
                if hook_text:
                    hook_clip = self._create_text_clip(
                        hook_text,
                        video_settings,
                        duration=2.0,
                        position='top'
                    )
                    text_clips.append(hook_clip)
            
            # Add CTA text at the end
            if 'on_screen_text' in script_data and 'cta_text' in script_data['on_screen_text']:
                cta_text = script_data['on_screen_text']['cta_text']
                if cta_text:
                    cta_clip = self._create_text_clip(
                        cta_text,
                        video_settings,
                        duration=3.0,
                        position='bottom'
                    )
                    text_clips.append(cta_clip)
            
            # Overlay text clips on video
            if text_clips:
                final_video = CompositeVideoClip([video_clip] + text_clips)
                
                # Clean up text clips
                for clip in text_clips:
                    clip.close()
                
                return final_video
            
            return video_clip
            
        except Exception as e:
            logger.error(f"Failed to add text overlays: {str(e)}")
            return video_clip
    
    def _create_text_clip(self, text, video_settings, duration, position):
        """Create a text clip with styling"""
        try:
            # Determine text position
            if position == 'top':
                text_position = ('center', 0.1)  # 10% from top
            elif position == 'bottom':
                text_position = ('center', 0.9)  # 90% from top (bottom)
            else:
                text_position = video_settings['position']
            
            # Create text clip
            txt_clip = TextClip(
                text,
                fontsize=video_settings['font_size'],
                color=video_settings['font_color'],
                font='Arial-Bold',
                stroke_color=video_settings['stroke_color'],
                stroke_width=video_settings['stroke_width']
            ).set_position(text_position).set_duration(duration)
            
            return txt_clip
            
        except Exception as e:
            logger.error(f"Failed to create text clip: {str(e)}")
            # Return a simple text clip without styling
            return TextClip(text, fontsize=40).set_position('center').set_duration(duration)
    
    def add_transitions(self, video_clips, transition_type='fade'):
        """Add transitions between video clips"""
        try:
            if transition_type == 'fade':
                # Add fade in/out transitions
                for i, clip in enumerate(video_clips):
                    video_clips[i] = clip.fadein(0.5).fadeout(0.5)
            
            return video_clips
            
        except Exception as e:
            logger.error(f"Failed to add transitions: {str(e)}")
            return video_clips
    
    def optimize_video_size(self, input_path, output_path, target_size_mb=50):
        """Optimize video file size for web delivery"""
        try:
            # Get current file size
            current_size = os.path.getsize(input_path) / (1024 * 1024)  # MB
            
            if current_size <= target_size_mb:
                logger.info(f"Video size ({current_size:.2f}MB) is already under target ({target_size_mb}MB)")
                return input_path
            
            # Calculate bitrate to achieve target size
            target_bitrate = (target_size_mb * 8 * 1024 * 1024) / (self._get_video_duration(input_path) * 1000)
            target_bitrate = int(target_bitrate)  # kbps
            
            logger.info(f"Compressing video from {current_size:.2f}MB to target {target_size_mb}MB (bitrate: {target_bitrate}kbps)")
            
            # Use ffmpeg to compress
            import ffmpeg
            (
                ffmpeg
                .input(input_path)
                .output(output_path, video_bitrate=f'{target_bitrate}k', audio_bitrate='128k')
                .overwrite_output()
                .run(quiet=True)
            )
            
            # Verify the compressed file
            new_size = os.path.getsize(output_path) / (1024 * 1024)
            logger.info(f"Compressed video size: {new_size:.2f}MB")
            
            return output_path
            
        except Exception as e:
            logger.error(f"Video optimization failed: {str(e)}")
            return input_path
    
    def _get_video_duration(self, video_path):
        """Get video duration in seconds"""
        try:
            clip = VideoFileClip(video_path)
            duration = clip.duration
            clip.close()
            return duration
        except Exception as e:
            logger.error(f"Failed to get video duration: {str(e)}")
            return 30.0  # Default duration
