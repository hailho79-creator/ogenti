"""
Agent Tool Manager
100개 모든 에이전트에 티어별 전용 도구 할당 및 관리
"""

from typing import Dict, List, Any, Optional
import json
import time
from loguru import logger

from core.tier_tools import tier_tools_system, SpecializedTool, ToolCategory, ToolRarity
from core.agent_registry import AGENT_REGISTRY, get_agent_profile
from core.pricing_model import get_performance_metrics


class AgentToolManager:
    """에이전트 도구 관리자"""
    
    def __init__(self):
        self.agent_tools = {}
        self.tool_usage_stats = {}
        self.performance_history = {}
        
        # 모든 에이전트에 도구 할당
        self._initialize_all_agent_tools()
    
    def _initialize_all_agent_tools(self):
        """모든 100개 에이전트에 초기 도구 할당"""
        
        for agent_id, agent_profile in AGENT_REGISTRY.items():
            # 에이전트 성능 점수 계산 (가격 기반)
            performance_score = self._calculate_performance_from_price(agent_profile.price)
            
            # 티어별 도구 할당
            assigned_tools = tier_tools_system.assign_tools_to_agent(
                agent_id, agent_profile.tier, performance_score
            )
            
            # 도메인별 보너스 도구 추가
            domain_bonus_tools = self._get_domain_bonus_tools(
                agent_profile.domain, agent_profile.tier
            )
            
            # 최종 도구 목록
            final_tools = assigned_tools + domain_bonus_tools
            
            self.agent_tools[agent_id] = {
                "profile": agent_profile,
                "assigned_tools": final_tools,
                "performance_score": performance_score,
                "domain_bonus_tools": domain_bonus_tools,
                "total_power_cost": sum(tool.power_cost for tool in final_tools),
                "last_updated": time.time()
            }
            
            # 사용 통계 초기화
            self.tool_usage_stats[agent_id] = {
                tool.id: {
                    "uses": 0,
                    "successes": 0,
                    "total_time": 0.0,
                    "last_used": 0.0
                } for tool in final_tools
            }
        
        logger.info(f"Initialized tools for {len(self.agent_tools)} agents")
    
    def _calculate_performance_from_price(self, price: float) -> float:
        """가격으로부터 성능 점수 계산"""
        # 가격-성능 매핑
        price_performance_map = {
            0: 0.2,      # Free
            2.5: 0.35,    # $2.5
            6.0: 0.5,     # $6
            12.0: 0.65,   # $12
            25.0: 0.75,   # $25
            48.0: 0.85,   # $48
            80.0: 0.92,   # $80
            150.0: 0.98,  # $150
            199.0: 1.0    # $199
        }
        
        # 가장 가까운 가격 찾기
        closest_price = min(price_performance_map.keys(), key=lambda x: abs(x - price))
        return price_performance_map[closest_price]
    
    def _get_domain_bonus_tools(self, domain: str, tier: str) -> List[SpecializedTool]:
        """도메인별 보너스 도구"""
        bonus_tools = []
        
        # 코딩 도메인 보너스
        if domain == "coding":
            if tier in ["B+", "A", "A+", "S", "S+"]:
                bonus_tools.extend([
                    tier_tools_system.tools_registry.get("system_architect"),
                    tier_tools_system.tools_registry.get("ml_engine")
                ])
            if tier in ["A+", "S", "S+"]:
                bonus_tools.append(tier_tools_system.tools_registry.get("api_tester"))
        
        # 데이터 분석 도메인 보너스
        elif domain == "data_analysis":
            if tier in ["C+", "B", "B+"]:
                bonus_tools.append(tier_tools_system.tools_registry.get("ml_engine"))
            if tier in ["A+", "S", "S+"]:
                bonus_tools.extend([
                    tier_tools_system.tools_registry.get("api_tester"),
                    tier_tools_system.tools_registry.get("log_analyzer")
                ])
        
        # 디자인 도메인 보너스
        elif domain == "design":
            if tier in ["B+", "A", "A+"]:
                bonus_tools.append(tier_tools_system.tools_registry.get("creative_synthesizer"))
            if tier in ["A+", "S", "S+"]:
                bonus_tools.append(tier_tools_system.tools_registry.get("performance_monitor"))
        
        # 리서치 도메인 보너스
        elif domain == "research":
            if tier in ["B+", "A", "A+"]:
                bonus_tools.extend([
                    tier_tools_system.tools_registry.get("security_scanner"),
                    tier_tools_system.tools_registry.get("api_tester")
                ])
            if tier in ["S", "S+"]:
                bonus_tools.extend([
                    tier_tools_system.tools_registry.get("log_analyzer"),
                    tier_tools_system.tools_registry.get("deployment_manager")
                ])
        
        # 자동화 도메인 보너스
        elif domain == "automation":
            if tier in ["B+", "A", "A+"]:
                bonus_tools.extend([
                    tier_tools_system.tools_registry.get("system_architect"),
                    tier_tools_system.tools_registry.get("creative_synthesizer")
                ])
            if tier in ["S", "S+"]:
                bonus_tools.append(tier_tools_system.tools_registry.get("deployment_manager"))
        
        # 필터링하여 유효한 도구만 반환
        return [tool for tool in bonus_tools if tool is not None]
    
    def get_agent_tools(self, agent_id: str) -> List[SpecializedTool]:
        """에이전트의 할당된 도구 가져오기"""
        if agent_id in self.agent_tools:
            return self.agent_tools[agent_id]["assigned_tools"]
        return []
    
    def use_tool(self, agent_id: str, tool_id: str, task_data: Dict) -> Dict:
        """에이전트가 도구 사용"""
        
        # 도구 사용 가능 확인
        if not tier_tools_system.can_agent_use_tool(agent_id, tool_id):
            return {
                "success": False,
                "error": "Tool not available for this agent tier",
                "tool_id": tool_id,
                "agent_id": agent_id
            }
        
        tool = tier_tools_system.tools_registry.get(tool_id)
        if not tool:
            return {
                "success": False,
                "error": "Tool not found",
                "tool_id": tool_id,
                "agent_id": agent_id
            }
        
        # 사용 통계 업데이트
        if agent_id not in self.tool_usage_stats:
            self.tool_usage_stats[agent_id] = {}
        
        if tool_id not in self.tool_usage_stats[agent_id]:
            self.tool_usage_stats[agent_id][tool_id] = {
                "uses": 0,
                "successes": 0,
                "total_time": 0.0,
                "last_used": 0.0
            }
        
        stats = self.tool_usage_stats[agent_id][tool_id]
        stats["uses"] += 1
        stats["last_used"] = time.time()
        
        # 도구 실행 시뮬레이션
        start_time = time.time()
        
        try:
            # 도구 성능 배수 계산
            agent_performance = self.agent_tools[agent_id]["performance_score"]
            performance_multiplier = tier_tools_system.get_tool_performance_multiplier(
                tool_id, agent_performance
            )
            
            # 도구 실행 (실제로는 각 도구의 execute 메소드 호출)
            result = self._execute_tool_simulation(tool, task_data, performance_multiplier)
            
            execution_time = time.time() - start_time
            stats["total_time"] += execution_time
            
            if result.get("success", False):
                stats["successes"] += 1
            
            # 도구 진화 확인
            if tool.evolution_potential > 0 and stats["uses"] >= 10:
                success_rate = stats["successes"] / stats["uses"]
                if success_rate > 0.8:
                    evolved_tool = tier_tools_system.evolve_tool(tool_id, {
                        "success_rate": success_rate,
                        "usage_count": stats["uses"]
                    })
                    
                    if evolved_tool:
                        result["evolved_tool"] = evolved_tool.id
                        logger.info(f"Tool {tool_id} evolved to {evolved_tool.id}")
            
            return {
                "success": True,
                "result": result,
                "tool_id": tool_id,
                "agent_id": agent_id,
                "execution_time": execution_time,
                "performance_multiplier": performance_multiplier
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tool_id": tool_id,
                "agent_id": agent_id
            }
    
    def _execute_tool_simulation(self, tool: SpecializedTool, task_data: Dict, 
                             performance_multiplier: float) -> Dict:
        """도구 실행 시뮬레이션"""
        
        # 도구 카테고리별 실행 로직
        if tool.category == ToolCategory.DATA_PROCESSING:
            return self._simulate_data_processing(tool, task_data, performance_multiplier)
        elif tool.category == ToolCategory.ANALYSIS:
            return self._simulate_analysis(tool, task_data, performance_multiplier)
        elif tool.category == ToolCategory.CREATION:
            return self._simulate_creation(tool, task_data, performance_multiplier)
        elif tool.category == ToolCategory.AI_INTELLIGENCE:
            return self._simulate_ai_intelligence(tool, task_data, performance_multiplier)
        elif tool.category == ToolCategory.MONITORING:
            return self._simulate_monitoring(tool, task_data, performance_multiplier)
        elif tool.category == ToolCategory.SECURITY:
            return self._simulate_security(tool, task_data, performance_multiplier)
        else:
            return self._simulate_basic_automation(tool, task_data, performance_multiplier)
    
    def _simulate_data_processing(self, tool: SpecializedTool, task_data: Dict, 
                                performance_multiplier: float) -> Dict:
        """데이터 처리 시뮬레이션"""
        data_size = task_data.get("data_size", 1000)
        complexity = task_data.get("complexity", 0.5)
        
        processing_speed = 100 * performance_multiplier  # MB/s
        estimated_time = (data_size / processing_speed) * (1 + complexity)
        
        return {
            "processed_items": data_size,
            "processing_time": estimated_time,
            "accuracy": min(0.95, 0.7 + performance_multiplier * 0.2),
            "output_size": data_size
        }
    
    def _simulate_analysis(self, tool: SpecializedTool, task_data: Dict, 
                         performance_multiplier: float) -> Dict:
        """분석 시뮬레이션"""
        analysis_depth = task_data.get("depth", 5)
        data_points = task_data.get("data_points", 1000)
        
        insights_found = int(analysis_depth * performance_multiplier * 2)
        confidence = min(0.98, 0.6 + performance_multiplier * 0.3)
        
        return {
            "insights_generated": insights_found,
            "confidence_score": confidence,
            "patterns_detected": insights_found // 2,
            "data_points_analyzed": data_points
        }
    
    def _simulate_creation(self, tool: SpecializedTool, task_data: Dict, 
                          performance_multiplier: float) -> Dict:
        """창작 시뮬레이션"""
        creativity_level = task_data.get("creativity", 0.7)
        complexity = task_data.get("complexity", 0.5)
        
        quality_score = (creativity_level * performance_multiplier) / (1 + complexity)
        innovation_score = min(0.9, creativity_level * performance_multiplier * 0.8)
        
        return {
            "created_items": int(5 * performance_multiplier),
            "quality_score": quality_score,
            "innovation_score": innovation_score,
            "originality": min(0.95, creativity_level * performance_multiplier)
        }
    
    def _simulate_ai_intelligence(self, tool: SpecializedTool, task_data: Dict, 
                                performance_multiplier: float) -> Dict:
        """AI 지능 시뮬레이션"""
        task_complexity = task_data.get("complexity", 0.8)
        reasoning_depth = int(10 * performance_multiplier)
        
        solutions_generated = int(reasoning_depth * 0.7)
        accuracy = min(0.99, 0.8 + performance_multiplier * 0.15)
        
        return {
            "solutions_proposed": solutions_generated,
            "reasoning_depth": reasoning_depth,
            "accuracy": accuracy,
            "novelty_score": min(0.9, task_complexity * performance_multiplier)
        }
    
    def _simulate_monitoring(self, tool: SpecializedTool, task_data: Dict, 
                             performance_multiplier: float) -> Dict:
        """모니터링 시뮬레이션"""
        data_points = task_data.get("data_points", 1000)
        time_range = task_data.get("time_range_hours", 24)
        
        alerts_detected = int(data_points * 0.02 * performance_multiplier)
        anomalies_found = int(data_points * 0.01 * performance_multiplier)
        
        return {
            "data_points_analyzed": data_points,
            "time_range_hours": time_range,
            "alerts_detected": alerts_detected,
            "anomalies_found": anomalies_found,
            "health_score": min(0.99, 0.7 + performance_multiplier * 0.2),
            "recommendations": max(1, int(anomalies_found * 0.5))
        }
    
    def _simulate_security(self, tool: SpecializedTool, task_data: Dict, 
                          performance_multiplier: float) -> Dict:
        """보안 스캔 시뮬레이션"""
        scan_scope = task_data.get("scan_scope", "full")
        target_count = task_data.get("target_count", 10)
        
        vulnerabilities_found = int(target_count * 0.3 * performance_multiplier)
        critical_issues = max(0, int(vulnerabilities_found * 0.1))
        
        return {
            "targets_scanned": target_count,
            "vulnerabilities_found": vulnerabilities_found,
            "critical_issues": critical_issues,
            "security_score": min(0.99, 0.6 + performance_multiplier * 0.25),
            "scan_coverage": min(1.0, 0.7 + performance_multiplier * 0.2)
        }
    
    def _simulate_basic_automation(self, tool: SpecializedTool, task_data: Dict, 
                                 performance_multiplier: float) -> Dict:
        """기본 자동화 시뮬레이션"""
        tasks_count = task_data.get("tasks_count", 10)
        task_complexity = task_data.get("complexity", 0.3)
        
        tasks_completed = int(tasks_count * performance_multiplier)
        success_rate = min(0.95, 0.8 + performance_multiplier * 0.1)
        
        return {
            "tasks_completed": tasks_completed,
            "success_rate": success_rate,
            "time_saved": tasks_completed * 5 * (1 - task_complexity),
            "error_rate": max(0.05, 0.1 - performance_multiplier * 0.05)
        }
    
    def get_agent_tool_ranking(self) -> List[Dict]:
        """에이전트 도구 파워 랭킹"""
        rankings = []
        
        for agent_id, tool_data in self.agent_tools.items():
            total_power = tool_data["total_power_cost"]
            tool_count = len(tool_data["assigned_tools"])
            performance_score = tool_data["performance_score"]
            
            # 파워 스코어 계산
            power_score = (total_power * performance_score) + (tool_count * 10)
            
            rankings.append({
                "agent_id": agent_id,
                "agent_name": tool_data["profile"].name,
                "tier": tool_data["profile"].tier,
                "total_power": total_power,
                "tool_count": tool_count,
                "performance_score": performance_score,
                "power_score": power_score,
                "has_legendary_tools": any(
                    tool.rarity == ToolRarity.LEGENDARY 
                    for tool in tool_data["assigned_tools"]
                ),
                "has_evolution_tools": any(
                    tool.evolution_potential > 0 
                    for tool in tool_data["assigned_tools"]
                )
            })
        
        # 파워 스코어로 정렬
        return sorted(rankings, key=lambda x: x["power_score"], reverse=True)
    
    def optimize_agent_tools(self, agent_id: str, recent_tasks: List[Dict]) -> List[str]:
        """에이전트 도구 최적화 추천"""
        if agent_id not in self.agent_tools:
            return []
        
        # 최근 작업 분석
        task_patterns = self._analyze_task_patterns(recent_tasks)
        
        # 현재 도구 분석
        current_tools = self.tool_usage_stats.get(agent_id, {})
        underutilized_tools = [
            tool_id for tool_id, stats in current_tools.items()
            if stats["uses"] < 5 and stats["successes"] / max(1, stats["uses"]) < 0.6
        ]
        
        recommendations = []
        
        # 사용 패턴 기반 추천
        if task_patterns.get("analysis_heavy", False):
            analysis_tools = [
                tool.id for tool in self.agent_tools[agent_id]["assigned_tools"]
                if tool.category == ToolCategory.ANALYSIS
            ]
            recommendations.extend(analysis_tools)
        
        if task_patterns.get("creation_heavy", False):
            creation_tools = [
                tool.id for tool in self.agent_tools[agent_id]["assigned_tools"]
                if tool.category == ToolCategory.CREATION
            ]
            recommendations.extend(creation_tools)
        
        # 활용도 낮은 도구 제거 추천
        recommendations.extend([f"remove:{tool}" for tool in underutilized_tools])
        
        return list(set(recommendations))
    
    def _analyze_task_patterns(self, tasks: List[Dict]) -> Dict:
        """작업 패턴 분석"""
        patterns = {
            "analysis_heavy": 0,
            "creation_heavy": 0,
            "automation_heavy": 0,
            "ai_heavy": 0
        }
        
        for task in tasks:
            task_type = task.get("type", "general")
            if task_type in ["analysis", "research", "data_processing"]:
                patterns["analysis_heavy"] += 1
            elif task_type in ["creation", "design", "coding"]:
                patterns["creation_heavy"] += 1
            elif task_type in ["automation", "file_management", "system_control"]:
                patterns["automation_heavy"] += 1
            elif task_type in ["ai", "ml", "intelligence"]:
                patterns["ai_heavy"] += 1
        
        # 비율로 변환
        total_tasks = len(tasks)
        if total_tasks > 0:
            for key in patterns:
                patterns[key] = patterns[key] / total_tasks > 0.3
        
        return patterns
    
    def export_agent_tools_report(self, output_path: str):
        """에이전트 도구 보고서 내보내기"""
        report = {
            "summary": {
                "total_agents": len(self.agent_tools),
                "total_unique_tools": len(set(
                    tool.id for tools in self.agent_tools.values()
                    for tool in tools["assigned_tools"]
                )),
                "average_tools_per_agent": sum(
                    len(tools["assigned_tools"]) 
                    for tools in self.agent_tools.values()
                ) / len(self.agent_tools),
                "legendary_tools_assigned": sum(
                    1 for tools in self.agent_tools.values()
                    for tool in tools["assigned_tools"]
                    if tool.rarity == ToolRarity.LEGENDARY
                )
            },
            "agent_rankings": self.get_agent_tool_ranking(),
            "agent_tools": {
                agent_id: {
                    "agent_name": tools["profile"].name,
                    "tier": tools["profile"].tier,
                    "domain": tools["profile"].domain,
                    "price": tools["profile"].price,
                    "performance_score": tools["performance_score"],
                    "tool_count": len(tools["assigned_tools"]),
                    "total_power_cost": tools["total_power_cost"],
                    "tools": [
                        {
                            "id": tool.id,
                            "name": tool.name,
                            "category": tool.category.value,
                            "rarity": tool.rarity.value,
                            "performance_multiplier": tool.performance_multiplier,
                            "power_cost": tool.power_cost,
                            "capabilities": tool.capabilities
                        } for tool in tools["assigned_tools"]
                    ],
                    "usage_stats": self.tool_usage_stats.get(agent_id, {}),
                    "domain_bonus_tools": [
                        tool.id for tool in tools.get("domain_bonus_tools", [])
                    ]
                } for agent_id, tools in self.agent_tools.items()
            },
            "tool_usage_summary": self._get_tool_usage_summary(),
            "optimization_recommendations": self._generate_optimization_recommendations()
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Agent tools report exported to {output_path}")
    
    def _get_tool_usage_summary(self) -> Dict:
        """도구 사용 요약"""
        all_usage = {}
        
        for agent_id, tools_stats in self.tool_usage_stats.items():
            for tool_id, stats in tools_stats.items():
                if tool_id not in all_usage:
                    all_usage[tool_id] = {
                        "total_uses": 0,
                        "total_successes": 0,
                        "total_time": 0.0,
                        "used_by_agents": []
                    }
                
                all_usage[tool_id]["total_uses"] += stats["uses"]
                all_usage[tool_id]["total_successes"] += stats["successes"]
                all_usage[tool_id]["total_time"] += stats["total_time"]
                all_usage[tool_id]["used_by_agents"].append(agent_id)
        
        # 성공률 계산
        for tool_id, data in all_usage.items():
            if data["total_uses"] > 0:
                data["success_rate"] = data["total_successes"] / data["total_uses"]
                data["avg_time"] = data["total_time"] / data["total_uses"]
            else:
                data["success_rate"] = 0.0
                data["avg_time"] = 0.0
        
        return all_usage
    
    def _generate_optimization_recommendations(self) -> List[Dict]:
        """최적화 추천 생성"""
        recommendations = []
        
        # 사용도 낮은 도구 식별
        tool_usage = self._get_tool_usage_summary()
        underutilized = [
            tool_id for tool_id, data in tool_usage.items()
            if data["total_uses"] < 10 and data["success_rate"] < 0.7
        ]
        
        for tool_id in underutilized:
            recommendations.append({
                "type": "underutilized_tool",
                "tool_id": tool_id,
                "recommendation": "Consider tool improvement or better task assignment",
                "current_usage": tool_usage[tool_id]["total_uses"],
                "success_rate": tool_usage[tool_id]["success_rate"]
            })
        
        # 과도하게 사용되는 도구 식별
        overutilized = [
            tool_id for tool_id, data in tool_usage.items()
            if data["total_uses"] > 100 and data["success_rate"] < 0.5
        ]
        
        for tool_id in overutilized:
            recommendations.append({
                "type": "overutilized_tool",
                "tool_id": tool_id,
                "recommendation": "Consider tool upgrade or load balancing",
                "current_usage": tool_usage[tool_id]["total_uses"],
                "success_rate": tool_usage[tool_id]["success_rate"]
            })
        
        return recommendations


# 전역 인스턴스
agent_tool_manager = AgentToolManager()
