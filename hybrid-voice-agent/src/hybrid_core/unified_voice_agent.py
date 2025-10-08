"""
Unified Hybrid Voice Agent combining OpenAI RealtimeAgent, Parlant Guidelines, and Coral Protocol.
This is the main integration point that orchestrates all three frameworks.
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable, Tuple
from dataclasses import dataclass
from enum import Enum
import uuid
from datetime import datetime
from dotenv import load_dotenv

# Import our framework integrations
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai_integration.realtime_agent import OpenAIRealtimeAgent, RealtimeConfig, RealtimeVoiceInterface
from openai_integration.agent_builder import OpenAIAgentBuilder, VoiceWorkflowBuilder, AgentConfig, AgentType
from parlant_integration.guidelines_engine import GuidelinesEngine, Guideline, GuidelineType, Priority
from coral_integration.coral_server import CoralClient, CoralAgent

load_dotenv()
logger = logging.getLogger(__name__)

class AgentMode(Enum):
    """Operational modes for the hybrid agent."""
    VOICE_ONLY = "voice_only"
    TEXT_ONLY = "text_only"
    MIXED = "mixed"
    MULTI_AGENT = "multi_agent"

class ProcessingPhase(Enum):
    """Phases of request processing."""
    INPUT_VALIDATION = "input_validation"
    GUIDELINE_APPLICATION = "guideline_application"
    AGENT_ROUTING = "agent_routing"
    RESPONSE_GENERATION = "response_generation"
    COHERENCE_CHECK = "coherence_check"
    OUTPUT_DELIVERY = "output_delivery"

@dataclass
class HybridConfig:
    """Configuration for the hybrid voice agent."""
    # OpenAI Configuration
    openai_api_key: str
    realtime_model: str = "gpt-realtime"
    voice: str = "alloy"
    
    # Coral Configuration
    coral_server_url: str = "ws://localhost:8080"
    
    # Agent Configuration
    agent_name: str = "Hybrid Voice Assistant"
    agent_description: str = "Advanced voice assistant with multi-agent capabilities"
    
    # Processing Configuration
    enable_guidelines: bool = True
    enable_multi_agent: bool = True
    enable_voice_optimization: bool = True
    
    # Voice Configuration
    max_response_words: int = 150
    voice_timeout_seconds: float = 10.0

@dataclass
class ProcessingContext:
    """Context for processing a user request."""
    request_id: str
    user_input: str
    mode: AgentMode
    timestamp: datetime
    metadata: Dict[str, Any]
    
    # Processing state
    current_phase: ProcessingPhase = ProcessingPhase.INPUT_VALIDATION
    matched_guidelines: List[Any] = None
    routed_agent: Optional[str] = None
    generated_response: Optional[str] = None
    final_response: Optional[str] = None
    
    def __post_init__(self):
        if self.matched_guidelines is None:
            self.matched_guidelines = []

class HybridVoiceAgent:
    """
    Unified hybrid voice agent that combines all three frameworks:
    - OpenAI RealtimeAgent for advanced voice processing
    - Parlant Guidelines for reliable agent control
    - Coral Protocol for multi-agent orchestration
    """
    
    def __init__(self, config: HybridConfig):
        self.config = config
        self.agent_id = f"hybrid-{uuid.uuid4().hex[:8]}"
        
        # Framework components
        self.openai_agent: Optional[RealtimeVoiceInterface] = None
        self.agent_builder: Optional[OpenAIAgentBuilder] = None
        self.guidelines_engine: Optional[GuidelinesEngine] = None
        self.coral_client: Optional[CoralClient] = None
        
        # State management
        self.is_initialized = False
        self.current_mode = AgentMode.VOICE_ONLY
        self.active_threads: Dict[str, str] = {}  # thread_id -> agent_id mapping
        
        # Event handlers
        self.event_handlers: Dict[str, Callable] = {}
        self._setup_event_handlers()
        
        # Processing pipeline
        self.processing_pipeline: List[Callable] = [
            self._phase_input_validation,
            self._phase_guideline_application,
            self._phase_agent_routing,
            self._phase_response_generation,
            self._phase_coherence_check,
            self._phase_output_delivery
        ]
    
    def _setup_event_handlers(self):
        """Set up event handlers for different frameworks."""
        self.event_handlers.update({
            "message_received": self._handle_coral_message,
            "agent_joined": self._handle_agent_joined,
            "agent_left": self._handle_agent_left,
            "error": self._handle_error
        })
    
    async def initialize(self) -> bool:
        """Initialize all framework components."""
        try:
            logger.info("Initializing Hybrid Voice Agent...")
            
            # 1. Initialize OpenAI RealtimeAgent
            await self._initialize_openai()
            
            # 2. Initialize Parlant Guidelines Engine
            self._initialize_parlant()
            
            # 3. Initialize Coral Protocol Client
            if self.config.enable_multi_agent:
                await self._initialize_coral()
            
            self.is_initialized = True
            logger.info("✅ Hybrid Voice Agent initialized successfully")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Hybrid Voice Agent: {e}")
            return False
    
    async def _initialize_openai(self):
        """Initialize OpenAI components."""
        logger.info("Initializing OpenAI RealtimeAgent...")
        
        # Initialize RealtimeAgent
        self.openai_agent = RealtimeVoiceInterface(
            api_key=self.config.openai_api_key,
            instructions=f"""You are {self.config.agent_name}, {self.config.agent_description}.
            
            Key behaviors:
            - Keep responses concise and conversational for voice delivery
            - Always confirm before taking actions
            - Route complex requests to specialized agents when available
            - Maintain a friendly, professional tone
            
            You work within a multi-agent system where you can:
            - Coordinate with specialized agents for calendar, email, tasks, etc.
            - Apply business rules and guidelines automatically
            - Ensure coherent and safe responses
            """
        )
        
        if not await self.openai_agent.start():
            raise Exception("Failed to start OpenAI RealtimeAgent")
        
        # Initialize Agent Builder
        self.agent_builder = OpenAIAgentBuilder(self.config.openai_api_key)
        
        logger.info("✅ OpenAI components initialized")
    
    def _initialize_parlant(self):
        """Initialize Parlant Guidelines Engine."""
        logger.info("Initializing Parlant Guidelines Engine...")
        
        self.guidelines_engine = GuidelinesEngine()
        
        # Add hybrid-specific guidelines
        self._add_hybrid_guidelines()
        
        logger.info("✅ Parlant Guidelines Engine initialized")
    
    def _add_hybrid_guidelines(self):
        """Add hybrid-specific guidelines."""
        # Multi-agent coordination guideline
        coordination_guideline = Guideline(
            guideline_id="hybrid-coordination",
            name="Multi-Agent Coordination",
            description="Coordinate with specialized agents for complex tasks",
            guideline_type=GuidelineType.BUSINESS_RULE,
            priority=Priority.HIGH,
            conditions=[
                "user_input contains 'schedule'",
                "user_input contains 'email'", 
                "user_input contains 'task'",
                "user_input contains 'note'"
            ],
            actions=[
                "route_to_specialist",
                "confirm_with_user",
                "coordinate_response"
            ],
            examples=[
                {"good": "I'll connect you with our calendar specialist to schedule that meeting."}
            ]
        )
        
        # Voice optimization guideline
        voice_optimization = Guideline(
            guideline_id="hybrid-voice-optimization",
            name="Voice Response Optimization",
            description="Optimize all responses for voice delivery in hybrid mode",
            guideline_type=GuidelineType.VOICE_SPECIFIC,
            priority=Priority.HIGH,
            conditions=["mode equals 'voice'", "mode equals 'mixed'"],
            actions=[
                f"limit_words {self.config.max_response_words}",
                "use_natural_speech",
                "avoid_complex_formatting"
            ]
        )
        
        self.guidelines_engine.add_guideline(coordination_guideline)
        self.guidelines_engine.add_guideline(voice_optimization)
    
    async def _initialize_coral(self):
        """Initialize Coral Protocol client."""
        logger.info("Initializing Coral Protocol client...")
        
        self.coral_client = CoralClient(self.config.coral_server_url)
        
        if await self.coral_client.connect():
            # Register as an agent
            agent_data = {
                "agent_id": self.agent_id,
                "name": self.config.agent_name,
                "description": self.config.agent_description,
                "capabilities": [
                    "voice_processing",
                    "natural_language",
                    "multi_modal",
                    "coordination",
                    "guidelines_enforcement"
                ],
                "framework": "hybrid_openai_parlant_coral",
                "metadata": {
                    "voice_enabled": True,
                    "realtime_capable": True,
                    "guideline_compliant": True
                }
            }
            
            await self.coral_client.register_agent(agent_data)
            
            # Set up message handlers
            self.coral_client.on_message("message_received", self._handle_coral_message)
            self.coral_client.on_message("agent_joined", self._handle_agent_joined)
            
            logger.info("✅ Coral Protocol client initialized")
        else:
            logger.warning("⚠️ Failed to connect to Coral server - multi-agent features disabled")
    
    async def shutdown(self):
        """Shutdown all components gracefully."""
        logger.info("Shutting down Hybrid Voice Agent...")
        
        if self.openai_agent:
            await self.openai_agent.stop()
        
        if self.coral_client:
            await self.coral_client.disconnect()
        
        logger.info("✅ Hybrid Voice Agent shutdown complete")
    
    async def process_voice_input(self, audio_data: bytes) -> Tuple[Optional[str], Optional[bytes]]:
        """
        Process voice input through the complete hybrid pipeline.
        Returns (text_response, audio_response)
        """
        if not self.is_initialized:
            raise Exception("Agent not initialized")
        
        try:
            # Create processing context
            context = ProcessingContext(
                request_id=str(uuid.uuid4()),
                user_input="",  # Will be filled by STT
                mode=AgentMode.VOICE_ONLY,
                timestamp=datetime.now(),
                metadata={"input_type": "audio", "audio_length": len(audio_data)}
            )
            
            # Process through OpenAI RealtimeAgent
            text_response, audio_response = await self.openai_agent.speak_and_listen(audio_data)
            
            if text_response:
                context.user_input = text_response
                context.generated_response = text_response
                
                # Run through processing pipeline
                processed_context = await self._run_processing_pipeline(context)
                
                # If response was modified by guidelines/coordination
                if processed_context.final_response != text_response:
                    # Generate new audio for modified response
                    # This would need TTS conversion - simplified for now
                    audio_response = None  # Would convert processed_context.final_response to audio
                
                return processed_context.final_response, audio_response
            
            return text_response, audio_response
            
        except Exception as e:
            logger.error(f"Error processing voice input: {e}")
            raise
    
    async def process_text_input(self, text: str, mode: AgentMode = AgentMode.TEXT_ONLY) -> str:
        """Process text input through the hybrid pipeline."""
        if not self.is_initialized:
            raise Exception("Agent not initialized")
        
        try:
            # Create processing context
            context = ProcessingContext(
                request_id=str(uuid.uuid4()),
                user_input=text,
                mode=mode,
                timestamp=datetime.now(),
                metadata={"input_type": "text"}
            )
            
            # Run through processing pipeline
            processed_context = await self._run_processing_pipeline(context)
            
            return processed_context.final_response or "I apologize, but I couldn't process your request."
            
        except Exception as e:
            logger.error(f"Error processing text input: {e}")
            return "I'm sorry, I encountered an error processing your request."
    
    async def _run_processing_pipeline(self, context: ProcessingContext) -> ProcessingContext:
        """Run the request through the complete processing pipeline."""
        
        for phase_handler in self.processing_pipeline:
            try:
                context = await phase_handler(context)
                if context.current_phase == ProcessingPhase.OUTPUT_DELIVERY:
                    break
            except Exception as e:
                logger.error(f"Error in processing phase {context.current_phase}: {e}")
                context.final_response = "I encountered an error processing your request."
                break
        
        return context
    
    # Processing Pipeline Phases
    
    async def _phase_input_validation(self, context: ProcessingContext) -> ProcessingContext:
        """Phase 1: Validate and normalize input."""
        context.current_phase = ProcessingPhase.INPUT_VALIDATION
        
        if not context.user_input or not context.user_input.strip():
            context.final_response = "I didn't catch that. Could you please repeat?"
            context.current_phase = ProcessingPhase.OUTPUT_DELIVERY
            return context
        
        # Normalize input using guidelines engine
        if self.guidelines_engine:
            context.user_input = self.guidelines_engine.glossary.normalize_text(context.user_input)
        
        logger.debug(f"Input validated: {context.user_input[:50]}...")
        return context
    
    async def _phase_guideline_application(self, context: ProcessingContext) -> ProcessingContext:
        """Phase 2: Apply Parlant guidelines."""
        context.current_phase = ProcessingPhase.GUIDELINE_APPLICATION
        
        if self.guidelines_engine and self.config.enable_guidelines:
            # Process request to find matching guidelines
            guidelines_context = {
                "user_input": context.user_input,
                "mode": context.mode.value,
                "agent_type": "hybrid",
                "timestamp": context.timestamp.isoformat()
            }
            
            processing_result = await self.guidelines_engine.process_request(
                context.user_input, guidelines_context
            )
            
            context.matched_guidelines = processing_result["matched_guidelines"]
            context.metadata["guidelines_applied"] = len(context.matched_guidelines)
            context.metadata["recommendations"] = processing_result["recommendations"]
        
        logger.debug(f"Guidelines applied: {len(context.matched_guidelines)} matches")
        return context
    
    async def _phase_agent_routing(self, context: ProcessingContext) -> ProcessingContext:
        """Phase 3: Route to appropriate agent if needed."""
        context.current_phase = ProcessingPhase.AGENT_ROUTING
        
        # Determine if request needs specialized agent
        specialized_agent = self._determine_specialized_agent(context.user_input)
        
        if specialized_agent and self.coral_client and self.config.enable_multi_agent:
            context.routed_agent = specialized_agent
            context.metadata["routing"] = specialized_agent
            
            # In a full implementation, this would:
            # 1. Create/join a thread with the specialized agent
            # 2. Send the request to that agent
            # 3. Wait for response
            # For now, we'll continue with the main agent
        
        logger.debug(f"Agent routing: {context.routed_agent or 'main'}")
        return context
    
    async def _phase_response_generation(self, context: ProcessingContext) -> ProcessingContext:
        """Phase 4: Generate response using OpenAI."""
        context.current_phase = ProcessingPhase.RESPONSE_GENERATION
        
        if context.routed_agent:
            # Would integrate with specialized agent here
            # For now, generate with main agent but note the routing
            modified_input = f"[Note: This request relates to {context.routed_agent} capabilities] {context.user_input}"
        else:
            modified_input = context.user_input
        
        # Generate response using OpenAI
        response = await self.openai_agent.chat(modified_input)
        context.generated_response = response
        
        logger.debug(f"Response generated: {len(response) if response else 0} chars")
        return context
    
    async def _phase_coherence_check(self, context: ProcessingContext) -> ProcessingContext:
        """Phase 5: Check response coherence and compliance."""
        context.current_phase = ProcessingPhase.COHERENCE_CHECK
        
        if not context.generated_response:
            context.final_response = "I'm sorry, I couldn't generate a response to your request."
            return context
        
        if self.guidelines_engine and self.config.enable_guidelines:
            # Validate response against guidelines
            validation_context = {
                "mode": context.mode.value,
                "agent_type": "hybrid",
                "max_words": self.config.max_response_words
            }
            
            validation_result = await self.guidelines_engine.validate_response(
                context.generated_response, validation_context
            )
            
            context.metadata["coherence_check"] = validation_result
            
            if validation_result["passed"]:
                context.final_response = context.generated_response
            else:
                # Apply corrections based on guidelines
                context.final_response = self._apply_corrections(
                    context.generated_response, validation_result
                )
        else:
            context.final_response = context.generated_response
        
        logger.debug(f"Coherence check: {'passed' if context.final_response else 'failed'}")
        return context
    
    async def _phase_output_delivery(self, context: ProcessingContext) -> ProcessingContext:
        """Phase 6: Prepare final output."""
        context.current_phase = ProcessingPhase.OUTPUT_DELIVERY
        
        # Ensure we have a response
        if not context.final_response:
            context.final_response = "I apologize, but I couldn't provide a suitable response."
        
        # Apply final voice optimizations if needed
        if context.mode in [AgentMode.VOICE_ONLY, AgentMode.MIXED]:
            context.final_response = self._optimize_for_voice(context.final_response)
        
        # Log the interaction
        self._log_interaction(context)
        
        logger.debug("Output delivery prepared")
        return context
    
    # Helper Methods
    
    def _determine_specialized_agent(self, user_input: str) -> Optional[str]:
        """Determine if request needs a specialized agent."""
        input_lower = user_input.lower()
        
        if any(word in input_lower for word in ["schedule", "meeting", "appointment", "calendar"]):
            return "calendar"
        elif any(word in input_lower for word in ["email", "message", "send", "inbox"]):
            return "email"
        elif any(word in input_lower for word in ["task", "todo", "reminder", "deadline"]):
            return "tasks"
        elif any(word in input_lower for word in ["note", "remember", "save", "record"]):
            return "notes"
        elif any(word in input_lower for word in ["search", "find", "lookup", "google"]):
            return "search"
        
        return None
    
    def _apply_corrections(self, response: str, validation_result: Dict[str, Any]) -> str:
        """Apply corrections based on validation results."""
        corrected = response
        
        # Apply basic corrections
        coherence_issues = validation_result.get("coherence_check", {}).get("issues", [])
        
        for issue in coherence_issues:
            if "too long" in issue.lower():
                # Truncate response
                words = corrected.split()
                if len(words) > self.config.max_response_words:
                    corrected = " ".join(words[:self.config.max_response_words]) + "..."
        
        return corrected
    
    def _optimize_for_voice(self, response: str) -> str:
        """Optimize response for voice delivery."""
        optimized = response
        
        # Replace URLs with voice-friendly descriptions
        import re
        url_pattern = r'https?://[^\s]+'
        optimized = re.sub(url_pattern, '[link]', optimized)
        
        # Clean up formatting
        optimized = optimized.replace('*', '').replace('_', '')
        
        return optimized
    
    def _log_interaction(self, context: ProcessingContext):
        """Log the interaction for analytics."""
        log_data = {
            "request_id": context.request_id,
            "timestamp": context.timestamp.isoformat(),
            "mode": context.mode.value,
            "input_length": len(context.user_input),
            "output_length": len(context.final_response) if context.final_response else 0,
            "guidelines_applied": len(context.matched_guidelines),
            "routed_agent": context.routed_agent,
            "processing_time": (datetime.now() - context.timestamp).total_seconds()
        }
        
        logger.info(f"Interaction logged: {json.dumps(log_data)}")
    
    # Event Handlers for Coral Protocol
    
    async def _handle_coral_message(self, data: Dict[str, Any]):
        """Handle incoming message from Coral Protocol."""
        message = data.get("message", {})
        thread_id = message.get("thread_id")
        sender_id = message.get("sender_id")
        content = message.get("content")
        
        if sender_id != self.agent_id:  # Don't process our own messages
            logger.info(f"Received message from {sender_id}: {content[:50]}...")
            
            # Process the message and potentially respond
            response = await self.process_text_input(content, AgentMode.MULTI_AGENT)
            
            if response and self.coral_client:
                await self.coral_client.send_message(thread_id, response)
    
    async def _handle_agent_joined(self, data: Dict[str, Any]):
        """Handle agent joining a thread."""
        agent_id = data.get("agent_id")
        thread_id = data.get("thread_id")
        logger.info(f"Agent {agent_id} joined thread {thread_id}")
    
    async def _handle_agent_left(self, data: Dict[str, Any]):
        """Handle agent leaving a thread."""
        agent_id = data.get("agent_id")
        thread_id = data.get("thread_id")
        logger.info(f"Agent {agent_id} left thread {thread_id}")
    
    async def _handle_error(self, data: Dict[str, Any]):
        """Handle error events."""
        error = data.get("error", "Unknown error")
        logger.error(f"Received error: {error}")

# Test function
async def test_hybrid_voice_agent():
    """Test the unified hybrid voice agent."""
    print("🚀 Testing Unified Hybrid Voice Agent...")
    
    # Check for required API keys
    openai_api_key = os.getenv('OPENAI_API_KEY')
    if not openai_api_key:
        print("❌ OpenAI API key not found")
        return
    
    config = HybridConfig(
        openai_api_key=openai_api_key,
        agent_name="Test Hybrid Assistant",
        enable_multi_agent=False  # Disable for testing without Coral server
    )
    
    agent = HybridVoiceAgent(config)
    
    try:
        # Initialize agent
        if await agent.initialize():
            print("✅ Hybrid agent initialized")
            
            # Test text processing
            response = await agent.process_text_input(
                "Hello! Can you help me schedule a meeting for tomorrow at 2 PM?",
                AgentMode.TEXT_ONLY
            )
            
            print(f"✅ Text response: {response[:100]}...")
            
            # Test with guidelines
            response2 = await agent.process_text_input(
                "This is a very long request that should trigger the voice optimization guidelines because it contains many words and complex formatting that might not be suitable for voice delivery and should be simplified according to our business rules.",
                AgentMode.VOICE_ONLY
            )
            
            print(f"✅ Voice-optimized response: {response2[:100]}...")
            
            print("✅ Hybrid Voice Agent test completed!")
            
        else:
            print("❌ Failed to initialize hybrid agent")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await agent.shutdown()

if __name__ == "__main__":
    asyncio.run(test_hybrid_voice_agent())