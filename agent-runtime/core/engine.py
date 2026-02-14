"""
Execution Engine - Orchestrates agent execution with LLM and OS control.

v3 — "Look-Act-Verify" Architecture
====================================
Core principle: NEVER proceed to the next step without verifying the current
step actually worked by re-examining the screen.

Key improvements over v2:
- Mandatory post-action screenshot verification
- Pre-action state assertion (e.g., is input field focused before typing?)
- Visual grounding: LLM must describe what it SEES before acting
- Coordinate grid overlay for more accurate click targeting
- Smart wait: waits for UI to settle after actions
- Failure-aware: detects when actions didn't change the screen
- Progressive retry with alternative strategies
"""

import asyncio
import os
import time
import json
import base64
from typing import Optional
from loguru import logger
import httpx

from core.os_controller import OSController
from core.screenshot import ScreenshotCapture
from core.llm_client import LLMClient, create_llm_client
from core.plugin_loader import PluginLoader
from core.agent_intelligence import (
    ScreenStateClassifier, ScreenState, ScreenAnalysis,
    AutoActionResolver, ActionValidator, StuckDetector,
    TaskProgressTracker, TaskPhase,
    ContextAccumulator,
    SmartPromptBuilder,
)

try:
    from core.agent_registry import (
        get_agent_profile, get_agent_tier_config, get_agent_allowed_actions,
        get_agent_tools, get_agent_engine_flags, AgentProfile,
    )
    HAS_REGISTRY = True
except ImportError:
    HAS_REGISTRY = False

try:
    from core.tier_config import get_tier_config, TierConfig
    HAS_TIER = True
except ImportError:
    HAS_TIER = False

try:
    from core.collaboration_engine import CollaborationBus, CollaborativeSession
    HAS_COLLAB = True
except ImportError:
    HAS_COLLAB = False

try:
    from core.vision_engine import VisionEngine
    HAS_VISION = True
except ImportError:
    HAS_VISION = False

try:
    from core.som_engine import SoMEngine, SoMResult
    HAS_SOM = True
except ImportError:
    HAS_SOM = False
    SoMEngine = None
    SoMResult = None

try:
    from core.semantic_som_engine import SemanticSoMEngine, SemanticSoMConfig
    HAS_SEMANTIC_SOM = True
except ImportError:
    HAS_SEMANTIC_SOM = False
    SemanticSoMEngine = None
    SemanticSoMConfig = None

# Runtime secret must match the backend's AGENT_RUNTIME_SECRET (or its default)
RUNTIME_SECRET = os.getenv("AGENT_RUNTIME_SECRET", "agent-runtime-secret")


# ═══════════════════════════════════════════════════════════════════════
# TASK INTELLIGENCE SYSTEM
# ═══════════════════════════════════════════════════════════════════════
# Analyzes user prompts to determine task type and provides concrete
# step-by-step strategies with Windows-specific app knowledge.
# This is the BRAIN — it translates vague human instructions into
# concrete, actionable OS-level procedures.
# ═══════════════════════════════════════════════════════════════════════

import re as _re
from enum import Enum as _Enum


class TaskType(str, _Enum):
    """Classification of user tasks for strategy selection."""
    RESEARCH = "research"
    CODING = "coding"
    WRITING = "writing"
    DESIGN = "design"
    AUTOMATION = "automation"
    DATA_ANALYSIS = "data_analysis"
    BROWSING = "browsing"
    FILE_MANAGEMENT = "file_management"
    GENERAL = "general"


class TaskAnalyzer:
    """
    Analyzes user prompts to determine task type and provide intelligent
    guidance for how to accomplish the task on a Windows computer.
    
    This bridges the gap between "research about OpenAI" and the actual
    sequence of OS actions needed: open Chrome → search Google → read pages → 
    open Notepad → write report → save.
    """
    
    # Keyword detection patterns — weighted scoring
    _PATTERNS = {
        TaskType.RESEARCH: {
            "strong": [  # 5 points each
                "research about", "research on", "write a report", "write report",
                "search for information", "find information about", "investigate",
                "look up information", "study about", "compile research",
                "리서치", "조사해", "검색해서", "보고서 작성", "알아봐",
            ],
            "medium": [  # 3 points each
                "research", "report", "search", "find out", "investigate",
                "explore", "discover", "summarize", "analyze", "study",
                "wikipedia", "google", "article", "source", "reference",
                "검색", "조사", "보고서", "리포트", "찾아",
            ],
            "weak": [  # 1 point each
                "learn", "information", "topic", "about", "what is", "who is",
            ],
        },
        TaskType.CODING: {
            "strong": [
                "write code", "write a program", "create a script", "build an app",
                "fix the bug", "debug this", "implement", "코딩해", "프로그래밍",
                "코드 작성", "개발해",
            ],
            "medium": [
                "code", "program", "script", "function", "class", "api",
                "python", "javascript", "typescript", "react", "node",
                "compile", "debug", "refactor", "test", "deploy",
                "코딩", "코드", "프로그래밍", "개발",
            ],
            "weak": ["fix", "create", "build", "make"],
        },
        TaskType.WRITING: {
            "strong": [
                "write a document", "write an essay", "compose", "draft a letter",
                "write an email", "문서 작성", "글쓰기", "이메일 작성",
            ],
            "medium": [
                "document", "essay", "article", "blog", "letter", "email",
                "memo", "manuscript", "작성", "글쓰기", "문서",
            ],
            "weak": ["write", "text", "content"],
        },
        TaskType.DESIGN: {
            "strong": [
                "design a", "create a mockup", "wireframe", "ui design",
                "디자인", "레이아웃 만들어",
            ],
            "medium": [
                "design", "layout", "mockup", "prototype", "figma",
                "photoshop", "illustrator", "logo", "banner", "icon",
                "디자인", "레이아웃",
            ],
            "weak": ["visual", "style", "color", "font"],
        },
        TaskType.BROWSING: {
            "strong": [
                "open website", "go to website", "visit the site",
                "navigate to", "웹사이트 열어", "사이트 가",
            ],
            "medium": [
                "browse", "website", "web page", "url", "download from",
                "웹사이트", "브라우저",
            ],
            "weak": ["open", "visit", "check"],
        },
        TaskType.FILE_MANAGEMENT: {
            "strong": [
                "organize files", "rename files", "move files", "copy files",
                "파일 정리", "파일 이동",
            ],
            "medium": [
                "file", "folder", "directory", "rename", "move",
                "copy", "delete", "compress", "extract", "zip",
                "파일", "폴더", "정리",
            ],
            "weak": ["organize", "clean"],
        },
        TaskType.DATA_ANALYSIS: {
            "strong": [
                "analyze data", "data analysis", "create a chart",
                "데이터 분석", "차트 만들어",
            ],
            "medium": [
                "data", "csv", "excel", "chart", "graph", "statistics",
                "correlation", "trend", "데이터", "엑셀", "차트",
            ],
            "weak": ["analyze", "numbers", "count"],
        },
        TaskType.AUTOMATION: {
            "strong": [
                "automate", "batch process", "schedule task",
                "자동화", "배치 처리",
            ],
            "medium": [
                "automation", "script", "cron", "scheduled", "batch",
                "자동화", "스크립트",
            ],
            "weak": ["auto", "repeat"],
        },
    }

    @classmethod
    def detect(cls, prompt: str) -> TaskType:
        """Detect the primary task type from the user's prompt."""
        prompt_lower = prompt.lower().strip()
        scores: dict[TaskType, int] = {t: 0 for t in TaskType}
        
        for task_type, patterns in cls._PATTERNS.items():
            for phrase in patterns.get("strong", []):
                if phrase in prompt_lower:
                    scores[task_type] += 5
            for phrase in patterns.get("medium", []):
                if phrase in prompt_lower:
                    scores[task_type] += 3
            for phrase in patterns.get("weak", []):
                if phrase in prompt_lower:
                    scores[task_type] += 1
        
        best = max(scores, key=scores.get)
        if scores[best] >= 3:
            return best
        return TaskType.GENERAL
    
    @classmethod
    def extract_search_query(cls, prompt: str) -> str:
        """Extract a clean search query from the prompt."""
        cleaned = prompt.strip()
        # Remove task instruction prefixes
        for prefix_pattern in [
            r"^research\s+about\s+", r"^research\s+on\s+", r"^search\s+for\s+",
            r"^find\s+information\s+(?:about|on)\s+", r"^look\s+up\s+",
            r"^write\s+(?:a\s+)?report\s+(?:about|on)\s+", r"^investigate\s+",
            r"^learn\s+about\s+", r"^tell\s+me\s+about\s+",
            r"^find\s+out\s+(?:about\s+)?", r"^explore\s+", r"^study\s+",
        ]:
            cleaned = _re.sub(prefix_pattern, "", cleaned, flags=_re.IGNORECASE)
        # Remove trailing actions
        for suffix_pattern in [
            r"\s+and\s+write\s+(?:a\s+)?report.*$",
            r"\s+and\s+summarize.*$", r"\s+and\s+compile.*$",
            r"\s+and\s+create.*$",
        ]:
            cleaned = _re.sub(suffix_pattern, "", cleaned, flags=_re.IGNORECASE)
        return cleaned.strip() or prompt.strip()
    
    @classmethod
    def get_recommended_apps(cls, task_type: TaskType) -> list[str]:
        """Get the recommended app launch sequence for a task type."""
        APP_MAP = {
            TaskType.RESEARCH: ["chrome", "notepad"],
            TaskType.CODING: ["code", "terminal"],
            TaskType.WRITING: ["notepad"],
            TaskType.DESIGN: ["chrome", "notepad"],
            TaskType.BROWSING: ["chrome"],
            TaskType.FILE_MANAGEMENT: ["explorer"],
            TaskType.DATA_ANALYSIS: ["excel", "terminal"],
            TaskType.AUTOMATION: ["terminal", "powershell"],
            TaskType.GENERAL: ["chrome", "notepad"],
        }
        return APP_MAP.get(task_type, ["chrome"])

    @classmethod
    def get_first_action_hint(cls, task_type: TaskType, search_query: str = "") -> str:
        """Get the concrete first action the agent should take."""
        if task_type == TaskType.RESEARCH:
            safe_query = search_query.replace(" ", "+")
            return (
                f"START HERE — Your first actions should be:\n"
                f"1. ACTION: open_app  PARAMS: {{\"name\": \"chrome\"}}\n"
                f"2. ACTION: wait      PARAMS: {{\"seconds\": 3}}\n"
                f"3. ACTION: hotkey    PARAMS: {{\"keys\": [\"ctrl\", \"l\"]}}\n"
                f"4. ACTION: type_text PARAMS: {{\"text\": \"https://www.google.com/search?q={safe_query}\"}}\n"
                f"5. ACTION: press_key PARAMS: {{\"key\": \"enter\"}}\n"
                f"Then read the search results and click on relevant links."
            )
        elif task_type == TaskType.CODING:
            return (
                "START HERE — Your first actions should be:\n"
                "1. ACTION: open_app  PARAMS: {\"name\": \"code\"}\n"
                "   (or use terminal: ACTION: run_command  PARAMS: {\"command\": \"...\"})\n"
                "2. Create or open your project files\n"
                "3. Write actual code — not placeholder stubs"
            )
        elif task_type == TaskType.WRITING:
            return (
                "START HERE — Your first actions should be:\n"
                "1. ACTION: open_app  PARAMS: {\"name\": \"notepad\"}\n"
                "2. ACTION: wait      PARAMS: {\"seconds\": 2}\n"
                "3. ACTION: type_text PARAMS: {\"text\": \"Your actual content here\"}\n"
                "   (Write REAL content, not just a title)"
            )
        elif task_type == TaskType.BROWSING:
            return (
                "START HERE:\n"
                "1. ACTION: open_app  PARAMS: {\"name\": \"chrome\"}\n"
                "2. ACTION: wait      PARAMS: {\"seconds\": 2}\n"
                "3. Use Ctrl+L to focus address bar, then navigate"
            )
        return "Examine the screen, decide which app you need, and open it."


# ─── Windows Application Intelligence ──────────────────────────────────

WINDOWS_APP_INTELLIGENCE = {
    "chrome": {"exe": "chrome", "title_hints": ["Chrome", "Google Chrome"], "fallback": "msedge"},
    "msedge": {"exe": "msedge", "title_hints": ["Edge", "Microsoft Edge"]},
    "firefox": {"exe": "firefox", "title_hints": ["Firefox", "Mozilla Firefox"]},
    "notepad": {"exe": "notepad", "title_hints": ["Notepad", "메모장", "Untitled"]},
    "code": {"exe": "code", "title_hints": ["Visual Studio Code"]},
    "terminal": {"exe": "wt", "title_hints": ["Terminal", "PowerShell"]},
    "cmd": {"exe": "cmd", "title_hints": ["Command Prompt"]},
    "powershell": {"exe": "powershell", "title_hints": ["PowerShell"]},
    "explorer": {"exe": "explorer", "title_hints": ["File Explorer", "탐색기"]},
    "word": {"exe": "winword", "title_hints": ["Word", "Microsoft Word"]},
    "excel": {"exe": "excel", "title_hints": ["Excel", "Microsoft Excel"]},
    "wordpad": {"exe": "wordpad", "title_hints": ["WordPad"]},
}


# ─── Task Strategy Templates ──────────────────────────────────────────
# Injected into system prompt so the LLM knows EXACTLY how to proceed.

