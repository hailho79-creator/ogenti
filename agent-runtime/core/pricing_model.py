"""
Enhanced Pricing Model for 100 Agents
Performance-based pricing with intelligence tiers
"""

from dataclasses import dataclass
from typing import Dict, List
from enum import Enum


class IntelligenceTier(Enum):
    BASIC = "basic"           # Simple tasks, basic reasoning
    INTERMEDIATE = "intermediate"  # Moderate complexity, learning
    ADVANCED = "advanced"     # Complex tasks, adaptation
    EXPERT = "expert"         # Highly complex, strategic
    GENIUS = "genius"        # Ultra-complex, creative synthesis
    MASTER = "master"         # Full-stack, multi-domain mastery


@dataclass
class PricingTier:
    tier: str
    intelligence_level: IntelligenceTier
    base_price: float
    performance_multiplier: float
    capabilities: List[str]
    max_concurrent_tasks: int
    learning_rate: float
    reasoning_depth: int
    creativity_score: float
    problem_solving_score: float


# Enhanced pricing model with 100 agents
PRICING_TIERS = {
    # ── Pricing v2 — Realistic pricing based on GPU server cost recovery ──
    # GPU server (RunPod A100 80GB): ~$1,200/month
    # Target: subscriptions cover server costs, individual agents are affordable
    # Individual agents: $0 ~ $19.99 max
    # Subscriptions: $4.99 / $14.99 / $39.99 per month

    # TIER F (Free $0 - Basic Intelligence)
    "F": PricingTier(
        tier="F",
        intelligence_level=IntelligenceTier.BASIC,
        base_price=0.0,
        performance_multiplier=1.0,
        capabilities=["basic_commands", "simple_automation", "text_processing"],
        max_concurrent_tasks=1,
        learning_rate=0.1,
        reasoning_depth=1,
        creativity_score=0.2,
        problem_solving_score=0.3
    ),
    
    # TIER E (Entry $0.49-1.99 - Enhanced Basic)
    "E": PricingTier(
        tier="E",
        intelligence_level=IntelligenceTier.BASIC,
        base_price=0.99,
        performance_multiplier=1.2,
        capabilities=["basic_commands", "simple_automation", "text_processing", "pattern_recognition"],
        max_concurrent_tasks=2,
        learning_rate=0.15,
        reasoning_depth=2,
        creativity_score=0.3,
        problem_solving_score=0.4
    ),
    
    # TIER D (Starter $2-4 - Intermediate Intelligence)
    "D": PricingTier(
        tier="D",
        intelligence_level=IntelligenceTier.INTERMEDIATE,
        base_price=2.49,
        performance_multiplier=1.5,
        capabilities=["automation", "data_processing", "basic_learning", "context_awareness"],
        max_concurrent_tasks=3,
        learning_rate=0.25,
        reasoning_depth=3,
        creativity_score=0.4,
        problem_solving_score=0.5
    ),
    
    # TIER C (Standard $3-5 - Advanced Intelligence)
    "C": PricingTier(
        tier="C",
        intelligence_level=IntelligenceTier.ADVANCED,
        base_price=3.99,
        performance_multiplier=2.0,
        capabilities=["advanced_automation", "learning", "adaptation", "complex_reasoning"],
        max_concurrent_tasks=5,
        learning_rate=0.4,
        reasoning_depth=4,
        creativity_score=0.6,
        problem_solving_score=0.7
    ),
    
    # TIER B (Enhanced $4-7 - Expert Intelligence)
    "B": PricingTier(
        tier="B",
        intelligence_level=IntelligenceTier.EXPERT,
        base_price=5.99,
        performance_multiplier=3.0,
        capabilities=["expert_reasoning", "strategic_planning", "creative_problem_solving", "deep_learning"],
        max_concurrent_tasks=8,
        learning_rate=0.6,
        reasoning_depth=6,
        creativity_score=0.8,
        problem_solving_score=0.85
    ),
    
    # TIER A (Premium $6-10 - Genius Intelligence)
    "A": PricingTier(
        tier="A",
        intelligence_level=IntelligenceTier.GENIUS,
        base_price=9.99,
        performance_multiplier=5.0,
        capabilities=["genius_reasoning", "creative_synthesis", "systems_thinking", "metacognition"],
        max_concurrent_tasks=12,
        learning_rate=0.8,
        reasoning_depth=8,
        creativity_score=0.9,
        problem_solving_score=0.95
    ),
    
    # TIER S (Pro $10-15 - Master Intelligence)
    "S": PricingTier(
        tier="S",
        intelligence_level=IntelligenceTier.MASTER,
        base_price=14.99,
        performance_multiplier=10.0,
        capabilities=["advanced_reasoning", "multi_domain_mastery", "strategic_planning", "autonomous_execution"],
        max_concurrent_tasks=20,
        learning_rate=1.0,
        reasoning_depth=10,
        creativity_score=1.0,
        problem_solving_score=1.0
    ),
    
    # TIER S+ (Ultra $15-20 - Master+ Intelligence)
    "S+": PricingTier(
        tier="S+",
        intelligence_level=IntelligenceTier.MASTER,
        base_price=19.99,
        performance_multiplier=20.0,
        capabilities=["full_autonomy", "cross_domain_expertise", "advanced_planning", "enterprise_automation"],
        max_concurrent_tasks=50,
        learning_rate=1.2,
        reasoning_depth=12,
        creativity_score=1.0,
        problem_solving_score=1.0
    )
}


