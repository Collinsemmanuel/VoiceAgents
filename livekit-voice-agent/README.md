# Advanced Voice Agent with Groq + ElevenLabs

A fully-featured conversational voice agent with real-time speech processing using Groq's fast inference and ElevenLabs TTS.

## ✨ Features

- 🎤 **Full Voice Support**: Real-time speech-to-text and text-to-speech
- 🚀 **Ultra-Fast LLM**: Uses Groq's `llama-3.1-8b-instant` model (840 TPS)
- 💰 **Cost Optimized**: Optimized for free tier usage with cheapest models
- 🎧 **Multiple Modes**: Text, Voice, and Mixed interaction modes
- 🗣️ **High-Quality TTS**: ElevenLabs neural voice synthesis
- 🎙️ **Advanced STT**: Groq Whisper Large v3 for accurate transcription
- 🧠 **Conversation Memory**: Maintains context with smart history management
- ⚡ **Low Latency**: Optimized for real-time voice conversations

## 🎯 Interaction Modes

### 1. Text Mode 💬
Traditional text-based chat interface

### 2. Voice Mode 🎙️ 
Hands-free voice conversation
- Speak naturally to the assistant
- Automatic speech detection
- Real-time responses with voice output

### 3. Mixed Mode 🎙️💬
Hybrid text and voice interaction
- Type messages or use voice commands
- `speak` - Switch to voice input
- `listen` - Replay last response with TTS

## 🚀 Quick Start

### 1. Setup Environment

```bash
# Navigate to project directory
cd VoiceAgents/livekit-voice-agent

# Activate virtual environment
source venv/bin/activate

# Install dependencies (minimal setup)
pip install python-dotenv aiohttp
```

### 2. Configure API Keys

Edit `.env` file with your API keys:

```bash
# Required - Get from console.groq.com
GROQ_API_KEY=your_groq_api_key_here

# Required for voice - Get from elevenlabs.io
ELEVEN_API_KEY=your_elevenlabs_api_key

# Optional
LIVEKIT_URL=wss://your_livekit_url
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret

# Configuration
GROQ_LLM_MODEL=llama-3.1-8b-instant
GROQ_STT_MODEL=whisper-large-v3
LOG_LEVEL=INFO
```

### 3. Get API Keys

