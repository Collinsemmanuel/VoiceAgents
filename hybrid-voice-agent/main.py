#!/usr/bin/env python3
"""
Main entry point for the Hybrid Voice Agent.
Demonstrates the integration of OpenAI RealtimeAgent, Parlant Guidelines, and Coral Protocol.
"""

import os
import asyncio
import logging
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from src.hybrid_core.unified_voice_agent import HybridVoiceAgent, HybridConfig, AgentMode

async def interactive_demo():
    """Run an interactive demo of the hybrid voice agent."""
    print("🚀 Hybrid Voice Agent Demo")
    print("=" * 60)
    print("Combining OpenAI RealtimeAgent + Parlant Guidelines + Coral Protocol")
    print("=" * 60)
    
    # Check for required API keys
    openai_api_key = os.getenv('OPENAI_API_KEY')
    if not openai_api_key:
        print("❌ Error: OPENAI_API_KEY not found in environment")
        print("Please add your OpenAI API key to the .env file")
        return
    
    # Create configuration
    config = HybridConfig(
        openai_api_key=openai_api_key,
        coral_server_url=os.getenv('CORAL_SERVER_URL', 'ws://localhost:8080'),
        agent_name=os.getenv('AGENT_NAME', 'Hybrid Voice Assistant'),
        agent_description=os.getenv('AGENT_DESCRIPTION', 'Advanced voice assistant with multi-agent capabilities'),
        enable_guidelines=os.getenv('ENABLE_GUIDELINES', 'true').lower() == 'true',
        enable_multi_agent=os.getenv('ENABLE_MULTI_AGENT', 'true').lower() == 'true',
        enable_voice_optimization=os.getenv('ENABLE_VOICE_OPTIMIZATION', 'true').lower() == 'true',
        max_response_words=int(os.getenv('MAX_RESPONSE_WORDS', '150')),
        voice_timeout_seconds=float(os.getenv('VOICE_TIMEOUT_SECONDS', '10.0')),
        realtime_model=os.getenv('REALTIME_MODEL', 'gpt-realtime'),
        voice=os.getenv('VOICE', 'alloy')
    )
    
    # Initialize agent
    agent = HybridVoiceAgent(config)
    
    try:
        print("\n🔧 Initializing agent components...")
        
        if await agent.initialize():
            print("✅ Hybrid Voice Agent initialized successfully!")
            print(f"   - OpenAI RealtimeAgent: {'✅' if agent.openai_agent else '❌'}")
            print(f"   - Parlant Guidelines: {'✅' if agent.guidelines_engine else '❌'}")
            print(f"   - Coral Protocol: {'✅' if agent.coral_client and agent.coral_client.connected else '⚠️ (server not available)'}")
            
            await run_interactive_session(agent)
            
        else:
            print("❌ Failed to initialize agent")
            
    except KeyboardInterrupt:
        print("\n\n👋 Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n🔧 Shutting down agent...")
        await agent.shutdown()
        print("✅ Shutdown complete")

async def run_interactive_session(agent: HybridVoiceAgent):
    """Run an interactive session with the agent."""
    print("\n🎤 Interactive Session Started")
    print("=" * 50)
    print("Available Commands:")
    print("  - Type any message to chat with the agent")
    print("  - 'mode voice' - Switch to voice mode (text simulation)")
    print("  - 'mode text' - Switch to text mode")
    print("  - 'mode mixed' - Switch to mixed mode")
    print("  - 'guidelines' - Show active guidelines")
    print("  - 'export' - Export guidelines to file")
    print("  - 'stats' - Show agent statistics")
    print("  - 'help' - Show this help")
    print("  - 'quit' - Exit the demo")
    print("=" * 50)
    
    current_mode = AgentMode.TEXT_ONLY
    interaction_count = 0
    
    while True:
        try:
            user_input = input(f"\n[{current_mode.value}] You: ").strip()
            
            if not user_input:
                continue
            
            # Handle special commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            elif user_input.lower() == 'help':
                await show_help()
                continue
            elif user_input.lower().startswith('mode '):
                mode_str = user_input.split(' ', 1)[1]
                current_mode = await change_mode(mode_str)
                continue
            elif user_input.lower() == 'guidelines':
                await show_guidelines(agent)
                continue
            elif user_input.lower() == 'export':
                await export_guidelines(agent)
                continue
            elif user_input.lower() == 'stats':
                await show_stats(agent, interaction_count)
                continue
            
            # Process user input
            print("🤔 Processing...", end="", flush=True)
            
            start_time = asyncio.get_event_loop().time()
            response = await agent.process_text_input(user_input, current_mode)
            end_time = asyncio.get_event_loop().time()
            
            print("\r" + " " * 15 + "\r", end="")  # Clear "Processing..."
            
            # Display response with metadata
            processing_time = (end_time - start_time) * 1000  # Convert to ms
            
            print(f"🤖 Assistant ({processing_time:.0f}ms): {response}")
            
            # Show processing details if guidelines were applied
            if hasattr(agent, '_last_context') and agent._last_context:
                context = agent._last_context
                if context.matched_guidelines:
                    print(f"   📋 Guidelines applied: {len(context.matched_guidelines)}")
                if context.routed_agent:
                    print(f"   🔀 Routed to: {context.routed_agent}")
            
            interaction_count += 1
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")