def calculate_agent_price(base_tier: str, performance_score: float, specialization_bonus: float = 0.0) -> float:
    """Calculate dynamic price based on performance and specialization"""
    tier_config = PRICING_TIERS.get(base_tier, PRICING_TIERS["F"])
    
    # Base price with performance multiplier
    adjusted_price = tier_config.base_price * (1 + (performance_score - 0.5) * tier_config.performance_multiplier)
    
    # Add specialization bonus
    adjusted_price += specialization_bonus
    
    # Apply tier-specific constraints
    if base_tier == "F":
        return 0.0
    elif base_tier == "S+":
        return max(14.99, min(24.99, adjusted_price))
    else:
        return max(0.49, adjusted_price)


def get_intelligence_requirements(tier: str) -> Dict:
    """Get intelligence requirements for a tier"""
    tier_config = PRICING_TIERS.get(tier, PRICING_TIERS["F"])
    
    return {
        "min_reasoning_depth": tier_config.reasoning_depth,
        "required_capabilities": tier_config.capabilities,
        "max_learning_rate": tier_config.learning_rate,
        "creativity_threshold": tier_config.creativity_score,
        "problem_solving_threshold": tier_config.problem_solving_score,
        "concurrent_task_limit": tier_config.max_concurrent_tasks
    }


def recommend_tier(task_complexity: float, required_intelligence: float, budget: float) -> str:
    """Recommend appropriate tier based on requirements and budget"""
    
    # Simple tier recommendation based on complexity
    if task_complexity <= 0.2:
        recommended = "F"
    elif task_complexity <= 0.4:
        recommended = "E"
    elif task_complexity <= 0.6:
        recommended = "D"
    elif task_complexity <= 0.8:
        recommended = "C"
    elif task_complexity <= 1.2:
        recommended = "B"
    elif task_complexity <= 1.8:
        recommended = "A"
    else:
        recommended = "S"
    
    # Budget adjustment
    if budget > 0:
        for tier in ["F", "E", "D", "C", "B", "A", "S", "S+"]:
            tier_price = PRICING_TIERS[tier].base_price
            if tier_price <= budget:
                recommended = tier
            else:
                break
    
    return recommended


def get_performance_metrics(tier: str) -> Dict:
    """Get performance metrics for a tier"""
    tier_config = PRICING_TIERS.get(tier, PRICING_TIERS["F"])
    
    return {
        "intelligence_level": tier_config.intelligence_level.value,
        "base_performance": tier_config.performance_multiplier,
        "learning_capability": tier_config.learning_rate,
        "reasoning_capability": tier_config.reasoning_depth,
        "creativity_capability": tier_config.creativity_score,
        "problem_solving_capability": tier_config.problem_solving_score,
        "task_capacity": tier_config.max_concurrent_tasks
    }
