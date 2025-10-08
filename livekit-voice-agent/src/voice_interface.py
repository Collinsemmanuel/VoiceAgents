"""
Voice interface for the Groq voice agent.
Provides audio recording, playback, and integration with Groq STT/TTS services.
"""

import os
import io
import base64
import asyncio
import logging
import tempfile
from typing import Optional, Callable
import aiohttp
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class GroqSTT:
    """Speech-to-Text using Groq's Whisper models."""
    
    def __init__(self, api_key: str, model: str = "whisper-large-v3"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.groq.com/openai/v1"
        
    async def transcribe_audio(self, audio_file_path: str) -> str:
        """Transcribe audio file to text using Groq Whisper."""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                with open(audio_file_path, 'rb') as audio_file:
                    form_data = aiohttp.FormData()
                    form_data.add_field('file', audio_file, filename='audio.wav', content_type='audio/wav')
                    form_data.add_field('model', self.model)
                    form_data.add_field('response_format', 'text')
                    
                    async with session.post(
                        f"{self.base_url}/audio/transcriptions",
                        headers=headers,
                        data=form_data
                    ) as response:
                        
                        if response.status != 200:
                            error_text = await response.text()
                            logger.error(f"Groq STT error {response.status}: {error_text}")
                            raise Exception(f"STT error: {response.status}")
                        
                        transcription = await response.text()
                        return transcription.strip()
                        
        except Exception as e:
            logger.error(f"Error in transcription: {e}")
            raise

class ElevenLabsTTS:
    """Text-to-Speech using ElevenLabs API."""
    
    def __init__(self, api_key: str, voice_id: str = "21m00Tcm4TlvDq8ikWAM"):
        self.api_key = api_key
        self.voice_id = voice_id  # Default voice: Rachel
        self.base_url = "https://api.elevenlabs.io/v1"
        
    async def synthesize_speech(self, text: str, output_path: str) -> str:
        """Convert text to speech and save to file."""
        
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }
        
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/text-to-speech/{self.voice_id}",
                    headers=headers,
                    json=data
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"ElevenLabs TTS error {response.status}: {error_text}")
                        raise Exception(f"TTS error: {response.status}")
                    
                    audio_content = await response.read()
                    
                    with open(output_path, 'wb') as audio_file:
                        audio_file.write(audio_content)
                    
                    return output_path
                    
        except Exception as e:
            logger.error(f"Error in TTS: {e}")
            raise

