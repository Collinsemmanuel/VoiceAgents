#!/usr/bin/env python3
"""
Quick audio test to verify the fix for the "rain" sound issue.
"""

import os
import asyncio
from dotenv import load_dotenv
from voice_interface import ElevenLabsTTS, SimpleAudioPlayer

load_dotenv()

async def test_audio_fix():
    """Test the improved audio player."""
    print("🔧 Testing Audio Fix")
    print("=" * 30)
    
    elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
    if not elevenlabs_api_key:
        print("❌ ElevenLabs API key not found")
        return
    
    try:
        # Create TTS and player
        tts = ElevenLabsTTS(elevenlabs_api_key)
        player = SimpleAudioPlayer()
        
        # Generate test audio
        test_text = "Hello! This is a test of the improved audio player. Can you hear me clearly now?"
        test_file = "/tmp/audio_fix_test.mp3"
        
        print("📡 Generating test speech...")
        await tts.synthesize_speech(test_text, test_file)
        
        if os.path.exists(test_file):
            print(f"✅ Audio file created: {test_file}")
            
            # Show file info
            try:
                process = await asyncio.create_subprocess_shell(
                    f"file {test_file}",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await process.communicate()
                if process.returncode == 0:
                    print(f"📊 File info: {stdout.decode().strip()}")
            except:
                pass
            
            print("\n🔊 Playing audio with improved player...")
            print("   Listen for clear speech (not rain/static)")
            
            # Play with improved player
            await player.play_audio(test_file)
            
            print("✅ Audio playback completed!")
            print(f"   Used player: {player.working_player}")
            
            # Clean up
            os.unlink(test_file)
            
        else:
            print("❌ Failed to create audio file")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_audio_fix())