"""
Groq API integration for the voice agent.
Handles LLM chat completions and STT functionality.
"""

import os
import json
import aiohttp
import asyncio
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class GroqClient:
    """Client for interacting with Groq API."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.groq.com/openai/v1"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        model: str = "llama-3.1-8b-instant",
        max_tokens: int = 500,
        temperature: float = 0.7
    ) -> str:
        """Send a chat completion request to Groq."""
        
        if not self.session:
            raise RuntimeError("GroqClient must be used as async context manager")
        
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload
            ) as response:
                
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Groq API error {response.status}: {error_text}")
                    raise Exception(f"Groq API error: {response.status}")
                
                data = await response.json()
                
                if "choices" not in data or not data["choices"]:
                    raise Exception("No response from Groq API")
                
                return data["choices"][0]["message"]["content"]
                
        except aiohttp.ClientError as e:
            logger.error(f"Network error calling Groq API: {e}")
            raise Exception(f"Network error: {e}")
        except Exception as e:
            logger.error(f"Error in chat completion: {e}")
            raise

class ConversationManager:
    """Manages conversation context and chat history."""
    
    def __init__(self, system_prompt: str, max_history: int = 10):
        self.system_prompt = system_prompt
        self.max_history = max_history
        self.conversation_history = []
        self.reset_conversation()
    
    def reset_conversation(self):
        """Reset the conversation to start fresh."""
        self.conversation_history = [
            {"role": "system", "content": self.system_prompt}
        ]
    
    def add_user_message(self, message: str):
        """Add a user message to the conversation."""
        self.conversation_history.append({"role": "user", "content": message})
        self._trim_history()
    
    def add_assistant_message(self, message: str):
        """Add an assistant message to the conversation."""
        self.conversation_history.append({"role": "assistant", "content": message})
        self._trim_history()
    
    def get_messages(self) -> List[Dict[str, str]]:
        """Get the current conversation messages."""
        return self.conversation_history.copy()
    
    def _trim_history(self):
        """Trim conversation history to stay within max_history limit."""
        # Always keep the system message at index 0
        if len(self.conversation_history) > self.max_history + 1:
            # Keep system message + last max_history messages
            self.conversation_history = [
                self.conversation_history[0]  # system message
            ] + self.conversation_history[-(self.max_history):]

class GroqVoiceAgent:
    """Voice agent with Groq integration."""
    
    def __init__(
        self, 
        api_key: str,
        llm_model: str = "llama-3.1-8b-instant",
        system_prompt: str = "You are a helpful voice assistant."
    ):
        self.api_key = api_key
        self.llm_model = llm_model
        self.conversation = ConversationManager(system_prompt)
        
    async def process_text_input(self, user_input: str) -> str:
        """Process text input and return assistant response."""
        
        # Add user message to conversation
        self.conversation.add_user_message(user_input)
        
        # Get response from Groq
        async with GroqClient(self.api_key) as client:
            try:
                response = await client.chat_completion(
                    messages=self.conversation.get_messages(),
                    model=self.llm_model,
                    max_tokens=300,  # Keep responses concise for voice
                    temperature=0.7
                )
                
                # Add assistant response to conversation
                self.conversation.add_assistant_message(response)
                
                return response
                
            except Exception as e:
                logger.error(f"Error processing input: {e}")
                error_response = "I'm sorry, I'm having trouble processing that right now."
                self.conversation.add_assistant_message(error_response)
                return error_response
    
    def reset_conversation(self):
        """Reset the conversation context."""
        self.conversation.reset_conversation()
    
    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get the current conversation history."""
        return self.conversation.get_messages()

# Test function
async def test_groq_integration():
    """Test the Groq integration."""
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        print("Error: GROQ_API_KEY not found in environment")
        return
    
    agent = GroqVoiceAgent(
        api_key=api_key,
        system_prompt="You are a helpful voice assistant. Keep responses brief and conversational."
    )
    
    print("Testing Groq integration...")
    print("Type messages to test (or 'quit' to exit)")
    
    while True:
        user_input = input("\nYou: ").strip()
        if user_input.lower() in ['quit', 'exit', 'q']:
            break
        
        if user_input:
            try:
                response = await agent.process_text_input(user_input)
                print(f"Assistant: {response}")
            except Exception as e:
                print(f"Error: {e}")

if __name__ == "__main__":
    # Load environment variables for testing
    from dotenv import load_dotenv
    load_dotenv()
    
    asyncio.run(test_groq_integration())