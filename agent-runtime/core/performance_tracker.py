"""
Agent Performance Tracking and Optimization System
Tracks agent performance, optimizes pricing, and manages intelligence evolution
"""

import json
import time
import statistics
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict
from loguru import logger
import os

from core.pricing_model import PRICING_TIERS, calculate_agent_price, get_performance_metrics


@dataclass
class PerformanceMetric:
    """Single performance metric record"""
    agent_id: str
    task_type: str
    timestamp: float
    success: bool
    execution_time: float
    accuracy: float
    efficiency: float
    user_satisfaction: float
    complexity_handled: float
    error_rate: float
    learning_improvement: float


@dataclass
class AgentPerformance:
    """Comprehensive performance data for an agent"""
    agent_id: str
    total_tasks: int = 0
    successful_tasks: int = 0
    failed_tasks: int = 0
    avg_execution_time: float = 0.0
    avg_accuracy: float = 0.0
    avg_efficiency: float = 0.0
    avg_satisfaction: float = 0.0
    complexity_score: float = 0.0
    error_rate: float = 0.0
    learning_rate: float = 0.0
    performance_trend: float = 0.0
    last_updated: float = field(default_factory=time.time)
    intelligence_score: float = 0.0
    recommended_tier: str = ""
    price_optimization: float = 0.0