async def show_help():
    """Show help information."""
    print("\n📖 Help - Hybrid Voice Agent Commands")
    print("=" * 40)
    print("Chat Commands:")
    print("  - Just type naturally to chat with the agent")
    print("  - Try: 'Schedule a meeting tomorrow at 2pm'")
    print("  - Try: 'Help me organize my tasks'")
    print("  - Try: 'Take a note about this conversation'")
    print()
    print("Mode Commands:")
    print("  - 'mode text' - Text-only mode")
    print("  - 'mode voice' - Voice-optimized mode")
    print("  - 'mode mixed' - Mixed mode")
    print()
    print("System Commands:")
    print("  - 'guidelines' - View active guidelines")
    print("  - 'export' - Export guidelines to JSON")
    print("  - 'stats' - Show agent statistics")
    print("  - 'quit' - Exit the demo")

async def change_mode(mode_str: str) -> AgentMode:
    """Change the agent mode."""
    mode_map = {
        'text': AgentMode.TEXT_ONLY,
        'voice': AgentMode.VOICE_ONLY,
        'mixed': AgentMode.MIXED,
        'multi': AgentMode.MULTI_AGENT
    }
    
    if mode_str.lower() in mode_map:
        new_mode = mode_map[mode_str.lower()]
        print(f"✅ Switched to {new_mode.value} mode")
        return new_mode
    else:
        print(f"❌ Unknown mode: {mode_str}")
        print("Available modes: text, voice, mixed, multi")
        return AgentMode.TEXT_ONLY

async def show_guidelines(agent: HybridVoiceAgent):
    """Show active guidelines."""
    if not agent.guidelines_engine:
        print("❌ Guidelines engine not available")
        return
    
    guidelines = agent.guidelines_engine.guidelines
    
    print(f"\n📋 Active Guidelines ({len(guidelines)})")
    print("=" * 40)
    
    for guideline in guidelines.values():
        status = "✅" if guideline.active else "❌"
        print(f"{status} {guideline.name}")
        print(f"   Type: {guideline.guideline_type.value}")
        print(f"   Priority: {guideline.priority.name}")
        print(f"   Conditions: {len(guideline.conditions)}")
        print()

async def export_guidelines(agent: HybridVoiceAgent):
    """Export guidelines to a file."""
    if not agent.guidelines_engine:
        print("❌ Guidelines engine not available")
        return
    
    try:
        exported = agent.guidelines_engine.export_guidelines()
        
        filename = f"guidelines_export_{agent.agent_id}.json"
        
        import json
        with open(filename, 'w') as f:
            json.dump(exported, f, indent=2, default=str)
        
        print(f"✅ Guidelines exported to {filename}")
        print(f"   Guidelines: {len(exported['guidelines'])}")
        print(f"   Glossary terms: {len(exported['glossary'])}")
        
    except Exception as e:
        print(f"❌ Export failed: {e}")

async def show_stats(agent: HybridVoiceAgent, interaction_count: int):
    """Show agent statistics."""
    print(f"\n📊 Agent Statistics")
    print("=" * 30)
    print(f"Agent ID: {agent.agent_id}")
    print(f"Interactions: {interaction_count}")
    print(f"Initialized: {'✅' if agent.is_initialized else '❌'}")
    print(f"Current mode: {agent.current_mode.value}")
    
    if agent.guidelines_engine:
        guidelines_count = len(agent.guidelines_engine.guidelines)
        glossary_count = len(agent.guidelines_engine.glossary.terms)
        print(f"Guidelines loaded: {guidelines_count}")
        print(f"Glossary terms: {glossary_count}")
    
    if agent.coral_client:
        connected = "✅" if agent.coral_client.connected else "❌"
        print(f"Coral connection: {connected}")

async def run_automated_tests():
    """Run automated tests of the hybrid agent."""
    print("🧪 Running Automated Tests")
    print("=" * 40)
    
    # Import test modules
    from src.openai_integration.realtime_agent import test_realtime_agent
    from src.openai_integration.agent_builder import test_agent_builder
    from src.parlant_integration.guidelines_engine import test_guidelines_engine
    from src.coral_integration.coral_server import test_coral_protocol
    from src.hybrid_core.unified_voice_agent import test_hybrid_voice_agent
    
    tests = [
        ("OpenAI RealtimeAgent", test_realtime_agent),
        ("OpenAI Agent Builder", test_agent_builder),
        ("Parlant Guidelines Engine", test_guidelines_engine),
        ("Coral Protocol", test_coral_protocol),
        ("Hybrid Voice Agent", test_hybrid_voice_agent)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n🔍 Testing {test_name}...")
        try:
            await test_func()
            print(f"✅ {test_name} - PASSED")
            results.append((test_name, "PASSED"))
        except Exception as e:
            print(f"❌ {test_name} - FAILED: {e}")
            results.append((test_name, "FAILED"))
    
    # Summary
    print(f"\n📋 Test Results Summary")
    print("=" * 30)
    passed = sum(1 for _, result in results if result == "PASSED")
    total = len(results)
    
    for test_name, result in results:
        status = "✅" if result == "PASSED" else "❌"
        print(f"{status} {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")

async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Hybrid Voice Agent Demo")
    parser.add_argument(
        '--mode',
        choices=['interactive', 'test'],
        default='interactive',
        help='Run mode: interactive demo or automated tests'
    )
    
    args = parser.parse_args()
    
    if args.mode == 'interactive':
        await interactive_demo()
    elif args.mode == 'test':
        await run_automated_tests()

if __name__ == "__main__":
    asyncio.run(main())