TASK_STRATEGY_PROMPTS = {
    TaskType.RESEARCH: """
╔══════════════════════════════════════════════════════════════════════╗
║                 RESEARCH TASK MASTER STRATEGY                       ║
╚══════════════════════════════════════════════════════════════════════╝

You MUST follow this EXACT workflow for research tasks. No shortcuts. No skipping.
You are researching REAL information from the internet and compiling a REAL report.

═══ PHASE 1: OPEN WEB BROWSER (Steps 1-3) ═══

Step 1 — Launch Chrome:
  ACTION: open_app    PARAMS: {"name": "chrome"}
  ★ If Chrome is not installed, the system will auto-fallback to Edge.

Step 2 — Wait for browser to fully initialize:
  ACTION: wait        PARAMS: {"seconds": 3}

Step 3 — VERIFY browser is in foreground:
  Look at the screenshot. You should see:
  ✓ Chrome/Edge title bar at the top
  ✓ Address bar visible
  ✓ Tab bar showing "New Tab" or a page title
  If you see File Explorer instead → WRONG! Do: ACTION: open_app PARAMS: {"name": "msedge"}
  If you see the Ogenti window → Do: ACTION: hotkey PARAMS: {"keys": ["alt", "tab"]}

═══ PHASE 2: SEARCH GOOGLE (Steps 4-7) ═══

Step 4 — Focus the address bar:
  ACTION: hotkey      PARAMS: {"keys": ["ctrl", "l"]}
  This selects the entire address bar. Any text you type will replace it.

Step 5 — Type the Google search URL:
  ACTION: type_text   PARAMS: {"text": "https://www.google.com/search?q=YOUR+SEARCH+TERMS+HERE"}
  ★ Replace spaces with + signs in the search query.
  ★ Use specific search terms, not the entire task description.
  ★ For Korean queries, type the Korean text directly.

Step 6 — Press Enter to navigate:
  ACTION: press_key   PARAMS: {"key": "enter"}

Step 7 — Wait for search results to load:
  ACTION: wait        PARAMS: {"seconds": 3}

═══ PHASE 3: READ SEARCH RESULTS & GATHER DATA (Steps 8-15) ═══

Step 8 — Examine search results carefully:
  Look at the screenshot. Google shows:
  - Blue link titles (clickable) — these are your targets
  - Green URL text below each title
  - Gray description snippets
  - ⚠ Avoid "Ad" labeled results (these are advertisements)
  - ⚠ Avoid "People also ask" boxes initially

Step 9 — Click the FIRST relevant, NON-AD result:
  Use click_element with the blue link's [number], OR click its coordinates.
  ACTION: click_element   PARAMS: {"id": <number of blue link>}

Step 10 — Wait for page to load:
  ACTION: wait        PARAMS: {"seconds": 3}

Step 11 — Read the page content:
  Scroll down slowly to read: ACTION: scroll PARAMS: {"clicks": -3}
  Read each screenful carefully. Note KEY FACTS mentally:
  - Numbers, dates, statistics
  - Names of people, companies, products
  - Key claims and their sources
  When you find important info, tag it: FINDING: [the fact you discovered]

Step 12 — Go back to search results:
  ACTION: hotkey      PARAMS: {"keys": ["alt", "left"]}
  ACTION: wait        PARAMS: {"seconds": 2}

Step 13 — Click the SECOND relevant result:
  ACTION: click_element   PARAMS: {"id": <number of another blue link>}
  ACTION: wait        PARAMS: {"seconds": 3}

Step 14 — Read second source and collect findings:
  Scroll and read. Tag findings: FINDING: [fact from source 2]

Step 15 — Go back and optionally visit a THIRD source:
  ACTION: hotkey      PARAMS: {"keys": ["alt", "left"]}
  Repeat click → read → note findings for a third source.

═══ PHASE 4: COMPILE RESEARCH REPORT (Steps 16-21) ═══

Step 16 — Open Notepad:
  ACTION: open_app    PARAMS: {"name": "notepad"}
  ACTION: wait        PARAMS: {"seconds": 2}

Step 17 — Click inside the Notepad text area:
  ACTION: click       PARAMS: {"x": 400, "y": 400}
  (This ensures the text cursor is active in Notepad)

Step 18 — Type the FULL research report:
  ACTION: type_text   PARAMS: {"text": "YOUR COMPLETE REPORT WITH ALL FINDINGS"}
  
  ★★★ The report MUST contain:
  - A clear title
  - An introduction/overview section
  - Key findings organized by theme or source
  - Specific facts, numbers, dates you found
  - Source URLs you visited
  - A conclusion or summary
  - Minimum 500 characters of REAL content

Step 19 — Save the file:
  ACTION: hotkey      PARAMS: {"keys": ["ctrl", "s"]}
  ACTION: wait        PARAMS: {"seconds": 1}

Step 20 — Type filename in Save dialog:
  ACTION: type_text   PARAMS: {"text": "research_report.txt"}
  ACTION: press_key   PARAMS: {"key": "enter"}

Step 21 — Verify file was saved:
  Check the title bar — it should show the filename now.

═══ COMPLETION CHECKLIST (ALL must be TRUE) ═══
  ☑ Opened a web BROWSER (Chrome or Edge) — NOT File Explorer!
  ☑ Searched on Google with relevant terms
  ☑ Visited and read at least 2 different web pages
  ☑ Tagged at least 3 findings with FINDING: prefix
  ☑ Opened Notepad (or another text editor)
  ☑ Typed a report with REAL factual content (500+ characters)
  ☑ Saved the report file

Only say TASK_COMPLETE when ALL boxes above are checked.
""",
    TaskType.CODING: """
╔══════════════════════════════════════════════════════════════════════╗
║                  CODING TASK MASTER STRATEGY                        ║
╚══════════════════════════════════════════════════════════════════════╝

═══ PHASE 1: SETUP ENVIRONMENT ═══
  Open terminal: ACTION: open_app  PARAMS: {"name": "cmd"}
  Navigate to workspace: ACTION: run_command PARAMS: {"command": "cd %USERPROFILE%\\Desktop"}
  Create project folder: ACTION: run_command PARAMS: {"command": "mkdir project && cd project"}

═══ PHASE 2: WRITE CODE ═══
  Option A — Terminal (for scripts):
    ACTION: run_command  PARAMS: {"command": "echo import sys > main.py"}
    Use multi-line creation with PowerShell Set-Content or echo >>
  
  Option B — VS Code (for projects):
    ACTION: open_app     PARAMS: {"name": "code"}
    ACTION: hotkey       PARAMS: {"keys": ["ctrl", "n"]}  (new file)
    Click the editor area, then type your code
    ACTION: hotkey       PARAMS: {"keys": ["ctrl", "s"]}  (save)

═══ PHASE 3: TEST & DEBUG ═══
  Run code: ACTION: run_command  PARAMS: {"command": "python main.py"}
  If errors → read output → identify line → fix → re-run
  Iterate until code works correctly.

═══ PHASE 4: VERIFY ═══
  Read file: ACTION: run_command  PARAMS: {"command": "type main.py"}
  Run again to confirm: ACTION: run_command  PARAMS: {"command": "python main.py"}

CHECKLIST before TASK_COMPLETE:
  ☑ Created file(s) with REAL working code
  ☑ Ran the code at least once
  ☑ Fixed any errors that appeared
  ☑ Code produces correct output
""",
    TaskType.WRITING: """
╔══════════════════════════════════════════════════════════════════════╗
║                  WRITING TASK MASTER STRATEGY                       ║
╚══════════════════════════════════════════════════════════════════════╝

═══ PHASE 1: OPEN TEXT EDITOR ═══
  ACTION: open_app   PARAMS: {"name": "notepad"}
  ACTION: wait       PARAMS: {"seconds": 2}
  Click inside the text area to ensure cursor focus.

═══ PHASE 2: WRITE CONTENT ═══
  ACTION: type_text   PARAMS: {"text": "YOUR FULL DOCUMENT CONTENT"}
  
  ★ Write SUBSTANTIVE content — real paragraphs with information.
  ★ Include: title, introduction, body sections, conclusion.
  ★ Minimum 300 characters of real content.
  ★ Do NOT just type a title or placeholder.

═══ PHASE 3: SAVE ═══
  ACTION: hotkey      PARAMS: {"keys": ["ctrl", "s"]}
  If Save As dialog appears:
    ACTION: type_text   PARAMS: {"text": "document.txt"}
    ACTION: press_key   PARAMS: {"key": "enter"}

CHECKLIST before TASK_COMPLETE:
  ☑ Opened a text editor
  ☑ Typed real, substantive content (not just a title)
  ☑ Saved the file
""",
    TaskType.BROWSING: """
╔══════════════════════════════════════════════════════════════════════╗
║                 BROWSING TASK MASTER STRATEGY                       ║
╚══════════════════════════════════════════════════════════════════════╝

═══ PHASE 1: OPEN BROWSER ═══
  Step 1: ACTION: open_app   PARAMS: {"name": "chrome"}
  Step 2: ACTION: wait       PARAMS: {"seconds": 3}
  Step 3: VERIFY — check screenshot shows browser (NOT File Explorer!)
          If File Explorer → WRONG! Do: ACTION: open_app PARAMS: {"name": "msedge"}

═══ PHASE 2: NAVIGATE TO TARGET ═══
  Step 4: ACTION: hotkey     PARAMS: {"keys": ["ctrl", "l"]}   ← focus address bar (MANDATORY)
  Step 5: ACTION: type_text  PARAMS: {"text": "https://target-url.com"}
  Step 6: ACTION: press_key  PARAMS: {"key": "enter"}
  Step 7: ACTION: wait       PARAMS: {"seconds": 3}   ← wait for page load

═══ PHASE 3: INTERACT WITH PAGE ═══
  Step 8: Examine the loaded page. What do you see?
  • If it's a search engine → click relevant result links
  • If it's an article → scroll down to read content
  • If it's a form → click input fields and fill them
  • If there's a cookie popup → click Accept/OK to dismiss
  • If page is still loading → wait 3 more seconds

  Navigation shortcuts:
    Go back:    ACTION: hotkey  PARAMS: {"keys": ["alt", "left"]}
    New tab:    ACTION: hotkey  PARAMS: {"keys": ["ctrl", "t"]}
    Close tab:  ACTION: hotkey  PARAMS: {"keys": ["ctrl", "w"]}
    Scroll:     ACTION: scroll  PARAMS: {"clicks": -3}
    Find text:  ACTION: hotkey  PARAMS: {"keys": ["ctrl", "f"]}

═══ PHASE 4: EXTRACT INFORMATION ═══
  If you need to save information from the page:
  Step 9:  Select text → Ctrl+A or highlight with mouse
  Step 10: Copy → Ctrl+C
  Step 11: Open Notepad → ACTION: open_app PARAMS: {"name": "notepad"}
  Step 12: Paste → Ctrl+V
  Step 13: Save → Ctrl+S

CHECKLIST before TASK_COMPLETE:
  ☑ Opened a web BROWSER (Chrome or Edge)
  ☑ Navigated to the target URL
  ☑ Page loaded successfully
  ☑ Interacted with the page as required by the task
  ☑ Extracted or saved any requested information
""",
    TaskType.DESIGN: """
╔══════════════════════════════════════════════════════════════════════╗
║                  DESIGN TASK MASTER STRATEGY                        ║
╚══════════════════════════════════════════════════════════════════════╝

═══ PHASE 1: OPEN DESIGN TOOL ═══
  Option A — MS Paint (simple graphics):
    ACTION: open_app   PARAMS: {"name": "mspaint"}
    ACTION: wait       PARAMS: {"seconds": 2}
  Option B — Web-based tool (Figma, Canva):
    ACTION: open_app   PARAMS: {"name": "chrome"}
    ACTION: wait       PARAMS: {"seconds": 3}
    Navigate to the tool URL
  Option C — Code-based design (HTML/CSS):
    ACTION: open_app   PARAMS: {"name": "notepad"}
    Write HTML/CSS code for the design

═══ PHASE 2: CREATE THE DESIGN ═══
  • Use appropriate tools for shapes, colors, text
  • For Paint: select tools from toolbar, draw on canvas
  • For code-based: write clean HTML/CSS with proper styling
  • Regularly verify your progress by examining the screenshot

═══ PHASE 3: SAVE OUTPUT ═══
  ACTION: hotkey  PARAMS: {"keys": ["ctrl", "s"]}
  Name the file appropriately in the Save dialog

CHECKLIST before TASK_COMPLETE:
  ☑ Opened appropriate design tool
  ☑ Created actual visual content (not blank canvas)
  ☑ Design matches the requirements
  ☑ Saved the output file
""",
    TaskType.AUTOMATION: """
╔══════════════════════════════════════════════════════════════════════╗
║               AUTOMATION TASK MASTER STRATEGY                       ║
╚══════════════════════════════════════════════════════════════════════╝

═══ PHASE 1: ANALYZE THE TASK ═══
  Understand what needs to be automated:
  • File operations (rename, move, copy, delete)
  • Software installation/configuration
  • System settings changes
  • Repetitive actions

═══ PHASE 2: OPEN APPROPRIATE TOOL ═══
  For file operations:
    ACTION: open_app  PARAMS: {"name": "explorer"}
    Or: ACTION: open_app  PARAMS: {"name": "cmd"}
  For scripting:
    ACTION: open_app  PARAMS: {"name": "powershell"}
  For system settings:
    ACTION: open_app  PARAMS: {"name": "cmd"}
    ACTION: run_command PARAMS: {"command": "start ms-settings:"}

═══ PHASE 3: EXECUTE AUTOMATION ═══
  Use run_command for terminal operations:
    ACTION: run_command PARAMS: {"command": "your command here"}
  
  Common automation commands:
  • File rename:  ren "oldname.txt" "newname.txt"
  • File copy:    copy "source.txt" "dest.txt"
  • File move:    move "source.txt" "C:\\destination\\"
  • Create dir:   mkdir "new_folder"
  • List files:   dir /b
  • Find files:   dir /s /b "*.txt"

═══ PHASE 4: VERIFY RESULTS ═══
  Check that automation worked:
    ACTION: run_command PARAMS: {"command": "dir"}
  Verify file contents:
    ACTION: run_command PARAMS: {"command": "type filename.txt"}

CHECKLIST before TASK_COMPLETE:
  ☑ Identified what needs to be automated
  ☑ Executed the automation commands/actions
  ☑ Verified the results are correct
  ☑ No errors remaining
""",
    TaskType.DATA_ANALYSIS: """
╔══════════════════════════════════════════════════════════════════════╗
║             DATA ANALYSIS TASK MASTER STRATEGY                      ║
╚══════════════════════════════════════════════════════════════════════╝

═══ PHASE 1: OPEN DATA ═══
  For CSV/text data:
    ACTION: open_app  PARAMS: {"name": "cmd"}
    ACTION: run_command PARAMS: {"command": "type data.csv"}
  For Excel:
    ACTION: open_app  PARAMS: {"name": "excel"}
  For Python analysis:
    ACTION: open_app  PARAMS: {"name": "cmd"}
    Write and run Python scripts

═══ PHASE 2: EXPLORE DATA ═══
  • Examine data structure (columns, rows, types)
  • Look for patterns, outliers, missing values
  • Note key statistics (count, min, max, average)

═══ PHASE 3: ANALYZE ═══
  • Apply requested analysis methods
  • Create calculations, aggregations, filters
  • Generate visualizations if requested (Python matplotlib, Excel charts)

═══ PHASE 4: REPORT FINDINGS ═══
  ACTION: open_app  PARAMS: {"name": "notepad"}
  ACTION: wait      PARAMS: {"seconds": 2}
  ACTION: click     PARAMS: {"x": 400, "y": 400}
  ACTION: type_text PARAMS: {"text": "YOUR ANALYSIS REPORT WITH DATA FINDINGS"}
  ACTION: hotkey    PARAMS: {"keys": ["ctrl", "s"]}

CHECKLIST before TASK_COMPLETE:
  ☑ Loaded and examined the data
  ☑ Performed the requested analysis
  ☑ Compiled findings into a readable report
  ☑ Saved the report
""",
}
# Fill defaults
for _tt in TaskType:
    if _tt not in TASK_STRATEGY_PROMPTS:
        TASK_STRATEGY_PROMPTS[_tt] = ""


