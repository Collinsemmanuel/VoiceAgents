#!/usr/bin/env python3
"""
Test script for voice functionality.
"""

import os
import asyncio
import logging
from dotenv import load_dotenv
from voice_interface import VoiceInterface, GroqSTT, ElevenLabsTTS

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_tts_only():
    """Test only Text-to-Speech functionality."""
    print("🔊 Testing TTS (Text-to-Speech)")
    
    elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
    if not elevenlabs_api_key:
        print("❌ ElevenLabs API key not found")
        return
    
    try:
        tts = ElevenLabsTTS(elevenlabs_api_key)
        
        test_text = "Hello! This is a test of the voice agent's text to speech functionality."
        print(f"🗣️ Speaking: {test_text}")
        
        # Create temporary audio file
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            await tts.synthesize_speech(test_text, temp_file.name)
            
            # Try to play the audio
            from voice_interface import SimpleAudioPlayer
            player = SimpleAudioPlayer()
            await player.play_audio(temp_file.name)
            
            # Clean up
            os.unlink(temp_file.name)
        
        print("✅ TTS test completed successfully!")
        
    except Exception as e:
        print(f"❌ TTS test failed: {e}")

async def test_stt_only():
    """Test only Speech-to-Text functionality.""" 
    print("🎙️ Testing STT (Speech-to-Text)")
    
    groq_api_key = os.getenv('GROQ_API_KEY')
    if not groq_api_key:
        print("❌ Groq API key not found")
        return
    
    try:
        from voice_interface import SimpleAudioRecorder
        
        recorder = SimpleAudioRecorder()
        stt = GroqSTT(groq_api_key)
        
        print("🎙️ Recording for 5 seconds... Please speak!")
        
        # Create temporary audio file
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            await recorder.record_audio(5.0, temp_file.name)
            
            print("🤔 Transcribing...")
            transcription = await stt.transcribe_audio(temp_file.name)
            
            print(f"📝 Transcription: {transcription}")
            
            # Clean up
            os.unlink(temp_file.name)
        
        print("✅ STT test completed successfully!")
        
    except Exception as e:
        print(f"❌ STT test failed: {e}")

async def test_full_voice_interface():
    """Test the complete voice interface."""
    print("🎤 Testing Full Voice Interface")
    
    groq_api_key = os.getenv('GROQ_API_KEY')
    elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
    
    if not groq_api_key or not elevenlabs_api_key:
        print("❌ Missing API keys")
        return
    
    try:
        voice = VoiceInterface(groq_api_key, elevenlabs_api_key)
        
        print("🎙️ Say something for 5 seconds...")
        transcription = await voice.record_and_transcribe(5.0)
        
        if transcription.strip():
            print(f"📝 You said: {transcription}")
            
            response = f"You just said: '{transcription}'. This is a test response from the voice interface."
            print(f"🗣️ Speaking response: {response}")
            
            await voice.speak_text(response)
            
            print("✅ Full voice interface test completed!")
        else:
            print("🔇 No speech detected")
            
        voice.cleanup()
        
    except Exception as e:
        print(f"❌ Full voice test failed: {e}")

async def test_system_audio():
    """Test system audio capabilities."""
    print("🔊 Testing system audio capabilities")
    
    # Test audio recording commands
    commands_to_test = [
        "which arecord",
        "which rec", 
        "which ffmpeg",
        "which aplay",
        "which play",
        "which paplay"
    ]
    
    available_commands = []
    
    for cmd in commands_to_test:
        try:
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                command_name = cmd.split()[-1]
                available_commands.append(command_name)
                print(f"✅ {command_name} available")
            else:
                command_name = cmd.split()[-1]
                print(f"❌ {command_name} not available")
                
        except Exception as e:
            command_name = cmd.split()[-1]
            print(f"❌ {command_name} error: {e}")
    
    if available_commands:
        print(f"✅ Available audio tools: {', '.join(available_commands)}")
    else:
        print("❌ No audio tools found. You may need to install:")
        print("   - alsa-utils (for arecord/aplay)")
        print("   - sox (for rec/play)")
        print("   - ffmpeg (for ffmpeg)")
        print("   - pulseaudio-utils (for paplay)")

async def interactive_test_menu():
    """Interactive test menu."""
    print("🧪 Voice Agent Test Suite")
    print("=" * 40)
    
    while True:
        print("\nAvailable Tests:")
        print("  [1] Test system audio capabilities")
        print("  [2] Test TTS (Text-to-Speech) only")
        print("  [3] Test STT (Speech-to-Text) only") 
        print("  [4] Test full voice interface")
        print("  [5] Exit")
        
        try:
            choice = input("\nSelect test (1-5): ").strip()
            
            if choice == "1":
                await test_system_audio()
            elif choice == "2":
                await test_tts_only()
            elif choice == "3":
                await test_stt_only()
            elif choice == "4":
                await test_full_voice_interface()
            elif choice == "5":
                break
            else:
                print("Invalid choice. Please enter 1-5.")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"❌ Test error: {e}")
    
    print("\n👋 Testing complete!")

if __name__ == "__main__":
    asyncio.run(interactive_test_menu())