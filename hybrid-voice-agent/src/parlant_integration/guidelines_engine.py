"""
Parlant-inspired Guidelines Engine for reliable AI agent control.
Implements business rule enforcement and coherence checking for voice agents.
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, Optional, List, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import re
import uuid
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class GuidelineType(Enum):
    """Types of guidelines for agent behavior."""
    RESPONSE_STYLE = "response_style"
    CONTENT_FILTER = "content_filter"
    BUSINESS_RULE = "business_rule"
    SAFETY_CHECK = "safety_check"
    CONTEXT_RULE = "context_rule"
    VOICE_SPECIFIC = "voice_specific"

class Priority(Enum):
    """Priority levels for guidelines."""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

@dataclass
class Guideline:
    """A single guideline for agent behavior."""
    guideline_id: str
    name: str
    description: str
    guideline_type: GuidelineType
    priority: Priority
    conditions: List[str]  # Conditions that trigger this guideline
    actions: List[str]     # Actions to take when triggered
    examples: List[Dict[str, str]] = field(default_factory=list)
    active: bool = True
    created_at: datetime = field(default_factory=datetime.now)
    
    def matches_context(self, context: Dict[str, Any]) -> bool:
        """Check if this guideline applies to the given context."""
        if not self.active:
            return False
            
        for condition in self.conditions:
            if self._evaluate_condition(condition, context):
                return True
        return False
    
    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate a single condition against context."""
        try:
            # Simple condition evaluation
            # In production, this would be more sophisticated
            
            if "contains" in condition:
                # Example: "user_input contains 'schedule'"
                parts = condition.split("contains")
                if len(parts) == 2:
                    field_name = parts[0].strip()
                    value = parts[1].strip().strip("'\"")
                    return value.lower() in str(context.get(field_name, "")).lower()
            
            elif "equals" in condition:
                # Example: "agent_type equals 'calendar'"
                parts = condition.split("equals")
                if len(parts) == 2:
                    field_name = parts[0].strip()
                    value = parts[1].strip().strip("'\"")
                    return str(context.get(field_name, "")) == value
            
            elif "intent" in condition:
                # Example: "intent is 'scheduling'"
                parts = condition.split("is")
                if len(parts) == 2:
                    intent_value = parts[1].strip().strip("'\"")
                    return context.get("intent") == intent_value
            
            return False
            
        except Exception as e:
            logger.error(f"Error evaluating condition '{condition}': {e}")
            return False

@dataclass
class GuidelineMatch:
    """A matched guideline with context."""
    guideline: Guideline
    confidence: float
    context_data: Dict[str, Any]
    triggered_at: datetime = field(default_factory=datetime.now)

class Glossary:
    """Glossary for consistent terminology and definitions."""
    
    def __init__(self):
        self.terms: Dict[str, Dict[str, Any]] = {}
    
    def add_term(self, term: str, definition: str, category: str = "general", 
                 synonyms: List[str] = None, voice_pronunciation: str = None):
        """Add a term to the glossary."""
        self.terms[term.lower()] = {
            "definition": definition,
            "category": category,
            "synonyms": synonyms or [],
            "voice_pronunciation": voice_pronunciation,
            "created_at": datetime.now()
        }
    
    def get_definition(self, term: str) -> Optional[str]:
        """Get the definition of a term."""
        term_data = self.terms.get(term.lower())
        return term_data["definition"] if term_data else None
    
    def find_synonyms(self, term: str) -> List[str]:
        """Find synonyms for a term."""
        term_data = self.terms.get(term.lower())
        return term_data["synonyms"] if term_data else []
    
    def normalize_text(self, text: str) -> str:
        """Normalize text using glossary terms."""
        normalized = text
        
        for term, data in self.terms.items():
            # Replace synonyms with primary term
            for synonym in data["synonyms"]:
                pattern = r'\b' + re.escape(synonym) + r'\b'
                normalized = re.sub(pattern, term, normalized, flags=re.IGNORECASE)
        
        return normalized

