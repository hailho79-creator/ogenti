"""
Research Agent v2 — Tier A (Premium mid, $19.99)
Slug: research_agent

Domain: research
Engines: Vision + SoM + Planner (NO memory)
Tools: web_extract, source_credibility, citation_format, save_source, fact_cross_reference,
       compare_sources, research_timeline, gap_analysis, browser_navigate, google_search,
       extract_page_text, open_new_tab, summarize_content (13 tools)
Actions: Research domain (browser, typing, scrolling. NO run_command, NO drag)

v2 — NOW WITH REAL BROWSER INTELLIGENCE:
- Knows to open Chrome FIRST before anything else
- Knows Ctrl+L → type URL → Enter workflow
- Forces minimum 2 website visits before allowing completion
- Compiles research into Notepad report
- Prevents premature TASK_COMPLETE
"""

import asyncio
import json
from plugins.base_plugin import BasePlugin

try:
    from core.engine import AgentContext
    from core.planner_engine import PlannerEngine
except ImportError:
    AgentContext = None
    PlannerEngine = None

try:
    from core.dynamic_intelligence import DynamicIntelligence, ThinkingMode, ComplexityLevel, Context
    from core.adaptive_reasoning import AdaptiveReasoning, CommandComplexity, ReasoningType
    from core.learning_engine import LearningEngine
    HAS_INTELLIGENCE = True
except ImportError:
    HAS_INTELLIGENCE = False


