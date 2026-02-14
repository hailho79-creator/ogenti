"""
Dynamic Intelligence System - Adaptive Agent Intelligence

Replaces hardcoded behaviors with flexible, learning-capable intelligence.
Features:
- Adaptive thinking patterns
- Complex command decomposition  
- Contextual decision making
- Learning from experience
- Dynamic strategy adjustment
"""

import re
import time
import json
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict, Any
from loguru import logger


class ThinkingMode(Enum):
    ANALYTICAL = "analytical"
    CREATIVE = "creative" 
    STRATEGIC = "strategic"
    TACTICAL = "tactical"
    ADAPTIVE = "adaptive"
    METACOGNITIVE = "metacognitive"  # Self-reflection and awareness
    QUANTITATIVE = "quantitative"  # Mathematical and statistical thinking
    ETHICAL = "ethical"       # Value-based decision making
    SYSTEMS_THINKING = "systems_thinking"  # Holistic system analysis
    CREATIVE_SYNTHESIS = "creative_synthesis"  # Novel idea combination
    CRITICAL_THINKING = "critical_thinking"  # Evaluation and skepticism
    INTUITIVE = "intuitive"   # Pattern recognition and gut feelings
    COLLABORATIVE = "collaborative"  # Multi-agent coordination


class ComplexityLevel(Enum):
    SIMPLE = 1
    MODERATE = 2
    COMPLEX = 3
    VERY_COMPLEX = 4
    EXPERT = 5


@dataclass
class Context:
    task_type: str = ""
    current_state: str = ""
    previous_actions: List[Dict] = field(default_factory=list)
    environment: Dict = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)
    goals: List[str] = field(default_factory=list)
    time_remaining: Optional[float] = None


@dataclass
class Thought:
    content: str
    confidence: float
    reasoning: str
    alternatives: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


