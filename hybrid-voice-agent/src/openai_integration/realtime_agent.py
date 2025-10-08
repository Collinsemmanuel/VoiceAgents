"""
OpenAI RealtimeAgent integration for advanced voice processing.
Implements the new OpenAI Agents SDK with RealtimeAgent for speech-to-speech processing.
"""

import os
import json
import asyncio
import logging
import websockets
import base64
from typing import Dict, Any, Optional, Callable, List, Tuple
from dataclasses import dataclass
from enum import Enum
import uuid
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class EventType(Enum):
    """OpenAI Realtime API event types."""
    # Session events
    SESSION_UPDATE = "session.update"
    
    # Input events
    INPUT_AUDIO_BUFFER_APPEND = "input_audio_buffer.append"
    INPUT_AUDIO_BUFFER_COMMIT = "input_audio_buffer.commit"
    INPUT_AUDIO_BUFFER_CLEAR = "input_audio_buffer.clear"
    
    # Response events
    RESPONSE_CREATE = "response.create"
    RESPONSE_CANCEL = "response.cancel"
    
    # Conversation events
    CONVERSATION_ITEM_CREATE = "conversation.item.create"
    CONVERSATION_ITEM_DELETE = "conversation.item.delete"

@dataclass
class RealtimeConfig:
    """Configuration for OpenAI RealtimeAgent."""
    api_key: str
    model: str = "gpt-realtime"
    voice: str = "alloy"
    temperature: float = 0.7
    max_tokens: int = 1000
    turn_detection_threshold: float = 0.5
    silence_duration_ms: int = 500
    prefix_padding_ms: int = 300
    instructions: str = "You are a helpful voice assistant. Be conversational, friendly, and concise."

