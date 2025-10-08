"""
OpenAI Agent Builder integration for visual workflow design.
Implements the new OpenAI Agent Builder SDK for creating and managing agent workflows.
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import uuid
from dotenv import load_dotenv
import aiohttp

load_dotenv()
logger = logging.getLogger(__name__)

class AgentType(Enum):
    """Types of agents in the workflow."""
    TRIAGE = "triage"
    SEARCH = "search"
    KNOWLEDGE = "knowledge"
    ACCOUNT = "account"
    CALENDAR = "calendar"
    EMAIL = "email"
    TASKS = "tasks"
    NOTES = "notes"
    WORKFLOW = "workflow"

class ToolType(Enum):
    """Types of tools available to agents."""
    WEB_SEARCH = "web_search"
    FILE_SEARCH = "file_search"
    CODE_INTERPRETER = "code_interpreter"
    FUNCTION_CALL = "function"
    MCP_SERVER = "mcp_server"

@dataclass
class AgentConfig:
    """Configuration for an individual agent."""
    agent_id: str
    name: str
    agent_type: AgentType
    instructions: str
    model: str = "gpt-4"
    temperature: float = 0.7
    max_tokens: int = 1000
    tools: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.tools is None:
            self.tools = []

@dataclass
class WorkflowNode:
    """A node in the agent workflow."""
    node_id: str
    agent_config: AgentConfig
    position: Dict[str, float]  # x, y coordinates
    connections: List[str] = None  # Connected node IDs
    
    def __post_init__(self):
        if self.connections is None:
            self.connections = []

@dataclass
class WorkflowEdge:
    """An edge connecting two workflow nodes."""
    edge_id: str
    source_node: str
    target_node: str
    condition: Optional[str] = None
    label: Optional[str] = None

@dataclass
class AgentWorkflow:
    """Complete agent workflow definition."""
    workflow_id: str
    name: str
    description: str
    nodes: List[WorkflowNode]
    edges: List[WorkflowEdge]
    entry_point: str  # Node ID of the entry point
    
class OpenAIAgentBuilder:
    """
    OpenAI Agent Builder integration for creating and managing multi-agent workflows.
    """
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1"
        self.workflows: Dict[str, AgentWorkflow] = {}
        self.session = None
        
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests."""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "OpenAI-Beta": "assistants=v2"
        }
    
    async def create_agent(self, config: AgentConfig) -> Dict[str, Any]:
        """Create a new agent using the Assistants API."""
        if not self.session:
            raise Exception("Session not initialized. Use async context manager.")
        
        payload = {
            "model": config.model,
            "name": config.name,
            "instructions": config.instructions,
            "tools": config.tools,
            "temperature": config.temperature,
            "metadata": {
                "agent_type": config.agent_type.value,
                "agent_id": config.agent_id
            }
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/assistants",
                headers=self._get_headers(),
                json=payload
            ) as response:
                
                if response.status == 200:
                    agent_data = await response.json()
                    logger.info(f"Created agent: {config.name} ({agent_data['id']})")
                    return agent_data
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to create agent: {response.status} - {error_text}")
                    raise Exception(f"Agent creation failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error creating agent: {e}")
            raise
    
    async def update_agent(self, agent_id: str, config: AgentConfig) -> Dict[str, Any]:
        """Update an existing agent."""
        if not self.session:
            raise Exception("Session not initialized. Use async context manager.")
        
        payload = {
            "model": config.model,
            "name": config.name,
            "instructions": config.instructions,
            "tools": config.tools,
            "temperature": config.temperature,
            "metadata": {
                "agent_type": config.agent_type.value,
                "agent_id": config.agent_id
            }
        }
        
        try:
            async with self.session.post(
                f"{self.base_url}/assistants/{agent_id}",
                headers=self._get_headers(),
                json=payload
            ) as response:
                
                if response.status == 200:
                    agent_data = await response.json()
                    logger.info(f"Updated agent: {config.name}")
                    return agent_data
                else:
                    error_text = await response.text()
                    logger.error(f"Failed to update agent: {response.status} - {error_text}")
                    raise Exception(f"Agent update failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error updating agent: {e}")
            raise
    
    def create_workflow(self, name: str, description: str) -> str:
        """Create a new workflow."""
        workflow_id = str(uuid.uuid4())
        
        workflow = AgentWorkflow(
            workflow_id=workflow_id,
            name=name,
            description=description,
            nodes=[],
            edges=[],
            entry_point=""
        )
        
        self.workflows[workflow_id] = workflow
        logger.info(f"Created workflow: {name} ({workflow_id})")
        
        return workflow_id
    
    def add_agent_to_workflow(self, workflow_id: str, agent_config: AgentConfig, 
                            position: Dict[str, float]) -> str:
        """Add an agent to a workflow."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        node_id = str(uuid.uuid4())
        node = WorkflowNode(
            node_id=node_id,
            agent_config=agent_config,
            position=position
        )
        
        self.workflows[workflow_id].nodes.append(node)
        
        # Set as entry point if first node
        if not self.workflows[workflow_id].entry_point:
            self.workflows[workflow_id].entry_point = node_id
        
        logger.info(f"Added agent {agent_config.name} to workflow {workflow_id}")
        return node_id
    
    def connect_agents(self, workflow_id: str, source_node: str, target_node: str,
                      condition: str = None, label: str = None) -> str:
        """Connect two agents in a workflow."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        edge_id = str(uuid.uuid4())
        edge = WorkflowEdge(
            edge_id=edge_id,
            source_node=source_node,
            target_node=target_node,
            condition=condition,
            label=label
        )
        
        self.workflows[workflow_id].edges.append(edge)
        
        # Update source node connections
        for node in self.workflows[workflow_id].nodes:
            if node.node_id == source_node:
                node.connections.append(target_node)
                break
        
        logger.info(f"Connected {source_node} -> {target_node} in workflow {workflow_id}")
        return edge_id
    
    def get_workflow(self, workflow_id: str) -> Optional[AgentWorkflow]:
        """Get a workflow by ID."""
        return self.workflows.get(workflow_id)
    
    def export_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Export workflow to JSON-serializable format."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        
        return {
            "workflow_id": workflow.workflow_id,
            "name": workflow.name,
            "description": workflow.description,
            "entry_point": workflow.entry_point,
            "nodes": [
                {
                    "node_id": node.node_id,
                    "agent_config": asdict(node.agent_config),
                    "position": node.position,
                    "connections": node.connections
                }
                for node in workflow.nodes
            ],
            "edges": [
                {
                    "edge_id": edge.edge_id,
                    "source_node": edge.source_node,
                    "target_node": edge.target_node,
                    "condition": edge.condition,
                    "label": edge.label
                }
                for edge in workflow.edges
            ]
        }
    
    def import_workflow(self, workflow_data: Dict[str, Any]) -> str:
        """Import workflow from JSON data."""
        workflow_id = workflow_data["workflow_id"]
        
        # Recreate nodes
        nodes = []
        for node_data in workflow_data["nodes"]:
            agent_config_data = node_data["agent_config"]
            agent_config = AgentConfig(
                agent_id=agent_config_data["agent_id"],
                name=agent_config_data["name"],
                agent_type=AgentType(agent_config_data["agent_type"]),
                instructions=agent_config_data["instructions"],
                model=agent_config_data.get("model", "gpt-4"),
                temperature=agent_config_data.get("temperature", 0.7),
                max_tokens=agent_config_data.get("max_tokens", 1000),
                tools=agent_config_data.get("tools", [])
            )
            
            node = WorkflowNode(
                node_id=node_data["node_id"],
                agent_config=agent_config,
                position=node_data["position"],
                connections=node_data["connections"]
            )
            nodes.append(node)
        
        # Recreate edges
        edges = []
        for edge_data in workflow_data["edges"]:
            edge = WorkflowEdge(
                edge_id=edge_data["edge_id"],
                source_node=edge_data["source_node"],
                target_node=edge_data["target_node"],
                condition=edge_data.get("condition"),
                label=edge_data.get("label")
            )
            edges.append(edge)
        
        # Create workflow
        workflow = AgentWorkflow(
            workflow_id=workflow_id,
            name=workflow_data["name"],
            description=workflow_data["description"],
            nodes=nodes,
            edges=edges,
            entry_point=workflow_data["entry_point"]
        )
        
        self.workflows[workflow_id] = workflow
        logger.info(f"Imported workflow: {workflow.name}")
        
        return workflow_id