class SimpleAudioRecorder:
    """Simple audio recorder using system commands."""
    
    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        
    async def record_audio(self, duration: float, output_path: str) -> str:
        """Record audio for specified duration."""
        try:
            # Try different recording commands based on system
            commands = [
                f"arecord -f S16_LE -r {self.sample_rate} -c {self.channels} -d {duration} {output_path}",
                f"rec -r {self.sample_rate} -c {self.channels} -b 16 {output_path} trim 0 {duration}",
                f"ffmpeg -f alsa -i default -t {duration} -ar {self.sample_rate} -ac {self.channels} {output_path}"
            ]
            
            for cmd in commands:
                try:
                    process = await asyncio.create_subprocess_shell(
                        cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    
                    stdout, stderr = await process.communicate()
                    
                    if process.returncode == 0:
                        logger.info(f"Audio recorded successfully: {output_path}")
                        return output_path
                    
                except Exception as e:
                    logger.debug(f"Recording command failed: {cmd}, error: {e}")
                    continue
            
            raise Exception("No suitable audio recording command found")
            
        except Exception as e:
            logger.error(f"Error recording audio: {e}")
            raise

class SimpleAudioPlayer:
    """Improved audio player with better MP3 support."""
    
    def __init__(self):
        # Prioritize players that handle MP3 well
        self.mp3_players = [
            "ffplay -nodisp -autoexit -af volume=1.0",
            "mpv --no-video --volume=100",
            "vlc --intf dummy --play-and-exit",
            "play -q"
        ]
        
        self.wav_players = [
            "aplay -q",
            "paplay",
            "ffplay -nodisp -autoexit",
            "play -q"
        ]
        
        self.working_player = None
    
    async def _find_working_player(self, audio_path: str):
        """Find a working audio player for the given file type."""
        file_ext = audio_path.lower().split('.')[-1]
        
        # Choose appropriate player list based on file type
        if file_ext == 'mp3':
            players = self.mp3_players
        else:
            players = self.wav_players
        
        for player_template in players:
            try:
                cmd = f"{player_template} \"{audio_path}\""
                
                # Test if the command exists
                player_name = player_template.split()[0]
                test_process = await asyncio.create_subprocess_shell(
                    f"which {player_name}",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await test_process.communicate()
                
                if test_process.returncode == 0:
                    # Player exists, try to use it
                    process = await asyncio.create_subprocess_shell(
                        cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    
                    stdout, stderr = await process.communicate()
                    
                    if process.returncode == 0:
                        logger.info(f"Using {player_name} for audio playback")
                        self.working_player = player_template
                        return True
                    else:
                        logger.debug(f"Player {player_name} failed: {stderr.decode()[:100]}")
                
            except Exception as e:
                logger.debug(f"Player test failed: {player_template}, error: {e}")
                continue
        
        return False
    
    async def play_audio(self, audio_path: str) -> None:
        """Play audio file with the best available player."""
        try:
            # If we don't have a working player, find one
            if not self.working_player:
                if not await self._find_working_player(audio_path):
                    raise Exception("No suitable audio player found")
            
            # Use the working player
            cmd = f"{self.working_player} \"{audio_path}\""
            
            logger.debug(f"Playing audio with command: {cmd}")
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                logger.info(f"Audio played successfully: {audio_path}")
            else:
                error_msg = stderr.decode().strip()
                logger.error(f"Audio playback failed: {error_msg}")
                
                # Try to find a different player if current one fails
                self.working_player = None
                if await self._find_working_player(audio_path):
                    # Retry with new player
                    await self.play_audio(audio_path)
                else:
                    raise Exception(f"Audio playback failed: {error_msg}")
                    
        except Exception as e:
            logger.error(f"Error playing audio: {e}")
            raise

class VoiceInterface:
    """Main voice interface combining STT, TTS, and audio I/O."""
    
    def __init__(self, groq_api_key: str, elevenlabs_api_key: str):
        self.stt = GroqSTT(groq_api_key)
        self.tts = ElevenLabsTTS(elevenlabs_api_key)
        self.recorder = SimpleAudioRecorder()
        self.player = SimpleAudioPlayer()
        self.temp_dir = tempfile.mkdtemp()
        
    async def record_and_transcribe(self, duration: float = 5.0) -> str:
        """Record audio and convert to text."""
        # Create temporary file for recording
        audio_path = os.path.join(self.temp_dir, f"recording_{asyncio.get_event_loop().time()}.wav")
        
        try:
            # Record audio
            await self.recorder.record_audio(duration, audio_path)
            
            # Transcribe audio
            transcription = await self.stt.transcribe_audio(audio_path)
            
            # Clean up
            if os.path.exists(audio_path):
                os.remove(audio_path)
            
            return transcription
            
        except Exception as e:
            logger.error(f"Error in record_and_transcribe: {e}")
            if os.path.exists(audio_path):
                os.remove(audio_path)
            raise
    
    async def speak_text(self, text: str) -> None:
        """Convert text to speech and play it."""
        # Create temporary file for TTS output
        audio_path = os.path.join(self.temp_dir, f"tts_{asyncio.get_event_loop().time()}.mp3")
        
        try:
            # Generate speech
            await self.tts.synthesize_speech(text, audio_path)
            
            # Play audio
            await self.player.play_audio(audio_path)
            
            # Clean up
            if os.path.exists(audio_path):
                os.remove(audio_path)
                
        except Exception as e:
            logger.error(f"Error in speak_text: {e}")
            if os.path.exists(audio_path):
                os.remove(audio_path)
            raise
    
    async def start_voice_conversation(self, llm_callback: Callable[[str], str]):
        """Start a voice conversation loop."""
        print("🎤 Voice conversation started!")
        print("Press Ctrl+C to stop")
        
        try:
            while True:
                print("\n🎙️  Listening... (5 seconds)")
                
                try:
                    # Record and transcribe
                    user_input = await self.record_and_transcribe(5.0)
                    
                    if user_input.strip():
                        print(f"👤 You said: {user_input}")
                        
                        # Get response from LLM
                        response = await llm_callback(user_input)
                        print(f"🤖 Assistant: {response}")
                        
                        # Speak the response
                        await self.speak_text(response)
                    else:
                        print("🔇 No speech detected, trying again...")
                        
                except Exception as e:
                    print(f"❌ Error: {e}")
                    print("Continuing...")
                    
                await asyncio.sleep(1)  # Brief pause between interactions
                
        except KeyboardInterrupt:
            print("\n👋 Voice conversation ended!")
    
    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
        except Exception as e:
            logger.error(f"Error cleaning up temp directory: {e}")

# Test function
async def test_voice_interface():
    """Test the voice interface components."""
    groq_api_key = os.getenv('GROQ_API_KEY')
    elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
    
    if not groq_api_key or not elevenlabs_api_key:
        print("Error: Missing API keys")
        return
    
    voice = VoiceInterface(groq_api_key, elevenlabs_api_key)
    
    try:
        # Test TTS
        print("Testing TTS...")
        await voice.speak_text("Hello! This is a test of the voice interface.")
        
        # Test STT
        print("Testing STT - say something in the next 5 seconds...")
        transcription = await voice.record_and_transcribe(5.0)
        print(f"You said: {transcription}")
        
    except Exception as e:
        print(f"Test failed: {e}")
    finally:
        voice.cleanup()

if __name__ == "__main__":
    asyncio.run(test_voice_interface())