class OpenAIRealtimeAgent:
    """
    OpenAI RealtimeAgent for advanced speech-to-speech processing.
    Implements the new OpenAI Agents SDK features.
    """
    
    def __init__(self, config: RealtimeConfig):
        self.config = config
        self.websocket = None
        self.session_id = None
        self.is_connected = False
        self.audio_queue = asyncio.Queue()
        self.response_queue = asyncio.Queue()
        self.conversation_history = []
        
        # Event handlers
        self.event_handlers: Dict[str, Callable] = {}
        self._setup_default_handlers()
        
        # Audio processing
        self.current_audio_buffer = b""
        self.is_speaking = False
        
    def _setup_default_handlers(self):
        """Set up default event handlers."""
        self.event_handlers.update({
            "session.created": self._handle_session_created,
            "session.updated": self._handle_session_updated,
            "input_audio_buffer.committed": self._handle_audio_committed,
            "input_audio_buffer.speech_started": self._handle_speech_started,
            "input_audio_buffer.speech_stopped": self._handle_speech_stopped,
            "response.created": self._handle_response_created,
            "response.done": self._handle_response_done,
            "response.audio.delta": self._handle_audio_delta,
            "response.audio.done": self._handle_audio_done,
            "response.text.delta": self._handle_text_delta,
            "response.text.done": self._handle_text_done,
            "error": self._handle_error
        })
    
    async def connect(self) -> bool:
        """Connect to OpenAI Realtime API."""
        try:
            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "OpenAI-Beta": "realtime=v1"
            }
            
            self.websocket = await websockets.connect(
                "wss://api.openai.com/v1/realtime",
                extra_headers=headers
            )
            
            self.is_connected = True
            logger.info("Connected to OpenAI Realtime API")
            
            # Start listening for events
            asyncio.create_task(self._listen_for_events())
            
            # Initialize session
            await self._initialize_session()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to OpenAI Realtime API: {e}")
            self.is_connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from OpenAI Realtime API."""
        if self.websocket:
            await self.websocket.close()
            self.is_connected = False
            logger.info("Disconnected from OpenAI Realtime API")
    
    async def _initialize_session(self):
        """Initialize the session with configuration."""
        session_config = {
            "type": EventType.SESSION_UPDATE.value,
            "session": {
                "modalities": ["text", "audio"],
                "instructions": self.config.instructions,
                "voice": self.config.voice,
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
                "input_audio_transcription": {
                    "model": "whisper-1"
                },
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": self.config.turn_detection_threshold,
                    "prefix_padding_ms": self.config.prefix_padding_ms,
                    "silence_duration_ms": self.config.silence_duration_ms
                },
                "tools": [],
                "tool_choice": "auto",
                "temperature": self.config.temperature,
                "max_response_output_tokens": self.config.max_tokens
            }
        }
        
        await self._send_event(session_config)
    
    async def _send_event(self, event: Dict[str, Any]):
        """Send an event to the OpenAI Realtime API."""
        if not self.is_connected or not self.websocket:
            raise Exception("Not connected to OpenAI Realtime API")
        
        try:
            await self.websocket.send(json.dumps(event))
            logger.debug(f"Sent event: {event['type']}")
        except Exception as e:
            logger.error(f"Failed to send event: {e}")
            raise
    
    async def _listen_for_events(self):
        """Listen for events from OpenAI Realtime API."""
        try:
            async for message in self.websocket:
                try:
                    event = json.loads(message)
                    event_type = event.get("type")
                    
                    if event_type in self.event_handlers:
                        await self.event_handlers[event_type](event)
                    else:
                        logger.debug(f"Unhandled event type: {event_type}")
                        
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse event: {e}")
                except Exception as e:
                    logger.error(f"Error handling event: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("WebSocket connection closed")
            self.is_connected = False
        except Exception as e:
            logger.error(f"Error in event listener: {e}")
            self.is_connected = False
    
    # Event Handlers
    async def _handle_session_created(self, event: Dict[str, Any]):
        """Handle session.created event."""
        session = event.get("session", {})
        self.session_id = session.get("id")
        logger.info(f"Session created: {self.session_id}")
    
    async def _handle_session_updated(self, event: Dict[str, Any]):
        """Handle session.updated event."""
        logger.info("Session updated")
    
    async def _handle_audio_committed(self, event: Dict[str, Any]):
        """Handle input_audio_buffer.committed event."""
        logger.debug("Audio buffer committed")
    
    async def _handle_speech_started(self, event: Dict[str, Any]):
        """Handle input_audio_buffer.speech_started event."""
        logger.debug("Speech started")
        self.is_speaking = True
    
    async def _handle_speech_stopped(self, event: Dict[str, Any]):
        """Handle input_audio_buffer.speech_stopped event."""
        logger.debug("Speech stopped")
        self.is_speaking = False
    
    async def _handle_response_created(self, event: Dict[str, Any]):
        """Handle response.created event."""
        response = event.get("response", {})
        response_id = response.get("id")
        logger.debug(f"Response created: {response_id}")
    
    async def _handle_response_done(self, event: Dict[str, Any]):
        """Handle response.done event."""
        response = event.get("response", {})
        logger.debug(f"Response done: {response.get('id')}")
        
        # Add to conversation history
        self.conversation_history.append({
            "role": "assistant",
            "response": response
        })
    
    async def _handle_audio_delta(self, event: Dict[str, Any]):
        """Handle response.audio.delta event."""
        delta = event.get("delta")
        if delta:
            # Decode base64 audio data
            audio_data = base64.b64decode(delta)
            await self.audio_queue.put(audio_data)
    
    async def _handle_audio_done(self, event: Dict[str, Any]):
        """Handle response.audio.done event."""
        logger.debug("Audio response completed")
        await self.audio_queue.put(None)  # Signal end of audio
    
    async def _handle_text_delta(self, event: Dict[str, Any]):
        """Handle response.text.delta event."""
        delta = event.get("delta")
        if delta:
            logger.debug(f"Text delta: {delta}")
    
    async def _handle_text_done(self, event: Dict[str, Any]):
        """Handle response.text.done event."""
        text = event.get("text")
        if text:
            logger.info(f"Text response: {text}")
            await self.response_queue.put(text)
    
    async def _handle_error(self, event: Dict[str, Any]):
        """Handle error event."""
        error = event.get("error", {})
        error_message = error.get("message", "Unknown error")
        logger.error(f"OpenAI Realtime API error: {error_message}")
    
    # Public Methods
    async def send_audio(self, audio_data: bytes):
        """Send audio data to the API."""
        if not self.is_connected:
            raise Exception("Not connected to OpenAI Realtime API")
        
        # Encode audio data as base64
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        event = {
            "type": EventType.INPUT_AUDIO_BUFFER_APPEND.value,
            "audio": audio_base64
        }
        
        await self._send_event(event)
    
    async def commit_audio(self):
        """Commit the current audio buffer."""
        if not self.is_connected:
            raise Exception("Not connected to OpenAI Realtime API")
        
        event = {
            "type": EventType.INPUT_AUDIO_BUFFER_COMMIT.value
        }
        
        await self._send_event(event)
    
    async def clear_audio_buffer(self):
        """Clear the audio input buffer."""
        if not self.is_connected:
            raise Exception("Not connected to OpenAI Realtime API")
        
        event = {
            "type": EventType.INPUT_AUDIO_BUFFER_CLEAR.value
        }
        
        await self._send_event(event)
    
    async def send_text(self, text: str):
        """Send a text message to the assistant."""
        if not self.is_connected:
            raise Exception("Not connected to OpenAI Realtime API")
        
        # Create conversation item
        item_id = str(uuid.uuid4())
        
        event = {
            "type": EventType.CONVERSATION_ITEM_CREATE.value,
            "item": {
                "id": item_id,
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": text
                    }
                ]
            }
        }
        
        await self._send_event(event)
        
        # Create response
        response_event = {
            "type": EventType.RESPONSE_CREATE.value,
            "response": {
                "modalities": ["text", "audio"]
            }
        }
        
        await self._send_event(response_event)
    
    async def get_audio_response(self) -> Optional[bytes]:
        """Get the next audio response chunk."""
        try:
            audio_chunk = await asyncio.wait_for(self.audio_queue.get(), timeout=10.0)
            return audio_chunk
        except asyncio.TimeoutError:
            return None
    
    async def get_text_response(self) -> Optional[str]:
        """Get the next text response."""
        try:
            text_response = await asyncio.wait_for(self.response_queue.get(), timeout=10.0)
            return text_response
        except asyncio.TimeoutError:
            return None
    
    def add_tool(self, tool_definition: Dict[str, Any]):
        """Add a tool to the session."""
        # This would be implemented to add tools to the session
        # Tools allow the agent to call functions and APIs
        pass
    
    async def interrupt_response(self):
        """Interrupt the current response."""
        if not self.is_connected:
            return
        
        event = {
            "type": EventType.RESPONSE_CANCEL.value
        }
        
        await self._send_event(event)

class RealtimeVoiceInterface:
    """
    High-level interface for the OpenAI RealtimeAgent.
    Provides easy-to-use methods for voice interactions.
    """
    
    def __init__(self, api_key: str, instructions: str = None):
        config = RealtimeConfig(
            api_key=api_key,
            instructions=instructions or "You are a helpful voice assistant. Be conversational, friendly, and concise."
        )
        
        self.agent = OpenAIRealtimeAgent(config)
        self.is_recording = False
        
    async def start(self) -> bool:
        """Start the voice interface."""
        return await self.agent.connect()
    
    async def stop(self):
        """Stop the voice interface."""
        await self.agent.disconnect()
    
    async def speak_and_listen(self, audio_data: bytes) -> Tuple[Optional[str], Optional[bytes]]:
        """
        Send audio data and get both text and audio responses.
        Returns (text_response, audio_response)
        """
        if not self.agent.is_connected:
            raise Exception("Agent not connected")
        
        # Send audio
        await self.agent.send_audio(audio_data)
        await self.agent.commit_audio()
        
        # Get responses
        text_response = await self.agent.get_text_response()
        
        # Collect audio response chunks
        audio_chunks = []
        while True:
            chunk = await self.agent.get_audio_response()
            if chunk is None:  # End of audio
                break
            audio_chunks.append(chunk)
        
        audio_response = b''.join(audio_chunks) if audio_chunks else None
        
        return text_response, audio_response
    
    async def chat(self, message: str) -> Optional[str]:
        """Send a text message and get a text response."""
        if not self.agent.is_connected:
            raise Exception("Agent not connected")
        
        await self.agent.send_text(message)
        return await self.agent.get_text_response()

# Test function
async def test_realtime_agent():
    """Test the OpenAI RealtimeAgent."""
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ OpenAI API key not found")
        return
    
    print("🤖 Testing OpenAI RealtimeAgent...")
    
    interface = RealtimeVoiceInterface(
        api_key=api_key,
        instructions="You are a helpful voice assistant. Keep responses brief and conversational."
    )
    
    try:
        # Start the interface
        if await interface.start():
            print("✅ Connected to OpenAI Realtime API")
            
            # Test text chat
            response = await interface.chat("Hello! How are you today?")
            if response:
                print(f"🤖 Response: {response}")
            
            # Wait a bit for any audio
            await asyncio.sleep(2)
            
            print("✅ RealtimeAgent test completed!")
            
        else:
            print("❌ Failed to connect to OpenAI Realtime API")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await interface.stop()

if __name__ == "__main__":
    asyncio.run(test_realtime_agent())