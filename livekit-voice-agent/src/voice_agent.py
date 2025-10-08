#!/usr/bin/env python3

import os
import logging
import asyncio
from typing import Optional
from dotenv import load_dotenv

# Import our integrations
from groq_integration import GroqVoiceAgent
from voice_interface import VoiceInterface

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger("voice-agent")

class AdvancedVoiceAgent:
    """
    Advanced voice agent with full voice capabilities using Groq API and ElevenLabs.
    Supports both text and voice interactions.
    """
    
    def __init__(self):
        self.groq_api_key = os.getenv('GROQ_API_KEY')
        self.livekit_url = os.getenv('LIVEKIT_URL')
        self.livekit_api_key = os.getenv('LIVEKIT_API_KEY')
        self.livekit_api_secret = os.getenv('LIVEKIT_API_SECRET')
        self.elevenlabs_api_key = os.getenv('ELEVEN_API_KEY')
        
        # Model configuration
        self.llm_model = os.getenv('GROQ_LLM_MODEL', 'llama-3.1-8b-instant')
        self.stt_model = os.getenv('GROQ_STT_MODEL', 'whisper-large-v3')
        self.system_prompt = os.getenv('SYSTEM_PROMPT', 
            "You are a helpful voice assistant created with Groq. "
            "Be conversational, friendly, and concise in your responses. "
            "Keep responses brief as they will be spoken aloud.")
        
        self._validate_config()
        
        # Initialize components
        self.groq_agent = GroqVoiceAgent(
            api_key=self.groq_api_key,
            llm_model=self.llm_model,
            system_prompt=self.system_prompt
        )
        
        # Initialize voice interface if ElevenLabs key is available
        self.voice_interface = None
        if self.elevenlabs_api_key:
            self.voice_interface = VoiceInterface(
                groq_api_key=self.groq_api_key,
                elevenlabs_api_key=self.elevenlabs_api_key
            )
    
    def _validate_config(self):
        """Validate that required environment variables are set."""
        required_vars = ['GROQ_API_KEY']
        missing_vars = [var for var in required_vars if not os.getenv(var)]
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {missing_vars}")
        
        logger.info("Configuration validated successfully")
        logger.info(f"Using LLM model: {self.llm_model}")
        logger.info(f"Using STT model: {self.stt_model}")
        
        if self.elevenlabs_api_key:
            logger.info("Voice interface enabled with ElevenLabs TTS")
        else:
            logger.warning("ElevenLabs API key not found - voice mode disabled")
    
    async def start_interactive_mode(self):
        """Start the agent in interactive mode with voice and text options."""
        logger.info("Starting voice agent in interactive mode...")
        
        print("🎤 Advanced Voice Agent")
        print("=" * 60)
        print(f"LLM Model: {self.llm_model}")
        print(f"STT Model: {self.stt_model}")
        print("Connected to Groq API ✓")
        
        if self.voice_interface:
            print("Voice interface enabled ✓")
        else:
            print("Voice interface disabled (missing ElevenLabs API key)")
        
        print()
        print("Available Modes:")
        print("  [1] Text Mode - Type messages")
        if self.voice_interface:
            print("  [2] Voice Mode - Speak to the assistant")
            print("  [3] Mixed Mode - Voice + text commands")
        print()
        print("Commands:")
        print("  - 'reset' to clear conversation history")
        print("  - 'history' to view conversation")
        print("  - 'mode' to switch modes")
        print("  - 'quit' to exit")
        print("=" * 60)
        
        # Choose initial mode
        mode = await self._choose_mode()
        
        try:
            if mode == "text":
                await self._text_mode()
            elif mode == "voice" and self.voice_interface:
                await self._voice_mode()
            elif mode == "mixed" and self.voice_interface:
                await self._mixed_mode()
            else:
                await self._text_mode()  # Fallback
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
        finally:
            if self.voice_interface:
                self.voice_interface.cleanup()
    
    async def _choose_mode(self) -> str:
        """Let user choose interaction mode."""
        while True:
            try:
                if self.voice_interface:
                    choice = input("\nChoose mode (1=text, 2=voice, 3=mixed): ").strip()
                    if choice == "1":
                        return "text"
                    elif choice == "2":
                        return "voice"
                    elif choice == "3":
                        return "mixed"
                    else:
                        print("Invalid choice. Please enter 1, 2, or 3.")
                else:
                    print("Only text mode available (voice interface disabled)")
                    return "text"
            except KeyboardInterrupt:
                raise
    
    async def _text_mode(self):
        """Text-only interaction mode."""
        print("\n💬 Text Mode Active")
        print("Type your messages below...")
        
        while True:
            try:
                user_input = input("\n💬 You: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    break
                elif user_input.lower() == 'reset':
                    self.groq_agent.reset_conversation()
                    print("🔄 Conversation reset!")
                    continue
                elif user_input.lower() == 'history':
                    self._show_conversation_history()
                    continue
                elif user_input.lower() == 'mode':
                    print("Mode switching not available in text mode")
                    continue
                
                if user_input:
                    print("🤔 Thinking...", end="", flush=True)
                    response = await self.groq_agent.process_text_input(user_input)
                    print("\r" + " " * 15 + "\r", end="")  # Clear "Thinking..."
                    print(f"🤖 Assistant: {response}")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Error in text mode: {e}")
                print(f"❌ Error: {e}")
    
    async def _voice_mode(self):
        """Voice-only interaction mode."""
        print("\n🎙️ Voice Mode Active")
        print("Speak to the assistant (press Ctrl+C to exit)")
        
        async def llm_callback(user_input: str) -> str:
            """Callback for voice interface to get LLM responses."""
            return await self.groq_agent.process_text_input(user_input)
        
        try:
            await self.voice_interface.start_voice_conversation(llm_callback)
        except Exception as e:
            logger.error(f"Error in voice mode: {e}")
            print(f"❌ Voice mode error: {e}")
    
    async def _mixed_mode(self):
        """Mixed voice and text interaction mode."""
        print("\n🎙️💬 Mixed Mode Active")
        print("Commands:")
        print("  - Type 'speak' to switch to voice input")
        print("  - Type 'listen' to hear the last response")
        print("  - Type normally for text chat")
        
        while True:
            try:
                user_input = input("\n🎙️💬 You: ").strip()
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    break
                elif user_input.lower() == 'reset':
                    self.groq_agent.reset_conversation()
                    print("🔄 Conversation reset!")
                    continue
                elif user_input.lower() == 'history':
                    self._show_conversation_history()
                    continue
                elif user_input.lower() == 'speak':
                    await self._handle_voice_input()
                    continue
                elif user_input.lower() == 'listen':
                    await self._repeat_last_response()
                    continue
                
                if user_input:
                    print("🤔 Thinking...", end="", flush=True)
                    response = await self.groq_agent.process_text_input(user_input)
                    print("\r" + " " * 15 + "\r", end="")  # Clear "Thinking..."
                    print(f"🤖 Assistant: {response}")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Error in mixed mode: {e}")
                print(f"❌ Error: {e}")
    
    async def _handle_voice_input(self):
        """Handle voice input in mixed mode."""
        try:
            print("🎙️ Listening for 5 seconds...")
            user_input = await self.voice_interface.record_and_transcribe(5.0)
            
            if user_input.strip():
                print(f"🎙️ You said: {user_input}")
                print("🤔 Thinking...", end="", flush=True)
                response = await self.groq_agent.process_text_input(user_input)
                print("\r" + " " * 15 + "\r", end="")  # Clear "Thinking..."
                print(f"🤖 Assistant: {response}")
                
                # Ask if user wants to hear the response
                hear_response = input("🔊 Play response aloud? (y/n): ").strip().lower()
                if hear_response in ['y', 'yes']:
                    await self.voice_interface.speak_text(response)
            else:
                print("🔇 No speech detected")
                
        except Exception as e:
            logger.error(f"Error in voice input: {e}")
            print(f"❌ Voice input error: {e}")
    
    async def _repeat_last_response(self):
        """Repeat the last assistant response using TTS."""
        try:
            history = self.groq_agent.get_conversation_history()
            
            # Find last assistant message
            last_response = None
            for message in reversed(history):
                if message["role"] == "assistant":
                    last_response = message["content"]
                    break
            
            if last_response:
                print(f"🔊 Playing: {last_response}")
                await self.voice_interface.speak_text(last_response)
            else:
                print("No previous response to play")
                
        except Exception as e:
            logger.error(f"Error playing last response: {e}")
            print(f"❌ Error: {e}")
    
    def _show_conversation_history(self):
        """Display the conversation history."""
        history = self.groq_agent.get_conversation_history()
        
        print("\n📜 Conversation History:")
        print("-" * 30)
        
        for i, message in enumerate(history):
            role = message["role"]
            content = message["content"]
            
            if role == "system":
                print(f"⚙️  System: {content[:80]}{'...' if len(content) > 80 else ''}")
            elif role == "user":
                print(f"👤 You: {content}")
            elif role == "assistant":
                print(f"🤖 Assistant: {content}")
            
            if i < len(history) - 1:
                print()
        
        print("-" * 30)

async def main():
    """Main entry point for the voice agent."""
    try:
        agent = AdvancedVoiceAgent()
        await agent.start_interactive_mode()
    except Exception as e:
        logger.error(f"Failed to start voice agent: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)