**Groq API Key:**
1. Sign up at [console.groq.com](https://console.groq.com)
2. Create API key (free tier: 6,000 TPM)
3. Add to `.env` file

**ElevenLabs API Key:**
1. Sign up at [elevenlabs.io](https://elevenlabs.io)
2. Get API key from profile
3. Add to `.env` file

### 4. Install Audio Dependencies (Linux)

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install alsa-utils pulseaudio-utils

# Or install FFmpeg for broader compatibility
sudo apt-get install ffmpeg

# Test audio
arecord --version
aplay --version
```

### 5. Run the Voice Agent

```bash
cd src
python voice_agent.py
```

## 🎮 Usage Examples

### Voice Mode Example
```
🎤 Advanced Voice Agent
============================================================
LLM Model: llama-3.1-8b-instant
STT Model: whisper-large-v3
Connected to Groq API ✓
Voice interface enabled ✓

Available Modes:
  [1] Text Mode - Type messages
  [2] Voice Mode - Speak to the assistant  
  [3] Mixed Mode - Voice + text commands

Choose mode (1=text, 2=voice, 3=mixed): 2

🎙️ Voice Mode Active
Speak to the assistant (press Ctrl+C to exit)

🎙️ Listening... (5 seconds)
👤 You said: What's the weather like today?
🤖 Assistant: I don't have access to real-time weather data, but I can help you find weather information! You can check weather apps like Weather.com or your local weather service for current conditions.
🔊 [Assistant speaks the response aloud]

🎙️ Listening... (5 seconds)
```

### Mixed Mode Example
```
🎙️💬 Mixed Mode Active
Commands:
  - Type 'speak' to switch to voice input
  - Type 'listen' to hear the last response
  - Type normally for text chat

🎙️💬 You: speak
🎙️ Listening for 5 seconds...
🎙️ You said: Tell me a joke
🤖 Assistant: Why don't scientists trust atoms? Because they make up everything!
🔊 Play response aloud? (y/n): y
[Assistant speaks the joke]

🎙️💬 You: That's funny! Tell me another one
🤖 Assistant: Here's another one: Why did the scarecrow win an award? Because he was outstanding in his field!

🎙️💬 You: listen
🔊 Playing: Here's another one: Why did the scarecrow win an award? Because he was outstanding in his field!
```

## 🧪 Testing Voice Components

```bash
cd src
python test_voice.py
```

Test menu options:
1. **System Audio Check** - Verify audio tools
2. **TTS Test** - Test text-to-speech only
3. **STT Test** - Test speech-to-text only
4. **Full Voice Test** - Complete voice pipeline

## 📁 Project Structure

```
VoiceAgents/livekit-voice-agent/
├── src/
│   ├── voice_agent.py          # Main application with all modes
│   ├── groq_integration.py     # Groq API integration
│   ├── voice_interface.py      # Voice processing pipeline
│   └── test_voice.py          # Voice component testing
├── venv/                       # Python virtual environment
├── requirements.txt            # Dependencies
├── .env                       # Your API keys
└── README.md                  # This file
```

## ⚙️ Technical Specifications

### Models & Pricing
- **LLM**: `llama-3.1-8b-instant` - $0.05/$0.08 per million tokens
- **STT**: `whisper-large-v3` - $0.111 per hour transcribed
- **TTS**: ElevenLabs neural voices - ~$0.18/1K characters

### Performance
- **Groq LLM Speed**: ~840 tokens/second
- **STT Accuracy**: State-of-the-art Whisper Large v3
- **TTS Quality**: Premium neural voice synthesis
- **Latency**: < 2 seconds for typical voice interactions

### Free Tier Limits
- **Groq**: 6,000 tokens per minute (generous free tier)
- **ElevenLabs**: 10,000 characters/month free
- Optimized for cost-effective usage

## 🔧 Audio System Requirements

### Linux (Recommended)
```bash
# ALSA (most common)
sudo apt-get install alsa-utils

# PulseAudio
sudo apt-get install pulseaudio-utils  

# FFmpeg (universal)
sudo apt-get install ffmpeg
```

### macOS
```bash
# Install FFmpeg via Homebrew
brew install ffmpeg
```

### Windows
- Install FFmpeg and add to PATH
- Or use Windows Subsystem for Linux (WSL)

## 🛠️ Advanced Configuration

### Voice Settings
```python
# In voice_interface.py, customize:

# Recording settings
sample_rate = 16000  # Hz
channels = 1         # Mono
duration = 5.0       # seconds

# TTS settings
voice_id = "21m00Tcm4TlvDq8ikWAM"  # Rachel (default)
stability = 0.5
similarity_boost = 0.5

# STT settings  
model = "whisper-large-v3"
response_format = "text"
```

### Conversation Settings
```python
# In groq_integration.py:
max_history = 10        # conversation turns
max_tokens = 300        # response length
temperature = 0.7       # creativity level
```

## 🚨 Troubleshooting

### Audio Issues
```bash
# Test microphone
arecord -l
arecord -f S16_LE -r 16000 -c 1 -d 3 test.wav

# Test speakers
aplay test.wav

# Check PulseAudio
pulseaudio --check
```

### API Issues
- **Groq Rate Limits**: Check [console.groq.com/settings/limits](https://console.groq.com/settings/limits)
- **ElevenLabs Quota**: Check usage at [elevenlabs.io](https://elevenlabs.io)
- **Network Issues**: Verify internet connection and firewall settings

### Common Errors
- **"No audio recording command found"**: Install audio tools
- **"STT error 400"**: Check audio file format/size
- **"TTS error 401"**: Verify ElevenLabs API key
- **"Rate limit exceeded"**: Wait or upgrade API plan

## 🎯 Use Cases

### Personal Assistant
- Voice-controlled task management
- Natural conversation interface
- Hands-free information queries

### Accessibility
- Voice interface for text-based tools
- Audio feedback for visually impaired users
- Speech-to-text transcription

### Development & Testing
- Voice AI prototype development
- STT/TTS pipeline testing
- Conversation flow design

### Education
- Language learning practice
- Interactive voice tutorials
- Speech therapy applications

## 🔮 Future Enhancements

### Planned Features
- [ ] Voice activity detection (VAD)
- [ ] Interrupt handling mid-speech
- [ ] Multiple voice personalities
- [ ] Real-time streaming STT
- [ ] Background noise suppression

### Integration Options
- [ ] LiveKit Cloud deployment
- [ ] WebRTC browser support
- [ ] Mobile app integration
- [ ] Smart speaker compatibility
- [ ] Telephony integration

## 📚 API Documentation

- [Groq API Docs](https://console.groq.com/docs)
- [ElevenLabs API](https://docs.elevenlabs.io/)
- [LiveKit Agents](https://docs.livekit.io/agents/)
- [Groq + LiveKit](https://console.groq.com/docs/livekit)

## 📄 License

This project is for educational and testing purposes. Please review the terms of service for Groq and ElevenLabs APIs.

---

**Ready to chat with your voice agent? Get your API keys and start talking!** 🎤✨