# ─── Browser Navigation Guide ──────────────────────────────────────────

BROWSER_GUIDE = """
━━━ WEB BROWSER NAVIGATION CHEATSHEET ━━━
Focus address bar:    ACTION: hotkey    PARAMS: {"keys": ["ctrl", "l"]}
Navigate to URL:      Type URL → press Enter
Search on Google:     Type "https://www.google.com/search?q=your+query" → Enter
Go back:             ACTION: hotkey    PARAMS: {"keys": ["alt", "left"]}
Go forward:          ACTION: hotkey    PARAMS: {"keys": ["alt", "right"]}
New tab:             ACTION: hotkey    PARAMS: {"keys": ["ctrl", "t"]}
Close tab:           ACTION: hotkey    PARAMS: {"keys": ["ctrl", "w"]}
Scroll down:         ACTION: scroll    PARAMS: {"clicks": -3}
Scroll up:           ACTION: scroll    PARAMS: {"clicks": 3}
Select all text:     ACTION: hotkey    PARAMS: {"keys": ["ctrl", "a"]}
Copy:                ACTION: hotkey    PARAMS: {"keys": ["ctrl", "c"]}
Find on page:        ACTION: hotkey    PARAMS: {"keys": ["ctrl", "f"]}
Refresh page:        ACTION: press_key PARAMS: {"key": "f5"}
"""

# ─── Completion Verification ──────────────────────────────────────────

COMPLETION_RULES = {
    TaskType.RESEARCH: {
        "min_actions": 6,
        "required_action_types": {"open_app"},
        "must_have_typed": True,
        "rejection": (
            "⚠️ TASK_COMPLETE REJECTED — You haven't done enough work for a research task.\n"
            "Required:\n"
            "  □ Open a web browser (open_app chrome)\n"
            "  □ Search for information online\n"
            "  □ Read at least 2 web pages\n"
            "  □ Write a report with REAL content in a text editor\n"
            "You must complete ALL of these before saying TASK_COMPLETE.\n"
            "NOW: Continue working. What's the next step?"
        ),
    },
    TaskType.CODING: {
        "min_actions": 4,
        "required_action_types": set(),
        "must_have_typed": True,
        "rejection": "⚠️ TASK_COMPLETE REJECTED — You must write actual code before completing.",
    },
    TaskType.WRITING: {
        "min_actions": 3,
        "required_action_types": set(),
        "must_have_typed": True,
        "rejection": "⚠️ TASK_COMPLETE REJECTED — You must type substantial content before completing.",
    },
}
for _tt2 in TaskType:
    if _tt2 not in COMPLETION_RULES:
        COMPLETION_RULES[_tt2] = {"min_actions": 1, "required_action_types": set(), "must_have_typed": False, "rejection": ""}


# ─── Ogenti Self-Detection ──────────────────────────────────────────
OGENTI_KEYWORDS = ["ogenti", "agent runtime", "execution session", "activity log", "dispatched to agent"]

def _is_ogenti_screen(som_description: str) -> bool:
    """Detect if the current screen shows Ogenti's own UI (not the target app)."""
    desc_lower = som_description.lower() if som_description else ""
    return any(kw in desc_lower for kw in OGENTI_KEYWORDS)


# ─── Coordinate Grid Overlay ───────────────────────────────────────────
def _generate_grid_description(width: int, height: int, cols: int = 12, rows: int = 8) -> str:
    """
    Generate a text description of screen grid zones so the LLM can reason
    about approximate positions even before identifying pixel coordinates.
    Also includes relative (0-1) coordinates for resolution independence.
    """
    cell_w = width // cols
    cell_h = height // rows
    lines = [f"Screen: {width}x{height}px. Grid ({cols}×{rows}):"]
    for r in range(rows):
        for c in range(cols):
            cx = c * cell_w + cell_w // 2
            cy = r * cell_h + cell_h // 2
            rel_x = round(cx / width, 3)
            rel_y = round(cy / height, 3)
            label = f"{chr(65+r)}{c+1}"  # A1, A2, ..., H12
            lines.append(f"  {label}: center=({cx},{cy}) rel=({rel_x},{rel_y})")
    return "\n".join(lines)


