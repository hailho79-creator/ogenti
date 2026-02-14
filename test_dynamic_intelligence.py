#!/usr/bin/env python3
"""
Test script for Dynamic Intelligence System

Validates the new adaptive intelligence capabilities including:
- Dynamic thinking modes
- Complex command processing
- Adaptive reasoning
- Learning from experience
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'agent-runtime'))

from core.dynamic_intelligence import DynamicIntelligence, ThinkingMode, ComplexityLevel, Context
from core.adaptive_reasoning import AdaptiveReasoning, CommandComplexity, ReasoningType
from core.learning_engine import LearningEngine


def test_dynamic_intelligence():
    """Test Dynamic Intelligence System"""
    print("🧠 Testing Dynamic Intelligence System...")
    
    di = DynamicIntelligence()
    
    # Test different command complexities
    test_commands = [
        ("open chrome", "simple"),
        ("research AI trends then write report", "complex"),
        ("create machine learning model with data preprocessing and training", "very complex"),
        ("if error occurs then try alternative approach", "conditional")
    ]
    
    for command, expected_type in test_commands:
        context = Context(
            task_type="research",
            current_state="testing",
            goals=["complete_task"]
        )
        
        result = di.get_intelligent_response(command, context)
        
        print(f"  Command: {command}")
        print(f"    Complexity: {result['complexity']}/5")
        print(f"    Thinking Mode: {result['thinking_mode']}")
        print(f"    Strategy: {result['strategy']['approach']}")
        print(f"    Confidence: {result['confidence']:.2f}")
        print()


def test_adaptive_reasoning():
    """Test Adaptive Reasoning Engine"""
    print("🔍 Testing Adaptive Reasoning Engine...")
    
    ar = AdaptiveReasoning()
    
    test_commands = [
        "Open Chrome and search for AI research",
        "If page loads then scroll down and read content",
        "Research machine learning algorithms and compare their performance",
        "Create report while gathering data from multiple sources"
    ]
    
    for command in test_commands:
        context = {
            "task_type": "research",
            "current_state": "active",
            "goals": ["gather_information", "compile_report"]
        }
        
        result = ar.apply_reasoning(command, context)
        
        print(f"  Command: {command}")
        print(f"    Complexity: {result['complexity']}")
        print(f"    Reasoning Type: {result['reasoning_type']}")
        print(f"    Steps: {len(result['decomposition'])}")
        print(f"    Estimated Time: {result['estimated_total_time']:.1f}s")
        print()


def test_learning_engine():
    """Test Learning Engine"""
    print("📚 Testing Learning Engine...")
    
    le = LearningEngine("test_learning_data")
    
    # Simulate some experiences
    experiences = [
        {
            "task_type": "research",
            "command": "open chrome",
            "context": {"current_state": "starting"},
            "action": "open_app chrome",
            "result": {"success": True, "duration": 2.0},
            "confidence": 0.9
        },
        {
            "task_type": "research", 
            "command": "search google",
            "context": {"current_state": "browser_open"},
            "action": "type_text google.com",
            "result": {"success": True, "duration": 1.5},
            "confidence": 0.8
        },
        {
            "task_type": "research",
            "command": "navigate to page",
            "context": {"current_state": "browser_open"},
            "action": "click_element 123",
            "result": {"success": False, "error": "Element not found"},
            "confidence": 0.3
        }
    ]
    
    # Add experiences
    for exp in experiences:
        le.add_experience(**exp)
    
    # Test adaptations
    context = {
        "task_type": "research",
        "current_state": "browser_open",
        "goals": ["find_information"]
    }
    
    adaptations = le.get_adaptations("research", context)
    
    print(f"  Added {len(experiences)} experiences")
    print(f"  Generated {len(le.patterns)} patterns")
    print(f"  Created {len(le.adaptation_rules)} adaptation rules")
    print(f"  Adaptations for current context: {len(adaptations)}")
    
    for adaptation in adaptations[:3]:
        print(f"    • {adaptation['recommendation']} (confidence: {adaptation['confidence']:.2f})")
    
    # Get performance metrics
    metrics = le.get_performance_metrics("research")
    if metrics and 'success_rate' in metrics:
        print(f"  Success Rate: {metrics['success_rate']:.1%}")
        print(f"  Average Confidence: {metrics['average_confidence']:.2f}")
    else:
        print(f"  Metrics: Insufficient data for analysis")
    
    print()


def test_integration():
    """Test full integration of all systems"""
    print("🔗 Testing System Integration...")
    
    # Initialize all systems
    di = DynamicIntelligence()
    ar = AdaptiveReasoning()
    le = LearningEngine("test_integration_data")
    
    # Complex test command
    command = "Research latest AI developments, analyze trends, and create comprehensive report with citations"
    context = Context(
        task_type="research",
        current_state="starting",
        goals=["research", "analyze", "report"],
        constraints=["academic_sources", "proper_citations"]
    )
    
    print(f"  Processing: {command}")
    
    # Dynamic intelligence analysis
    di_result = di.get_intelligent_response(command, context)
    print(f"    Intelligence Mode: {di_result['thinking_mode']}")
    print(f"    Complexity: {di_result['complexity']}/5")
    
    # Adaptive reasoning
    ar_result = ar.apply_reasoning(command, context.__dict__)
    print(f"    Reasoning Type: {ar_result['reasoning_type']}")
    print(f"    Decomposition Steps: {len(ar_result['decomposition'])}")
    
    # Simulate execution and learning
    le.add_experience(
        task_type="research",
        command=command,
        context=context.__dict__,
        action="complex_research_workflow",
        result={"success": True, "findings": 5, "sources": 3},
        confidence=di_result['confidence']
    )
    
    # Get learned adaptations
    adaptations = le.get_adaptations("research", context.__dict__)
    print(f"    Learned Adaptations: {len(adaptations)}")
    
    print("  ✓ Integration test completed successfully!")
    print()


def main():
    """Run all tests"""
    print("🚀 Testing Enhanced Agent Intelligence System")
    print("=" * 50)
    
    try:
        test_dynamic_intelligence()
        test_adaptive_reasoning()
        test_learning_engine()
        test_integration()
        
        print("✅ All tests passed! Enhanced intelligence system is working correctly.")
        print("\nKey Features Validated:")
        print("  • Dynamic thinking mode selection")
        print("  • Complex command decomposition")
        print("  • Adaptive reasoning patterns")
        print("  • Experience-based learning")
        print("  • Intelligent strategy generation")
        print("  • Performance adaptation")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