class VoiceWorkflowBuilder:
    """
    Builder for creating voice-optimized agent workflows.
    """
    
    def __init__(self, agent_builder: OpenAIAgentBuilder):
        self.builder = agent_builder
        
    def create_voice_assistant_workflow(self) -> str:
        """Create a comprehensive voice assistant workflow."""
        
        # Create workflow
        workflow_id = self.builder.create_workflow(
            name="Voice Assistant Workflow",
            description="Multi-agent voice assistant with specialized capabilities"
        )
        
        # 1. Triage Agent (Entry Point)
        triage_config = AgentConfig(
            agent_id="triage-agent",
            name="Triage Agent",
            agent_type=AgentType.TRIAGE,
            instructions="""You are a triage agent for a voice assistant system. 
            Your job is to analyze user requests and route them to the appropriate specialized agent.
            
            Available agents:
            - Calendar Agent: For scheduling, meetings, appointments
            - Email Agent: For reading, writing, managing emails
            - Tasks Agent: For todo lists, reminders, task management
            - Notes Agent: For taking notes, searching knowledge
            - Search Agent: For web searches and general information
            - Account Agent: For user account and system functions
            
            Always respond with a clear routing decision and any context needed.""",
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "route_to_agent",
                        "description": "Route the request to a specialized agent",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "target_agent": {
                                    "type": "string",
                                    "enum": ["calendar", "email", "tasks", "notes", "search", "account"]
                                },
                                "context": {
                                    "type": "string",
                                    "description": "Context to pass to the target agent"
                                }
                            },
                            "required": ["target_agent"]
                        }
                    }
                }
            ]
        )
        
        triage_node = self.builder.add_agent_to_workflow(
            workflow_id, triage_config, {"x": 100, "y": 100}
        )
        
        # 2. Calendar Agent
        calendar_config = AgentConfig(
            agent_id="calendar-agent",
            name="Calendar Agent",
            agent_type=AgentType.CALENDAR,
            instructions="""You are a calendar management specialist. Help users with:
            - Scheduling meetings and appointments
            - Checking availability and calendar conflicts
            - Managing recurring events
            - Setting reminders
            
            Always confirm details before making changes and provide clear summaries.""",
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "schedule_event",
                        "description": "Schedule a new calendar event",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "start_time": {"type": "string"},
                                "duration": {"type": "integer"},
                                "attendees": {"type": "array", "items": {"type": "string"}}
                            },
                            "required": ["title", "start_time"]
                        }
                    }
                }
            ]
        )
        
        calendar_node = self.builder.add_agent_to_workflow(
            workflow_id, calendar_config, {"x": 300, "y": 50}
        )
        
        # 3. Email Agent
        email_config = AgentConfig(
            agent_id="email-agent",
            name="Email Agent",
            agent_type=AgentType.EMAIL,
            instructions="""You are an email management specialist. Help users with:
            - Reading and summarizing emails
            - Composing and sending messages
            - Managing inbox organization
            - Setting up filters and rules
            
            Always maintain professional tone and confirm before sending.""",
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "send_email",
                        "description": "Send an email message",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "to": {"type": "string"},
                                "subject": {"type": "string"},
                                "body": {"type": "string"}
                            },
                            "required": ["to", "subject", "body"]
                        }
                    }
                }
            ]
        )
        
        email_node = self.builder.add_agent_to_workflow(
            workflow_id, email_config, {"x": 300, "y": 150}
        )
        
        # 4. Tasks Agent
        tasks_config = AgentConfig(
            agent_id="tasks-agent",
            name="Tasks Agent",
            agent_type=AgentType.TASKS,
            instructions="""You are a task management specialist. Help users with:
            - Creating and organizing todo lists
            - Setting priorities and deadlines
            - Tracking progress on projects
            - Managing reminders
            
            Keep tasks clear, actionable, and well-organized.""",
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "create_task",
                        "description": "Create a new task",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "description": {"type": "string"},
                                "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                                "due_date": {"type": "string"}
                            },
                            "required": ["title"]
                        }
                    }
                }
            ]
        )
        
        tasks_node = self.builder.add_agent_to_workflow(
            workflow_id, tasks_config, {"x": 300, "y": 250}
        )
        
        # 5. Notes Agent
        notes_config = AgentConfig(
            agent_id="notes-agent",
            name="Notes Agent",
            agent_type=AgentType.NOTES,
            instructions="""You are a knowledge management specialist. Help users with:
            - Taking and organizing notes
            - Searching through existing knowledge
            - Creating summaries and insights
            - Building knowledge connections
            
            Focus on clarity, organization, and easy retrieval.""",
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "save_note",
                        "description": "Save a new note",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "content": {"type": "string"},
                                "tags": {"type": "array", "items": {"type": "string"}}
                            },
                            "required": ["content"]
                        }
                    }
                }
            ]
        )
        
        notes_node = self.builder.add_agent_to_workflow(
            workflow_id, notes_config, {"x": 300, "y": 350}
        )
        
        # 6. Search Agent
        search_config = AgentConfig(
            agent_id="search-agent",
            name="Search Agent",
            agent_type=AgentType.SEARCH,
            instructions="""You are an information retrieval specialist. Help users with:
            - Web searches for current information
            - Fact-checking and verification
            - Research and analysis
            - Finding relevant resources
            
            Provide accurate, up-to-date information with sources.""",
            tools=[
                {
                    "type": "web_search"
                }
            ]
        )
        
        search_node = self.builder.add_agent_to_workflow(
            workflow_id, search_config, {"x": 500, "y": 150}
        )
        
        # Connect triage to all specialized agents
        self.builder.connect_agents(workflow_id, triage_node, calendar_node, 
                                  condition="calendar", label="Calendar Requests")
        self.builder.connect_agents(workflow_id, triage_node, email_node,
                                  condition="email", label="Email Requests")
        self.builder.connect_agents(workflow_id, triage_node, tasks_node,
                                  condition="tasks", label="Task Requests")
        self.builder.connect_agents(workflow_id, triage_node, notes_node,
                                  condition="notes", label="Note Requests")
        self.builder.connect_agents(workflow_id, triage_node, search_node,
                                  condition="search", label="Search Requests")
        
        logger.info(f"Created voice assistant workflow: {workflow_id}")
        return workflow_id

# Test function
async def test_agent_builder():
    """Test the OpenAI Agent Builder integration."""
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ OpenAI API key not found")
        return
    
    print("🏗️ Testing OpenAI Agent Builder...")
    
    async with OpenAIAgentBuilder(api_key) as builder:
        try:
            # Create voice workflow builder
            voice_builder = VoiceWorkflowBuilder(builder)
            
            # Create voice assistant workflow
            workflow_id = voice_builder.create_voice_assistant_workflow()
            
            # Get and display workflow
            workflow = builder.get_workflow(workflow_id)
            if workflow:
                print(f"✅ Created workflow: {workflow.name}")
                print(f"   Nodes: {len(workflow.nodes)}")
                print(f"   Edges: {len(workflow.edges)}")
                print(f"   Entry point: {workflow.entry_point}")
                
                # Export workflow
                exported = builder.export_workflow(workflow_id)
                print(f"   Exported workflow data size: {len(json.dumps(exported))} bytes")
            
            print("✅ Agent Builder test completed!")
            
        except Exception as e:
            print(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_agent_builder())