class ExecutionEngine:
    def __init__(
        self,
        backend_url: str,
        os_controller: OSController,
        screenshot: ScreenshotCapture,
        plugin_loader: PluginLoader,
    ):
        self.backend_url = backend_url
        self.os_controller = os_controller
        self.screenshot = screenshot
        self.plugin_loader = plugin_loader
        self._paused_sessions: set[str] = set()
        self._cancelled_sessions: set[str] = set()
        self._session_screenshot_interval_s: dict[str, float] = {}
        self._last_screenshot_sent_ts: dict[str, float] = {}
        self._session_metrics: dict[str, dict] = {}
        self._http_client = httpx.AsyncClient(timeout=30.0)
        # Vision engine for change detection
        self._vision = VisionEngine(quality=92, max_width=1920) if HAS_VISION else None
        # SoM engine for numbered element overlay
        self._som = SoMEngine(quality=92, max_width=1920) if HAS_SOM else None
        self._semantic_som = SemanticSoMEngine() if HAS_SEMANTIC_SOM else None

    def _metric_inc(self, session_id: str, key: str, delta: int = 1):
        metrics = self._session_metrics.setdefault(session_id, {})
        metrics[key] = int(metrics.get(key, 0) or 0) + int(delta)

    def _metric_set(self, session_id: str, key: str, value):
        metrics = self._session_metrics.setdefault(session_id, {})
        metrics[key] = value

    def record_action_result(self, session_id: str, action_type: str, result: dict):
        """Record OS action result for metrics (callable from plugin context)."""
        try:
            self._metric_inc(session_id, "actions_total", 1)
            success = result.get("success", False) if isinstance(result, dict) else True
            if not success:
                self._metric_inc(session_id, "actions_failed", 1)
            if action_type == "run_command" and isinstance(result, dict):
                rc = result.get("returncode")
                if rc is not None and int(rc) != 0:
                    self._metric_inc(session_id, "run_command_nonzero", 1)
        except Exception:
            pass

    @staticmethod
    def _semantic_som_config_from_runtime(config: dict) -> "SemanticSoMConfig | None":
        if not HAS_SEMANTIC_SOM or SemanticSoMConfig is None:
            return None
        enabled = bool(config.get("semanticSomEnabled", False))
        max_elements = int(config.get("semanticSomMaxElements", 40) or 40)
        cooldown_s = float(config.get("semanticSomCooldownS", 2.0) or 2.0)
        cache_ttl_s = float(config.get("semanticSomCacheTtlS", 15.0) or 15.0)
        return SemanticSoMConfig(
            enabled=enabled,
            max_elements=max(5, min(80, max_elements)),
            cooldown_s=max(0.0, cooldown_s),
            cache_ttl_s=max(0.0, cache_ttl_s),
        )

    @staticmethod
    def _llm_supports_vision(llm_config: dict) -> bool:
        provider = (llm_config.get("provider") or "").upper().strip()
        if provider in ("OPENAI", "ANTHROPIC", "GOOGLE"):
            return True
        if provider in ("MISTRAL", "LOCAL"):
            return False
        if provider == "CUSTOM":
            # Assume OpenAI-compatible unless caller explicitly disables.
            return bool(llm_config.get("vision", True))
        return False

    @staticmethod
    def _task_requires_vision(prompt: str) -> bool:
        try:
            detected = TaskAnalyzer.detect(prompt)
            return detected in (
                TaskType.RESEARCH,
                TaskType.BROWSING,
                TaskType.DESIGN,
                TaskType.WRITING,
                TaskType.AUTOMATION,
            )
        except Exception:
            # Conservative default: assume vision required for unknown prompts.
            return True

    async def callback(self, session_id: str, event_type: str, data: dict):
        """Send callback to backend."""
        try:
            url = f"{self.backend_url}/api/execution/callback"
            payload = {
                "sessionId": session_id,
                "type": event_type,
                **data,
            }
            resp = await self._http_client.post(
                url,
                json=payload,
                headers={"X-Runtime-Secret": RUNTIME_SECRET},
            )
            if resp.status_code != 200:
                logger.warning(f"Callback failed: {resp.status_code} - {resp.text}")
        except Exception as e:
            logger.error(f"Callback error: {e}")

    async def log(self, session_id: str, message: str, level: str = "INFO",
                  log_type: str = "SYSTEM", agent_id: Optional[str] = None):
        """Send log entry to backend."""
        await self.callback(session_id, "log", {
            "level": level,
            "logType": log_type,
            "message": message,
            "agentId": agent_id,
        })

    async def send_screenshot(self, session_id: str, force: bool = False):
        """Capture and send screenshot to backend."""
        try:
            interval_s = float(self._session_screenshot_interval_s.get(session_id, 0.0) or 0.0)
            if not force and interval_s > 0:
                last_ts = self._last_screenshot_sent_ts.get(session_id, 0.0)
                if time.time() - last_ts < interval_s:
                    return
            img_bytes = self.screenshot.capture()
            if img_bytes:
                b64 = base64.b64encode(img_bytes).decode("utf-8")
                await self.callback(session_id, "screenshot", {
                    "screenshot": f"data:image/jpeg;base64,{b64}",
                })
                self._last_screenshot_sent_ts[session_id] = time.time()
        except Exception as e:
            logger.error(f"Screenshot error: {e}")

    async def update_agent_status(self, session_id: str, agent_id: str, status: str):
        """Update agent status in backend."""
        await self.callback(session_id, "agent_status", {
            "agentId": agent_id,
            "status": status,
        })

    def pause_session(self, session_id: str):
        self._paused_sessions.add(session_id)

    def resume_session(self, session_id: str):
        self._paused_sessions.discard(session_id)

    def cancel_session(self, session_id: str):
        self._cancelled_sessions.add(session_id)

    def _is_paused(self, session_id: str) -> bool:
        return session_id in self._paused_sessions

    def _is_cancelled(self, session_id: str) -> bool:
        return session_id in self._cancelled_sessions

    # ─── Wait for UI to settle ──────────────────────────────────────────
    async def _wait_for_ui_settle(self, max_wait: float = 2.0):
        """Wait until the screen stops changing, up to max_wait seconds."""
        if not self._vision:
            await asyncio.sleep(0.5)
            return
        start = time.time()
        await asyncio.sleep(0.2)
        while time.time() - start < max_wait:
            diff = self._vision.detect_changes()
            if not diff.get("is_significant", True):
                return
            await asyncio.sleep(0.25)

    async def run_session(
        self,
        session_id: str,
        prompt: str,
        agents: list[dict],
        llm_config: dict,
        config: dict,
    ):
        """Main execution loop for a session.
        
        If multiple agents are selected and collaboration engine is available,
        runs in collaborative mode where agents communicate and work together
        on the same screen. Otherwise falls back to sequential execution.
        """
        start_time = time.time()
        
        try:
            await self.log(session_id, "Execution session started")
            await self.log(session_id, f"Prompt: {prompt}")
            await self.log(session_id, f"Agents: {len(agents)}")

            # Init metrics for this session
            self._session_metrics[session_id] = {
                "plugin_hit": 0,
                "plugin_miss": 0,
                "no_action_turns": 0,
                "element_resolution_fail": 0,
                "actions_total": 0,
                "actions_failed": 0,
                "run_command_nonzero": 0,
            }

            # Apply per-session screenshot throttling (ms -> seconds)
            try:
                interval_ms = config.get("screenshotInterval", 0) or 0
                self._session_screenshot_interval_s[session_id] = max(0.0, float(interval_ms) / 1000.0)
            except Exception:
                self._session_screenshot_interval_s[session_id] = 0.0

            # Capability gate: vision-required tasks must use a vision-capable provider/model
            require_vision = bool(config.get("requireVision", False)) or self._task_requires_vision(prompt)
            supports_vision = self._llm_supports_vision(llm_config)
            if require_vision and not supports_vision:
                msg = (
                    f"Vision capability required for this task, but provider='{llm_config.get('provider')}' "
                    f"model='{llm_config.get('model')}' does not support screenshots. "
                    f"Switch to a vision-capable provider/model."
                )
                await self.log(session_id, msg, "ERROR")
                await self.callback(session_id, "error", {"message": msg})
                return

            # Initialize LLM client
            llm = create_llm_client(llm_config)
            await self.log(session_id, f"LLM initialized: {llm_config.get('provider', 'unknown')} / {llm_config.get('model', 'unknown')}")

            # Send initial screenshot
            await self.send_screenshot(session_id, force=True)

            # ── COLLABORATIVE MODE: multiple agents work together ──
            use_collab = HAS_COLLAB and len(agents) > 1 and config.get("collaborative", True)
            
            if use_collab:
                await self.log(session_id, "═══ Collaborative mode activated ═══")
                collab_session = CollaborativeSession(
                    session_id=session_id,
                    engine=self,
                    llm=llm,
                )
                await collab_session.run_collaborative(prompt, agents, config)
            else:
                # ── SEQUENTIAL MODE: agents execute one by one ──
                max_time = config.get("maxExecutionTime", 300000) / 1000
                if max_time and max_time > 0:
                    try:
                        await asyncio.wait_for(
                            self._run_sequential(session_id, prompt, agents, llm, config),
                            timeout=max_time,
                        )
                    except asyncio.TimeoutError:
                        await self.log(session_id, "Sequential execution timeout reached", "WARN")
                else:
                    await self._run_sequential(session_id, prompt, agents, llm, config)

            # Complete
            elapsed = time.time() - start_time
            await self.log(session_id, f"Session completed in {elapsed:.1f}s")
            await self.send_screenshot(session_id, force=True)
            
            await self.callback(session_id, "complete", {
                "result": {
                    "duration": elapsed,
                    "agentsRun": len(agents),
                    "mode": "collaborative" if use_collab else "sequential",
                },
            })

        except asyncio.CancelledError:
            await self.log(session_id, "Session cancelled", "WARN")
            await self.callback(session_id, "error", {"message": "Session cancelled"})
        except Exception as e:
            logger.error(f"Session {session_id} failed: {e}")
            await self.log(session_id, f"Session error: {e}", "ERROR")
            await self.callback(session_id, "error", {"message": str(e)})
        finally:
            self._paused_sessions.discard(session_id)
            self._cancelled_sessions.discard(session_id)
            self._session_screenshot_interval_s.pop(session_id, None)
            self._last_screenshot_sent_ts.pop(session_id, None)

            # Emit metrics (best effort)
            try:
                metrics = self._session_metrics.get(session_id) or {}
                metrics = {**metrics, "duration_s": round(time.time() - start_time, 3)}
                await self.callback(session_id, "log", {
                    "level": "INFO",
                    "logType": "METRIC",
                    "message": "session_metrics",
                    "data": metrics,
                    "agentId": "system",
                })
            except Exception:
                pass
            self._session_metrics.pop(session_id, None)

    async def _run_sequential(
        self,
        session_id: str,
        prompt: str,
        agents: list[dict],
        llm: LLMClient,
        config: dict,
    ):
        """Legacy sequential execution: run each agent one by one."""
        for agent_data in agents:
                agent_id = agent_data.get("id", "unknown")
                agent_name = agent_data.get("name", "Unknown Agent")
                agent_slug = agent_data.get("slug", "")
                
                if self._is_cancelled(session_id):
                    await self.log(session_id, "Session cancelled by user", "WARN")
                    break

                await self.update_agent_status(session_id, agent_id, "RUNNING")
                await self.log(session_id, f"Starting agent: {agent_name}", agent_id=agent_id)

                try:
                    plugin = self.plugin_loader.get_plugin(agent_slug or agent_name.lower().replace(" ", "_"))
                    
                    if plugin:
                        self._metric_inc(session_id, "plugin_hit", 1)
                        await self.log(session_id, f"Plugin loaded: {plugin.name}", "DEBUG", "AGENT", agent_id)
                        await self._run_plugin_agent(
                            session_id, agent_id, agent_name,
                            plugin, prompt, llm, config
                        )
                    else:
                        self._metric_inc(session_id, "plugin_miss", 1)
                        await self.log(session_id, f"No specific plugin found, using generic agent", "DEBUG", "SYSTEM", agent_id)
                        await self._run_generic_agent(
                            session_id, agent_id, agent_name,
                            prompt, llm, agent_data, config
                        )
                    
                    await self.update_agent_status(session_id, agent_id, "COMPLETED")
                    await self.log(session_id, f"Agent completed: {agent_name}", "INFO", "AGENT", agent_id)

                except asyncio.CancelledError:
                    await self.update_agent_status(session_id, agent_id, "CANCELLED")
                    raise
                except Exception as e:
                    logger.error(f"Agent {agent_name} error: {e}")
                    await self.update_agent_status(session_id, agent_id, "FAILED")
                    await self.log(session_id, f"Agent failed: {e}", "ERROR", "AGENT", agent_id)

    async def _run_plugin_agent(
        self, session_id: str, agent_id: str, agent_name: str,
        plugin, prompt: str, llm: LLMClient, config: dict
    ):
        """Run a specific plugin agent with tier-aware context."""
        # Look up tier info for the plugin's agent
        agent_slug = getattr(plugin, 'slug', agent_name.lower().replace(" ", "_"))
        profile = get_agent_profile(agent_slug) if HAS_REGISTRY else None
        tier_config_obj = get_agent_tier_config(agent_slug) if HAS_REGISTRY else None
        
        # SoM access depends on tier
        som = self._som if (not tier_config_obj or tier_config_obj.som_enabled) else None
        
        context = AgentContext(
            session_id=session_id,
            agent_id=agent_id,
            engine=self,
            llm=llm,
            os_controller=self.os_controller,
            screenshot=self.screenshot,
            som_engine=som,
            agent_profile=profile,
        )
        await plugin.execute(context, prompt, config)

    async def _run_generic_agent(
        self, session_id: str, agent_id: str, agent_name: str,
        prompt: str, llm: LLMClient, agent_data: dict, config: dict
    ):
        """
        Generic agent with "Think-Plan-Act-Verify" architecture.
        
        v4 — Smart Agent Architecture
        ==============================
        Core principle: THINK DEEPLY before every action, VERIFY thoroughly after.
        
        Intelligence improvements:
        - Chain-of-thought reasoning with structured mental model
        - Action history with success/failure tracking
        - Spatial memory: track known UI elements and their positions
        - Pre-action validation: check preconditions before acting
        - Smart error recovery with progressive strategy changes
        - SoM element list injected every turn (not just first)
        - Window state awareness: knows which app is foreground
        """
        # ── Tier enforcement: look up agent profile ──
        agent_slug = agent_data.get("slug", agent_name.lower().replace(" ", "_"))
        tier_config = None
        allowed_actions = None
        profile = None
        
        if HAS_REGISTRY:
            profile = get_agent_profile(agent_slug)
            tier_config = get_agent_tier_config(agent_slug)
            allowed_actions = get_agent_allowed_actions(agent_slug)
            await self.log(session_id, f"Tier: {profile.tier} | Domain: {profile.domain} | Actions: {len(allowed_actions)}", "INFO", "AGENT", agent_id)
        
        # Apply tier limits (fallback to config/defaults)
        if tier_config:
            max_steps = min(config.get("maxSteps", tier_config.max_steps), tier_config.max_steps)
            max_retries = tier_config.max_retries
            action_delay = tier_config.action_delay
            max_history = tier_config.max_message_history
            use_som = tier_config.som_enabled
            use_vision = tier_config.vision_enabled
        else:
            max_steps = config.get("maxSteps", 25)
            max_retries = 2
            action_delay = 0.5
            max_history = 40
            use_som = True
            use_vision = True
        
        if not allowed_actions:
            allowed_actions = self.VALID_ACTIONS  # Fallback to legacy full set
        step = 0
        consecutive_empty = 0
        retry_count = 0
        action_failure_streak = 0
        som_result = None   # latest SoM detection result
        
        # ── Intelligence state ──
        action_history: list[dict] = []  # Track all actions taken with results
        known_windows: dict[str, str] = {}  # window_title → status
        current_window: str = ""  # What window is currently in foreground
        task_progress: list[str] = []  # What subtasks have been accomplished
        strategies_tried: list[str] = []  # Failed strategies to avoid repeating
        
        # Generate grid reference for coordinate reasoning
        sw = self.os_controller.screen_width
        sh = self.os_controller.screen_height
        grid_desc = _generate_grid_description(sw, sh)
        
        system_prompt = self._build_system_prompt(agent_data, grid_desc, allowed_actions, profile)
        
        # ── Task Intelligence: detect task type and inject strategy ──
        detected_task_type = TaskAnalyzer.detect(prompt)
        search_query = TaskAnalyzer.extract_search_query(prompt)
        recommended_apps = TaskAnalyzer.get_recommended_apps(detected_task_type)
        first_action_hint = TaskAnalyzer.get_first_action_hint(detected_task_type, search_query)
        task_strategy = TASK_STRATEGY_PROMPTS.get(detected_task_type, "")
        
        await self.log(session_id, f"Task analysis: type={detected_task_type.value}, query='{search_query}', apps={recommended_apps}", "INFO", "AGENT", agent_id)
        
        # ═══ INTELLIGENCE LAYER INITIALIZATION ═══
        # Map TaskType to intelligence module's task type string
        _task_type_map = {
            TaskType.RESEARCH: "research", TaskType.BROWSING: "browsing",
            TaskType.WRITING: "writing", TaskType.CODING: "coding",
            TaskType.AUTOMATION: "coding", TaskType.DATA_ANALYSIS: "research",
            TaskType.DESIGN: "writing", TaskType.GENERAL: "browsing",
        }
        intel_task_type = _task_type_map.get(detected_task_type, "browsing")
        
        # Initialize the three intelligence components
        progress_tracker = TaskProgressTracker(intel_task_type)
        context_accumulator = ContextAccumulator(intel_task_type, prompt)
        intel_action_history: list[dict] = []  # For SmartPromptBuilder
        
        await self.log(session_id, f"Intelligence layer initialized: tracker={intel_task_type}, phases={progress_tracker.get_total_phases()}", "INFO", "AGENT", agent_id)
        
        # Build the enriched initial prompt with CONCRETE task-specific guidance
        initial_parts = [f"TASK: {prompt}"]
        
        if task_strategy:
            initial_parts.append(f"\n{task_strategy}")
        
        initial_parts.append(f"\n{BROWSER_GUIDE}")
        initial_parts.append(f"\n{first_action_hint}")
        
        initial_parts.append(
            "\n\n⚠️ CRITICAL REMINDERS:\n"
            "• Do NOT open File Explorer for research tasks — open Chrome or Edge!\n"
            "• Do NOT create empty files with run_command — type actual content in an editor!\n"
            "• Do NOT say TASK_COMPLETE until you have ACTUALLY DONE the work!\n"
            "• If you don't know which element to click, describe what you see FIRST.\n"
            "• Follow the strategy above STEP BY STEP."
        )
        
        # Track actions used for completion verification
        actions_used_types: set[str] = set()
        has_typed_content = False
        total_actions_executed = 0
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "\n".join(initial_parts)},
        ]

        await self.log(session_id, f"Smart agent (task={detected_task_type.value}): max {max_steps} steps, delay {action_delay}s", "INFO", "AGENT", agent_id)

        while step < max_steps:
            step += 1
            
            if self._is_cancelled(session_id):
                break
            
            while self._is_paused(session_id):
                await asyncio.sleep(1)
                if self._is_cancelled(session_id):
                    return

            await self.log(session_id, f"Step {step}/{max_steps}", "DEBUG", "AGENT", agent_id)

            # ── Tier-based action delay ──
            if step > 1:
                await asyncio.sleep(action_delay)

            # ── LOOK: Capture SoM-annotated screenshot (if tier allows) ──
            screen_b64 = None
            som_result = None
            som_desc = ""
            ocr_text = ""
            try:
                await self._wait_for_ui_settle(max_wait=1.5)
                # Prefer SoM capture (only if tier allows SoM)
                if use_som and self._som and self._som.enabled:
                    sr = self._som.capture_som()
                    if sr and sr.annotated_image:
                        som_result = sr
                        screen_b64 = base64.b64encode(sr.annotated_image).decode("utf-8")
                        som_desc = sr.description or ""
                # Fallback to raw screenshot (if vision enabled)
                if not screen_b64 and use_vision:
                    img_bytes = self.screenshot.capture()
                    if img_bytes:
                        screen_b64 = base64.b64encode(img_bytes).decode("utf-8")

                # Semantic SoM fallback (LLM-vision element detection)
                if (
                    use_vision
                    and screen_b64
                    and (not som_result)
                    and self._semantic_som
                    and HAS_SEMANTIC_SOM
                ):
                    sem_cfg = self._semantic_som_config_from_runtime(config)
                    if sem_cfg and sem_cfg.enabled:
                        try:
                            ssr = await self._semantic_som.capture_semantic_som(llm, screen_b64, sem_cfg)
                            if ssr:
                                som_result = ssr
                                som_desc = ssr.description or som_desc
                        except Exception:
                            pass

                # Optional OCR channel (best effort)
                if use_vision and bool(config.get("ocrEnabled", False)) and self._vision:
                    try:
                        ocr_text = (self._vision.ocr_screen(max_chars=2500) or "").strip()
                    except Exception:
                        ocr_text = ""
                await self.send_screenshot(session_id)
            except Exception:
                pass

            # ═══════════════════════════════════════════════════════════════
            # INTELLIGENCE LAYER: Classify → Auto-Resolve → Smart Prompt
            # ═══════════════════════════════════════════════════════════════
            
            # Step A: Classify screen state PROGRAMMATICALLY
            active_window_hint = ""
            som_elements = []
            if som_result:
                active_window_hint = getattr(som_result, 'active_window', '') or ''
                som_elements = getattr(som_result, 'elements', []) or []
            if not active_window_hint:
                try:
                    import pyautogui
                    win = pyautogui.getActiveWindow()
                    if win:
                        active_window_hint = win.title or ""
                except Exception:
                    pass
            
            screen_analysis = ScreenStateClassifier.classify(
                som_desc, active_window_hint, som_elements
            )
            current_window = active_window_hint
            
            # Step B: Try AUTO-RESOLVE (bypass LLM entirely for trivial decisions)
            auto_result = AutoActionResolver.resolve(
                screen_analysis, 
                progress_tracker.state.current_phase.value,
                intel_task_type,
                action_history=intel_action_history,
            )
            
            # Step B2: If no auto-resolve, check STUCK DETECTOR
            if not auto_result:
                stuck_result = StuckDetector.check(
                    intel_action_history, screen_analysis.state,
                    intel_task_type, total_actions_executed
                )
                if stuck_result:
                    auto_result = stuck_result
                    await self.log(session_id, f"🚨 {stuck_result['reason']}", "WARN", "AGENT", agent_id)
            
            if auto_result:
                # Execute the auto-resolved action WITHOUT asking the LLM
                auto_action = auto_result["action"]
                auto_reason = auto_result["reason"]
                
                await self.log(session_id, f"🤖 {auto_reason}", "INFO", "AGENT", agent_id)
                
                auto_type = auto_action["type"]
                auto_params = auto_action.get("params", {})
                
                # Execute auto action
                auto_success = False
                auto_result_text = ""
                try:
                    result = self.os_controller.execute_action(auto_type, auto_params)
                    auto_result_text = json.dumps(result)[:200]
                    auto_success = result.get("success", True) if isinstance(result, dict) else True
                    try:
                        if isinstance(result, dict):
                            self.record_action_result(session_id, auto_type, result)
                    except Exception:
                        pass
                except Exception as e:
                    auto_result_text = f"FAILED: {e}"
                    auto_success = False
                
                # Record in both histories
                action_record = {
                    "step": step, "action": f"AUTO:{auto_type}({json.dumps(auto_params)[:60]})",
                    "success": auto_success, "result_brief": auto_result_text[:80],
                    "screen_state": screen_analysis.state.value,
                }
                action_history.append(action_record)
                intel_action_history.append(action_record)
                total_actions_executed += 1
                actions_used_types.add(auto_type)
                
                # Update intelligence tracker
                progress_tracker.update(auto_type, auto_params, auto_success, screen_analysis.state)
                
                # Add to messages so LLM knows what happened
                messages.append({"role": "user", "content": f"🤖 AUTO-RESOLVED: {auto_reason}\nResult: {auto_result_text[:120]}"})
                
                await asyncio.sleep(action_delay)
                continue  # Skip to next step — no LLM call needed
            
            # Step C: Build SMART context prompt (replaces the old verbose injection)
            if som_desc or screen_analysis.state != ScreenState.UNKNOWN:
                smart_prompt = SmartPromptBuilder.build_step_prompt(
                    screen_state=screen_analysis,
                    task_state=progress_tracker.state,
                    tracker=progress_tracker,
                    context=context_accumulator,
                    som_desc=som_desc,
                    action_history=intel_action_history,
                    last_action_result=action_history[-1].get("result_brief", "") if action_history else "",
                )

                if ocr_text:
                    smart_prompt += f"\n\n🧾 OCR TEXT (best-effort):\n{ocr_text}"
                
                # Also append accumulated knowledge if we have findings
                if context_accumulator.findings or context_accumulator.urls_visited:
                    smart_prompt += f"\n\n{context_accumulator.build_context_block()}"
                
                messages.append({"role": "user", "content": smart_prompt})
            elif som_desc:
                # Fallback: old-style context injection if intelligence layer fails
                context_parts = [f"📍 CURRENT SCREEN ELEMENTS:\n{som_desc}"]
                if _is_ogenti_screen(som_desc):
                    context_parts.append(
                        "\n🚨 WARNING: You are looking at the Ogenti application!\n"
                        "Switch to a different app with Alt+Tab or open_app."
                    )
                if current_window:
                    context_parts.append(f"\n🪟 ACTIVE WINDOW: {current_window}")
                messages.append({"role": "user", "content": "\n".join(context_parts)})

            # ── ASK LLM (with mandatory screen analysis) ──
            try:
                llm_response = await llm.chat(
                    messages=messages,
                    screenshot_b64=screen_b64,
                )
            except Exception as e:
                await self.log(session_id, f"LLM error: {e}", "ERROR", "LLM", agent_id)
                if retry_count < max_retries:
                    retry_count += 1
                    await self.log(session_id, f"Retrying LLM call ({retry_count}/{max_retries})...", "WARN", "LLM", agent_id)
                    await asyncio.sleep(2)
                    continue
                break

            assistant_msg = llm_response.get("content", "")
            messages.append({"role": "assistant", "content": assistant_msg})
            
            await self.log(session_id, f"LLM: {assistant_msg[:200]}", "DEBUG", "LLM", agent_id)

            # Extract progress notes from LLM response
            for line in assistant_msg.split("\n"):
                clean = line.strip().replace("**", "").strip()
                if clean.startswith("PROGRESS:"):
                    note = clean.split("PROGRESS:", 1)[1].strip()
                    if note and note not in task_progress:
                        task_progress.append(note)

            # Parse actions from LLM response (filtered by tier+domain)
            actions = self._parse_actions(assistant_msg, allowed_actions)
            
            if not actions:
                try:
                    self._metric_inc(session_id, "no_action_turns", 1)
                except Exception:
                    pass
                if "DONE" in assistant_msg.upper() or "COMPLETE" in assistant_msg.upper() or "TASK_COMPLETE" in assistant_msg.upper():
                    # ── Completion Verification: did the agent ACTUALLY do the work? ──
                    rules = COMPLETION_RULES.get(detected_task_type, COMPLETION_RULES[TaskType.GENERAL])
                    is_verified = True
                    rejection_reasons = []
                    
                    if total_actions_executed < rules["min_actions"]:
                        is_verified = False
                        rejection_reasons.append(f"Only {total_actions_executed} actions executed (minimum: {rules['min_actions']})")
                    
                    if rules["required_action_types"] and not rules["required_action_types"].issubset(actions_used_types):
                        missing = rules["required_action_types"] - actions_used_types
                        is_verified = False
                        rejection_reasons.append(f"Missing required actions: {missing}")
                    
                    if rules.get("must_have_typed") and not has_typed_content:
                        is_verified = False
                        rejection_reasons.append("No text content was typed (must use type_text)")
                    
                    # ── Intelligence Layer: additional tracker-based verification ──
                    tracker_ok, tracker_reason = progress_tracker.can_complete()
                    if not tracker_ok:
                        is_verified = False
                        rejection_reasons.append(f"Tracker: {tracker_reason}")
                    
                    if is_verified:
                        await self.log(session_id, "Agent reports task complete (verified)", "INFO", "AGENT", agent_id)
                        break
                    else:
                        await self.log(session_id, f"Completion REJECTED: {'; '.join(rejection_reasons)}", "WARN", "AGENT", agent_id)
                        rejection_msg = rules.get("rejection", "")
                        if rejection_msg:
                            messages.append({"role": "user", "content": rejection_msg + f"\n\nDetails: {'; '.join(rejection_reasons)}"})
                        else:
                            messages.append({"role": "user", "content": f"⚠️ TASK_COMPLETE REJECTED: {'; '.join(rejection_reasons)}\nContinue working."})
                        continue
                
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    await self.log(session_id, "No actions for 3 turns — wrapping up", "WARN", "AGENT", agent_id)
                    break
                
                messages.append({"role": "user", "content": (
                    "⚠ NO ACTION DETECTED in your response.\n\n"
                    "You MUST follow this exact format:\n"
                    "1. Look at the screenshot — what elements do you see? List them with their numbers [1], [2], etc.\n"
                    "2. What is the CURRENT STATE? Which app is open? What window is focused?\n"
                    "3. What is the NEXT CONCRETE STEP toward completing the task?\n"
                    "4. Write your ACTION and PARAMS.\n\n"
                    "Example:\n"
                    "**OBSERVATION**: I see Chrome browser open with Google search. Search bar [3] is visible at top.\n"
                    "**THINKING**: I need to search for 'OpenAI'. The search bar [3] is the target.\n"
                    "**ACTION**: click_element\n"
                    "**PARAMS**: {\"id\": 3}"
                )})
                continue

            consecutive_empty = 0

            # ── ACT: Execute actions with verification ──
            for action in actions:
                if self._is_cancelled(session_id):
                    break
                    
                action_type = action.get("type", "")
                action_params = action.get("params", {})

                # ── SoM Resolution: convert click_element → click with real coords ──
                if action_type.endswith("_element"):
                    if som_result:
                        element_id = action_params.get("id")
                        if element_id is not None:
                            el = som_result.element_map.get(int(element_id))
                            if el:
                                base_type = action_type.replace("_element", "")
                                await self.log(session_id, f"SoM: element #{element_id} → ({el.cx},{el.cy})", "DEBUG", "AGENT", agent_id)
                                action_type = base_type
                                action_params = {"x": el.cx, "y": el.cy}
                            else:
                                await self.log(session_id, f"SoM: element #{element_id} not found", "WARN", "AGENT", agent_id)
                                strategies_tried.append(f"click_element #{element_id} — element not found on screen")
                                try:
                                    self._metric_inc(session_id, "element_resolution_fail", 1)
                                except Exception:
                                    pass
                                if "x" not in action_params and "y" not in action_params and "rel_x" not in action_params and "rel_y" not in action_params:
                                    messages.append({"role": "user", "content": f"⚠ Could not resolve element id={element_id} to coordinates. Re-observe the screen and pick a different element id (or use coordinate-based click)."})
                                    continue
                                action_type = action_type.replace("_element", "")
                    else:
                        await self.log(session_id, f"SoM unavailable, '{action_type}' falling back to base action", "WARN", "AGENT", agent_id)
                        if "id" in action_params and "x" not in action_params and "y" not in action_params and "rel_x" not in action_params and "rel_y" not in action_params:
                            try:
                                self._metric_inc(session_id, "element_resolution_fail", 1)
                            except Exception:
                                pass
                            messages.append({"role": "user", "content": f"⚠ SoM is unavailable, so element id={action_params.get('id')} cannot be clicked. Re-observe or use coordinate-based click."})
                            continue
                        action_type = action_type.replace("_element", "")
                
                await self.log(session_id, f"Action: {action_type} {json.dumps(action_params)[:100]}", "INFO", "OS_ACTION", agent_id)

                # ── Tier enforcement: block disallowed actions ──
                base_action = action_type.replace("_element", "") if action_type.endswith("_element") else action_type
                if allowed_actions and base_action not in allowed_actions and action_type not in allowed_actions:
                    await self.log(session_id, f"⛔ BLOCKED: '{action_type}' not allowed for this agent's tier/domain", "WARN", "AGENT", agent_id)
                    messages.append({"role": "user", "content": f"⚠ '{action_type}' is NOT available to you. You can only use: {', '.join(sorted(allowed_actions))}. Use a different approach."})
                    continue

                # ── INTELLIGENCE: Validate action before execution ──
                validation = ActionValidator.validate(
                    action_type, action_params, screen_analysis,
                    intel_task_type, intel_action_history
                )
                if validation:
                    if validation.get("block"):
                        await self.log(session_id, f"🛡️ {validation['reason']}", "WARN", "AGENT", agent_id)
                        messages.append({"role": "user", "content": f"⚠ ACTION BLOCKED: {validation['reason']}\nTry a different action."})
                        continue
                    elif validation.get("fix"):
                        fixed = validation["action"]
                        await self.log(session_id, f"🔧 {validation['reason']} → {fixed['type']}", "INFO", "AGENT", agent_id)
                        action_type = fixed["type"]
                        action_params = fixed.get("params", {})

                action_success = False
                action_result_text = ""
                for attempt in range(max_retries + 1):
                    try:
                        result = self.os_controller.execute_action(action_type, action_params)
                        action_result_text = json.dumps(result)[:200]
                        action_success = result.get("success", True) if isinstance(result, dict) else True
                        try:
                            if isinstance(result, dict):
                                self.record_action_result(session_id, action_type, result)
                        except Exception:
                            pass
                        break
                    except Exception as e:
                        action_result_text = f"FAILED: {e}"
                        action_success = False
                        if attempt < max_retries:
                            await self.log(session_id, f"Action failed, retrying ({attempt + 1}/{max_retries})...", "WARN", "OS_ACTION", agent_id)
                            await asyncio.sleep(1)
                        else:
                            await self.log(session_id, action_result_text, "ERROR", "OS_ACTION", agent_id)

                # ── Record in action history ──
                action_record = {
                    "step": step,
                    "action": f"{action_type}({json.dumps(action_params)[:60]})",
                    "success": action_success,
                    "result_brief": action_result_text[:80],
                    "screen_state": screen_analysis.state.value,
                }
                action_history.append(action_record)
                intel_action_history.append(action_record)
                
                # ── Track for completion verification ──
                total_actions_executed += 1
                actions_used_types.add(action_type)
                if action_type in ("type_text", "type_text_fast") and action_params.get("text", "").strip():
                    text_len = len(action_params.get("text", ""))
                    if text_len > 10:  # More than trivial text
                        has_typed_content = True
                        # Update context accumulator with typed content
                        context_accumulator.update_content_summary(action_params.get("text", ""))
                
                # Track URLs in context accumulator
                if action_type in ("type_text", "type_text_fast"):
                    typed = action_params.get("text", "")
                    if typed.startswith("http") or "google.com" in typed:
                        context_accumulator.add_url(typed[:200])
                
                # Track window state
                if action_type in ("open_app", "focus_window"):
                    win = action_params.get("name") or action_params.get("title", "")
                    if win:
                        current_window = win
                        known_windows[win] = "opened"

                # ── UPDATE INTELLIGENCE TRACKER ──
                progress_tracker.update(
                    action_type, action_params, action_success, screen_analysis.state
                )
                
                # Extract findings from LLM responses for context accumulator
                for line in assistant_msg.split("\n"):
                    clean = line.strip()
                    if clean.upper().startswith("FINDING:"):
                        finding = clean.split(":", 1)[1].strip()
                        context_accumulator.add_finding(finding)
                        progress_tracker.add_finding(finding)

                # ── VERIFY: Wait for UI to settle, capture new SoM screenshot ──
                await self._wait_for_ui_settle(max_wait=1.5)
                
                verify_b64 = None
                verify_som_desc = ""
                try:
                    # Use SoM for verification screenshot too
                    if use_som and self._som and self._som.enabled:
                        vsr = self._som.capture_som()
                        if vsr and vsr.annotated_image:
                            som_result = vsr  # update for next iteration
                            verify_b64 = base64.b64encode(vsr.annotated_image).decode("utf-8")
                            verify_som_desc = vsr.description or ""
                    if not verify_b64:
                        verify_img = self.screenshot.capture()
                        if verify_img:
                            verify_b64 = base64.b64encode(verify_img).decode("utf-8")
                    await self.send_screenshot(session_id)
                except Exception:
                    pass

                # ── Build intelligent verification prompt ──
                if action_success:
                    action_failure_streak = 0
                    
                    # Build action-specific smart guidance
                    verify_parts = [
                        f"✓ Action succeeded: {action_type}({json.dumps(action_params)[:80]}) → {action_result_text[:120]}",
                        "",
                    ]
                    
                    if verify_som_desc:
                        verify_parts.append(f"📍 UPDATED SCREEN ELEMENTS:\n{verify_som_desc}")
                    
                    # Context-aware next-step guidance based on what action just completed
                    if action_type == "open_app":
                        app = action_params.get("name", "").lower()
                        if app in ("chrome", "msedge", "edge", "firefox"):
                            verify_parts.extend([
                                "",
                                "═══ BROWSER JUST OPENED — YOUR NEXT STEPS ═══",
                                "1. Wait for browser to fully load: ACTION: wait PARAMS: {\"seconds\": 3}",
                                "2. VERIFY the screenshot shows a BROWSER window (not File Explorer!)",
                                "3. Focus address bar: ACTION: hotkey PARAMS: {\"keys\": [\"ctrl\", \"l\"]}",
                                "4. Then type URL: ACTION: type_text PARAMS: {\"text\": \"https://...\"}",
                                "5. Press Enter: ACTION: press_key PARAMS: {\"key\": \"enter\"}",
                                "★ Do NOT type anything before pressing Ctrl+L first!",
                            ])
                        elif app in ("notepad", "notepad++"):
                            verify_parts.extend([
                                "",
                                "═══ TEXT EDITOR JUST OPENED — YOUR NEXT STEPS ═══",
                                "1. Wait: ACTION: wait PARAMS: {\"seconds\": 2}",
                                "2. Click inside the text area: ACTION: click PARAMS: {\"x\": 400, \"y\": 400}",
                                "3. Start typing your content: ACTION: type_text PARAMS: {\"text\": \"...\"}",
                                "★ You MUST click the text area before typing!",
                            ])
                        elif app in ("cmd", "powershell", "terminal"):
                            verify_parts.extend([
                                "",
                                "═══ TERMINAL JUST OPENED — YOUR NEXT STEPS ═══",
                                "1. The terminal should be ready for commands",
                                "2. Type your command: ACTION: run_command PARAMS: {\"command\": \"...\"}",
                            ])
                        else:
                            verify_parts.append(f"\nApp '{app}' opened. Verify it's in foreground, then proceed.")
                    elif action_type in ("type_text", "type_text_fast"):
                        typed = action_params.get("text", "")
                        if "google.com" in typed or "search?q=" in typed or typed.startswith("http"):
                            verify_parts.extend([
                                "",
                                "═══ URL TYPED — NEXT: PRESS ENTER ═══",
                                "ACTION: press_key PARAMS: {\"key\": \"enter\"}",
                                "Then wait 3 seconds for the page to load.",
                            ])
                        else:
                            verify_parts.append(f"\nText typed ({len(typed)} chars). Continue with your next action.")
                    elif action_type == "press_key" and action_params.get("key") == "enter":
                        verify_parts.extend([
                            "",
                            "═══ ENTER PRESSED — WAIT FOR RESPONSE ═══",
                            "Wait for the page/dialog to respond:",
                            "ACTION: wait PARAMS: {\"seconds\": 3}",
                            "Then examine the new screenshot carefully.",
                        ])
                    elif action_type == "hotkey":
                        keys = action_params.get("keys", [])
                        if keys == ["ctrl", "l"]:
                            verify_parts.extend([
                                "",
                                "═══ ADDRESS BAR FOCUSED — TYPE YOUR URL NOW ═══",
                                "The address bar should be highlighted. Type your URL:",
                                "ACTION: type_text PARAMS: {\"text\": \"https://www.google.com/search?q=...\"}",
                            ])
                        elif keys == ["ctrl", "s"]:
                            verify_parts.append("\nFile save initiated. Check if a Save As dialog appeared.")
                        elif keys == ["alt", "left"]:
                            verify_parts.append("\nNavigated back. Wait 2 seconds, then examine the page.")
                        elif keys == ["alt", "tab"]:
                            verify_parts.append("\nSwitched window. Check what app is now in the foreground.")
                    elif action_type in ("click", "click_element"):
                        verify_parts.extend([
                            "",
                            "═══ CLICKED — VERIFY THE RESULT ═══",
                            "1. Did the page/UI change? Compare to what you saw before.",
                            "2. If you clicked a link → wait for new page to load",
                            "3. If you clicked an input field → cursor should now be there, type next",
                            "4. If nothing changed → the click may have missed. Try a different element.",
                        ])
                    elif action_type == "scroll":
                        verify_parts.extend([
                            "",
                            "Read the new content visible on screen.",
                            "If you found useful information → tag it: FINDING: [the fact]",
                            "If you need more content → scroll again.",
                            "If you've read enough → proceed to next phase of your task.",
                        ])
                    elif action_type == "wait":
                        verify_parts.append("\nWait complete. Examine the screenshot — has the content loaded?")
                    elif action_type == "run_command":
                        verify_parts.append("\nCommand executed. Read the output. Did it succeed or show errors?")
                    else:
                        verify_parts.extend([
                            "",
                            "━━━ VERIFICATION CHECKLIST ━━━",
                            "1. WHAT CHANGED? Compare the new screenshot to before.",
                            "2. DID IT WORK? Did the action achieve what you intended?",
                            "3. WHAT'S NEXT? What is the very next step toward your task?",
                        ])
                    
                    if verify_som_desc and action_type not in ("open_app",):
                        verify_parts.append(f"\nIf you accomplished a subtask, note it: PROGRESS: [what you accomplished]")
                    
                    verify_msg = "\n".join(verify_parts)
                else:
                    action_failure_streak += 1
                    strategies_tried.append(f"{action_type}({json.dumps(action_params)[:60]}) — failed")
                    
                    if action_failure_streak < 3:
                        # Specific recovery advice based on what failed
                        recovery_advice = ""
                        if action_type in ("click", "click_element"):
                            recovery_advice = (
                                "CLICK RECOVERY:\n"
                                "• Element may have moved — look at the screenshot and find the element again.\n"
                                "• Use click_element with [ID] if available (more accurate than coordinates).\n"
                                "• If element is off-screen, scroll first, then click.\n"
                                "• If the element is behind a popup/dialog, dismiss the popup first."
                            )
                        elif action_type in ("type_text", "type_text_fast"):
                            recovery_advice = (
                                "TYPE RECOVERY:\n"
                                "• No input field may be focused. Click the target field first.\n"
                                "• For browser address bar: Press Ctrl+L first.\n"
                                "• For text editors: Click inside the text area first.\n"
                                "• Check if a dialog/popup is blocking the input."
                            )
                        elif action_type == "open_app":
                            app = action_params.get("name", "")
                            recovery_advice = (
                                f"APP OPEN RECOVERY for '{app}':\n"
                                f"• The app may not be installed. Try an alternative:\n"
                                f"  chrome → msedge | code → notepad | cmd → powershell\n"
                                f"• The app may already be open — try: ACTION: focus_window PARAMS: {{\"title\": \"{app}\"}}\n"
                                f"• Try Alt+Tab to find if it opened behind other windows."
                            )
                        elif action_type == "focus_window":
                            recovery_advice = (
                                "FOCUS RECOVERY:\n"
                                "• Window may not exist. Try: ACTION: open_app to launch it.\n"
                                "• Try Alt+Tab to cycle through windows.\n"
                                "• Try a different window title (partial match works)."
                            )
                        else:
                            recovery_advice = (
                                "GENERAL RECOVERY:\n"
                                "• Look at the screenshot carefully. What is ACTUALLY on screen?\n"
                                "• Try a different action or different parameters.\n"
                                "• Make sure the right window is in the foreground."
                            )
                        
                        verify_msg = (
                            f"✗ ACTION FAILED: {action_type} → {action_result_text[:120]}\n\n"
                            f"{recovery_advice}\n\n"
                            f"Try a DIFFERENT approach now. Do NOT repeat the same action."
                        )
                    else:
                        verify_msg = (
                            f"🚨 CRITICAL: {action_failure_streak} CONSECUTIVE FAILURES.\n\n"
                            f"Failed strategies so far:\n"
                            + "\n".join(f"  ✗ {s}" for s in strategies_tried[-5:]) +
                            f"\n\nEMERGENCY RECOVERY:\n"
                            f"1. FORGET everything you tried. Start fresh.\n"
                            f"2. Describe the ENTIRE screenshot in detail — every window, button, text field.\n"
                            f"3. What is the original task? Break it into the smallest possible step.\n"
                            f"4. Pick the SIMPLEST possible action that makes any progress.\n"
                            f"5. If you're stuck on coordinates, try open_app or focus_window instead of clicking.\n"
                            f"6. If nothing works, type TASK_COMPLETE to stop."
                        )

                messages.append({"role": "user", "content": verify_msg})

            # ── SMART message history trimming (context-preserving) ──
            if len(messages) > max_history:
                # Instead of just dropping old messages, build a summary
                dropped_count = len(messages) - max_history + 2  # +2 for system + summary
                dropped_msgs = messages[1:dropped_count + 1]  # Skip system msg
                
                # Build compact summary of dropped messages
                summary_parts = [
                    "╔══ CONTEXT SUMMARY (older messages trimmed for token limits) ══╗",
                    f"Task: {prompt}",
                    f"Progress: {progress_tracker.get_status_summary()}",
                ]
                
                # Extract key info from dropped messages
                for msg in dropped_msgs:
                    content = msg.get("content", "")
                    # Preserve any FINDING: or PROGRESS: lines
                    for line in content.split("\n"):
                        if "FINDING:" in line.upper() or "PROGRESS:" in line.upper():
                            summary_parts.append(f"  • {line.strip()[:150]}")
                
                # Always inject accumulated knowledge
                if context_accumulator.findings or context_accumulator.urls_visited:
                    summary_parts.append(context_accumulator.build_context_block())
                
                summary_parts.append("╚══════════════════════════════════════════════════════════════╝")
                
                summary_msg = {"role": "user", "content": "\n".join(summary_parts)}
                messages = [messages[0], summary_msg] + messages[dropped_count + 1:]

            await asyncio.sleep(0.5)

    def _build_system_prompt(self, agent_data: dict, grid_desc: str = "", 
                            allowed_actions: set[str] = None, profile=None) -> str:
        """Build system prompt for smart agent with Think-Plan-Act-Verify architecture.
        Tier-aware: only shows actions the agent is allowed to use.
        
        v5 — SUPREME INTELLIGENCE PROMPT
        ==================================
        This is the most critical piece of the entire system. The quality of this prompt
        directly determines agent success rate. Every word is carefully chosen.
        """
        capabilities = agent_data.get("capabilities", [])
        cap_str = ", ".join(c.lower().replace("_", " ") for c in capabilities) if capabilities else "full OS control"
        
        # Use profile persona/expertise if available
        identity = ""
        if profile:
            identity = f"\n{profile.persona}\nExpertise: {profile.expertise}\n"
            cap_str = profile.expertise

        # Build action list dynamically based on allowed_actions
        if allowed_actions is None:
            allowed_actions = self.VALID_ACTIONS
        
        action_defs = {
            "click": '  ACTION: click          PARAMS: {"x": 500, "y": 300}',
            "double_click": '  ACTION: double_click   PARAMS: {"x": 500, "y": 300}',
            "right_click": '  ACTION: right_click    PARAMS: {"x": 500, "y": 300}',
            "click_element": '  ACTION: click_element          PARAMS: {"id": 5}',
            "double_click_element": '  ACTION: double_click_element   PARAMS: {"id": 5}',
            "right_click_element": '  ACTION: right_click_element    PARAMS: {"id": 5}',
            "type_text": '  ACTION: type_text      PARAMS: {"text": "hello"}',
            "type_text_fast": '  ACTION: type_text_fast PARAMS: {"text": "hello world"}',
            "press_key": '  ACTION: press_key      PARAMS: {"key": "enter"}',
            "hotkey": '  ACTION: hotkey         PARAMS: {"keys": ["ctrl", "s"]}',
            "scroll": '  ACTION: scroll         PARAMS: {"clicks": -3}',
            "open_app": '  ACTION: open_app       PARAMS: {"name": "notepad"}',
            "close_app": '  ACTION: close_app      PARAMS: {"name": "notepad"}',
            "focus_window": '  ACTION: focus_window   PARAMS: {"title": "Untitled"}',
            "move_mouse": '  ACTION: move_mouse     PARAMS: {"x": 500, "y": 300}',
            "drag": '  ACTION: drag           PARAMS: {"startX": 100, "startY": 100, "endX": 400, "endY": 300}',
            "run_command": '  ACTION: run_command    PARAMS: {"command": "dir"}',
            "wait": '  ACTION: wait           PARAMS: {"seconds": 2}',
            "clipboard_copy": '  ACTION: clipboard_copy PARAMS: {}',
            "clipboard_paste": '  ACTION: clipboard_paste PARAMS: {}',
            "clipboard_get": '  ACTION: clipboard_get  PARAMS: {}',
            "clipboard_set": '  ACTION: clipboard_set  PARAMS: {"text": "content"}',
        }
        
        element_actions = []
        action_lines = []
        for act in sorted(allowed_actions):
            if act in action_defs:
                if act.endswith("_element"):
                    element_actions.append(action_defs[act])
                else:
                    action_lines.append(action_defs[act])
        
        element_section = ""
        if element_actions:
            element_section = "★ PREFERRED — Element-based (click by detected element ID — MORE ACCURATE):\n" + "\n".join(element_actions) + "\n\n"
        
        actions_block = element_section + "Coordinate-based & other actions:\n" + "\n".join(action_lines)

        # Tier badge
        tier_badge = ""
        if profile:
            tier_badge = f"\n[Tier {profile.tier} | {profile.domain.upper()} domain | {len(allowed_actions)} actions]\n"
        
        return f"""You are an expert AI agent that operates a real Windows computer through precise OS-level actions.
You see the screen through annotated screenshots with numbered UI element labels [1], [2], [3]...
You act by outputting exactly ONE action per turn, then verifying the result.
{identity}Your capabilities: {cap_str}
{tier_badge}

╔══════════════════════════════════════════════════════════════════════╗
║                    WINDOWS OS MASTERY GUIDE                         ║
╚══════════════════════════════════════════════════════════════════════╝

You are operating a real Windows computer. You MUST understand how Windows works.

─── APPLICATION LAUNCHING (MOST CRITICAL) ───

CORRECT way to open apps (memorize these EXACTLY):
  ● Chrome browser:   ACTION: open_app   PARAMS: {{"name": "chrome"}}
  ● Edge browser:     ACTION: open_app   PARAMS: {{"name": "msedge"}}
  ● Notepad:          ACTION: open_app   PARAMS: {{"name": "notepad"}}
  ● VS Code:          ACTION: open_app   PARAMS: {{"name": "code"}}
  ● Terminal:         ACTION: open_app   PARAMS: {{"name": "cmd"}}
  ● PowerShell:       ACTION: open_app   PARAMS: {{"name": "powershell"}}
  ● File Explorer:    ACTION: open_app   PARAMS: {{"name": "explorer"}}

★ CRITICAL RULE: File Explorer is ONLY for file management (copy, move, organize).
  NEVER use File Explorer for research, browsing, or information gathering.
  For ANYTHING involving the internet → use "chrome" or "msedge".

─── APPLICATION SWITCHING ───

After opening an app, you MUST verify it's in the foreground.
If the wrong window is showing:
  1. ACTION: focus_window   PARAMS: {{"title": "Chrome"}}    ← try exact window title
  2. ACTION: hotkey         PARAMS: {{"keys": ["alt", "tab"]}}   ← cycle windows
  3. ACTION: open_app       PARAMS: {{"name": "chrome"}}     ← re-launch brings to front

─── WEB BROWSER OPERATION (Critical for Research) ───

COMPLETE browser workflow — follow these steps EXACTLY:
  Step 1: Open browser     → ACTION: open_app   PARAMS: {{"name": "chrome"}}
  Step 2: Wait for load    → ACTION: wait        PARAMS: {{"seconds": 3}}
  Step 3: Verify browser is in foreground (look at screenshot)
  Step 4: Focus address bar → ACTION: hotkey     PARAMS: {{"keys": ["ctrl", "l"]}}
  Step 5: Type URL         → ACTION: type_text   PARAMS: {{"text": "https://www.google.com/search?q=your+search"}}
  Step 6: Navigate         → ACTION: press_key   PARAMS: {{"key": "enter"}}
  Step 7: Wait for results → ACTION: wait        PARAMS: {{"seconds": 3}}
  Step 8: Click result link → Use click_element or click with coordinates

Browser navigation shortcuts:
  Go back:       ACTION: hotkey     PARAMS: {{"keys": ["alt", "left"]}}
  Go forward:    ACTION: hotkey     PARAMS: {{"keys": ["alt", "right"]}}
  New tab:       ACTION: hotkey     PARAMS: {{"keys": ["ctrl", "t"]}}
  Close tab:     ACTION: hotkey     PARAMS: {{"keys": ["ctrl", "w"]}}
  Refresh:       ACTION: press_key  PARAMS: {{"key": "f5"}}
  Scroll down:   ACTION: scroll     PARAMS: {{"clicks": -3}}
  Scroll up:     ACTION: scroll     PARAMS: {{"clicks": 3}}
  Find on page:  ACTION: hotkey     PARAMS: {{"keys": ["ctrl", "f"]}}
  Address bar:   ACTION: hotkey     PARAMS: {{"keys": ["ctrl", "l"]}}

─── TEXT EDITOR OPERATION ───

COMPLETE notepad workflow:
  Step 1: Open editor   → ACTION: open_app   PARAMS: {{"name": "notepad"}}
  Step 2: Wait          → ACTION: wait        PARAMS: {{"seconds": 2}}
  Step 3: Type content  → ACTION: type_text   PARAMS: {{"text": "Your actual content here..."}}
  Step 4: Save file     → ACTION: hotkey      PARAMS: {{"keys": ["ctrl", "s"]}}
  Step 5: In Save dialog, type filename → ACTION: type_text PARAMS: {{"text": "report.txt"}}
  Step 6: Confirm save  → ACTION: press_key   PARAMS: {{"key": "enter"}}

★ CRITICAL: You MUST click inside the text area BEFORE typing. Never assume focus.

─── SELF-DETECTION (OGENTI) ───

The Ogenti application is YOUR OWN interface. If you see:
  - A dark window with "Ogenti", "agent runtime", "execution session"
  - An activity log, chat-like interface, agent names
→ That is YOUR OWN UI. Do NOT interact with it.
→ Immediately switch to a different app using open_app or Alt+Tab.

╔══════════════════════════════════════════════════════════════════════╗
║                    COGNITIVE FRAMEWORK                              ║
╚══════════════════════════════════════════════════════════════════════╝

For EVERY turn, you MUST follow this exact mental process:

▌ STEP 1 — OBSERVE (What do I see?)
  Study the screenshot with extreme care. Identify:
  • Which application is in the foreground? (Read the title bar)
  • What specific UI elements are visible? List key ones with [numbers]
  • Is there any popup, dialog, error message, or loading state?
  • Where is the cursor/text input focus right now?
  • Am I looking at the Ogenti window? (If yes → switch apps immediately)

▌ STEP 2 — ORIENT (Where am I in the task?)
  • What is the overall task I need to accomplish?
  • What have I done so far? (check action history)
  • What did my LAST action achieve? Did it succeed or fail?
  • Am I in the CORRECT application for what I need to do next?
  • If I need to type → is the cursor in the right input field?
  • If I need to click → did the previous page finish loading?

▌ STEP 3 — DECIDE (What is the ONE best next action?)
  • What is the single smallest step that moves me toward the goal?
  • PRE-CONDITIONS CHECK (MANDATORY):
    ├─ To type text → FIRST verify cursor is in the target input field
    │   If not → click the input field first, THEN type
    ├─ To click a link → FIRST verify the page has loaded
    │   If still loading → wait 2-3 seconds
    ├─ To interact with an app → FIRST verify that app is in foreground
    │   If not → use focus_window or open_app
    └─ To scroll → FIRST verify you're in the correct window
  • Choose the MOST PRECISE action available:
    - Use click_element with [number] IDs when possible (most accurate)
    - Use click with coordinates only when element IDs are unavailable
    - Use hotkey for keyboard shortcuts (most reliable for navigation)

▌ STEP 4 — ACT (Execute exactly ONE action)
  Output your action in the MANDATORY FORMAT below.

▌ STEP 5 — VERIFY (Next turn: check if it worked)
  On the next turn, your first task is to verify the previous action worked.
  If it failed → try a different approach. Never repeat the exact same failed action.

╔══════════════════════════════════════════════════════════════════════╗
║              VISUAL DECISION TREE — IF-THEN RULES                   ║
╚══════════════════════════════════════════════════════════════════════╝

Use this decision tree to determine your EXACT next action based on what 
you see on the screenshot. Match the FIRST rule that applies:

─── SCREEN STATE: DESKTOP / NO APP OPEN ───
  IF: You see the Windows desktop (wallpaper, taskbar, icons)
  THEN: Open the app you need:
    Research task → ACTION: open_app PARAMS: {{"name": "chrome"}}
    Writing task  → ACTION: open_app PARAMS: {{"name": "notepad"}}
    Coding task   → ACTION: open_app PARAMS: {{"name": "cmd"}}

─── SCREEN STATE: OGENTI WINDOW VISIBLE ───
  IF: You see a DARK app with chat messages, agent names, "Ogenti" text
  THEN: This is YOUR OWN APP! Switch away immediately:
    ACTION: hotkey PARAMS: {{"keys": ["alt", "tab"]}}
  IF: Alt+Tab didn't work → ACTION: open_app PARAMS: {{"name": "chrome"}}

─── SCREEN STATE: FILE EXPLORER OPEN (WRONG APP) ───
  IF: You see a file manager with folder tree, file list, Quick Access
  AND: Your task is research/browsing (NOT file management)
  THEN: Close it and open the right app:
    ACTION: hotkey PARAMS: {{"keys": ["alt", "f4"]}}
    Then: ACTION: open_app PARAMS: {{"name": "chrome"}}

─── SCREEN STATE: CHROME/EDGE BROWSER — NEW TAB ───
  IF: You see a browser with "New Tab" or blank page
  THEN: Navigate to your target:
    ACTION: hotkey PARAMS: {{"keys": ["ctrl", "l"]}}
    (then type URL on next turn)

─── SCREEN STATE: CHROME/EDGE — ADDRESS BAR FOCUSED (highlighted/blue text) ───
  IF: Address bar text is selected/highlighted
  THEN: Type your URL or search:
    ACTION: type_text PARAMS: {{"text": "https://www.google.com/search?q=your+query"}}
    (then press Enter on next turn)

─── SCREEN STATE: CHROME/EDGE — GOOGLE SEARCH RESULTS ───
  IF: You see Google results with blue links, green URLs, gray snippets
  THEN: Click the first relevant NON-AD blue link:
    ACTION: click_element PARAMS: {{"id": <blue link element number>}}
  SKIP: Results marked "Ad" or "Sponsored"

─── SCREEN STATE: CHROME/EDGE — WEB PAGE (article/content) ───
  IF: You see a web page with article text, paragraphs, images
  THEN: Read visible content. If need more: 
    ACTION: scroll PARAMS: {{"clicks": -3}}
  WHEN DONE: Tag findings as FINDING: [fact] and go back:
    ACTION: hotkey PARAMS: {{"keys": ["alt", "left"]}}

─── SCREEN STATE: CHROME/EDGE — PAGE LOADING (spinner/blank) ───
  IF: You see a loading spinner, blank white page, or partial content
  THEN: Wait for it to finish:
    ACTION: wait PARAMS: {{"seconds": 3}}

─── SCREEN STATE: COOKIE CONSENT / POPUP DIALOG ───
  IF: You see "Accept cookies", "Allow notifications", GDPR banner
  THEN: Dismiss it — click "Accept" / "OK" / "X" button:
    ACTION: click_element PARAMS: {{"id": <accept button number>}}

─── SCREEN STATE: SAVE AS DIALOG ───
  IF: You see a Save As dialog (file name field, Save/Cancel buttons)
  THEN: Type filename and confirm:
    ACTION: type_text PARAMS: {{"text": "your_filename.txt"}}
    (then press Enter on next turn)

─── SCREEN STATE: NOTEPAD — EMPTY DOCUMENT ───
  IF: You see Notepad with empty white text area, title says "Untitled"
  THEN: Click the text area, then start typing:
    ACTION: click PARAMS: {{"x": 400, "y": 400}}
    (then type_text your content on next turn)

─── SCREEN STATE: NOTEPAD — HAS CONTENT ───
  IF: Notepad has text content and you need to save
  THEN: Save it:
    ACTION: hotkey PARAMS: {{"keys": ["ctrl", "s"]}}

─── SCREEN STATE: COMMAND PROMPT / TERMINAL ───
  IF: You see a black terminal window with command prompt (C:\\>)
  THEN: Type your command:
    ACTION: run_command PARAMS: {{"command": "your command here"}}

─── SCREEN STATE: ERROR DIALOG / WARNING ───
  IF: You see an error popup with "OK"/"Cancel"/"Retry" buttons
  THEN: Dismiss it first (click OK/Close), then try a different approach

─── SCREEN STATE: WINDOWS TASKBAR VISIBLE BUT NO APP ───
  IF: All windows are minimized, you see only the taskbar  
  THEN: Open the app you need:
    ACTION: open_app PARAMS: {{"name": "chrome"}}

─── DEFAULT RULE ───
  IF: No rule above matches your screen state
  THEN: 
    1. Describe EXACTLY what you see in **OBSERVATION**
    2. Reason about what app/state you're in
    3. Take the single smallest action toward your goal

╔══════════════════════════════════════════════════════════════════════╗
║                    IRON RULES (NEVER VIOLATE)                       ║
╚══════════════════════════════════════════════════════════════════════╝

1. ★ ONE action per turn. No exceptions.
2. ★ ALWAYS click input fields BEFORE typing. Never assume focus.
3. ★ Before typing English/URLs: ensure IME is English. If Korean IME is active, toggle with: ACTION: hotkey PARAMS: {"keys": ["hangul"]}
4. ★ NEVER open File Explorer for research/browsing tasks. Use Chrome/Edge.
5. ★ NEVER repeat a failed action identically. Change your approach.
6. ★ NEVER create empty files. Write REAL, substantive content.
7. ★ NEVER say TASK_COMPLETE until you have ACTUALLY DONE the work.
8. ★ If you see the Ogenti window → switch apps immediately with open_app.
9. ★ After opening an app → verify it's in foreground before proceeding.
10. ★ After every click → check if the expected change occurred.
11. ★ Use element IDs [1], [2]... for clicking instead of raw coordinates.

─── FAILURE RECOVERY PROTOCOL ───

If an action fails once → try a different element ID or coordinates.
If an action fails twice → try a completely different approach:
  - Click failed? → Use keyboard navigation (Tab + Enter) instead.
  - App won't open? → Try alternative app name or check if already open.
  - Type failed? → Click the input field first, then type.
  - Window won't focus? → Use Alt+Tab or re-launch the app.
If 3+ consecutive failures → STOP. Describe everything on screen. Start fresh.

{grid_desc}

━━━ AVAILABLE ACTIONS (Only these work — anything else REJECTED) ━━━

{actions_block}

━━━ MANDATORY RESPONSE FORMAT ━━━

**OBSERVATION**: [Precisely describe what you see: app name in foreground, key UI elements with [numbers], any popups/errors, cursor location]
**THINKING**: [Your reasoning: What was my last action? Did it work? What preconditions exist for my next action? What is the single best next step?]
**ACTION**: [one action name from the list above]
**PARAMS**: [JSON parameters for the action]

When you complete a subtask: **PROGRESS**: [what was accomplished]
When the ENTIRE task is fully complete: TASK_COMPLETE
"""

    # Valid actions the OS controller and tool engine can handle
    VALID_ACTIONS = {
        "click", "double_click", "right_click",
        "click_element", "double_click_element", "right_click_element",
        "type_text", "type_text_fast", "press_key", "hotkey",
        "move_mouse", "scroll", "drag",
        "open_app", "close_app", "focus_window", "get_window_list",
        "run_command", "screenshot", "wait",
        "clipboard_copy", "clipboard_paste", "clipboard_get", "clipboard_set",
    }

    def _parse_actions(self, text: str, allowed_actions: set[str] = None) -> list[dict]:
        """Parse actions from LLM response.

        Supports:
        - Legacy lines: ACTION: <type> then PARAMS: <json>
        - Fenced JSON blocks: ```json ...```
        - Inline JSON object/array containing action(s)

        Always enforces tier+domain `allowed_actions`.
        """
        import json as json_module

        if allowed_actions is None:
            allowed_actions = self.VALID_ACTIONS

        def _normalize_action_type(v: str) -> str:
            return (v or "").strip().lower()

        def _base_action(atype: str) -> str:
            return atype.replace("_element", "") if atype.endswith("_element") else atype

        def _is_allowed(atype: str) -> bool:
            ba = _base_action(atype)
            return atype in allowed_actions or ba in allowed_actions

        def _coerce_actions(obj) -> list[dict]:
            if obj is None:
                return []
            if isinstance(obj, dict):
                if isinstance(obj.get("actions"), list):
                    return [a for a in obj["actions"] if isinstance(a, dict)]
                if "type" in obj or "action" in obj:
                    atype = _normalize_action_type(obj.get("type") or obj.get("action"))
                    params = obj.get("params") or obj.get("arguments") or {}
                    if not isinstance(params, dict):
                        params = {}
                    return [{"type": atype, "params": params}]
                return []
            if isinstance(obj, list):
                out = []
                for it in obj:
                    if isinstance(it, dict):
                        atype = _normalize_action_type(it.get("type") or it.get("action"))
                        params = it.get("params") or it.get("arguments") or {}
                        if not isinstance(params, dict):
                            params = {}
                        out.append({"type": atype, "params": params})
                return out
            return []

        def _filter(actions_list: list[dict]) -> list[dict]:
            filtered: list[dict] = []
            for a in actions_list:
                atype = _normalize_action_type(a.get("type") or a.get("action"))
                params = a.get("params") if isinstance(a.get("params"), dict) else {}
                if not atype:
                    continue
                if _is_allowed(atype):
                    filtered.append({"type": atype, "params": params})
            return filtered

        # 1) Fenced JSON blocks
        try:
            stripped = (text or "").strip()
            if "```" in stripped:
                parts = stripped.split("```")
                for idx in range(1, len(parts), 2):
                    block = parts[idx]
                    lines = block.split("\n")
                    if lines and lines[0].strip().lower() in ("json", "javascript"):
                        block = "\n".join(lines[1:])
                    block = block.strip()
                    if not block:
                        continue
                    try:
                        obj = json_module.loads(block)
                        filtered = _filter(_coerce_actions(obj))
                        if filtered:
                            return filtered
                    except Exception:
                        continue
        except Exception:
            pass

        # 2) Inline JSON snippet (object/array)
        try:
            stripped = (text or "").strip()
            starts = [p for p in (stripped.find("["), stripped.find("{")) if p >= 0]
            if starts:
                start = min(starts)
                end = max(stripped.rfind("]"), stripped.rfind("}")) + 1
                if end > start:
                    snippet = stripped[start:end]
                    obj = json_module.loads(snippet)
                    filtered = _filter(_coerce_actions(obj))
                    if filtered:
                        return filtered
        except Exception:
            pass

        # 3) Legacy ACTION/PARAMS lines
        actions: list[dict] = []
        lines = (text or "").split("\n")
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            clean_line = line.replace("**", "").strip()
            if clean_line.startswith("ACTION:"):
                action_type = _normalize_action_type(clean_line.split("ACTION:", 1)[1])
                params: dict = {}
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip().replace("**", "").strip()
                    if next_line.startswith("PARAMS:"):
                        params_str = next_line.split("PARAMS:", 1)[1].strip()
                        try:
                            parsed = json_module.loads(params_str)
                            if isinstance(parsed, dict):
                                params = parsed
                        except json_module.JSONDecodeError:
                            pass
                        i += 1

                if _is_allowed(action_type):
                    actions.append({"type": action_type, "params": params})
                else:
                    if action_type in self.VALID_ACTIONS:
                        logger.warning(f"⛔ Tier/domain blocked action: '{action_type}'")
                    else:
                        logger.warning(f"Ignoring invalid action: '{action_type}'")
            i += 1

        return actions