class PerformanceTracker:
    """
    Advanced performance tracking system for agent optimization
    """
    
    def __init__(self, storage_path: str = "performance_data"):
        self.storage_path = storage_path
        self.metrics: List[PerformanceMetric] = []
        self.agent_performances: Dict[str, AgentPerformance] = {}
        self.benchmark_data = {}
        self.optimization_history = []
        
        # Load existing data
        self._load_performance_data()
        
        # Initialize tracking parameters
        self.performance_window = 100  # Number of recent tasks to consider
        self.optimization_threshold = 0.1  # Performance change threshold for optimization
        self.intelligence_growth_rate = 0.05  # Monthly intelligence growth target
        
    def _load_performance_data(self):
        """Load existing performance data from storage"""
        try:
            os.makedirs(self.storage_path, exist_ok=True)
            
            # Load metrics
            metrics_file = os.path.join(self.storage_path, "metrics.json")
            if os.path.exists(metrics_file):
                with open(metrics_file, 'r') as f:
                    metrics_data = json.load(f)
                    self.metrics = [PerformanceMetric(**m) for m in metrics_data]
            
            # Load agent performances
            perf_file = os.path.join(self.storage_path, "agent_performances.json")
            if os.path.exists(perf_file):
                with open(perf_file, 'r') as f:
                    perf_data = json.load(f)
                    self.agent_performances = {
                        agent_id: AgentPerformance(**data) 
                        for agent_id, data in perf_data.items()
                    }
            
            # Load benchmarks
            bench_file = os.path.join(self.storage_path, "benchmarks.json")
            if os.path.exists(bench_file):
                with open(bench_file, 'r') as f:
                    self.benchmark_data = json.load(f)
                    
            logger.info(f"Loaded {len(self.metrics)} metrics, {len(self.agent_performances)} agent performances")
            
        except Exception as e:
            logger.warning(f"Failed to load performance data: {e}")
    
    def _save_performance_data(self):
        """Save performance data to storage"""
        try:
            # Save metrics
            metrics_file = os.path.join(self.storage_path, "metrics.json")
            metrics_data = [
                {
                    "agent_id": m.agent_id,
                    "task_type": m.task_type,
                    "timestamp": m.timestamp,
                    "success": m.success,
                    "execution_time": m.execution_time,
                    "accuracy": m.accuracy,
                    "efficiency": m.efficiency,
                    "user_satisfaction": m.user_satisfaction,
                    "complexity_handled": m.complexity_handled,
                    "error_rate": m.error_rate,
                    "learning_improvement": m.learning_improvement
                } for m in self.metrics
            ]
            with open(metrics_file, 'w') as f:
                json.dump(metrics_data, f, indent=2)
            
            # Save agent performances
            perf_file = os.path.join(self.storage_path, "agent_performances.json")
            perf_data = {
                agent_id: {
                    "agent_id": p.agent_id,
                    "total_tasks": p.total_tasks,
                    "successful_tasks": p.successful_tasks,
                    "failed_tasks": p.failed_tasks,
                    "avg_execution_time": p.avg_execution_time,
                    "avg_accuracy": p.avg_accuracy,
                    "avg_efficiency": p.avg_efficiency,
                    "avg_satisfaction": p.avg_satisfaction,
                    "complexity_score": p.complexity_score,
                    "error_rate": p.error_rate,
                    "learning_rate": p.learning_rate,
                    "performance_trend": p.performance_trend,
                    "last_updated": p.last_updated,
                    "intelligence_score": p.intelligence_score,
                    "recommended_tier": p.recommended_tier,
                    "price_optimization": p.price_optimization
                } for agent_id, p in self.agent_performances.items()
            }
            with open(perf_file, 'w') as f:
                json.dump(perf_data, f, indent=2)
            
            # Save benchmarks
            bench_file = os.path.join(self.storage_path, "benchmarks.json")
            with open(bench_file, 'w') as f:
                json.dump(self.benchmark_data, f, indent=2)
                
            logger.info("Performance data saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save performance data: {e}")
    
    def record_performance(self, agent_id: str, task_type: str, success: bool,
                         execution_time: float, accuracy: float, efficiency: float,
                         user_satisfaction: float, complexity_handled: float,
                         error_rate: float = 0.0, learning_improvement: float = 0.0):
        """Record a new performance metric"""
        metric = PerformanceMetric(
            agent_id=agent_id,
            task_type=task_type,
            timestamp=time.time(),
            success=success,
            execution_time=execution_time,
            accuracy=accuracy,
            efficiency=efficiency,
            user_satisfaction=user_satisfaction,
            complexity_handled=complexity_handled,
            error_rate=error_rate,
            learning_improvement=learning_improvement
        )
        
        self.metrics.append(metric)
        self._update_agent_performance(agent_id)
        
        # Periodic saving and optimization
        if len(self.metrics) % 10 == 0:
            self._optimize_agent_pricing()
            self._save_performance_data()
    
    def _update_agent_performance(self, agent_id: str):
        """Update performance summary for an agent"""
        # Get recent metrics for this agent
        recent_metrics = [
            m for m in self.metrics[-self.performance_window:] 
            if m.agent_id == agent_id
        ]
        
        if not recent_metrics:
            return
        
        # Calculate performance metrics
        total_tasks = len(recent_metrics)
        successful_tasks = sum(1 for m in recent_metrics if m.success)
        failed_tasks = total_tasks - successful_tasks
        
        avg_execution_time = statistics.mean([m.execution_time for m in recent_metrics])
        avg_accuracy = statistics.mean([m.accuracy for m in recent_metrics])
        avg_efficiency = statistics.mean([m.efficiency for m in recent_metrics])
        avg_satisfaction = statistics.mean([m.user_satisfaction for m in recent_metrics])
        avg_complexity = statistics.mean([m.complexity_handled for m in recent_metrics])
        avg_error_rate = statistics.mean([m.error_rate for m in recent_metrics])
        avg_learning = statistics.mean([m.learning_improvement for m in recent_metrics])
        
        # Calculate performance trend
        if len(recent_metrics) >= 10:
            early = recent_metrics[:len(recent_metrics)//2]
            late = recent_metrics[len(recent_metrics)//2:]
            
            early_success = sum(1 for m in early if m.success) / len(early)
            late_success = sum(1 for m in late if m.success) / len(late)
            performance_trend = late_success - early_success
        else:
            performance_trend = 0.0
        
        # Calculate intelligence score
        intelligence_score = self._calculate_intelligence_score(
            avg_accuracy, avg_efficiency, avg_complexity, avg_learning
        )
        
        # Determine recommended tier
        recommended_tier = self._recommend_tier(intelligence_score, avg_complexity)
        
        # Calculate price optimization
        price_optimization = self._calculate_price_optimization(agent_id, intelligence_score)
        
        # Update or create agent performance
        if agent_id not in self.agent_performances:
            self.agent_performances[agent_id] = AgentPerformance(agent_id=agent_id)
        
        perf = self.agent_performances[agent_id]
        perf.total_tasks = total_tasks
        perf.successful_tasks = successful_tasks
        perf.failed_tasks = failed_tasks
        perf.avg_execution_time = avg_execution_time
        perf.avg_accuracy = avg_accuracy
        perf.avg_efficiency = avg_efficiency
        perf.avg_satisfaction = avg_satisfaction
        perf.complexity_score = avg_complexity
        perf.error_rate = avg_error_rate
        perf.learning_rate = avg_learning
        perf.performance_trend = performance_trend
        perf.last_updated = time.time()
        perf.intelligence_score = intelligence_score
        perf.recommended_tier = recommended_tier
        perf.price_optimization = price_optimization
    
    def _calculate_intelligence_score(self, accuracy: float, efficiency: float, 
                                  complexity: float, learning: float) -> float:
        """Calculate comprehensive intelligence score"""
        # Weighted components
        accuracy_weight = 0.3
        efficiency_weight = 0.25
        complexity_weight = 0.25
        learning_weight = 0.2
        
        intelligence_score = (
            accuracy * accuracy_weight +
            efficiency * efficiency_weight +
            complexity * complexity_weight +
            learning * learning_weight
        )
        
        return min(1.0, max(0.0, intelligence_score))
    
    def _recommend_tier(self, intelligence_score: float, complexity_score: float) -> str:
        """Recommend appropriate tier based on performance"""
        combined_score = (intelligence_score + complexity_score) / 2
        
        if combined_score >= 0.95:
            return "S+"
        elif combined_score >= 0.85:
            return "S"
        elif combined_score >= 0.75:
            return "A"
        elif combined_score >= 0.65:
            return "B"
        elif combined_score >= 0.55:
            return "C"
        elif combined_score >= 0.45:
            return "D"
        elif combined_score >= 0.35:
            return "E"
        else:
            return "F"
    
    def _calculate_price_optimization(self, agent_id: str, intelligence_score: float) -> float:
        """Calculate price optimization recommendation"""
        current_perf = self.agent_performances.get(agent_id)
        if not current_perf:
            return 0.0
        
        # Base optimization on intelligence score and performance trend
        base_optimization = (intelligence_score - 0.5) * 50  # +/- $25
        trend_bonus = current_perf.performance_trend * 20  # +/- $10
        
        return base_optimization + trend_bonus
    
    def _optimize_agent_pricing(self):
        """Optimize pricing for all agents based on performance"""
        optimizations = []
        
        for agent_id, performance in self.agent_performances.items():
            if performance.price_optimization > self.optimization_threshold:
                new_price = self._calculate_optimized_price(agent_id, performance)
                
                if new_price:
                    optimizations.append({
                        "agent_id": agent_id,
                        "current_performance": performance.intelligence_score,
                        "recommended_tier": performance.recommended_tier,
                        "price_adjustment": performance.price_optimization,
                        "new_price": new_price,
                        "timestamp": time.time()
                    })
        
        if optimizations:
            self.optimization_history.extend(optimizations)
            logger.info(f"Generated {len(optimizations)} pricing optimizations")
    
    def _calculate_optimized_price(self, agent_id: str, performance: AgentPerformance) -> Optional[float]:
        """Calculate optimized price for an agent"""
        # Get current agent profile (simplified - would need registry access)
        current_tier = performance.recommended_tier
        
        if current_tier in PRICING_TIERS:
            tier_config = PRICING_TIERS[current_tier]
            base_price = tier_config.base_price
            
            # Adjust based on performance
            performance_multiplier = 1.0 + (performance.intelligence_score - 0.5) * tier_config.performance_multiplier
            
            optimized_price = base_price * performance_multiplier
            
            # Apply tier constraints
            if current_tier == "F":
                return 0.0
            elif current_tier == "S+":
                return max(100.0, min(199.0, optimized_price))
            else:
                return max(1.0, optimized_price)
        
        return None
    
    def get_agent_performance(self, agent_id: str) -> Optional[AgentPerformance]:
        """Get performance data for a specific agent"""
        return self.agent_performances.get(agent_id)
    
    def get_top_performers(self, limit: int = 10) -> List[Tuple[str, float]]:
        """Get top performing agents"""
        performers = [
            (agent_id, perf.intelligence_score) 
            for agent_id, perf in self.agent_performances.items()
        ]
        
        return sorted(performers, key=lambda x: x[1], reverse=True)[:limit]
    
    def get_performance_summary(self) -> Dict:
        """Get comprehensive performance summary"""
        if not self.agent_performances:
            return {}
        
        # Calculate overall statistics
        all_scores = [perf.intelligence_score for perf in self.agent_performances.values()]
        avg_intelligence = statistics.mean(all_scores)
        median_intelligence = statistics.median(all_scores)
        
        # Tier distribution
        tier_counts = defaultdict(int)
        for perf in self.agent_performances.values():
            tier_counts[perf.recommended_tier] += 1
        
        # Performance trends
        improving_agents = sum(1 for perf in self.agent_performances.values() if perf.performance_trend > 0.05)
        declining_agents = sum(1 for perf in self.agent_performances.values() if perf.performance_trend < -0.05)
        
        return {
            "total_agents": len(self.agent_performances),
            "avg_intelligence_score": avg_intelligence,
            "median_intelligence_score": median_intelligence,
            "tier_distribution": dict(tier_counts),
            "improving_agents": improving_agents,
            "declining_agents": declining_agents,
            "recent_optimizations": len([opt for opt in self.optimization_history if time.time() - opt["timestamp"] < 7*24*3600]),
            "total_metrics": len(self.metrics),
            "last_updated": time.time()
        }
    
    def benchmark_agent(self, agent_id: str, test_tasks: List[Dict]) -> Dict:
        """Run benchmark tests for an agent"""
        results = {
            "agent_id": agent_id,
            "timestamp": time.time(),
            "test_results": [],
            "overall_score": 0.0,
            "benchmark_tier": ""
        }
        
        total_score = 0.0
        for task in test_tasks:
            # Simulate task execution (in real system, would actually run)
            task_result = self._simulate_task_execution(agent_id, task)
            results["test_results"].append(task_result)
            total_score += task_result["score"]
        
        results["overall_score"] = total_score / len(test_tasks)
        results["benchmark_tier"] = self._recommend_tier(results["overall_score"], 0.7)
        
        # Store benchmark
        self.benchmark_data[agent_id] = results
        
        return results
    
    def _simulate_task_execution(self, agent_id: str, task: Dict) -> Dict:
        """Simulate task execution for benchmarking"""
        # This would be replaced with actual task execution in real system
        base_performance = self.agent_performances.get(agent_id)
        
        if base_performance:
            # Simulate based on historical performance
            task_complexity = task.get("complexity", 0.5)
            success_probability = base_performance.intelligence_score * (1.0 - task_complexity * 0.5)
            
            success = success_probability > 0.7
            execution_time = base_performance.avg_execution_time * (1.0 + task_complexity)
            accuracy = base_performance.avg_accuracy * (0.8 + success_probability * 0.2)
            
            score = (success * 0.4 + accuracy * 0.3 + 
                     (1.0 / execution_time) * 0.2 + 
                     (1.0 - task_complexity) * 0.1)
        else:
            # Default performance for new agents
            success = task.get("complexity", 0.5) < 0.7
            execution_time = 10.0
            accuracy = 0.7
            score = 0.5
        
        return {
            "task_id": task.get("id", "unknown"),
            "success": success,
            "execution_time": execution_time,
            "accuracy": accuracy,
            "score": score
        }
    
    def export_performance_report(self, output_path: str):
        """Export comprehensive performance report"""
        report = {
            "summary": self.get_performance_summary(),
            "agent_performances": {
                agent_id: {
                    "total_tasks": perf.total_tasks,
                    "success_rate": perf.successful_tasks / max(1, perf.total_tasks),
                    "avg_accuracy": perf.avg_accuracy,
                    "avg_efficiency": perf.avg_efficiency,
                    "intelligence_score": perf.intelligence_score,
                    "recommended_tier": perf.recommended_tier,
                    "performance_trend": perf.performance_trend
                } for agent_id, perf in self.agent_performances.items()
            },
            "top_performers": self.get_top_performers(20),
            "recent_optimizations": [
                opt for opt in self.optimization_history 
                if time.time() - opt["timestamp"] < 30*24*3600  # Last 30 days
            ],
            "benchmarks": self.benchmark_data,
            "optimization_recommendations": self._generate_optimization_recommendations()
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Performance report exported to {output_path}")
    
    def _generate_optimization_recommendations(self) -> List[Dict]:
        """Generate optimization recommendations for agents"""
        recommendations = []
        
        for agent_id, perf in self.agent_performances.items():
            if perf.performance_trend < -0.1:  # Declining performance
                recommendations.append({
                    "agent_id": agent_id,
                    "type": "performance_decline",
                    "priority": "high",
                    "recommendation": "Consider additional training or task reassignment",
                    "current_trend": perf.performance_trend,
                    "suggested_action": "Review task complexity and provide learning opportunities"
                })
            
            if perf.error_rate > 0.3:  # High error rate
                recommendations.append({
                    "agent_id": agent_id,
                    "type": "high_error_rate",
                    "priority": "medium",
                    "recommendation": "Error rate above threshold",
                    "current_error_rate": perf.error_rate,
                    "suggested_action": "Implement additional validation and error handling"
                })
            
            if perf.intelligence_score > 0.9 and perf.recommended_tier != "S+":  # Overperforming
                recommendations.append({
                    "agent_id": agent_id,
                    "type": "tier_upgrade",
                    "priority": "low",
                    "recommendation": "Consider tier upgrade based on performance",
                    "current_score": perf.intelligence_score,
                    "suggested_tier": "S+",
                    "suggested_action": "Evaluate pricing and tier assignment"
                })
        
        return recommendations
