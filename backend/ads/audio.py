import os
import asyncio
import edge_tts
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

class AudioSynthesizer:
    def __init__(self):
        self.culture_voice_mapping = {
            'American': 'en-US-JennyNeural',
            'British': 'en-GB-SoniaNeural',
            'Indian': 'en-IN-NeerjaNeural',
            'Japanese': 'ja-JP-NanamiNeural',
            'Chinese': 'zh-CN-XiaoxiaoNeural',
            'Brazilian': 'pt-BR-FranciscaNeural',
            'German': 'de-DE-KatjaNeural',
            'Spanish': 'es-ES-ElviraNeural',
            'French': 'fr-FR-DeniseNeural',
            'Italian': 'it-IT-ElsaNeural',
            'Korean': 'ko-KR-SunHiNeural',
            'Arabic': 'ar-SA-ZariyahNeural'
        }
    
    async def synthesize_voiceover(self, text, target_culture, output_path):
        """
        Synthesize voiceover audio using Edge-TTS
        """
        try:
            # Get appropriate voice for the target culture
            voice = self.culture_voice_mapping.get(target_culture, 'en-US-JennyNeural')
            
            logger.info(f"Synthesizing voiceover for {target_culture} culture using voice: {voice}")
            
            # Create TTS communication
            communicate = edge_tts.Communicate(text, voice)
            
            # Generate audio
            await communicate.save(output_path)
            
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
            # Run the async function in the event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(
                    self.synthesize_voiceover(text, target_culture, output_path)
                )
                return result
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Sync voiceover synthesis failed: {str(e)}")
            raise
    
    def get_available_voices(self):
        """
        Get list of available voices for debugging
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                voices = loop.run_until_complete(edge_tts.list_voices())
                return voices
            finally:
                loop.close()
        except Exception as e:
            logger.error(f"Failed to get voices: {str(e)}")
            return []
    
    def get_optimal_voice_for_platform(self, target_culture, target_platform):
        """
        Get the optimal voice based on culture and platform
        """
        base_voice = self.culture_voice_mapping.get(target_culture, 'en-US-JennyNeural')
        
        # Platform-specific voice adjustments
        platform_preferences = {
            'tiktok': {
                'American': 'en-US-AriaNeural',  # More energetic
                'Indian': 'en-IN-PrabhatNeural',  # Male option
            },
            'instagram': {
                'American': 'en-US-JennyNeural',  # Friendly
                'British': 'en-GB-LibbyNeural',   # Warm
            },
            'youtube': {
                'American': 'en-US-GuyNeural',    # Professional
                'British': 'en-GB-RyanNeural',    # Clear
            }
        }
        
        platform_voices = platform_preferences.get(target_platform, {})
        return platform_voices.get(target_culture, base_voice)
    
    def optimize_text_for_speech(self, text):
        """
        Optimize text for better speech synthesis
        """
        # Add pauses and formatting for better speech
        optimized = text
        
        # Add pauses after commas and periods
        optimized = optimized.replace(',', ', <break time="200ms"/>')
        optimized = optimized.replace('.', '. <break time="300ms"/>')
        optimized = optimized.replace('!', '! <break time="400ms"/>')
        optimized = optimized.replace('?', '? <break time="300ms"/>')
        
        # Handle abbreviations
        abbreviations = {
            'TikTok': 'Tik Tok',
            'AI': 'A I',
            'USA': 'U S A',
            'UK': 'U K'
        }
        
        for abbr, expansion in abbreviations.items():
            optimized = optimized.replace(abbr, expansion)
        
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