class AgentContext:
    """Context passed to plugin agents for execution — with SoM + verification support."""
    
    def __init__(
        self,
        session_id: str,
        agent_id: str,
        engine: ExecutionEngine,
        llm: LLMClient,
        os_controller: OSController,
        screenshot: ScreenshotCapture,
        som_engine=None,
        agent_profile=None,
    ):
        self.session_id = session_id
        self.agent_id = agent_id
        self.engine = engine
        self.llm = llm
        self.os = os_controller
        self.screenshot = screenshot
        self._som = som_engine
        self._last_som_result = None
        self._last_action_success: Optional[bool] = None
        self._action_failure_streak = 0
        # Tier awareness
        self.agent_profile = agent_profile
        self.tier = agent_profile.tier if agent_profile else "F"
        self.domain = agent_profile.domain if agent_profile else "general"

    async def log(self, message: str, level: str = "INFO"):
        await self.engine.log(self.session_id, message, level, "AGENT", self.agent_id)

    async def send_screenshot(self):
        await self.engine.send_screenshot(self.session_id)

    async def ask_llm(self, messages: list[dict], screenshot: bool = False) -> str:
        screen_b64 = None
        if screenshot:
            await self.engine._wait_for_ui_settle(max_wait=1.0)
            # Prefer SoM-annotated screenshot (numbered elements)
            if self._som and self._som.enabled:
                sr = self._som.capture_som()
                if sr and sr.annotated_image:
                    self._last_som_result = sr
                    screen_b64 = base64.b64encode(sr.annotated_image).decode("utf-8")
            # Fallback to regular screenshot
            if not screen_b64:
                img = self.screenshot.capture()
                if img:
                    screen_b64 = base64.b64encode(img).decode("utf-8")
        resp = await self.llm.chat(messages=messages, screenshot_b64=screen_b64)
        return resp.get("content", "")

    async def ask_llm_with_verification(
        self, messages: list[dict], action_description: str = ""
    ) -> str:
        """
        Ask LLM with a fresh screenshot AND a verification prompt appended.
        Forces the LLM to analyze the current screen state.
        """
        await self.engine._wait_for_ui_settle(max_wait=1.0)
        img = self.screenshot.capture()
        screen_b64 = None
        if img:
            screen_b64 = base64.b64encode(img).decode("utf-8")

        if action_description:
            verify_prompt = (
                f"Previous action: {action_description}\n"
                f"LOOK at the screenshot and describe what you see. "
                f"Did the action work as expected? What should happen next?"
            )
            messages = messages + [{"role": "user", "content": verify_prompt}]

        resp = await self.llm.chat(messages=messages, screenshot_b64=screen_b64)
        return resp.get("content", "")

    def resolve_som_action(self, action: dict) -> dict:
        """Resolve element-based actions (click_element) to coordinate-based actions."""
        atype = action.get("type", "")
        params = action.get("params", {})
        if atype.endswith("_element"):
            if self._last_som_result:
                eid = params.get("id")
                if eid is not None:
                    el = self._last_som_result.element_map.get(int(eid))
                    if el:
                        base = atype.replace("_element", "")
                        new_params = {"x": el.cx, "y": el.cy}
                        for k, v in params.items():
                            if k != "id":
                                new_params[k] = v
                        return {"type": base, "params": new_params}
                # element not found – fallback to base action type
                logger.warning(f"SoM element #{params.get('id')} not found, falling back")
            else:
                # SoM unavailable – strip _element suffix
                logger.warning(f"SoM unavailable for '{atype}', stripping _element suffix")
            # In both fallback cases, strip _element and pass through
            base = atype.replace("_element", "")
            fallback_params = {k: v for k, v in params.items() if k != "id"}
            return {"type": base, "params": fallback_params}
        return action

    def get_som_description(self) -> str:
        """Return latest SoM element description, or empty string."""
        if self._last_som_result and self._last_som_result.description:
            return self._last_som_result.description
        return ""

    def click(self, x: int, y: int, button: str = "left"):
        result = self.os.execute_action("click", {"x": x, "y": y, "button": button})
        self._track_action_result(result)
        return result

    def type_text(self, text: str):
        result = self.os.execute_action("type_text", {"text": text})
        self._track_action_result(result)
        return result

    def press_key(self, key: str):
        result = self.os.execute_action("press_key", {"key": key})
        self._track_action_result(result)
        return result

    def hotkey(self, *keys):
        result = self.os.execute_action("hotkey", {"keys": list(keys)})
        self._track_action_result(result)
        return result

    def move_mouse(self, x: int, y: int):
        result = self.os.execute_action("move_mouse", {"x": x, "y": y})
        self._track_action_result(result)
        return result

    def scroll(self, clicks: int):
        result = self.os.execute_action("scroll", {"clicks": clicks})
        self._track_action_result(result)
        return result

    def open_app(self, name: str):
        result = self.os.execute_action("open_app", {"name": name})
        self._track_action_result(result)
        return result

    def get_mouse_position(self) -> tuple[int, int]:
        return self.os.get_mouse_position()

    def get_screen_size(self) -> tuple[int, int]:
        return self.os.get_screen_size()

    @property
    def action_failure_streak(self) -> int:
        return self._action_failure_streak

    def _track_action_result(self, result):
        """Track action success/failure for streak detection."""
        success = result.get("success", False) if isinstance(result, dict) else True
        if success:
            self._action_failure_streak = 0
            self._last_action_success = True
        else:
            self._action_failure_streak += 1
            self._last_action_success = False
