#!/usr/bin/env python3
"""
Audio debugging script to diagnose playback issues.
"""

import os
import asyncio
import tempfile
from dotenv import load_dotenv

load_dotenv()

async def test_audio_system():
    """Test the audio system step by step."""
    print("🔊 Audio System Diagnostic")
    print("=" * 40)
    
    # Test 1: Check available audio commands
    print("\n1. Checking available audio commands...")
    
    commands = {
        "aplay": "aplay --version",
        "play": "play --version", 
        "ffplay": "ffplay -version",
        "paplay": "paplay --version",
        "mpv": "mpv --version",
        "vlc": "vlc --version"
    }
    
    available = []
    for name, cmd in commands.items():
        try:
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                available.append(name)
                print(f"   ✅ {name} available")
            else:
                print(f"   ❌ {name} not available")
        except:
            print(f"   ❌ {name} not found")
    
    if not available:
        print("\n❌ No audio players found! Install one of:")
        print("   sudo apt-get install alsa-utils")
        print("   sudo apt-get install sox") 
        print("   sudo apt-get install ffmpeg")
        return False
    
    # Test 2: Create a test tone
    print(f"\n2. Testing with available players: {available}")
    
    # Generate a simple test tone using sox or ffmpeg
    test_file = "/tmp/test_tone.wav"
    
    # Try to generate test tone
    tone_commands = [
        f"sox -n {test_file} synth 2 sine 440",  # 440Hz tone for 2 seconds
        f"ffmpeg -f lavfi -i 'sine=frequency=440:duration=2' -y {test_file}",
    ]
    
    tone_created = False
    for cmd in tone_commands:
        try:
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()
            
            if process.returncode == 0 and os.path.exists(test_file):
                print(f"   ✅ Test tone created with: {cmd.split()[0]}")
                tone_created = True
                break
        except:
            continue
    
    if not tone_created:
        print("   ❌ Could not create test tone")
        return False
    
    # Test 3: Play test tone with each available player
    print("\n3. Testing playback with each player...")
    
    playback_commands = {
        "aplay": f"aplay {test_file}",
        "play": f"play {test_file}",
        "ffplay": f"ffplay -nodisp -autoexit {test_file}",
        "paplay": f"paplay {test_file}",
        "mpv": f"mpv --no-video {test_file}",
        "vlc": f"vlc --intf dummy --play-and-exit {test_file}"
    }
    
    working_players = []
    for player in available:
        if player in playback_commands:
            cmd = playback_commands[player]
            print(f"   Testing {player}...")
            
            try:
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await process.communicate()
                
                if process.returncode == 0:
                    working_players.append(player)
                    print(f"   ✅ {player} works!")
                else:
                    print(f"   ❌ {player} failed: {stderr.decode()[:100]}")
                    
            except Exception as e:
                print(f"   ❌ {player} error: {e}")
    
    # Clean up test file
    if os.path.exists(test_file):
        os.unlink(test_file)
    
    if working_players:
        print(f"\n✅ Working audio players: {working_players}")
        return working_players[0]  # Return best player
    else:
        print("\n❌ No working audio players found!")
        return False

