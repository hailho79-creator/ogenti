"""
Tool Evolution and Progressive Unlocking System
도구 진화 및 성능 기반 점진적 잠금 해제 시스템
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
import json
import time
import random
from loguru import logger

from core.tier_tools import tier_tools_system, SpecializedTool, ToolRarity, ToolCategory


class PerformanceOptimization(Enum):
    """성능 최적화 유형"""
    USAGE_EFFICIENCY = "usage_efficiency"
    ACCURACY_IMPROVEMENT = "accuracy_improvement"
    SPEED_ENHANCEMENT = "speed_enhancement"
    RELIABILITY_BOOST = "reliability_boost"
    CAPABILITY_EXPANSION = "capability_expansion"


class CollaborationSynergy(Enum):
    """협업 시너지 유형"""
    KNOWLEDGE_SHARING = "knowledge_sharing"
    SKILL_COMPLEMENT = "skill_complement"
    RESOURCE_POOLING = "resource_pooling"
    COORDINATED_EXECUTION = "coordinated_execution"
    CROSS_DOMAIN_LEARNING = "cross_domain_learning"


class EvolutionTrigger(Enum):
    """진화 트리거 유형"""
    USAGE_MASTERY = "usage_mastery"
    PERFORMANCE_EXCELLENCE = "performance_excellence"
    COMBO_ACTIVATION = "combo_activation"
    MILESTONE_REACHED = "milestone_reached"


@dataclass
class EvolutionPath:
    """진화 경로 정의"""
    tool_id: str
    current_level: int
    max_level: int
    evolution_cost: int
    requirements: List[str]
    unlocked_abilities: List[str]
    next_evolution: Optional[str]


@dataclass
class ToolCombo:
    """도구 콤보 정의"""
    combo_id: str
    name: str
    required_tools: List[str]
    effect: str
    power_multiplier: float
    unlock_cost: int
    description: str


@dataclass
class ToolOptimization:
    """도구 최적화 정의"""
    tool_id: str
    optimization_type: PerformanceOptimization
    performance_gain: float
    resource_efficiency: float
    reliability_improvement: float
    new_capabilities: List[str]
    adaptation_history: List[str]


@dataclass
class CollaborativeProject:
    """협업 프로젝트 정의"""
    project_id: str
    name: str
    participating_agents: List[str]
    required_tools: List[str]
    synergy_type: CollaborationSynergy
    performance_multiplier: float
    completion_criteria: List[str]
    resource_allocation: Dict[str, float]


class ToolEvolutionSystem:
    """도구 최적화 및 진화 시스템"""
    
    def __init__(self):
        self.evolution_paths = self._initialize_evolution_paths()
        self.tool_combos = self._initialize_tool_combos()
        self.agent_evolutions: Dict[str, Any] = {}
        self.mastery_levels: Dict[str, Dict] = {}
        self.unlock_progress: Dict[str, Dict] = {}
        self.performance_improvements: Dict = {}
        self.agent_optimizations: Dict = {}
        self.collaboration_projects: Dict = {}
        
    def _initialize_evolution_paths(self) -> Dict[str, EvolutionPath]:
        """진화 경로 초기화"""
        return {
            "text_processor": EvolutionPath(
                tool_id="text_processor", current_level=1, max_level=5,
                evolution_cost=100, requirements=["basic_mastery"],
                unlocked_abilities=["advanced_formatting", "multilingual_support"],
                next_evolution="text_processor_advanced"
            ),
            "data_analyzer": EvolutionPath(
                tool_id="data_analyzer", current_level=1, max_level=5,
                evolution_cost=200, requirements=["statistical_mastery"],
                unlocked_abilities=["predictive_analysis", "anomaly_detection"],
                next_evolution="data_analyzer_pro"
            ),
            "code_generator": EvolutionPath(
                tool_id="code_generator", current_level=1, max_level=5,
                evolution_cost=300, requirements=["coding_mastery"],
                unlocked_abilities=["ai_assisted_coding", "auto_optimization"],
                next_evolution="code_generator_pro"
            ),
            "ml_engine": EvolutionPath(
                tool_id="ml_engine", current_level=1, max_level=5,
                evolution_cost=500, requirements=["ml_mastery"],
                unlocked_abilities=["deep_learning", "neural_architecture"],
                next_evolution="ml_engine_advanced"
            ),
            "security_scanner": EvolutionPath(
                tool_id="security_scanner", current_level=1, max_level=4,
                evolution_cost=400, requirements=["security_mastery"],
                unlocked_abilities=["advanced_vuln_scan", "penetration_testing"],
                next_evolution="security_scanner_pro"
            ),
            "deployment_manager": EvolutionPath(
                tool_id="deployment_manager", current_level=1, max_level=4,
                evolution_cost=450, requirements=["devops_mastery"],
                unlocked_abilities=["canary_deploy", "auto_rollback"],
                next_evolution=None
            ),
        }
    
    def _initialize_tool_combos(self) -> Dict[str, ToolCombo]:
        """도구 콤보 초기화"""
        return {
            "analysis_fusion": ToolCombo(
                combo_id="analysis_fusion", name="분석 융합",
                required_tools=["data_analyzer", "ml_engine"],
                effect="고급 패턴 인식 및 예측 분석",
                power_multiplier=2.5, unlock_cost=150,
                description="데이터 분석과 머신러닝을 결합하여 예측 정확도 250% 향상"
            ),
            "creative_synthesis": ToolCombo(
                combo_id="creative_synthesis", name="창작적 종합",
                required_tools=["design_assistant", "creative_synthesizer"],
                effect="혁신적 아이디어 생성 및 디자인 최적화",
                power_multiplier=2.5, unlock_cost=200,
                description="디자인과 창작 도구를 결합하여 혁신적 솔루션 생성"
            ),
            "system_mastery": ToolCombo(
                combo_id="system_mastery", name="시스템 마스터리",
                required_tools=["system_architect", "ml_engine"],
                effect="지능형 시스템 설계 및 최적화",
                power_multiplier=2.8, unlock_cost=250,
                description="시스템 아키텍처와 머신러닝을 결합하여 지능형 시스템 생성"
            ),
            "devops_pipeline": ToolCombo(
                combo_id="devops_pipeline", name="DevOps 파이프라인",
                required_tools=["deployment_manager", "log_analyzer", "performance_monitor"],
                effect="완전 자동화 배포 및 모니터링",
                power_multiplier=3.0, unlock_cost=350,
                description="배포, 로그 분석, 성능 모니터링을 결합하여 자동화 파이프라인 구축"
            ),
            "security_fortress": ToolCombo(
                combo_id="security_fortress", name="보안 포트리스",
                required_tools=["security_scanner", "api_tester", "log_analyzer"],
                effect="종합 보안 감사 및 실시간 위협 탐지",
                power_multiplier=3.0, unlock_cost=400,
                description="보안 스캐너, API 테스터, 로그 분석을 결합하여 종합 보안 체계 구축"
            ),
            "automation_nexus": ToolCombo(
                combo_id="automation_nexus", name="자동화 넥서스",
                required_tools=["file_manager", "system_architect", "ml_engine"],
                effect="지능형 자동화 에이전트 생성",
                power_multiplier=2.2, unlock_cost=180,
                description="파일 관리, 시스템 아키텍처, 머신러닝을 결합한 자동화 시스템"
            ),
        }
    
    def check_evolution_trigger(self, agent_id: str, tool_id: str, 
                           trigger: EvolutionTrigger, data: Dict) -> bool:
        """진화 트리거 확인"""
        if tool_id not in self.evolution_paths:
            return False
        
        if trigger == EvolutionTrigger.USAGE_MASTERY:
            usage_data = data.get("usage_data", {})
            if usage_data.get("uses", 0) >= 50 and usage_data.get("success_rate", 0) >= 0.9:
                return self._unlock_evolution(agent_id, tool_id, "usage_mastery")
        
        elif trigger == EvolutionTrigger.PERFORMANCE_EXCELLENCE:
            performance_score = data.get("performance_score", 0)
            if performance_score >= 0.95:
                return self._unlock_evolution(agent_id, tool_id, "performance_excellence")
        
        elif trigger == EvolutionTrigger.COMBO_ACTIVATION:
            combo_achievements = data.get("combo_achievements", 0)
            if combo_achievements >= 5:
                return self._unlock_evolution(agent_id, tool_id, "combo_mastery")
        
        elif trigger == EvolutionTrigger.MILESTONE_REACHED:
            milestone_level = data.get("milestone_level", 0)
            if milestone_level >= 3:
                return self._unlock_evolution(agent_id, tool_id, "milestone_reached")
        
        return False
    
    def _unlock_evolution(self, agent_id: str, tool_id: str, reason: str) -> bool:
        """진화 잠금 해제"""
        if agent_id not in self.agent_evolutions:
            self.agent_evolutions[agent_id] = {}
        
        if tool_id not in self.agent_evolutions[agent_id]:
            self.agent_evolutions[agent_id][tool_id] = []
        
        evolution_path = self.evolution_paths[tool_id]
        evolution_cost = evolution_path.evolution_cost
        
        evolution_record = {
            "timestamp": time.time(),
            "reason": reason,
            "cost_paid": evolution_cost,
            "new_level": evolution_path.current_level + 1,
            "unlocked_abilities": evolution_path.unlocked_abilities
        }
        
        self.agent_evolutions[agent_id][tool_id].append(evolution_record)
        
        if evolution_path.current_level < evolution_path.max_level:
            evolution_path.current_level += 1
            
            if evolution_path.next_evolution:
                next_tool_id = evolution_path.next_evolution
                if next_tool_id in tier_tools_system.tools_registry:
                    self._unlock_new_tool(agent_id, next_tool_id, "evolution_progression")
            
            logger.info(f"Tool {tool_id} evolved to level {evolution_path.current_level} for agent {agent_id}")
            return True
        
        return False
    
    def _unlock_new_tool(self, agent_id: str, tool_id: str, reason: str):
        """새로운 도구 잠금 해제"""
        if agent_id not in self.unlock_progress:
            self.unlock_progress[agent_id] = {}
        
        self.unlock_progress[agent_id][tool_id] = {
            "timestamp": time.time(),
            "reason": reason,
            "tool_id": tool_id
        }
        
        logger.info(f"New tool {tool_id} unlocked for agent {agent_id}")
    
    def activate_combo(self, agent_id: str, combo_id: str, 
                    available_tools: List[str]) -> Dict:
        """도구 콤보 활성화"""
        if combo_id not in self.tool_combos:
            return {"success": False, "error": "Combo not found", "combo_id": combo_id}
        
        combo = self.tool_combos[combo_id]
        missing_tools = [t for t in combo.required_tools if t not in available_tools]
        
        if missing_tools:
            return {
                "success": False,
                "error": f"Missing required tools: {missing_tools}",
                "combo_id": combo_id,
                "missing_tools": missing_tools
            }
        
        combo_effect = {
            "combo_id": combo_id,
            "name": combo.name,
            "effect": combo.effect,
            "power_multiplier": combo.power_multiplier,
            "duration": 300,
            "activated_at": time.time()
        }
        
        if agent_id not in self.agent_evolutions:
            self.agent_evolutions[agent_id] = {}
        if "combo_achievements" not in self.agent_evolutions[agent_id]:
            self.agent_evolutions[agent_id]["combo_achievements"] = 0
        self.agent_evolutions[agent_id]["combo_achievements"] += 1
        
        return {
            "success": True,
            "combo_effect": combo_effect,
            "message": f"콤보 '{combo.name}' 활성화! {combo.effect}"
        }
    
    def calculate_evolution_progress(self, agent_id: str, tool_id: str) -> Dict:
        """진화 진행률 계산"""
        if tool_id not in self.evolution_paths:
            return {"progress": 0.0, "current_level": 0, "max_level": 0}
        
        path = self.evolution_paths[tool_id]
        progress = path.current_level / path.max_level if path.max_level > 0 else 0.0
        
        return {
            "progress": progress,
            "current_level": path.current_level,
            "max_level": path.max_level,
            "next_evolution": path.next_evolution,
            "unlocked_abilities": path.unlocked_abilities,
            "evolution_cost": path.evolution_cost * (path.current_level + 1)
        }
    
    def get_available_combos(self, agent_id: str, available_tools: List[str]) -> List[Dict]:
        """사용 가능한 콤보 가져오기"""
        available = []
        for combo_id, combo in self.tool_combos.items():
            missing = [t for t in combo.required_tools if t not in available_tools]
            if not missing:
                available.append({
                    "combo_id": combo_id,
                    "name": combo.name,
                    "description": combo.description,
                    "effect": combo.effect,
                    "power_multiplier": combo.power_multiplier,
                    "unlock_cost": combo.unlock_cost,
                    "required_tools": combo.required_tools
                })
        return available
    
    def master_tool(self, agent_id: str, tool_id: str, mastery_data: Dict) -> Dict:
        """도구 마스터리"""
        if agent_id not in self.mastery_levels:
            self.mastery_levels[agent_id] = {}
        
        if tool_id not in self.mastery_levels[agent_id]:
            self.mastery_levels[agent_id][tool_id] = {
                "level": 1, "experience": 0, "achievements": []
            }
        
        mastery = self.mastery_levels[agent_id][tool_id]
        mastery["experience"] += mastery_data.get("experience_gained", 10)
        
        new_level = int(mastery["experience"] / 100) + 1
        if new_level > mastery["level"]:
            mastery["level"] = new_level
            mastery["achievements"].append(f"Level {new_level} reached")
            rewards = self._calculate_level_rewards(tool_id, new_level)
            mastery["achievements"].extend(rewards)
            return {"success": True, "level_up": True, "new_level": new_level, "rewards": rewards, "mastery": mastery}
        
        return {"success": True, "level_up": False, "current_level": mastery["level"], "experience": mastery["experience"], "mastery": mastery}
    
    def _calculate_level_rewards(self, tool_id: str, level: int) -> List[str]:
        """레벨업 보상 계산"""
        rewards = []
        if level == 2: rewards.append("Efficiency +10%")
        elif level == 3: rewards.append("Power Cost -20%")
        elif level == 4: rewards.append("Cooldown -30%")
        elif level == 5: rewards.append("Ultimate Mastery Achieved")
        
        tool_rewards = {
            "data_analyzer": (3, "Predictive Analysis Unlocked"),
            "code_generator": (4, "AI Code Generation Unlocked"),
            "security_scanner": (3, "Advanced Vulnerability Scanning Unlocked"),
            "deployment_manager": (3, "Zero-Downtime Deployment Unlocked"),
        }
        if tool_id in tool_rewards:
            req_level, reward = tool_rewards[tool_id]
            if level >= req_level:
                rewards.append(reward)
        return rewards
    
    def get_evolution_tree(self, agent_id: str) -> Dict:
        """에이전트의 진화 트리"""
        return {
            "agent_id": agent_id,
            "evolution_progress": {tid: self.calculate_evolution_progress(agent_id, tid) for tid in self.evolution_paths},
            "mastery_levels": self.mastery_levels.get(agent_id, {}),
            "unlocked_tools": list(self.unlock_progress.get(agent_id, {}).keys()),
            "total_evolution_points": self._calculate_evolution_points(agent_id)
        }
    
    def _calculate_evolution_points(self, agent_id: str) -> int:
        """진화 포인트 계산"""
        points = 0
        evolutions = self.agent_evolutions.get(agent_id, {})
        for key, value in evolutions.items():
            if isinstance(value, list): points += len(value) * 50
            elif isinstance(value, int): points += value * 100
        for mastery in self.mastery_levels.get(agent_id, {}).values():
            if isinstance(mastery, dict): points += mastery.get("experience", 0)
        return points
    
    def emergency_unlock(self, agent_id: str, situation: str) -> Dict:
        """긴급 상황 도구 잠금 해제"""
        emergency_situations = {
            "system_failure": ["system_architect", "ml_engine"],
            "data_crisis": ["data_analyzer", "log_analyzer"],
            "security_breach": ["security_scanner", "api_tester"],
            "deployment_failure": ["deployment_manager", "performance_monitor"]
        }
        
        if situation not in emergency_situations:
            return {"success": False, "error": "Unknown emergency situation", "situation": situation}
        
        unlocked = []
        for tool_id in emergency_situations[situation]:
            self._unlock_new_tool(agent_id, tool_id, f"emergency_{situation}")
            unlocked.append(tool_id)
        
        return {"success": True, "situation": situation, "unlocked_tools": unlocked, "duration": 600, "message": f"긴급 '{situation}' 도구 잠금 해제 완료"}
    
    def export_evolution_data(self, output_path: str):
        """진화 데이터 내보내기"""
        export_data = {
            "evolution_paths": {
                tid: {"current_level": p.current_level, "max_level": p.max_level, "evolution_cost": p.evolution_cost,
                       "requirements": p.requirements, "unlocked_abilities": p.unlocked_abilities, "next_evolution": p.next_evolution}
                for tid, p in self.evolution_paths.items()
            },
            "tool_combos": {
                cid: {"name": c.name, "required_tools": c.required_tools, "effect": c.effect,
                       "power_multiplier": c.power_multiplier, "unlock_cost": c.unlock_cost, "description": c.description}
                for cid, c in self.tool_combos.items()
            },
            "agent_evolutions": self.agent_evolutions,
            "mastery_levels": self.mastery_levels,
            "unlock_progress": self.unlock_progress,
        }
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        logger.info(f"Evolution data exported to {output_path}")


# 전역 인스턴스
tool_evolution_system = ToolEvolutionSystem()
