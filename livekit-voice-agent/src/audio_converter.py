"""
Audio format converter for better compatibility.
"""

import os
import asyncio
import tempfile
import logging

logger = logging.getLogger(__name__)

class AudioConverter:
    """Convert audio between formats for better compatibility."""
    
    async def mp3_to_wav(self, mp3_path: str, wav_path: str = None) -> str:
        """Convert MP3 to WAV for better compatibility."""
        if wav_path is None:
            # Create temporary WAV file
            wav_path = mp3_path.replace('.mp3', '.wav')
        
        try:
            # Use ffmpeg to convert MP3 to WAV
            cmd = f'ffmpeg -i "{mp3_path}" -acodec pcm_s16le -ar 44100 -ac 1 "{wav_path}" -y'
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0 and os.path.exists(wav_path):
                logger.info(f"Converted {mp3_path} to {wav_path}")
                return wav_path
            else:
                error_msg = stderr.decode()
                logger.error(f"Conversion failed: {error_msg}")
                raise Exception(f"MP3 to WAV conversion failed: {error_msg}")
                
        except Exception as e:
            logger.error(f"Error converting audio: {e}")
            raise
    
    async def ensure_compatible_format(self, audio_path: str) -> str:
        """Ensure audio is in a compatible format, converting if needed."""
        file_ext = audio_path.lower().split('.')[-1]
        
        if file_ext == 'mp3':
            # Try to convert to WAV for better compatibility
            try:
                wav_path = audio_path.replace('.mp3', '_converted.wav')
                return await self.mp3_to_wav(audio_path, wav_path)
            except:
                # If conversion fails, return original
                logger.warning("MP3 to WAV conversion failed, using original MP3")
                return audio_path
        else:
            # Already in compatible format
            return audio_path

# Update the VoiceInterface class to use the converter
class CompatibleVoiceInterface:
    """Voice interface with audio format conversion."""
    
    def __init__(self, groq_api_key: str, elevenlabs_api_key: str):
        from voice_interface import GroqSTT, ElevenLabsTTS, SimpleAudioRecorder, SimpleAudioPlayer
        
        self.stt = GroqSTT(groq_api_key)
        self.tts = ElevenLabsTTS(elevenlabs_api_key)
        self.recorder = SimpleAudioRecorder()
        self.player = SimpleAudioPlayer()
        self.converter = AudioConverter()
        self.temp_dir = tempfile.mkdtemp()
        
    async def speak_text(self, text: str) -> None:
        """Convert text to speech and play it with format conversion."""
        # Create temporary file for TTS output
        audio_path = os.path.join(self.temp_dir, f"tts_{asyncio.get_event_loop().time()}.mp3")
        
        try:
            # Generate speech
            await self.tts.synthesize_speech(text, audio_path)
            
            # Convert to compatible format if needed
            compatible_path = await self.converter.ensure_compatible_format(audio_path)
            
            # Play audio
            await self.player.play_audio(compatible_path)
            
            # Clean up
            if os.path.exists(audio_path):
                os.remove(audio_path)
            if compatible_path != audio_path and os.path.exists(compatible_path):
                os.remove(compatible_path)
                
        except Exception as e:
            logger.error(f"Error in speak_text: {e}")
            # Clean up on error
            if os.path.exists(audio_path):
                os.remove(audio_path)
            raise
    
    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except Exception as e:
            logger.error(f"Error cleaning up temp directory: {e}")

# Test the compatible interface
async def test_compatible_audio():
    """Test the compatible audio interface."""
    print("🔄 Testing Compatible Audio Interface")
    print("=" * 40)
    
    from dotenv import load_dotenv
    load_dotenv()
    
    groq_api_key = os.getenv('GROQ_API_KEY')
    elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
    
    if not groq_api_key or not elevenlabs_api_key:
        print("❌ Missing API keys")
        return
    
    try:
        interface = CompatibleVoiceInterface(groq_api_key, elevenlabs_api_key)
        
        test_text = "This is a test of the compatible audio interface. The sound should be clear, not like rain or static."
        
        print(f"🗣️ Speaking: {test_text}")
        await interface.speak_text(test_text)
        
        print("✅ Compatible audio test completed!")
        
        interface.cleanup()
        
    except Exception as e:
        print(f"❌ Compatible audio test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_compatible_audio())