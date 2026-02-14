"""
Tier-Based Specialized Tools System
각 티어별 전용 도구와 성능에 따른 도구 할당 시스템
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Any, Optional
from enum import Enum
import json


class ToolCategory(Enum):
    """도구 카테고리"""
    BASIC_AUTOMATION = "basic_automation"
    DATA_PROCESSING = "data_processing"
    COMMUNICATION = "communication"
    ANALYSIS = "analysis"
    CREATION = "creation"
    SYSTEM_CONTROL = "system_control"
    AI_INTELLIGENCE = "ai_intelligence"
    MONITORING = "monitoring"
    SECURITY = "security"


class ToolRarity(Enum):
    """도구 희귀성 등급"""
    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"


class ToolCapability(Enum):
    """도구 능력 등급"""
    ESSENTIAL = "essential"       # 필수 기능
    PROFESSIONAL = "professional"  # 전문가 수준
    ADVANCED = "advanced"        # 고급 기능
    EXPERT = "expert"           # 전문가 수준
    ENTERPRISE = "enterprise"     # 기업급 기능


@dataclass
class SpecializedTool:
    """전용 도구 정의"""
    id: str
    name: str
    category: ToolCategory
    capability: ToolCapability
    description: str
    capabilities: List[str]
    performance_multiplier: float
    intelligence_requirement: float
    tier_requirement: str
    resource_cost: int
    processing_time: float
    reliability_score: float
    rarity: ToolRarity = ToolRarity.COMMON
    power_cost: int = 10
    cooldown: float = 0.0
    max_uses_per_session: int = 100
    learning_adaptation: bool = False
    evolution_potential: float = 0.0
    specialization_bonus: Dict[str, float] = field(default_factory=dict)


class TierToolsSystem:
    """티어별 도구 시스템"""
    
    def __init__(self):
        self.tools_registry = self._initialize_tools()
        self.tier_tool_mapping = self._create_tier_mapping()
        self.agent_tool_assignments = {}
        self.tool_performance_cache = {}
        
    def _initialize_tools(self) -> Dict[str, SpecializedTool]:
        """모든 전용 도구 초기화"""
        tools = {}
        
        # ─── ESSENTIAL 도구 (모든 티어) ─────────────────────────────────
        
        tools["text_processor"] = SpecializedTool(
            id="text_processor", name="텍스트 프로세서", 
            category=ToolCategory.DATA_PROCESSING, capability=ToolCapability.ESSENTIAL,
            description="기본 텍스트 처리 및 포맷팅",
            capabilities=["format_text", "spell_check", "basic_grammar"],
            performance_multiplier=1.0, intelligence_requirement=0.1,
            tier_requirement="F", resource_cost=5, processing_time=2.0, reliability_score=0.95,
            rarity=ToolRarity.COMMON, power_cost=5, evolution_potential=0.1
        )
        
        tools["file_manager"] = SpecializedTool(
            id="file_manager", name="파일 관리자",
            category=ToolCategory.BASIC_AUTOMATION, capability=ToolCapability.ESSENTIAL,
            description="기본 파일 조작 및 관리",
            capabilities=["copy", "move", "delete", "rename", "create_folder"],
            performance_multiplier=1.0, intelligence_requirement=0.1,
            tier_requirement="F", resource_cost=3, processing_time=1.0, reliability_score=0.98,
            rarity=ToolRarity.COMMON, power_cost=3, evolution_potential=0.1
        )
        
        tools["web_browser"] = SpecializedTool(
            id="web_browser", name="웹 브라우저",
            category=ToolCategory.COMMUNICATION, capability=ToolCapability.ESSENTIAL,
            description="기본 웹 탐색 및 정보 검색",
            capabilities=["search", "navigate", "bookmark", "basic_form_fill"],
            performance_multiplier=1.0, intelligence_requirement=0.15,
            tier_requirement="F", resource_cost=8, processing_time=3.0, reliability_score=0.90,
            rarity=ToolRarity.COMMON, power_cost=8, evolution_potential=0.1
        )
        
        # ─── PROFESSIONAL 도구 (D+ 티어 이상) ──────────────────────────────
        
        tools["data_analyzer"] = SpecializedTool(
            id="data_analyzer", name="데이터 분석기",
            category=ToolCategory.ANALYSIS, capability=ToolCapability.PROFESSIONAL,
            description="중급 데이터 분석 및 시각화",
            capabilities=["statistical_analysis", "basic_ml", "data_visualization", "pattern_recognition"],
            performance_multiplier=1.8, intelligence_requirement=0.4,
            tier_requirement="D", resource_cost=15, processing_time=8.0, reliability_score=0.85,
            rarity=ToolRarity.UNCOMMON, power_cost=15, evolution_potential=0.2,
            specialization_bonus={"data_analysis": 0.3, "pattern_recognition": 0.2}
        )
        
        tools["code_generator"] = SpecializedTool(
            id="code_generator", name="코드 생성기",
            category=ToolCategory.CREATION, capability=ToolCapability.PROFESSIONAL,
            description="중급 코드 생성 및 최적화",
            capabilities=["generate_code", "optimize", "debug_assist", "syntax_check"],
            performance_multiplier=1.9, intelligence_requirement=0.45,
            tier_requirement="D", resource_cost=20, processing_time=10.0, reliability_score=0.88,
            rarity=ToolRarity.UNCOMMON, power_cost=20, evolution_potential=0.2,
            specialization_bonus={"coding": 0.4, "optimization": 0.3}
        )
        
        tools["design_assistant"] = SpecializedTool(
            id="design_assistant", name="디자인 어시스턴트",
            category=ToolCategory.CREATION, capability=ToolCapability.PROFESSIONAL,
            description="중급 디자인 보조 및 레이아웃 생성",
            capabilities=["layout_generation", "color_harmony", "typography", "ui_components"],
            performance_multiplier=1.7, intelligence_requirement=0.4,
            tier_requirement="D", resource_cost=18, processing_time=12.0, reliability_score=0.87,
            rarity=ToolRarity.UNCOMMON, power_cost=18, evolution_potential=0.15,
            specialization_bonus={"design": 0.35, "ux_optimization": 0.25}
        )
        
        # ─── ADVANCED 도구 (B+ 티어 이상) ─────────────────────────────────
        
        tools["ml_engine"] = SpecializedTool(
            id="ml_engine", name="머신러닝 엔진",
            category=ToolCategory.AI_INTELLIGENCE, capability=ToolCapability.ADVANCED,
            description="고급 머신러닝 및 딥러닝",
            capabilities=["deep_learning", "neural_networks", "model_training", "prediction"],
            performance_multiplier=2.8, intelligence_requirement=0.7,
            tier_requirement="B", resource_cost=35, processing_time=25.0, reliability_score=0.92,
            rarity=ToolRarity.RARE, power_cost=35, evolution_potential=0.3,
            specialization_bonus={"ml": 0.5, "prediction_accuracy": 0.4}
        )
        
        tools["system_architect"] = SpecializedTool(
            id="system_architect", name="시스템 아키텍트",
            category=ToolCategory.SYSTEM_CONTROL, capability=ToolCapability.ADVANCED,
            description="고급 시스템 설계 및 아키텍처",
            capabilities=["microservices", "scalability_design", "security_architecture", "performance_optimization"],
            performance_multiplier=2.5, intelligence_requirement=0.75,
            tier_requirement="B", resource_cost=40, processing_time=30.0, reliability_score=0.94,
            rarity=ToolRarity.RARE, power_cost=40, evolution_potential=0.3,
            specialization_bonus={"architecture": 0.6, "scalability": 0.5}
        )
        
        tools["creative_synthesizer"] = SpecializedTool(
            id="creative_synthesizer", name="크리에이티브 신세사이저",
            category=ToolCategory.CREATION, capability=ToolCapability.ADVANCED,
            description="창의적 아이디어 생성 및 혁신적 솔루션",
            capabilities=["idea_generation", "concept_blending", "innovative_solutions", "design_thinking"],
            performance_multiplier=2.3, intelligence_requirement=0.8,
            tier_requirement="B", resource_cost=45, processing_time=35.0, reliability_score=0.89,
            rarity=ToolRarity.RARE, power_cost=45, evolution_potential=0.25,
            specialization_bonus={"creativity": 0.7, "innovation": 0.6}
        )
        
        # ─── EXPERT 도구 (A+ 티어 이상) ──────────────────────────────────
        
        tools["api_tester"] = SpecializedTool(
            id="api_tester", name="API 테스터",
            category=ToolCategory.MONITORING, capability=ToolCapability.EXPERT,
            description="REST/GraphQL API 테스트 및 성능 측정",
            capabilities=["endpoint_testing", "load_testing", "response_validation", "api_documentation"],
            performance_multiplier=3.5, intelligence_requirement=0.8,
            tier_requirement="A", resource_cost=60, processing_time=30.0, reliability_score=0.96,
            rarity=ToolRarity.EPIC, power_cost=60, evolution_potential=0.3,
            specialization_bonus={"api": 0.7, "testing": 0.6}
        )
        
        tools["security_scanner"] = SpecializedTool(
            id="security_scanner", name="보안 스캐너",
            category=ToolCategory.SECURITY, capability=ToolCapability.EXPERT,
            description="코드 취약점 분석 및 보안 감사",
            capabilities=["vulnerability_scan", "dependency_audit", "code_analysis", "security_report"],
            performance_multiplier=3.8, intelligence_requirement=0.85,
            tier_requirement="A", resource_cost=70, processing_time=45.0, reliability_score=0.95,
            rarity=ToolRarity.EPIC, power_cost=70, evolution_potential=0.3,
            specialization_bonus={"security": 0.8, "audit": 0.7}
        )
        
        tools["performance_monitor"] = SpecializedTool(
            id="performance_monitor", name="성능 모니터",
            category=ToolCategory.MONITORING, capability=ToolCapability.EXPERT,
            description="애플리케이션 성능 모니터링 및 병목 분석",
            capabilities=["cpu_profiling", "memory_analysis", "bottleneck_detection", "optimization_suggestion"],
            performance_multiplier=3.5, intelligence_requirement=0.85,
            tier_requirement="A", resource_cost=65, processing_time=40.0, reliability_score=0.94,
            rarity=ToolRarity.EPIC, power_cost=65, evolution_potential=0.25,
            specialization_bonus={"performance": 0.7, "optimization": 0.6}
        )
        
        # ─── ENTERPRISE 도구 (S+ 티어) ─────────────────────────────────
        
        tools["log_analyzer"] = SpecializedTool(
            id="log_analyzer", name="로그 분석기",
            category=ToolCategory.MONITORING, capability=ToolCapability.EXPERT,
            description="대규모 로그 분석 및 이상 탐지",
            capabilities=["log_parsing", "anomaly_detection", "trend_analysis", "alert_generation"],
            performance_multiplier=4.0, intelligence_requirement=0.85,
            tier_requirement="S", resource_cost=80, processing_time=50.0, reliability_score=0.96,
            rarity=ToolRarity.LEGENDARY, power_cost=80, evolution_potential=0.4,
            specialization_bonus={"monitoring": 0.8, "analysis": 0.7, "diagnostics": 0.6}
        )
        
        tools["deployment_manager"] = SpecializedTool(
            id="deployment_manager", name="배포 관리자",
            category=ToolCategory.SYSTEM_CONTROL, capability=ToolCapability.EXPERT,
            description="CI/CD 파이프라인 관리 및 자동 배포",
            capabilities=["pipeline_management", "rollback", "blue_green_deploy", "health_check"],
            performance_multiplier=4.0, intelligence_requirement=0.85,
            tier_requirement="S", resource_cost=85, processing_time=60.0, reliability_score=0.95,
            rarity=ToolRarity.LEGENDARY, power_cost=85, evolution_potential=0.35,
            specialization_bonus={"deployment": 0.8, "devops": 0.7, "automation": 0.6}
        )
        
        return tools
    
    def _create_tier_mapping(self) -> Dict[str, List[str]]:
        """티어별 도구 매핑 생성"""
        return {
            "F": ["text_processor", "file_manager", "web_browser"],
            "E": ["text_processor", "file_manager", "web_browser", "data_analyzer"],
            "D": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant"],
            "C": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant"],
            "C+": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine"],
            "B": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine", "system_architect"],
            "B+": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine", "system_architect", "creative_synthesizer"],
            "A": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine", "system_architect", "creative_synthesizer"],
            "A+": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine", "system_architect", "creative_synthesizer", "api_tester", "security_scanner", "performance_monitor"],
            "S": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine", "system_architect", "creative_synthesizer", "api_tester", "security_scanner", "performance_monitor", "log_analyzer", "deployment_manager"],
            "S+": ["text_processor", "file_manager", "web_browser", "data_analyzer", "code_generator", "design_assistant", "ml_engine", "system_architect", "creative_synthesizer", "api_tester", "security_scanner", "performance_monitor", "log_analyzer", "deployment_manager"]
        }
    
    def assign_tools_to_agent(self, agent_id: str, agent_tier: str, 
                          performance_score: float = 0.5) -> List[SpecializedTool]:
        """에이전트에 티어와 성능에 따른 도구 할당"""
        
        # 기본 티어 도구 가져오기
        base_tools = self.tier_tool_mapping.get(agent_tier, [])
        
        # 성능에 따른 보너스 도구
        bonus_tools = []
        
        if performance_score > 0.8:  # 높은 성능
            if agent_tier in ["B", "B+"]:
                bonus_tools.append("creative_synthesizer")
            elif agent_tier in ["A", "A+"]:
                bonus_tools.extend(["api_tester", "security_scanner"])
            elif agent_tier == "S+":
                bonus_tools.append("deployment_manager")
        
        elif performance_score > 0.6:  # 중간 성능
            if agent_tier in ["C+", "B"]:
                bonus_tools.append("ml_engine")
            elif agent_tier in ["A", "A+"]:
                bonus_tools.append("performance_monitor")
        
        # 최종 도구 목록
        assigned_tool_ids = list(set(base_tools + bonus_tools))
        assigned_tools = [self.tools_registry[tool_id] for tool_id in assigned_tool_ids if tool_id in self.tools_registry]
        
        # 할당 기록
        self.agent_tool_assignments[agent_id] = {
            "tier": agent_tier,
            "performance_score": performance_score,
            "assigned_tools": assigned_tool_ids,
            "bonus_tools": bonus_tools,
            "timestamp": __import__("time").time()
        }
        
        return assigned_tools
    
    def get_tool_performance_multiplier(self, tool_id: str, agent_performance: float) -> float:
        """도구 성능 배수 계산"""
        if tool_id not in self.tools_registry:
            return 1.0
        
        tool = self.tools_registry[tool_id]
        base_multiplier = tool.performance_multiplier
        
        # 에이전트 성능에 따른 추가 배수
        performance_bonus = 1.0 + (agent_performance - 0.5) * 0.5
        
        return base_multiplier * performance_bonus
    
    def can_agent_use_tool(self, agent_id: str, tool_id: str) -> bool:
        """에이전트가 도구를 사용할 수 있는지 확인"""
        if tool_id not in self.tools_registry:
            return False
        
        tool = self.tools_registry[tool_id]
        
        # 티어 요구사항 확인
        if agent_id in self.agent_tool_assignments:
            agent_tier = self.agent_tool_assignments[agent_id]["tier"]
            tier_order = {"F": 0, "E": 1, "D": 2, "C": 3, "C+": 4, "B": 5, "B+": 6, "A": 7, "A+": 8, "S": 9, "S+": 10}
            
            agent_tier_level = tier_order.get(agent_tier, 0)
            required_tier_level = tier_order.get(tool.tier_requirement, 0)
            
            if agent_tier_level < required_tier_level:
                return False
        
        return True
    
    def evolve_tool(self, tool_id: str, usage_data: Dict) -> Optional[SpecializedTool]:
        """도구 진화"""
        if tool_id not in self.tools_registry:
            return None
        
        tool = self.tools_registry[tool_id]
        
        # 진화 잠재력이 있는 도구만 진화 가능
        if tool.evolution_potential <= 0:
            return None
        
        # 사용 데이터 기반 진화
        success_rate = usage_data.get("success_rate", 0.5)
        usage_count = usage_data.get("usage_count", 0)
        
        if success_rate > 0.8 and usage_count > 10:
            # 도구 성능 향상
            evolved_tool = SpecializedTool(
                id=tool.id + "_evolved",
                name=tool.name + " (진화)",
                category=tool.category,
                capability=tool.capability,
                description=tool.description + " - 성능 향상됨",
                capabilities=tool.capabilities + ["enhanced_performance"],
                performance_multiplier=tool.performance_multiplier * 1.2,
                intelligence_requirement=tool.intelligence_requirement * 0.9,
                tier_requirement=tool.tier_requirement,
                resource_cost=int(tool.resource_cost * 0.8),
                processing_time=tool.processing_time * 0.9,
                reliability_score=min(0.99, tool.reliability_score * 1.05),
                rarity=tool.rarity,
                power_cost=int(tool.power_cost * 0.8),
                cooldown=tool.cooldown * 0.9,
                max_uses_per_session=tool.max_uses_per_session + 5,
                learning_adaptation=True,
                evolution_potential=tool.evolution_potential * 0.5,
            )
            
            # 진화된 도구 저장
            self.tools_registry[evolved_tool.id] = evolved_tool
            
            return evolved_tool
        
        return None
    
    def get_tools_by_category(self, category: ToolCategory) -> List[SpecializedTool]:
        """카테고리별 도구 가져오기"""
        return [tool for tool in self.tools_registry.values() if tool.category == category]
    
    def get_tools_by_rarity(self, rarity: ToolRarity) -> List[SpecializedTool]:
        """희귀성별 도구 가져오기"""
        return [tool for tool in self.tools_registry.values() if tool.rarity == rarity]
    
    def get_agent_tool_summary(self, agent_id: str) -> Dict:
        """에이전트 도구 요약 정보"""
        if agent_id not in self.agent_tool_assignments:
            return {}
        
        assignment = self.agent_tool_assignments[agent_id]
        assigned_tools = [self.tools_registry[tool_id] for tool_id in assignment["assigned_tools"] if tool_id in self.tools_registry]
        
        total_power_cost = sum(tool.power_cost for tool in assigned_tools)
        categories = list(set(tool.category.value for tool in assigned_tools))
        
        return {
            "agent_id": agent_id,
            "tier": assignment["tier"],
            "performance_score": assignment["performance_score"],
            "total_tools": len(assigned_tools),
            "tool_categories": categories,
            "total_power_cost": total_power_cost,
            "average_performance_multiplier": sum(tool.performance_multiplier for tool in assigned_tools) / len(assigned_tools) if assigned_tools else 1.0,
            "has_learning_tools": any(tool.learning_adaptation for tool in assigned_tools),
            "has_evolution_tools": any(tool.evolution_potential > 0 for tool in assigned_tools),
            "assigned_tools": [
                {
                    "id": tool.id,
                    "name": tool.name,
                    "category": tool.category.value,
                    "rarity": tool.rarity.value,
                    "performance_multiplier": tool.performance_multiplier,
                    "power_cost": tool.power_cost
                } for tool in assigned_tools
            ]
        }
    
    def optimize_tool_assignment(self, agent_id: str, task_requirements: Dict) -> List[str]:
        """작업 요구사항에 따른 최적 도구 추천"""
        if agent_id not in self.agent_tool_assignments:
            return []
        
        assignment = self.agent_tool_assignments[agent_id]
        available_tools = assignment["assigned_tools"]
        
        # 작업 유형별 도구 필터링
        task_type = task_requirements.get("type", "general")
        complexity = task_requirements.get("complexity", 0.5)
        
        recommended_tools = []
        
        for tool_id in available_tools:
            if tool_id not in self.tools_registry:
                continue
                
            tool = self.tools_registry[tool_id]
            
            # 작업 유형 매칭
            if task_type == "analysis" and tool.category == ToolCategory.ANALYSIS:
                recommended_tools.append(tool_id)
            elif task_type == "creation" and tool.category == ToolCategory.CREATION:
                recommended_tools.append(tool_id)
            elif task_type == "automation" and tool.category == ToolCategory.BASIC_AUTOMATION:
                recommended_tools.append(tool_id)
            elif task_type == "ai" and tool.category == ToolCategory.AI_INTELLIGENCE:
                recommended_tools.append(tool_id)
            
            # 복잡도에 따른 성능 요구사항
            elif tool.performance_multiplier >= complexity * 2:
                recommended_tools.append(tool_id)
        
        return list(set(recommended_tools))
    
    def export_tool_registry(self, output_path: str):
        """도구 레지스트리 내보내기"""
        export_data = {
            "tools": {
                tool_id: {
                    "id": tool.id,
                    "name": tool.name,
                    "category": tool.category.value,
                    "rarity": tool.rarity.value,
                    "description": tool.description,
                    "capabilities": tool.capabilities,
                    "performance_multiplier": tool.performance_multiplier,
                    "intelligence_requirement": tool.intelligence_requirement,
                    "tier_requirement": tool.tier_requirement,
                    "power_cost": tool.power_cost,
                    "cooldown": tool.cooldown,
                    "max_uses_per_session": tool.max_uses_per_session,
                    "learning_adaptation": tool.learning_adaptation,
                    "evolution_potential": tool.evolution_potential
                } for tool_id, tool in self.tools_registry.items()
            },
            "tier_mappings": self.tier_tool_mapping,
            "agent_assignments": self.agent_tool_assignments
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)


# 전역 인스턴스
tier_tools_system = TierToolsSystem()
