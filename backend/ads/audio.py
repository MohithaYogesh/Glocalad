import os
import logging
from gtts import gTTS
from django.conf import settings

logger = logging.getLogger(__name__)


class AudioSynthesizer:

    def __init__(self):
        self.culture_voice_mapping = {
            'American': 'en',
            'British': 'en-GB',
            'Indian': 'en-IN',
            'Japanese': 'ja',
            'Chinese': 'zh-CN',
            'Brazilian': 'pt-BR',
            'German': 'de',
            'Spanish': 'es-ES',
            'French': 'fr-FR',
            'Italian': 'it-IT',
            'Korean': 'ko',
            'Arabic': 'ar'
        }

    def synthesize_voiceover(self, text, target_culture, output_path):
        """
        Synthesize voiceover audio using gTTS
        """
        try:
            # Get appropriate language for the target culture
            lang = self.culture_voice_mapping.get(target_culture, 'en')
            
            logger.info(f"Synthesizing voiceover for {target_culture} culture using language: {lang}")
            
            # Create TTS object
            tts = gTTS(text=text, lang=lang, slow=False)
            
            # Generate audio
            tts.save(output_path)
            
            logger.info(f"Voiceover saved to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Voiceover synthesis failed: {str(e)}")
            raise Exception(f"Failed to synthesize voiceover: {str(e)}")
    
    def synthesize_voiceover_sync(self, text, target_culture, output_path):
        """
        Synchronous wrapper for voiceover synthesis
        """
        try:
            result = self.synthesize_voiceover(text, target_culture, output_path)
            return result
        except Exception as e:
            logger.error(f"Sync voiceover synthesis failed: {str(e)}")
            raise Exception(
                f"Failed to synthesize audio using gTTS. "
                f"Error: {str(e)}"
            )
    
    
    def optimize_text_for_speech(self, text):
        """
        Optimize text for better speech synthesis
        """
        # Clean up text for speech
        optimized = text.strip()
        
        # Remove excessive whitespace
        optimized = ' '.join(optimized.split())
        
        return optimized
    
    def get_audio_duration(self, audio_path):
        """
        Get the duration of an audio file
        """
        try:
            import mutagen
            from mutagen.mp3 import MP3
            
            audio = MP3(audio_path)
            return audio.info.length
        except ImportError:
            logger.warning("mutagen not installed, cannot get audio duration")
            return None
        except Exception as e:
            logger.error(f"Failed to get audio duration: {str(e)}")
            return None