class DynamicIntelligence:
    """
    Core dynamic intelligence engine that adapts thinking patterns
    based on context, complexity, and experience.
    """
    
    def __init__(self):
        self.experience_memory = {}
        self.thinking_history = []
        self.adaptation_rules = self._load_adaptation_rules()
        self.current_mode = ThinkingMode.ADAPTIVE
        
    def _load_adaptation_rules(self) -> Dict:
        """Load adaptive thinking rules"""
        return {
            "task_complexity_mapping": {
                "research": {"min_complexity": ComplexityLevel.MODERATE, "preferred_mode": ThinkingMode.ANALYTICAL},
                "coding": {"min_complexity": ComplexityLevel.COMPLEX, "preferred_mode": ThinkingMode.STRATEGIC},
                "design": {"min_complexity": ComplexityLevel.MODERATE, "preferred_mode": ThinkingMode.CREATIVE},
                "automation": {"min_complexity": ComplexityLevel.COMPLEX, "preferred_mode": ThinkingMode.TACTICAL},
                "writing": {"min_complexity": ComplexityLevel.SIMPLE, "preferred_mode": ThinkingMode.CREATIVE}
            },
            "context_triggers": {
                "error_detected": ThinkingMode.ANALYTICAL,
                "stuck_detected": ThinkingMode.ADAPTIVE,
                "time_pressure": ThinkingMode.TACTICAL,
                "creative_block": ThinkingMode.CREATIVE
            }
        }
    
    def analyze_task_complexity(self, prompt: str, context: Context) -> ComplexityLevel:
        """Dynamically assess task complexity"""
        complexity_indicators = {
            ComplexityLevel.VERY_COMPLEX: [
                r"integrate.*multiple.*systems", r"complex.*algorithm", r"machine.*learning",
                r"enterprise.*scale", r"multi.*step.*process", r"advanced.*analysis"
            ],
            ComplexityLevel.COMPLEX: [
                r"create.*application", r"implement.*feature", r"database.*design",
                r"api.*development", r"automate.*workflow", r"data.*processing"
            ],
            ComplexityLevel.MODERATE: [
                r"research.*topic", r"write.*report", r"analyze.*data",
                r"design.*interface", r"basic.*automation"
            ],
            ComplexityLevel.SIMPLE: [
                r"open.*file", r"save.*document", r"simple.*search",
                r"basic.*task", r"quick.*action"
            ]
        }
        
        prompt_lower = prompt.lower()
        context_clues = len(context.goals) + len(context.constraints)
        
        for level, patterns in complexity_indicators.items():
            if any(re.search(pattern, prompt_lower) for pattern in patterns):
                if context_clues > 3:
                    return ComplexityLevel(min(level.value + 1, 5))
                return level
                
        # Base complexity on context clues
        if context_clues >= 5:
            return ComplexityLevel.COMPLEX
        elif context_clues >= 3:
            return ComplexityLevel.MODERATE
        else:
            return ComplexityLevel.SIMPLE
    
    def select_thinking_mode(self, complexity: ComplexityLevel, context: Context) -> ThinkingMode:
        """Select optimal thinking mode based on situation"""
        # Check for contextual triggers first
        for trigger, mode in self.adaptation_rules["context_triggers"].items():
            if trigger in context.current_state.lower():
                return mode
        
        # Use task-based preferences
        task_rules = self.adaptation_rules["task_complexity_mapping"].get(
            context.task_type, 
            {"preferred_mode": ThinkingMode.ADAPTIVE}
        )
        
        # Adjust based on complexity
        if complexity.value >= ComplexityLevel.COMPLEX.value:
            if task_rules["preferred_mode"] == ThinkingMode.ANALYTICAL:
                return ThinkingMode.STRATEGIC
            elif task_rules["preferred_mode"] == ThinkingMode.CREATIVE:
                return ThinkingMode.ADAPTIVE
        
        return task_rules["preferred_mode"]
    
    def decompose_command(self, prompt: str, context: Context) -> List[Thought]:
        """Break down complex commands into manageable thoughts"""
        thoughts = []
        
        # Identify command patterns
        if self._is_multi_step_command(prompt):
            subcommands = self._extract_subcommands(prompt)
            for i, subcmd in enumerate(subcommands):
                thought = Thought(
                    content=f"Step {i+1}: {subcmd}",
                    confidence=0.8,
                    reasoning=f"Decomposed from multi-step command",
                    metadata={"step": i+1, "total_steps": len(subcommands)}
                )
                thoughts.append(thought)
        else:
            # Single command analysis
            intent = self._extract_intent(prompt)
            thought = Thought(
                content=intent,
                confidence=0.9,
                reasoning="Direct command interpretation",
                metadata={"type": "single_command"}
            )
            thoughts.append(thought)
        
        return thoughts
    
    def _is_multi_step_command(self, prompt: str) -> bool:
        """Detect if command contains multiple steps"""
        multi_step_indicators = [
            r"then", r"after.*that", r"next", r"finally", r"first.*then",
            r"step.*\d+", r"\d+\.+.*\d+\.", r"and.*then", r"followed.*by"
        ]
        return any(re.search(indicator, prompt.lower()) for indicator in multi_step_indicators)
    
    def _extract_subcommands(self, prompt: str) -> List[str]:
        """Extract individual commands from multi-step prompt"""
        # Split on common separators
        separators = [r"\s+then\s+", r"\s+after\s+that\s+", r"\s+next\s+", r"\s+finally\s+"]
        
        parts = [prompt]
        for sep in separators:
            new_parts = []
            for part in parts:
                new_parts.extend(re.split(sep, part, flags=re.IGNORECASE))
            parts = new_parts
        
        # Clean up parts
        subcommands = []
        for part in parts:
            clean_part = re.sub(r"^(first|next|then|after that|finally)\s+", "", part.strip())
            if clean_part and len(clean_part) > 5:
                subcommands.append(clean_part)
        
        return subcommands
    
    def _extract_intent(self, prompt: str) -> str:
        """Extract core intent from single command"""
        # Remove conversational fluff
        cleaned = re.sub(r"^(please|can you|could you|i need you to|i want you to)\s+", "", prompt.lower())
        cleaned = re.sub(r"\s+(please|thanks|thank you)$", "", cleaned)
        
        # Identify action verbs
        action_patterns = [
            r"(create|make|build|generate|write|develop|implement)",
            r"(open|launch|start|run|execute)",
            r"(search|find|look for|research|investigate)",
            r"(analyze|examine|review|check|verify)",
            r"(save|store|export|download)",
            r"(close|exit|stop|terminate)"
        ]
        
        for pattern in action_patterns:
            match = re.search(pattern, cleaned)
            if match:
                action = match.group(1)
                object_part = cleaned[match.end():].strip()
                return f"{action} {object_part}" if object_part else action
        
        return cleaned.strip()
    
    def generate_adaptive_strategy(self, thoughts: List[Thought], context: Context, mode: ThinkingMode) -> Dict:
        """Generate adaptive execution strategy based on thinking mode"""
        strategy = {
            "mode": mode.value,
            "approach": "",
            "steps": [],
            "contingencies": [],
            "success_criteria": []
        }
        
        if mode == ThinkingMode.ANALYTICAL:
            strategy["approach"] = "Systematic analysis with verification"
            strategy["steps"] = self._generate_analytical_steps(thoughts, context)
            strategy["contingencies"] = ["If step fails: analyze error and retry", "If stuck: break down further"]
            
        elif mode == ThinkingMode.CREATIVE:
            strategy["approach"] = "Exploratory and innovative problem solving"
            strategy["steps"] = self._generate_creative_steps(thoughts, context)
            strategy["contingencies"] = ["If blocked: try alternative approach", "If stuck: brainstorm new solutions"]
            
        elif mode == ThinkingMode.STRATEGIC:
            strategy["approach"] = "High-level planning with milestone tracking"
            strategy["steps"] = self._generate_strategic_steps(thoughts, context)
            strategy["contingencies"] = ["If delayed: reassess priorities", "If blocked: pivot strategy"]
            
        elif mode == ThinkingMode.TACTICAL:
            strategy["approach"] = "Efficient execution with immediate feedback"
            strategy["steps"] = self._generate_tactical_steps(thoughts, context)
            strategy["contingencies"] = ["If error: immediate correction", "If slow: optimize path"]
            
        else:  # ADAPTIVE
            strategy["approach"] = "Flexible approach adjusting to conditions"
            strategy["steps"] = self._generate_adaptive_steps(thoughts, context)
            strategy["contingencies"] = ["Monitor and adjust continuously", "Switch modes as needed"]
        
        # Set success criteria based on context
        strategy["success_criteria"] = self._define_success_criteria(context)
        
        return strategy
    
    def _generate_analytical_steps(self, thoughts: List[Thought], context: Context) -> List[Dict]:
        """Generate systematic, verification-focused steps"""
        steps = []
        for i, thought in enumerate(thoughts):
            steps.append({
                "id": i + 1,
                "action": thought.content,
                "verification": f"Verify {thought.content.lower()} is correct",
                "expected_outcome": f"Confirmed {thought.content.lower()}",
                "confidence_threshold": 0.8
            })
        return steps
    
    def _generate_creative_steps(self, thoughts: List[Thought], context: Context) -> List[Dict]:
        """Generate exploratory, innovative steps"""
        steps = []
        for i, thought in enumerate(thoughts):
            steps.append({
                "id": i + 1,
                "action": thought.content,
                "exploration": f"Explore creative options for {thought.content.lower()}",
                "innovation": "Consider novel approaches",
                "flexibility": "Adapt based on discoveries"
            })
        return steps
    
    def _generate_strategic_steps(self, thoughts: List[Thought], context: Context) -> List[Dict]:
        """Generate high-level, milestone-focused steps"""
        steps = []
        milestones = self._identify_milestones(thoughts)
        for milestone in milestones:
            steps.append({
                "id": milestone["id"],
                "milestone": milestone["name"],
                "actions": milestone["actions"],
                "dependencies": milestone.get("dependencies", []),
                "success_metrics": milestone.get("metrics", [])
            })
        return steps
    
    def _generate_tactical_steps(self, thoughts: List[Thought], context: Context) -> List[Dict]:
        """Generate efficient, immediate-action steps"""
        steps = []
        for i, thought in enumerate(thoughts):
            steps.append({
                "id": i + 1,
                "action": thought.content,
                "immediate": True,
                "feedback": "Immediate result check",
                "optimization": "Fastest path to completion"
            })
        return steps
    
    def _generate_adaptive_steps(self, thoughts: List[Thought], context: Context) -> List[Dict]:
        """Generate flexible, context-aware steps"""
        steps = []
        for i, thought in enumerate(thoughts):
            steps.append({
                "id": i + 1,
                "action": thought.content,
                "monitor": "Continuously assess progress",
                "adjust": "Modify approach based on feedback",
                "fallback": "Have backup strategies ready"
            })
        return steps
    
    def _identify_milestones(self, thoughts: List[Thought]) -> List[Dict]:
        """Group thoughts into strategic milestones"""
        milestones = []
        current_milestone = {"id": 1, "name": "Initial Setup", "actions": [], "dependencies": []}
        
        for thought in thoughts:
            if "setup" in thought.content.lower() or "prepare" in thought.content.lower():
                current_milestone["actions"].append(thought.content)
            elif len(current_milestone["actions"]) >= 3:
                milestones.append(current_milestone)
                current_milestone = {
                    "id": len(milestones) + 2,
                    "name": f"Phase {len(milestones) + 2}",
                    "actions": [thought.content],
                    "dependencies": [milestones[-1]["id"]] if milestones else []
                }
            else:
                current_milestone["actions"].append(thought.content)
        
        if current_milestone["actions"]:
            milestones.append(current_milestone)
        
        return milestones
    
    def _define_success_criteria(self, context: Context) -> List[str]:
        """Define success criteria based on context"""
        criteria = []
        
        if context.task_type == "research":
            criteria.extend([
                "Multiple sources consulted",
                "Information verified and cross-referenced", 
                "Comprehensive report compiled",
                "Sources properly cited"
            ])
        elif context.task_type == "coding":
            criteria.extend([
                "Code compiles without errors",
                "Functionality tested and working",
                "Code follows best practices",
                "Documentation included"
            ])
        elif context.task_type == "design":
            criteria.extend([
                "Design meets requirements",
                "Visual elements properly aligned",
                "Color scheme consistent",
                "Final output saved"
            ])
        
        # Add context-specific criteria
        for goal in context.goals:
            criteria.append(f"Goal achieved: {goal}")
        
        return criteria
    
    def learn_from_experience(self, action_result: Dict, context: Context):
        """Learn from action outcomes to improve future decisions"""
        action = action_result.get("action", "")
        success = action_result.get("success", False)
        error = action_result.get("error", "")
        
        learning_key = f"{context.task_type}_{action}"
        
        if learning_key not in self.experience_memory:
            self.experience_memory[learning_key] = {
                "attempts": 0,
                "successes": 0,
                "errors": [],
                "contexts": [],
                "adaptations": []
            }
        
        memory = self.experience_memory[learning_key]
        memory["attempts"] += 1
        
        if success:
            memory["successes"] += 1
        else:
            memory["errors"].append(error)
            # Suggest adaptation
            adaptation = self._suggest_adaptation(action, error, context)
            if adaptation:
                memory["adaptations"].append(adaptation)
        
        memory["contexts"].append({
            "state": context.current_state,
            "constraints": context.constraints,
            "goals": context.goals
        })
    
    def _suggest_adaptation(self, action: str, error: str, context: Context) -> Optional[str]:
        """Suggest adaptation based on error analysis"""
        if "not found" in error.lower():
            return f"Verify target exists before {action}"
        elif "permission" in error.lower():
            return f"Check permissions before {action}"
        elif "timeout" in error.lower():
            return f"Add wait time before {action}"
        elif "syntax" in error.lower():
            return f"Validate syntax before {action}"
        return None
    
    def get_intelligent_response(self, prompt: str, context: Context) -> Dict:
        """Main intelligence processing method"""
        # Analyze complexity
        complexity = self.analyze_task_complexity(prompt, context)
        
        # Select thinking mode
        self.current_mode = self.select_thinking_mode(complexity, context)
        
        # Decompose command
        thoughts = self.decompose_command(prompt, context)
        
        # Generate strategy
        strategy = self.generate_adaptive_strategy(thoughts, context, self.current_mode)
        
        # Store thinking history
        self.thinking_history.append({
            "timestamp": time.time(),
            "prompt": prompt,
            "complexity": complexity.value,
            "mode": self.current_mode.value,
            "thoughts": [t.content for t in thoughts],
            "strategy": strategy
        })
        
        return {
            "complexity": complexity.value,
            "thinking_mode": self.current_mode.value,
            "thoughts": [{"content": t.content, "confidence": t.confidence} for t in thoughts],
            "strategy": strategy,
            "adaptations": self._get_relevant_adaptations(context.task_type),
            "confidence": self._calculate_overall_confidence(thoughts, complexity)
        }
    
    def _get_relevant_adaptations(self, task_type: str) -> List[str]:
        """Get relevant adaptations from experience memory"""
        adaptations = []
        for key, memory in self.experience_memory.items():
            if key.startswith(f"{task_type}_") and memory["adaptations"]:
                adaptations.extend(memory["adaptations"][-3:])  # Last 3 adaptations
        return list(set(adaptations))  # Remove duplicates
    
    def _calculate_overall_confidence(self, thoughts: List[Thought], complexity: ComplexityLevel) -> float:
        """Calculate overall confidence based on thoughts and complexity"""
        if not thoughts:
            return 0.5
        
        avg_thought_confidence = sum(t.confidence for t in thoughts) / len(thoughts)
        
        # Adjust based on complexity (higher complexity = lower base confidence)
        complexity_factor = 1.0 - (complexity.value - 1) * 0.1
        
        # Experience boost
        experience_factor = min(1.0, len(self.experience_memory) / 100)
        
        return min(1.0, avg_thought_confidence * complexity_factor + experience_factor * 0.1)
