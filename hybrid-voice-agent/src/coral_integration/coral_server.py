"""
Coral Protocol integration for multi-agent orchestration.
Implements Coral Server functionality for agent-to-agent communication via MCP.
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum
import uuid
import websockets
import aiohttp
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class MessageType(Enum):
    """Types of messages in Coral Protocol."""
    AGENT_REGISTER = "agent_register"
    AGENT_UNREGISTER = "agent_unregister"
    THREAD_CREATE = "thread_create"
    THREAD_JOIN = "thread_join"
    THREAD_LEAVE = "thread_leave"
    MESSAGE_SEND = "message_send"
    MESSAGE_RECEIVE = "message_receive"
    AGENT_DISCOVER = "agent_discover"
    STATUS_UPDATE = "status_update"

@dataclass
class CoralAgent:
    """Represents an agent in the Coral ecosystem."""
    agent_id: str
    name: str
    description: str
    capabilities: List[str]
    framework: str  # e.g., "openai", "langchain", "custom"
    endpoint_url: Optional[str] = None
    status: str = "active"
    metadata: Dict[str, Any] = field(default_factory=dict)
    registered_at: datetime = field(default_factory=datetime.now)
    last_seen: datetime = field(default_factory=datetime.now)

@dataclass
class CoralThread:
    """Represents a conversation thread between agents."""
    thread_id: str
    title: str
    description: str
    participants: List[str]  # Agent IDs
    created_by: str
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class CoralMessage:
    """A message in a Coral thread."""
    message_id: str
    thread_id: str
    sender_id: str
    content: str
    message_type: str = "text"
    mentions: List[str] = field(default_factory=list)  # Mentioned agent IDs
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

class CoralServer:
    """
    Coral Server implementation for agent orchestration.
    Provides MCP-compatible interface for agent communication.
    """
    
    def __init__(self, server_port: int = 8080):
        self.server_port = server_port
        self.agents: Dict[str, CoralAgent] = {}
        self.threads: Dict[str, CoralThread] = {}
        self.messages: Dict[str, List[CoralMessage]] = {}  # thread_id -> messages
        self.agent_connections: Dict[str, websockets.WebSocketServerProtocol] = {}
        
        # Event handlers
        self.event_handlers: Dict[MessageType, Callable] = {}
        self._setup_default_handlers()
        
        # Server state
        self.running = False
        self.server = None
    
    def _setup_default_handlers(self):
        """Set up default message handlers."""
        self.event_handlers.update({
            MessageType.AGENT_REGISTER: self._handle_agent_register,
            MessageType.AGENT_UNREGISTER: self._handle_agent_unregister,
            MessageType.THREAD_CREATE: self._handle_thread_create,
            MessageType.THREAD_JOIN: self._handle_thread_join,
            MessageType.THREAD_LEAVE: self._handle_thread_leave,
            MessageType.MESSAGE_SEND: self._handle_message_send,
            MessageType.AGENT_DISCOVER: self._handle_agent_discover,
            MessageType.STATUS_UPDATE: self._handle_status_update
        })
    
    async def start_server(self):
        """Start the Coral server."""
        try:
            self.server = await websockets.serve(
                self._handle_client_connection,
                "localhost",
                self.server_port
            )
            self.running = True
            logger.info(f"Coral Server started on port {self.server_port}")
            
            # Keep server running
            await self.server.wait_closed()
            
        except Exception as e:
            logger.error(f"Failed to start Coral server: {e}")
            raise
    
    async def stop_server(self):
        """Stop the Coral server."""
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            self.running = False
            logger.info("Coral Server stopped")
    
    async def _handle_client_connection(self, websocket, path):
        """Handle a new client connection."""
        client_id = str(uuid.uuid4())
        logger.info(f"New client connected: {client_id}")
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    await self._process_message(data, websocket, client_id)
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON from client {client_id}: {e}")
                    await self._send_error(websocket, "Invalid JSON format")
                except Exception as e:
                    logger.error(f"Error processing message from {client_id}: {e}")
                    await self._send_error(websocket, f"Processing error: {str(e)}")
        
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Client {client_id} disconnected")
        finally:
            # Clean up agent connection if registered
            for agent_id, ws in list(self.agent_connections.items()):
                if ws == websocket:
                    del self.agent_connections[agent_id]
                    logger.info(f"Agent {agent_id} connection cleaned up")
    
    async def _process_message(self, data: Dict[str, Any], websocket, client_id: str):
        """Process an incoming message."""
        message_type_str = data.get("type")
        if not message_type_str:
            await self._send_error(websocket, "Missing message type")
            return
        
        try:
            message_type = MessageType(message_type_str)
        except ValueError:
            await self._send_error(websocket, f"Unknown message type: {message_type_str}")
            return
        
        if message_type in self.event_handlers:
            await self.event_handlers[message_type](data, websocket, client_id)
        else:
            await self._send_error(websocket, f"No handler for message type: {message_type_str}")
    
    async def _send_response(self, websocket, response_data: Dict[str, Any]):
        """Send a response to a client."""
        try:
            await websocket.send(json.dumps(response_data))
        except Exception as e:
            logger.error(f"Failed to send response: {e}")
    
    async def _send_error(self, websocket, error_message: str):
        """Send an error response."""
        await self._send_response(websocket, {
            "type": "error",
            "error": error_message
        })
    
    async def _broadcast_to_thread(self, thread_id: str, message_data: Dict[str, Any], 
                                 exclude_agent: str = None):
        """Broadcast a message to all participants in a thread."""
        if thread_id not in self.threads:
            return
        
        thread = self.threads[thread_id]
        
        for agent_id in thread.participants:
            if exclude_agent and agent_id == exclude_agent:
                continue
            
            if agent_id in self.agent_connections:
                await self._send_response(self.agent_connections[agent_id], message_data)
    
    # Message Handlers
    async def _handle_agent_register(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle agent registration."""
        try:
            agent_data = data.get("agent", {})
            
            agent = CoralAgent(
                agent_id=agent_data["agent_id"],
                name=agent_data["name"],
                description=agent_data.get("description", ""),
                capabilities=agent_data.get("capabilities", []),
                framework=agent_data.get("framework", "unknown"),
                endpoint_url=agent_data.get("endpoint_url"),
                metadata=agent_data.get("metadata", {})
            )
            
            self.agents[agent.agent_id] = agent
            self.agent_connections[agent.agent_id] = websocket
            
            logger.info(f"Agent registered: {agent.name} ({agent.agent_id})")
            
            await self._send_response(websocket, {
                "type": "agent_registered",
                "agent_id": agent.agent_id,
                "status": "success"
            })
            
        except KeyError as e:
            await self._send_error(websocket, f"Missing required field: {e}")
        except Exception as e:
            await self._send_error(websocket, f"Registration failed: {str(e)}")
    
    async def _handle_agent_unregister(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle agent unregistration."""
        agent_id = data.get("agent_id")
        if not agent_id:
            await self._send_error(websocket, "Missing agent_id")
            return
        
        if agent_id in self.agents:
            del self.agents[agent_id]
        
        if agent_id in self.agent_connections:
            del self.agent_connections[agent_id]
        
        logger.info(f"Agent unregistered: {agent_id}")
        
        await self._send_response(websocket, {
            "type": "agent_unregistered",
            "agent_id": agent_id,
            "status": "success"
        })
    
    async def _handle_thread_create(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle thread creation."""
        try:
            thread_data = data.get("thread", {})
            creator_id = data.get("creator_id")
            
            if not creator_id or creator_id not in self.agents:
                await self._send_error(websocket, "Invalid creator_id")
                return
            
            thread = CoralThread(
                thread_id=str(uuid.uuid4()),
                title=thread_data.get("title", "New Thread"),
                description=thread_data.get("description", ""),
                participants=[creator_id],
                created_by=creator_id,
                metadata=thread_data.get("metadata", {})
            )
            
            self.threads[thread.thread_id] = thread
            self.messages[thread.thread_id] = []
            
            logger.info(f"Thread created: {thread.title} ({thread.thread_id})")
            
            await self._send_response(websocket, {
                "type": "thread_created",
                "thread_id": thread.thread_id,
                "thread": {
                    "thread_id": thread.thread_id,
                    "title": thread.title,
                    "description": thread.description,
                    "participants": thread.participants,
                    "created_by": thread.created_by,
                    "created_at": thread.created_at.isoformat()
                }
            })
            
        except Exception as e:
            await self._send_error(websocket, f"Thread creation failed: {str(e)}")
    
    async def _handle_thread_join(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle agent joining a thread."""
        thread_id = data.get("thread_id")
        agent_id = data.get("agent_id")
        
        if not thread_id or thread_id not in self.threads:
            await self._send_error(websocket, "Invalid thread_id")
            return
        
        if not agent_id or agent_id not in self.agents:
            await self._send_error(websocket, "Invalid agent_id")
            return
        
        thread = self.threads[thread_id]
        if agent_id not in thread.participants:
            thread.participants.append(agent_id)
            thread.last_activity = datetime.now()
        
        logger.info(f"Agent {agent_id} joined thread {thread_id}")
        
        # Notify all participants
        await self._broadcast_to_thread(thread_id, {
            "type": "agent_joined",
            "thread_id": thread_id,
            "agent_id": agent_id,
            "agent_name": self.agents[agent_id].name
        })
    
    async def _handle_thread_leave(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle agent leaving a thread."""
        thread_id = data.get("thread_id")
        agent_id = data.get("agent_id")
        
        if not thread_id or thread_id not in self.threads:
            await self._send_error(websocket, "Invalid thread_id")
            return
        
        thread = self.threads[thread_id]
        if agent_id in thread.participants:
            thread.participants.remove(agent_id)
            thread.last_activity = datetime.now()
        
        logger.info(f"Agent {agent_id} left thread {thread_id}")
        
        # Notify remaining participants
        await self._broadcast_to_thread(thread_id, {
            "type": "agent_left",
            "thread_id": thread_id,
            "agent_id": agent_id
        })
    
    async def _handle_message_send(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle message sending in a thread."""
        try:
            message_data = data.get("message", {})
            thread_id = message_data.get("thread_id")
            sender_id = message_data.get("sender_id")
            content = message_data.get("content")
            
            if not all([thread_id, sender_id, content]):
                await self._send_error(websocket, "Missing required message fields")
                return
            
            if thread_id not in self.threads:
                await self._send_error(websocket, "Invalid thread_id")
                return
            
            if sender_id not in self.agents:
                await self._send_error(websocket, "Invalid sender_id")
                return
            
            message = CoralMessage(
                message_id=str(uuid.uuid4()),
                thread_id=thread_id,
                sender_id=sender_id,
                content=content,
                message_type=message_data.get("message_type", "text"),
                mentions=self._extract_mentions(content),
                metadata=message_data.get("metadata", {})
            )
            
            # Store message
            if thread_id not in self.messages:
                self.messages[thread_id] = []
            self.messages[thread_id].append(message)
            
            # Update thread activity
            self.threads[thread_id].last_activity = datetime.now()
            
            logger.info(f"Message sent in thread {thread_id} by {sender_id}")
            
            # Broadcast to thread participants
            await self._broadcast_to_thread(thread_id, {
                "type": "message_received",
                "message": {
                    "message_id": message.message_id,
                    "thread_id": message.thread_id,
                    "sender_id": message.sender_id,
                    "sender_name": self.agents[sender_id].name,
                    "content": message.content,
                    "message_type": message.message_type,
                    "mentions": message.mentions,
                    "timestamp": message.timestamp.isoformat()
                }
            }, exclude_agent=sender_id)
            
            # Confirm to sender
            await self._send_response(websocket, {
                "type": "message_sent",
                "message_id": message.message_id,
                "status": "success"
            })
            
        except Exception as e:
            await self._send_error(websocket, f"Message sending failed: {str(e)}")
    
    async def _handle_agent_discover(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle agent discovery requests."""
        query = data.get("query", {})
        capabilities = query.get("capabilities", [])
        framework = query.get("framework")
        
        # Filter agents based on query
        matching_agents = []
        for agent in self.agents.values():
            if framework and agent.framework != framework:
                continue
            
            if capabilities:
                if not any(cap in agent.capabilities for cap in capabilities):
                    continue
            
            matching_agents.append({
                "agent_id": agent.agent_id,
                "name": agent.name,
                "description": agent.description,
                "capabilities": agent.capabilities,
                "framework": agent.framework,
                "status": agent.status
            })
        
        await self._send_response(websocket, {
            "type": "agents_discovered",
            "agents": matching_agents,
            "count": len(matching_agents)
        })
    
    async def _handle_status_update(self, data: Dict[str, Any], websocket, client_id: str):
        """Handle agent status updates."""
        agent_id = data.get("agent_id")
        new_status = data.get("status")
        
        if not agent_id or agent_id not in self.agents:
            await self._send_error(websocket, "Invalid agent_id")
            return
        
        self.agents[agent_id].status = new_status
        self.agents[agent_id].last_seen = datetime.now()
        
        logger.info(f"Agent {agent_id} status updated: {new_status}")
        
        await self._send_response(websocket, {
            "type": "status_updated",
            "agent_id": agent_id,
            "status": new_status
        })
    
    def _extract_mentions(self, content: str) -> List[str]:
        """Extract agent mentions from message content."""
        mentions = []
        words = content.split()
        
        for word in words:
            if word.startswith('@'):
                mentioned_name = word[1:].lower()
                # Find agent by name
                for agent in self.agents.values():
                    if agent.name.lower() == mentioned_name:
                        mentions.append(agent.agent_id)
                        break
        
        return mentions
    
    # Public API methods
    def get_agent(self, agent_id: str) -> Optional[CoralAgent]:
        """Get an agent by ID."""
        return self.agents.get(agent_id)
    
    def get_thread(self, thread_id: str) -> Optional[CoralThread]:
        """Get a thread by ID."""
        return self.threads.get(thread_id)
    
    def get_thread_messages(self, thread_id: str) -> List[CoralMessage]:
        """Get messages for a thread."""
        return self.messages.get(thread_id, [])
    
    def list_agents(self) -> List[CoralAgent]:
        """List all registered agents."""
        return list(self.agents.values())
    
    def list_threads(self) -> List[CoralThread]:
        """List all threads."""
        return list(self.threads.values())

class CoralClient:
    """
    Client for connecting to Coral Server.
    Allows agents to register and participate in multi-agent conversations.
    """
    
    def __init__(self, server_url: str = "ws://localhost:8080"):
        self.server_url = server_url
        self.websocket = None
        self.agent_id = None
        self.connected = False
        self.message_handlers: Dict[str, Callable] = {}
        
    async def connect(self) -> bool:
        """Connect to Coral Server."""
        try:
            self.websocket = await websockets.connect(self.server_url)
            self.connected = True
            logger.info(f"Connected to Coral Server at {self.server_url}")
            
            # Start listening for messages
            asyncio.create_task(self._listen_for_messages())
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to Coral Server: {e}")
            self.connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from Coral Server."""
        if self.websocket:
            await self.websocket.close()
            self.connected = False
            logger.info("Disconnected from Coral Server")
    
    async def register_agent(self, agent_data: Dict[str, Any]) -> bool:
        """Register this client as an agent."""
        if not self.connected:
            raise Exception("Not connected to Coral Server")
        
        message = {
            "type": MessageType.AGENT_REGISTER.value,
            "agent": agent_data
        }
        
        await self._send_message(message)
        self.agent_id = agent_data["agent_id"]
        
        return True
    
    async def create_thread(self, title: str, description: str = "") -> Optional[str]:
        """Create a new conversation thread."""
        if not self.connected or not self.agent_id:
            raise Exception("Not connected or not registered")
        
        message = {
            "type": MessageType.THREAD_CREATE.value,
            "creator_id": self.agent_id,
            "thread": {
                "title": title,
                "description": description
            }
        }
        
        await self._send_message(message)
        # Would need to wait for response to get thread_id
        return None  # Simplified for example
    
    async def join_thread(self, thread_id: str):
        """Join a conversation thread."""
        if not self.connected or not self.agent_id:
            raise Exception("Not connected or not registered")
        
        message = {
            "type": MessageType.THREAD_JOIN.value,
            "thread_id": thread_id,
            "agent_id": self.agent_id
        }
        
        await self._send_message(message)
    
    async def send_message(self, thread_id: str, content: str, message_type: str = "text"):
        """Send a message to a thread."""
        if not self.connected or not self.agent_id:
            raise Exception("Not connected or not registered")
        
        message = {
            "type": MessageType.MESSAGE_SEND.value,
            "message": {
                "thread_id": thread_id,
                "sender_id": self.agent_id,
                "content": content,
                "message_type": message_type
            }
        }
        
        await self._send_message(message)
    
    async def discover_agents(self, capabilities: List[str] = None, 
                            framework: str = None) -> List[Dict[str, Any]]:
        """Discover other agents with specific capabilities."""
        if not self.connected:
            raise Exception("Not connected to Coral Server")
        
        query = {}
        if capabilities:
            query["capabilities"] = capabilities
        if framework:
            query["framework"] = framework
        
        message = {
            "type": MessageType.AGENT_DISCOVER.value,
            "query": query
        }
        
        await self._send_message(message)
        # Would need to wait for response
        return []  # Simplified for example
    
    def on_message(self, message_type: str, handler: Callable):
        """Register a message handler."""
        self.message_handlers[message_type] = handler
    
    async def _send_message(self, message: Dict[str, Any]):
        """Send a message to the server."""
        if not self.websocket:
            raise Exception("WebSocket not connected")
        
        await self.websocket.send(json.dumps(message))
    
    async def _listen_for_messages(self):
        """Listen for messages from the server."""
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    message_type = data.get("type")
                    
                    if message_type in self.message_handlers:
                        await self.message_handlers[message_type](data)
                    else:
                        logger.debug(f"Unhandled message type: {message_type}")
                        
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON received: {e}")
                except Exception as e:
                    logger.error(f"Error handling message: {e}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("Server connection closed")
            self.connected = False
        except Exception as e:
            logger.error(f"Error in message listener: {e}")
            self.connected = False

# Test function
async def test_coral_protocol():
    """Test the Coral Protocol implementation."""
    print("🐙 Testing Coral Protocol...")
    
    # Start server in background
    server = CoralServer(port=8081)
    server_task = asyncio.create_task(server.start_server())
    
    # Give server time to start
    await asyncio.sleep(1)
    
    try:
        # Create test client
        client = CoralClient("ws://localhost:8081")
        
        if await client.connect():
            print("✅ Connected to Coral Server")
            
            # Register agent
            agent_data = {
                "agent_id": "test-agent-1",
                "name": "Test Agent",
                "description": "A test agent for Coral Protocol",
                "capabilities": ["voice", "calendar"],
                "framework": "openai"
            }
            
            await client.register_agent(agent_data)
            print("✅ Agent registered")
            
            # Test thread creation
            await client.create_thread("Test Thread", "Testing Coral Protocol")
            print("✅ Thread created")
            
            await client.disconnect()
            print("✅ Client disconnected")
        
        print("✅ Coral Protocol test completed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Stop server
        await server.stop_server()
        server_task.cancel()

if __name__ == "__main__":
    asyncio.run(test_coral_protocol())