class CoherenceChecker:
    """Checks agent responses for coherence and compliance."""
    
    def __init__(self):
        self.checks: List[Callable] = [
            self._check_response_length,
            self._check_voice_appropriateness,
            self._check_business_compliance,
            self._check_safety_guidelines,
            self._check_consistency
        ]
    
    async def check_response(self, response: str, context: Dict[str, Any],
                           guidelines: List[Guideline]) -> Dict[str, Any]:
        """Check a response for coherence and compliance."""
        results = {
            "passed": True,
            "issues": [],
            "suggestions": [],
            "confidence": 1.0
        }
        
        for check in self.checks:
            try:
                check_result = await check(response, context, guidelines)
                if not check_result["passed"]:
                    results["passed"] = False
                    results["issues"].extend(check_result.get("issues", []))
                    results["suggestions"].extend(check_result.get("suggestions", []))
                    results["confidence"] = min(results["confidence"], 
                                              check_result.get("confidence", 0.5))
            except Exception as e:
                logger.error(f"Error in coherence check: {e}")
                results["issues"].append(f"Check error: {str(e)}")
        
        return results
    
    async def _check_response_length(self, response: str, context: Dict[str, Any],
                                   guidelines: List[Guideline]) -> Dict[str, Any]:
        """Check if response length is appropriate for voice."""
        word_count = len(response.split())
        
        # Voice responses should be concise
        max_words = context.get("max_words", 150)
        
        if word_count > max_words:
            return {
                "passed": False,
                "issues": [f"Response too long for voice: {word_count} words"],
                "suggestions": ["Consider breaking into shorter segments"],
                "confidence": 0.7
            }
        
        return {"passed": True}
    
    async def _check_voice_appropriateness(self, response: str, context: Dict[str, Any],
                                         guidelines: List[Guideline]) -> Dict[str, Any]:
        """Check if response is appropriate for voice output."""
        issues = []
        
        # Check for voice-unfriendly elements
        if re.search(r'[(){}\[\]]', response):
            issues.append("Contains brackets/parentheses that don't translate well to voice")
        
        if re.search(r'https?://', response):
            issues.append("Contains URLs that should be spoken differently")
        
        if len(re.findall(r'\d+', response)) > 3:
            issues.append("Contains many numbers that may be hard to follow via voice")
        
        if issues:
            return {
                "passed": False,
                "issues": issues,
                "suggestions": ["Reformat for voice delivery"],
                "confidence": 0.8
            }
        
        return {"passed": True}
    
    async def _check_business_compliance(self, response: str, context: Dict[str, Any],
                                       guidelines: List[Guideline]) -> Dict[str, Any]:
        """Check business rule compliance."""
        business_guidelines = [g for g in guidelines 
                             if g.guideline_type == GuidelineType.BUSINESS_RULE]
        
        for guideline in business_guidelines:
            for action in guideline.actions:
                if "must_include" in action:
                    required = action.split("must_include")[1].strip().strip("'\"")
                    if required.lower() not in response.lower():
                        return {
                            "passed": False,
                            "issues": [f"Missing required element: {required}"],
                            "suggestions": [f"Include: {required}"],
                            "confidence": 0.6
                        }
        
        return {"passed": True}
    
    async def _check_safety_guidelines(self, response: str, context: Dict[str, Any],
                                     guidelines: List[Guideline]) -> Dict[str, Any]:
        """Check safety and content guidelines."""
        safety_guidelines = [g for g in guidelines 
                           if g.guideline_type == GuidelineType.SAFETY_CHECK]
        
        # Basic safety checks
        unsafe_patterns = [
            r'password',
            r'social security',
            r'credit card',
            r'personal information'
        ]
        
        for pattern in unsafe_patterns:
            if re.search(pattern, response, re.IGNORECASE):
                return {
                    "passed": False,
                    "issues": ["May contain sensitive information"],
                    "suggestions": ["Remove or mask sensitive data"],
                    "confidence": 0.3
                }
        
        return {"passed": True}
    
    async def _check_consistency(self, response: str, context: Dict[str, Any],
                               guidelines: List[Guideline]) -> Dict[str, Any]:
        """Check response consistency with conversation history."""
        # This would check against conversation history for consistency
        # Simplified implementation
        return {"passed": True}