async def test_elevenlabs_format():
    """Test ElevenLabs audio format specifically."""
    print("\n🎧 Testing ElevenLabs Audio Format")
    print("=" * 40)
    
    elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
    if not elevenlabs_api_key:
        print("❌ ElevenLabs API key not found")
        return
    
    try:
        from voice_interface import ElevenLabsTTS
        
        tts = ElevenLabsTTS(elevenlabs_api_key)
        
        # Create a test audio file
        test_text = "This is a test of the audio format."
        test_file = "/tmp/elevenlabs_test.mp3"
        
        print("📡 Generating test audio from ElevenLabs...")
        await tts.synthesize_speech(test_text, test_file)
        
        if os.path.exists(test_file):
            print(f"✅ Audio file created: {test_file}")
            
            # Check file info
            info_commands = [
                f"file {test_file}",
                f"ffprobe {test_file}",
                f"mediainfo {test_file}"
            ]
            
            for cmd in info_commands:
                try:
                    process = await asyncio.create_subprocess_shell(
                        cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    stdout, stderr = await process.communicate()
                    
                    if process.returncode == 0:
                        print(f"📊 File info ({cmd.split()[0]}):")
                        print(f"   {stdout.decode().strip()}")
                        break
                except:
                    continue
            
            # Try playing with different players
            print("\n🔊 Testing playback...")
            
            players = [
                f"ffplay -nodisp -autoexit {test_file}",
                f"mpv --no-video {test_file}",
                f"play {test_file}",
                f"aplay {test_file}",
            ]
            
            for player_cmd in players:
                player_name = player_cmd.split()[0]
                print(f"   Testing {player_name}...")
                
                try:
                    process = await asyncio.create_subprocess_shell(
                        player_cmd,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    stdout, stderr = await process.communicate()
                    
                    if process.returncode == 0:
                        print(f"   ✅ {player_name} successful!")
                        # Clean up and return successful player
                        os.unlink(test_file)
                        return player_name
                    else:
                        error_msg = stderr.decode().strip()
                        print(f"   ❌ {player_name} failed: {error_msg[:100]}")
                        
                except Exception as e:
                    print(f"   ❌ {player_name} error: {e}")
            
            # Clean up
            os.unlink(test_file)
            
        else:
            print("❌ Failed to create audio file")
            
    except Exception as e:
        print(f"❌ ElevenLabs test failed: {e}")

async def install_audio_suggestions():
    """Provide installation suggestions for audio tools."""
    print("\n💡 Audio Tools Installation Guide")
    print("=" * 40)
    
    print("If you're having audio issues, try installing:")
    print()
    
    print("🐧 Ubuntu/Debian:")
    print("   sudo apt-get update")
    print("   sudo apt-get install alsa-utils pulseaudio-utils")
    print("   sudo apt-get install sox ffmpeg")
    print("   sudo apt-get install mpv")
    print()
    
    print("🍎 macOS:")
    print("   brew install sox ffmpeg mpv")
    print()
    
    print("🪟 Windows:")
    print("   Install FFmpeg from https://ffmpeg.org/download.html")
    print("   Or use Windows Subsystem for Linux (WSL)")
    print()
    
    print("🔧 Common fixes for 'rain' sound:")
    print("   1. Wrong audio format/codec")
    print("   2. Sample rate mismatch") 
    print("   3. Audio driver issues")
    print("   4. Wrong audio output device")
    print()
    
    print("🎯 Quick test:")
    print("   speaker-test -t wav -c 2")

async def create_fixed_audio_player():
    """Create an improved audio player class."""
    print("\n🛠️ Creating improved audio player...")
    
    code = '''
class ImprovedAudioPlayer:
    """Improved audio player with better format support."""
    
    def __init__(self):
        self.preferred_players = [
            ("ffplay", "ffplay -nodisp -autoexit -af volume=1.0"),
            ("mpv", "mpv --no-video --volume=100"),
            ("play", "play -q"),
            ("aplay", "aplay -q"),
        ]
        self.working_player = None
    
    async def find_working_player(self):
        """Find the first working audio player."""
        test_file = "/tmp/silence.wav"
        
        # Create 1 second of silence for testing
        try:
            process = await asyncio.create_subprocess_shell(
                f"sox -n {test_file} trim 0.0 1.0",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await process.communicate()
        except:
            return None
        
        for name, cmd_template in self.preferred_players:
            try:
                cmd = f"{cmd_template} {test_file}"
                process = await asyncio.create_subprocess_shell(
                    cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await process.communicate()
                
                if process.returncode == 0:
                    self.working_player = cmd_template
                    print(f"✅ Using {name} for audio playback")
                    break
            except:
                continue
        
        # Clean up test file
        if os.path.exists(test_file):
            os.unlink(test_file)
        
        return self.working_player
    
    async def play_audio(self, audio_path):
        """Play audio with the working player."""
        if not self.working_player:
            await self.find_working_player()
        
        if not self.working_player:
            raise Exception("No working audio player found")
        
        cmd = f"{self.working_player} \\"{audio_path}\\""
        
        try:
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                error = stderr.decode()
                raise Exception(f"Audio playback failed: {error}")
                
        except Exception as e:
            raise Exception(f"Audio player error: {e}")
'''
    
    # Save the improved player
    with open("/tmp/improved_audio_player.py", "w") as f:
        f.write(code)
    
    print("✅ Improved audio player saved to /tmp/improved_audio_player.py")
    print("   This handles format issues and finds the best audio player")

async def main():
    """Main diagnostic function."""
    try:
        print("🎵 Voice Agent Audio Diagnostic Tool")
        print("=" * 50)
        
        # Test system audio
        working_player = await test_audio_system()
        
        if working_player:
            # Test ElevenLabs format specifically
            await test_elevenlabs_format()
        
        # Provide suggestions
        await install_audio_suggestions()
        
        # Create improved player
        await create_fixed_audio_player()
        
        print("\n🎯 Next Steps:")
        print("1. Install missing audio tools if needed")
        print("2. Test with: cd src && python test_voice.py")
        print("3. Try the improved audio player if issues persist")
        
    except KeyboardInterrupt:
        print("\n👋 Diagnostic cancelled")
    except Exception as e:
        print(f"\n❌ Diagnostic error: {e}")

if __name__ == "__main__":
    asyncio.run(main())