class ResearchAgent(BasePlugin):
    name = "Research Agent"
    description = "Premium research agent with browser intelligence, planning, source credibility scoring, and citation tools."
    version = "4.2.0"
    slug = "research_agent"

    async def execute(self, ctx: "AgentContext", prompt: str, config: dict):
        max_steps = self.get_max_steps(config)
        max_retries = self.get_max_retries()
        delay = self.get_action_delay()
        
        # Reset tracking
        self.reset_tracking()

        await ctx.log(f"◆ {self.name} v{self.version} [Tier {self.tier}/{self.domain}]")
        await ctx.log(f"  Steps: {max_steps} | Tools: {[t.name for t in self.tools]}")

        # Detect task type
        task_type = self._detect_task_type(prompt)
        if task_type not in ("research", "browsing"):
            task_type = "research"  # Force research strategy

        # ── PLANNER: Create research strategy (Tier A has planner) ──
        plan = None
        plan_text = ""
        if self._engine_flags.get("planner") and PlannerEngine:
            planner = PlannerEngine(max_replans=self._tier_config.max_replans)
            plan = await planner.create_plan(
                ctx.llm, prompt,
                context="Research task. Browser-based. No terminal. Plan search queries, sources, compilation."
            )
            plan_text = "\n\nResearch Plan:\n" + "\n".join(
                f"[{s.step_id}] {'✓' if s.status=='completed' else '→' if s.status=='running' else '○'} {s.description}"
                for s in plan.steps
            )
            await ctx.log(f"  Plan: {len(plan.steps)} steps")

        # Extract search query from prompt
        search_query = prompt
        for prefix in ["research", "find information about", "search for", "look up", "investigate"]:
            if prompt.lower().startswith(prefix):
                search_query = prompt[len(prefix):].strip()
                break

        system_prompt = self._build_base_system_prompt(
            task_type=task_type,
            extra_context=f"""
╔══════════════════════════════════════════════════════════════════════╗
║         RESEARCH AGENT — SPECIALIZED INSTRUCTIONS                   ║
╚══════════════════════════════════════════════════════════════════════╝

You are a RESEARCH SPECIALIST. Your job is to find REAL information from the 
internet and compile a comprehensive, factual research report.

═══ YOUR EXACT WORKFLOW (follow this PRECISE order) ═══

PHASE 1 — OPEN BROWSER (Steps 1-3):
  Step 1: ACTION: open_app    PARAMS: {{"name": "chrome"}}
  Step 2: ACTION: wait        PARAMS: {{"seconds": 3}}
  Step 3: VERIFY — you should see Chrome/Edge window with address bar.
          ⚠ If you see File Explorer → WRONG! Do: ACTION: open_app PARAMS: {{"name": "msedge"}}
          ⚠ If you see Ogenti dark chat window → IGNORE! Do: ACTION: hotkey PARAMS: {{"keys": ["alt", "tab"]}}

PHASE 2 — SEARCH GOOGLE (Steps 4-7):
  Step 4: ACTION: hotkey      PARAMS: {{"keys": ["ctrl", "l"]}}   ← MUST focus address bar!
  Step 5: ACTION: type_text   PARAMS: {{"text": "https://www.google.com/search?q={search_query.replace(' ', '+')}"}}
  Step 6: ACTION: press_key   PARAMS: {{"key": "enter"}}
  Step 7: ACTION: wait        PARAMS: {{"seconds": 3}}

PHASE 3 — READ SEARCH RESULTS (Steps 8-14):
  Step 8:  Look at the screenshot. Google shows:
           • Blue text = clickable links (your targets!)
           • Green URL text below = website address  
           • Gray snippets = preview text
           • "Ad" labels = ADVERTISEMENTS — SKIP THESE!
  Step 9:  Click FIRST relevant blue link using element [ID]:
           ACTION: click_element PARAMS: {{"id": <the number>}}
  Step 10: ACTION: wait       PARAMS: {{"seconds": 3}}
  Step 11: Scroll and read content. Tag discoveries:
           FINDING: [specific fact, number, or data point you found]
  Step 12: Go back to results:
           ACTION: hotkey     PARAMS: {{"keys": ["alt", "left"]}}
           ACTION: wait       PARAMS: {{"seconds": 2}}
  Step 13: Click SECOND relevant result. Read and tag findings.
  Step 14: Go back. Click THIRD result if needed for more data.

PHASE 4 — COMPILE REPORT (Steps 15-20):
  Step 15: ACTION: open_app   PARAMS: {{"name": "notepad"}}
  Step 16: ACTION: wait       PARAMS: {{"seconds": 2}}
  Step 17: ACTION: click      PARAMS: {{"x": 400, "y": 400}}  ← click text area
  Step 18: ACTION: type_text  PARAMS: {{"text": "YOUR COMPLETE RESEARCH REPORT"}}
           
           ★★★ Report MUST include:
           • Title of the research topic
           • Introduction / overview
           • Key findings organized by theme
           • Specific facts, numbers, dates, names from sources
           • URLs of sources visited
           • Conclusion / summary
           • Minimum 500 characters of REAL content
           
  Step 19: ACTION: hotkey     PARAMS: {{"keys": ["ctrl", "s"]}}
  Step 20: If Save As dialog → type filename → press Enter

═══ RESEARCH TOOL USAGE ═══

You have specialized research tools. Use them to ENHANCE your research:

  • google_search     — Generates optimized Google search URLs
  • web_extract       — Extracts structured data from copied page content
  • source_credibility— Scores source reliability (1-10 scale)
  • save_source       — Bookmarks important sources with notes
  • citation_format   — Creates proper citations (APA/MLA/Chicago)
  • fact_cross_reference — Verifies claims across saved sources
  • summarize_content — Creates concise summaries of long text
  • compare_sources   — Compares data between multiple sources

Usage format:
  TOOL: google_search
  TOOL_PARAMS: {{"query": "your search query"}}

═══ RESEARCH QUALITY STANDARDS ═══

  ✓ Visit at least 2 different websites (preferably 3+)
  ✓ Tag at least 3 findings with FINDING: prefix
  ✓ Cross-reference claims when possible
  ✓ Score source credibility for each source visited
  ✓ Write a report with REAL factual content (not placeholder text)
  ✓ Include source URLs in the report

  ✗ NEVER fabricate information you didn't actually read
  ✗ NEVER say TASK_COMPLETE before compiling a report
  ✗ NEVER open File Explorer for research — use BROWSER only
  ✗ NEVER skip the Notepad compilation step

═══ DOMAIN BOUNDARIES ═══

  You are a RESEARCHER. You browse the web and compile findings.
  You CANNOT run terminal commands (run_command is not in your allowed actions).
  You CANNOT write code or do file management.
  You CAN: open_app, click, type_text, scroll, hotkey, press_key, wait, focus_window.
{plan_text}""")

        # Track research metrics
        findings = []
        sources_count = 0
        urls_visited = []
        browser_opened = False
        report_started = False

        # ═══ DYNAMIC INTELLIGENCE LAYER ═══
        dynamic_intelligence = None
        adaptive_reasoning = None
        learning_engine = None
        if HAS_INTELLIGENCE:
            dynamic_intelligence = DynamicIntelligence()
            adaptive_reasoning = AdaptiveReasoning()
            learning_engine = LearningEngine()
            
            # Create context for intelligence systems
            context = Context(
                task_type=task_type,
                current_state="starting",
                previous_actions=[],
                environment={"browser_available": True},
                constraints=["no_terminal", "browser_only"],
                goals=["find_information", "compile_report"]
            )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": self._build_initial_user_message(prompt, task_type)},
        ]

        action_failure_streak = 0
        consecutive_empty = 0

        for step in range(max_steps):
            if step > 0:
                await asyncio.sleep(delay)

            # Update plan step context
            step_context = ""
            if plan:
                ready = plan.get_ready_steps()
                if ready:
                    ready[0].status = "running"
                    step_context = f" [Plan step: {ready[0].description}]"

            # ═══ DYNAMIC INTELLIGENCE PROCESSING ═══
            if HAS_INTELLIGENCE and dynamic_intelligence and adaptive_reasoning:
                try:
                    # Update context with current state
                    context.current_state = f"step_{step+1}"
                    context.previous_actions = [{"action": a.get("action", ""), "success": a.get("success", True)} for a in self._actions_executed_history] if hasattr(self, '_actions_executed_history') else []
                    
                    # Get intelligent response
                    intelligence_response = dynamic_intelligence.get_intelligent_response(prompt, context)
                    
                    # Apply adaptive reasoning to command
                    reasoning_result = adaptive_reasoning.apply_reasoning(prompt, context.__dict__)
                    
                    # Get learning-based adaptations
                    if learning_engine:
                        adaptations = learning_engine.get_adaptations(task_type, context.__dict__)
                        if adaptations:
                            adaptation_msg = "🧠 LEARNING ADAPTATIONS:\n" + "\n".join([f"• {a['recommendation']}" for a in adaptations[:3]])
                            messages.append({"role": "user", "content": adaptation_msg})
                    
                    # Add intelligence insights to context
                    intelligence_msg = f"🧠 INTELLIGENCE ANALYSIS:\n"
                    intelligence_msg += f"• Complexity: {intelligence_response['complexity']}/5\n"
                    intelligence_msg += f"• Thinking Mode: {intelligence_response['thinking_mode']}\n"
                    intelligence_msg += f"• Reasoning Type: {reasoning_result['reasoning_type']}\n"
                    intelligence_msg += f"• Command Complexity: {reasoning_result['complexity']}\n"
                    intelligence_msg += f"• Estimated Time: {reasoning_result.get('estimated_total_time', 0):.1f}s\n"
                    
                    if intelligence_response['strategy']['approach']:
                        intelligence_msg += f"• Strategy: {intelligence_response['strategy']['approach']}\n"
                    
                    messages.append({"role": "user", "content": intelligence_msg})
                    
                    # Store current context for learning
                    current_context = context.__dict__.copy()
                    
                except Exception as e:
                    await ctx.log(f"Dynamic intelligence error: {e}", "WARN")

            response = await ctx.ask_llm(messages, screenshot=True)
            messages.append({"role": "assistant", "content": response})

            if len(messages) > self._tier_config.max_message_history:
                # Intelligent context trimming with learning preservation
                max_h = self._tier_config.max_message_history
                if HAS_INTELLIGENCE and learning_engine:
                    dropped_count = len(messages) - max_h + 2
                    dropped = messages[1:dropped_count + 1]
                    
                    # Build intelligent summary
                    summary_parts = [
                        f"╔══ INTELLIGENT CONTEXT SUMMARY ══╗",
                        f"Task: {prompt}",
                        f"Intelligence Mode: {dynamic_intelligence.current_mode.value if dynamic_intelligence else 'unknown'}",
                    ]
                    
                    # Add learning insights
                    if learning_engine:
                        metrics = learning_engine.get_performance_metrics(task_type)
                        if task_type in metrics:
                            summary_parts.append(f"Success Rate: {metrics[task_type]['success_rate']:.1%}")
                    
                    summary_parts.append("╚══════════════════════════════════╝")
                    
                    summary_msg = {"role": "user", "content": "\n".join(summary_parts)}
                    messages = [messages[0], summary_msg] + messages[dropped_count + 1:]
                else:
                    messages = [messages[0]] + messages[-(max_h - 1):]

            # Extract findings and update learning
            if "FINDING:" in response:
                for line in response.split("\n"):
                    if line.strip().startswith("FINDING:"):
                        finding = line.split("FINDING:", 1)[1].strip()
                        findings.append(finding)
                        
                        # Update learning engine with finding
                        if HAS_INTELLIGENCE and learning_engine:
                            learning_engine.add_experience(
                                task_type=task_type,
                                command=prompt,
                                context=current_context if 'current_context' in locals() else {},
                                action="extract_finding",
                                result={"success": True, "finding": finding},
                                confidence=0.8
                            )

            # Check for completion — WITH VERIFICATION
            if "TASK_COMPLETE" in response.upper():
                allowed, reason = self._verify_completion_allowed(task_type)
                if allowed and sources_count >= 2 and self._has_typed_content:
                    await ctx.log(f"✓ Research complete — {len(findings)} findings, {sources_count} sources")
                    break
                else:
                    # Not enough work done
                    if sources_count < 2:
                        msg = f"❌ Cannot complete yet. Only {sources_count} sources visited. Need at least 2. Go back to Chrome and visit more sources."
                    elif not self._has_typed_content:
                        msg = "❌ Cannot complete yet. You haven't compiled your findings. Open Notepad and write a research report."
                    else:
                        msg = f"❌ Cannot complete: {reason}"
                    messages.append({"role": "user", "content": msg})
                    continue

            actions = self._parse_actions(response)
            if not actions:
                consecutive_empty += 1
                if consecutive_empty >= 3:
                    if not browser_opened:
                        messages.append({"role": "user", "content": "You MUST start by opening a browser!\nACTION: open_app\nPARAMS: {\"name\": \"chrome\"}\nDo this NOW."})
                    elif sources_count < 2:
                        messages.append({"role": "user", "content": "Search Google and visit sources. Use Ctrl+L to type in the address bar."})
                    else:
                        messages.append({"role": "user", "content": "Compile your findings now. Open Notepad and write the research report."})
                    consecutive_empty = 0
                else:
                    msg = self._get_unstuck_message(action_failure_streak, consecutive_empty, task_type)
                    messages.append({"role": "user", "content": msg})
                continue
            consecutive_empty = 0

            for action in actions:
                if action["type"] == "__tool__":
                    tool_name = action["tool_name"]
                    await ctx.log(f"  🔍 Tool: {tool_name}", "INFO")
                    result = await self._execute_tool(tool_name, action["params"])

                    if tool_name == "source_credibility" and result.get("success"):
                        sources_count += 1
                        msg = f"Source scored: {result['credibility_score']}/10 ({result['label']}) — {result.get('url', '')[:60]}"
                    elif tool_name == "save_source" and result.get("success"):
                        msg = f"Source saved. Total: {result['total_sources']}"
                    elif tool_name == "fact_cross_reference" and result.get("success"):
                        msg = f"Fact check: {result['confidence']} confidence — {result['supporting_sources']} supporting sources"
                    elif tool_name == "citation_format" and result.get("success"):
                        msg = f"Citation: {result['citation']}"
                    elif tool_name == "google_search" and result.get("success"):
                        msg = f"Search URL ready: {result.get('search_url', '')}. Now execute the steps to navigate there."
                    elif tool_name == "summarize_content" and result.get("success"):
                        msg = f"Summary: {'; '.join(result.get('key_points', [])[:3])}"
                    else:
                        msg = f"Tool result: {json.dumps(result)[:400]}"

                    messages.append({"role": "user", "content": msg + "\nContinue research..."})
                    continue

                atype, params = action["type"], action["params"]
                resolved = ctx.resolve_som_action(action) if hasattr(ctx, 'resolve_som_action') else action
                atype, params = resolved["type"], resolved["params"]

                # Track research-specific actions
                if atype == "open_app":
                    app_name = params.get("name", "").lower()
                    if app_name in ("chrome", "msedge", "firefox", "edge", "browser"):
                        browser_opened = True
                    if app_name in ("notepad", "code", "notepad++"):
                        report_started = True

                await ctx.log(f"  Step {step+1}: {atype}", "INFO")

                success = False
                for attempt in range(max_retries + 1):
                    result = await self._execute_action(ctx, atype, params)
                    if result.get("blocked"):
                        messages.append({"role": "user", "content": f"⚠ {result['error']}\nYou are a RESEARCHER. Browse and type only."})
                        break
                    if result.get("success", True):
                        success = True
                        break
                    if attempt < max_retries:
                        await asyncio.sleep(1)

                await asyncio.sleep(0.5)
                await ctx.send_screenshot()

                if success:
                    action_failure_streak = 0
                    
                    # Update learning engine with successful action
                    if HAS_INTELLIGENCE and learning_engine:
                        learning_engine.add_experience(
                            task_type=task_type,
                            command=prompt,
                            context=current_context if 'current_context' in locals() else {},
                            action=f"{atype}_{str(params)[:100]}",
                            result={"success": True, "duration": 0.5},
                            confidence=0.7
                        )
                    
                    # Track URLs in learning context
                    if HAS_INTELLIGENCE and learning_engine:
                        if atype in ("type_text", "type_text_fast"):
                            typed = params.get("text", "")
                            if typed.startswith("http") or "google.com" in typed:
                                learning_engine.add_experience(
                                    task_type=task_type,
                                    command="url_navigation",
                                    context=current_context if 'current_context' in locals() else {},
                                    action="navigate_to_url",
                                    result={"success": True, "url": typed[:200]},
                                    confidence=0.9
                                )
                    
                    # Smart context-aware feedback
                    if atype == "open_app":
                        app_name = params.get("name", "")
                        if app_name in ("chrome", "msedge", "edge", "firefox"):
                            messages.append({"role": "user", "content": f"Browser opened. Now press Ctrl+L to focus the address bar, then type a search URL."})
                        elif app_name in ("notepad", "code"):
                            messages.append({"role": "user", "content": f"Editor opened. Now type your research report with findings from {sources_count} sources."})
                        else:
                            messages.append({"role": "user", "content": f"'{atype}' done. Continue.{step_context}"})
                    elif atype in ("type_text", "type_text_fast"):
                        text = params.get("text", "")
                        if "google.com" in text or "search" in text.lower():
                            messages.append({"role": "user", "content": "URL typed. Press Enter to navigate."})
                        else:
                            messages.append({"role": "user", "content": f"Typed text. Continue writing or take next action.{step_context}"})
                    elif atype == "press_key" and params.get("key") == "enter":
                        messages.append({"role": "user", "content": "Enter pressed. Wait for page to load (2-3 seconds), then examine the screen."})
                    elif atype == "click" or atype == "click_element":
                        messages.append({"role": "user", "content": f"Clicked. Did the page change? Read what loaded. If it's a search result, look for useful information. Scroll down to read more."})
                    elif atype == "scroll":
                        messages.append({"role": "user", "content": "Scrolled. Read the new content visible on screen. Note any key findings with 'FINDING:' prefix."})
                    else:
                        messages.append({"role": "user", "content": f"'{atype}' done. Check page.{step_context}"})
                else:
                    action_failure_streak += 1
                    
                    # Update learning engine with failed action
                    if HAS_INTELLIGENCE and learning_engine:
                        learning_engine.add_experience(
                            task_type=task_type,
                            command=prompt,
                            context=current_context if 'current_context' in locals() else {},
                            action=f"{atype}_{str(params)[:100]}",
                            result={"success": False, "error": "Action failed"},
                            confidence=0.3
                        )
                    
                    msg = self._get_unstuck_message(action_failure_streak, 0, task_type)
                    messages.append({"role": "user", "content": msg})

            # Mark plan step complete
            if plan:
                ready = plan.get_ready_steps()
                if ready and ready[0].status == "running":
                    ready[0].status = "completed"

        await ctx.send_screenshot()
        
        # Final learning summary
        if HAS_INTELLIGENCE and learning_engine:
            learning_summary = learning_engine.get_learning_summary()
            await ctx.log(f"◆ LEARNING SUMMARY: {learning_summary['total_experiences']} experiences, {learning_summary['total_patterns']} patterns learned")
        
        await ctx.log(f"◆ {self.name} finished — {len(findings)} findings, {sources_count} sources scored, {self._actions_executed} actions")