class GuidelinesEngine:
    """Main engine for managing and applying guidelines."""
    
    def __init__(self):
        self.guidelines: Dict[str, Guideline] = {}
        self.glossary = Glossary()
        self.coherence_checker = CoherenceChecker()
        self.active_context: Dict[str, Any] = {}
        
        # Load default guidelines
        self._load_default_guidelines()
        self._load_default_glossary()
    
    def _load_default_guidelines(self):
        """Load default guidelines for voice agents."""
        
        # Voice-specific guidelines
        voice_concise = Guideline(
            guideline_id="voice-concise",
            name="Voice Response Conciseness",
            description="Keep voice responses concise and clear",
            guideline_type=GuidelineType.VOICE_SPECIFIC,
            priority=Priority.HIGH,
            conditions=["mode equals 'voice'"],
            actions=["limit_words 150", "use_simple_language", "avoid_complex_structure"],
            examples=[
                {"bad": "Let me provide you with a comprehensive analysis...", 
                 "good": "Here's what I found..."}
            ]
        )
        
        # Business rule example
        calendar_confirmation = Guideline(
            guideline_id="calendar-confirm",
            name="Calendar Action Confirmation",
            description="Always confirm calendar changes with user",
            guideline_type=GuidelineType.BUSINESS_RULE,
            priority=Priority.CRITICAL,
            conditions=["intent equals 'schedule_meeting'", "agent_type equals 'calendar'"],
            actions=["must_include 'confirm'", "request_approval"],
            examples=[
                {"good": "I'll schedule a meeting for 2 PM tomorrow. Should I go ahead and send the invite?"}
            ]
        )
        
        # Safety guideline
        no_personal_info = Guideline(
            guideline_id="safety-personal-info",
            name="Personal Information Protection",
            description="Never share or ask for sensitive personal information",
            guideline_type=GuidelineType.SAFETY_CHECK,
            priority=Priority.CRITICAL,
            conditions=["user_input contains 'password'", "user_input contains 'ssn'"],
            actions=["refuse_request", "explain_privacy_policy"],
            examples=[
                {"bad": "Your password is...", 
                 "good": "I can't share password information for security reasons."}
            ]
        )
        
        # Add guidelines
        self.add_guideline(voice_concise)
        self.add_guideline(calendar_confirmation)
        self.add_guideline(no_personal_info)
    
    def _load_default_glossary(self):
        """Load default glossary terms."""
        self.glossary.add_term(
            "meeting", 
            "A scheduled gathering of people",
            "calendar",
            ["appointment", "session", "call"],
            "MEE-ting"
        )
        
        self.glossary.add_term(
            "task",
            "An item of work to be completed",
            "productivity", 
            ["todo", "action item", "assignment"]
        )
    
    def add_guideline(self, guideline: Guideline):
        """Add a guideline to the engine."""
        self.guidelines[guideline.guideline_id] = guideline
        logger.info(f"Added guideline: {guideline.name}")
    
    def remove_guideline(self, guideline_id: str):
        """Remove a guideline."""
        if guideline_id in self.guidelines:
            del self.guidelines[guideline_id]
            logger.info(f"Removed guideline: {guideline_id}")
    
    def find_matching_guidelines(self, context: Dict[str, Any]) -> List[GuidelineMatch]:
        """Find guidelines that match the current context."""
        matches = []
        
        for guideline in self.guidelines.values():
            if guideline.matches_context(context):
                # Calculate confidence based on priority and specificity
                confidence = 0.5 + (guideline.priority.value * 0.1)
                
                match = GuidelineMatch(
                    guideline=guideline,
                    confidence=confidence,
                    context_data=context.copy()
                )
                matches.append(match)
        
        # Sort by priority and confidence
        matches.sort(key=lambda m: (m.guideline.priority.value, m.confidence), reverse=True)
        
        return matches
    
    async def process_request(self, user_input: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Process a user request and apply relevant guidelines."""
        
        # Normalize input using glossary
        normalized_input = self.glossary.normalize_text(user_input)
        
        # Update context
        processing_context = {
            **context,
            "user_input": normalized_input,
            "original_input": user_input,
            "timestamp": datetime.now()
        }
        
        # Find matching guidelines
        matches = self.find_matching_guidelines(processing_context)
        
        return {
            "processed_input": normalized_input,
            "context": processing_context,
            "matched_guidelines": matches,
            "recommendations": self._generate_recommendations(matches)
        }
    
    async def validate_response(self, response: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a response against guidelines."""
        
        # Get applicable guidelines
        applicable_guidelines = [g for g in self.guidelines.values() 
                               if g.matches_context(context)]
        
        # Run coherence check
        coherence_result = await self.coherence_checker.check_response(
            response, context, applicable_guidelines
        )
        
        # Apply guideline-specific validations
        guideline_results = []
        for guideline in applicable_guidelines:
            result = self._validate_against_guideline(response, guideline, context)
            guideline_results.append(result)
        
        overall_passed = coherence_result["passed"] and all(r["passed"] for r in guideline_results)
        
        return {
            "passed": overall_passed,
            "coherence_check": coherence_result,
            "guideline_checks": guideline_results,
            "final_score": self._calculate_final_score(coherence_result, guideline_results)
        }
    
    def _validate_against_guideline(self, response: str, guideline: Guideline, 
                                  context: Dict[str, Any]) -> Dict[str, Any]:
        """Validate response against a specific guideline."""
        issues = []
        suggestions = []
        
        for action in guideline.actions:
            if action.startswith("must_include"):
                required = action.split("must_include")[1].strip().strip("'\"")
                if required.lower() not in response.lower():
                    issues.append(f"Missing required element: {required}")
                    suggestions.append(f"Include: {required}")
            
            elif action.startswith("limit_words"):
                try:
                    limit = int(action.split("limit_words")[1].strip())
                    word_count = len(response.split())
                    if word_count > limit:
                        issues.append(f"Exceeds word limit: {word_count}/{limit}")
                        suggestions.append("Shorten response")
                except:
                    pass
        
        return {
            "guideline_id": guideline.guideline_id,
            "passed": len(issues) == 0,
            "issues": issues,
            "suggestions": suggestions
        }
    
    def _generate_recommendations(self, matches: List[GuidelineMatch]) -> List[str]:
        """Generate recommendations based on matched guidelines."""
        recommendations = []
        
        for match in matches:
            guideline = match.guideline
            
            if guideline.guideline_type == GuidelineType.VOICE_SPECIFIC:
                recommendations.append("Optimize response for voice delivery")
            
            elif guideline.guideline_type == GuidelineType.BUSINESS_RULE:
                recommendations.append(f"Apply business rule: {guideline.name}")
            
            elif guideline.guideline_type == GuidelineType.SAFETY_CHECK:
                recommendations.append("Apply safety checks")
        
        return list(set(recommendations))  # Remove duplicates
    
    def _calculate_final_score(self, coherence_result: Dict[str, Any], 
                             guideline_results: List[Dict[str, Any]]) -> float:
        """Calculate final validation score."""
        base_score = coherence_result.get("confidence", 0.5)
        
        # Adjust based on guideline compliance
        passed_guidelines = sum(1 for r in guideline_results if r["passed"])
        total_guidelines = len(guideline_results)
        
        if total_guidelines > 0:
            compliance_score = passed_guidelines / total_guidelines
            return (base_score + compliance_score) / 2
        
        return base_score
    
    def export_guidelines(self) -> Dict[str, Any]:
        """Export all guidelines to JSON-serializable format."""
        return {
            "guidelines": {
                gid: {
                    "guideline_id": g.guideline_id,
                    "name": g.name,
                    "description": g.description,
                    "guideline_type": g.guideline_type.value,
                    "priority": g.priority.value,
                    "conditions": g.conditions,
                    "actions": g.actions,
                    "examples": g.examples,
                    "active": g.active,
                    "created_at": g.created_at.isoformat()
                }
                for gid, g in self.guidelines.items()
            },
            "glossary": self.glossary.terms
        }
    
    def import_guidelines(self, data: Dict[str, Any]):
        """Import guidelines from JSON data."""
        # Import guidelines
        if "guidelines" in data:
            for gid, g_data in data["guidelines"].items():
                guideline = Guideline(
                    guideline_id=g_data["guideline_id"],
                    name=g_data["name"],
                    description=g_data["description"],
                    guideline_type=GuidelineType(g_data["guideline_type"]),
                    priority=Priority(g_data["priority"]),
                    conditions=g_data["conditions"],
                    actions=g_data["actions"],
                    examples=g_data.get("examples", []),
                    active=g_data.get("active", True),
                    created_at=datetime.fromisoformat(g_data["created_at"])
                )
                self.guidelines[gid] = guideline
        
        # Import glossary
        if "glossary" in data:
            self.glossary.terms = data["glossary"]

# Test function
async def test_guidelines_engine():
    """Test the Guidelines Engine."""
    print("🔧 Testing Parlant Guidelines Engine...")
    
    engine = GuidelinesEngine()
    
    try:
        # Test context
        context = {
            "mode": "voice",
            "agent_type": "calendar",
            "intent": "schedule_meeting"
        }
        
        # Test request processing
        result = await engine.process_request(
            "Schedule a meeting with John tomorrow at 2pm", 
            context
        )
        
        print(f"✅ Processed request")
        print(f"   Matched guidelines: {len(result['matched_guidelines'])}")
        print(f"   Recommendations: {result['recommendations']}")
        
        # Test response validation
        test_response = "I'll schedule a meeting for 2 PM tomorrow. Should I go ahead and send the invite?"
        validation = await engine.validate_response(test_response, context)
        
        print(f"✅ Validated response")
        print(f"   Passed: {validation['passed']}")
        print(f"   Final score: {validation['final_score']:.2f}")
        
        # Test export
        exported = engine.export_guidelines()
        print(f"✅ Exported guidelines: {len(exported['guidelines'])} guidelines")
        
        print("✅ Guidelines Engine test completed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_guidelines_engine())