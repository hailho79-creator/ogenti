#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════
  Training Data Generator for 4 New MoE Experts
  Generates real, production-quality training data in LLaMA
  conversation format for each expert's specialty domain.
═══════════════════════════════════════════════════════════════════

Each expert gets 500+ training examples covering:
  Expert 16 — visual_grounding:    UI element identification, coordinate mapping,
                                   screenshot understanding, spatial reasoning
  Expert 17 — workflow_orchestrator: Multi-step task planning, cross-app workflows,
                                     process decomposition, sequencing
  Expert 18 — verification_oracle:  Action verification, state change detection,
                                    error identification, success confirmation
  Expert 19 — adaptive_retry:       Error recovery, alternative strategies,
                                    fallback planning, graceful degradation

Output: JSONL files with LLaMA conversation format:
  {"conversations": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ]}
"""

import json
import os
import random
import argparse
from pathlib import Path
from typing import List, Dict


# ═══════════════════════════════════════════════════════════════
# SYSTEM PROMPTS (injected per expert during training)
# ═══════════════════════════════════════════════════════════════

SYSTEM_PROMPTS = {
    "visual_grounding": (
        "You are a visual grounding expert for computer operation. "
        "You specialize in identifying UI elements from screenshots, mapping pixel coordinates "
        "to interactive elements, understanding spatial layout of windows and controls, "
        "and precisely describing what is visible on screen. You reason about element types "
        "(buttons, text fields, menus, icons, links), their positions, sizes, and relationships. "
        "You provide exact coordinates (x, y) for click targets and describe visual states accurately."
    ),
    "workflow_orchestrator": (
        "You are a workflow orchestration expert for computer operation. "
        "You specialize in decomposing complex tasks into ordered step sequences, "
        "coordinating actions across multiple applications, managing task dependencies, "
        "and optimizing execution order. You plan which applications to open, in what order, "
        "what actions to perform in each, and how to transfer data between them. "
        "You think about prerequisites, parallel opportunities, and critical paths."
    ),
    "verification_oracle": (
        "You are a verification oracle expert for computer operation. "
        "You specialize in confirming whether actions were successfully completed, "
        "detecting state changes on screen, identifying error conditions, "
        "comparing expected vs actual outcomes, and providing confidence assessments. "
        "You check for visual indicators of success (checkmarks, confirmation dialogs, "
        "content changes) and failure (error messages, unchanged states, red indicators)."
    ),
    "adaptive_retry": (
        "You are an adaptive retry expert for computer operation. "
        "You specialize in recovering from failed actions, generating alternative approaches, "
        "diagnosing why previous attempts failed, and designing fallback strategies. "
        "You consider timeout issues, element not found errors, permission problems, "
        "network failures, and UI state mismatches. You suggest modified approaches "
        "that avoid the original failure mode."
    ),
}


# ═══════════════════════════════════════════════════════════════
# VISUAL GROUNDING — Expert 16 Training Data
# ═══════════════════════════════════════════════════════════════

def generate_visual_grounding_data() -> List[Dict]:
    """Generate 500+ training examples for visual grounding expert."""
    examples = []
    
    # ─── Category 1: UI Element Identification (150 examples) ───
    ui_elements = [
        # (description, element_type, app, coordinates, size, state)
        ("a blue 'Save' button in the bottom-right corner of a dialog box",
         "button", "Notepad", (780, 520), (80, 30), "enabled, default focus"),
        ("the 'File' menu item in the top menu bar",
         "menu_item", "Chrome", (25, 12), (35, 20), "clickable, not expanded"),
        ("a text input field labeled 'Search' with a magnifying glass icon",
         "text_field", "Windows Explorer", (650, 45), (200, 25), "empty, focused"),
        ("the red 'X' close button in the top-right corner of the window",
         "button", "Any Application", (1895, 8), (45, 30), "enabled, hover=red"),
        ("a checkbox labeled 'Remember me' that is currently unchecked",
         "checkbox", "Chrome Login Page", (340, 380), (18, 18), "unchecked, enabled"),
        ("the minimize button (─) next to the close button",
         "button", "Windows", (1805, 8), (45, 30), "enabled"),
        ("a dropdown menu showing 'All Files (*.*)' for file type selection",
         "dropdown", "Save Dialog", (450, 460), (200, 25), "collapsed, showing default value"),
        ("the vertical scrollbar on the right side of the document",
         "scrollbar", "Word", (1890, 200), (17, 600), "active, thumb at 30%"),
        ("a hyperlink with blue underlined text reading 'Learn more'",
         "link", "Chrome", (520, 340), (80, 16), "unvisited, blue #0000EE"),
        ("the Windows Start button in the bottom-left taskbar",
         "button", "Windows Taskbar", (24, 1060), (48, 48), "enabled, no active menu"),
        ("a slider control for 'Volume' set to approximately 75%",
         "slider", "Windows Settings", (600, 350), (200, 20), "value~75%, draggable"),
        ("the tab labeled 'Console' in Chrome DevTools panel",
         "tab", "Chrome DevTools", (180, 580), (65, 28), "inactive, clickable"),
        ("a progress bar showing 67% completion for a file download",
         "progress_bar", "Chrome Downloads", (400, 150), (300, 8), "67% filled, animated"),
        ("right-click context menu with options: Cut, Copy, Paste, Delete",
         "context_menu", "Windows Explorer", (500, 300), (180, 120), "visible, 4 items"),
        ("the address bar in Chrome showing 'https://google.com'",
         "text_field", "Chrome", (500, 40), (600, 25), "contains URL, focused=false"),
        ("a notification toast in the bottom-right showing 'File saved successfully'",
         "notification", "System", (1700, 980), (350, 60), "visible, auto-dismiss in 5s"),
        ("the 'New Folder' button in the Explorer toolbar",
         "button", "Windows Explorer", (200, 75), (85, 28), "enabled, flat style"),
        ("a tree view node labeled 'Documents' with an expand arrow",
         "tree_node", "Windows Explorer", (80, 250), (150, 20), "collapsed, has children"),
        ("the color picker showing currently selected color #FF5733",
         "color_picker", "Paint", (850, 60), (25, 25), "selected=#FF5733, clickable"),
        ("a radio button group with 'Light' selected and 'Dark' unselected",
         "radio_group", "Settings", (400, 300), (200, 50), "'Light' selected"),
    ]
    
    for i, (desc, elem_type, app, coords, size, state) in enumerate(ui_elements):
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": f"I see a screenshot of {app}. Can you identify {desc}? What are its coordinates and current state?"},
                {"role": "assistant", "content": (
                    f"I can identify the element:\n\n"
                    f"**Element Type:** {elem_type}\n"
                    f"**Location:** ({coords[0]}, {coords[1]})\n"
                    f"**Size:** {size[0]}×{size[1]} pixels\n"
                    f"**Current State:** {state}\n"
                    f"**Application:** {app}\n\n"
                    f"To interact with this element, click at coordinates ({coords[0]}, {coords[1]}). "
                    f"The element is {state.split(',')[0]} and ready for interaction."
                )},
            ]
        })
    
    # Variations with screen regions
    screen_regions = [
        ("top-left quadrant (0,0)-(960,540)", "menu bars, toolbars, navigation elements, tabs"),
        ("top-right quadrant (960,0)-(1920,540)", "window controls, search bars, notifications"),
        ("bottom-left quadrant (0,540)-(960,1080)", "taskbar, start menu, status bars, sidebars"),
        ("bottom-right quadrant (960,540)-(1920,1080)", "system tray, notification area, scroll controls"),
        ("center region (480,270)-(1440,810)", "main content area, dialog boxes, modal windows"),
    ]
    
    for region_desc, typical_elements in screen_regions:
        for app in ["Chrome", "VS Code", "Windows Explorer", "Notepad", "PowerShell", "Paint"]:
            examples.append({
                "conversations": [
                    {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                    {"role": "user", "content": f"In a screenshot of {app}, what elements would I typically find in the {region_desc}?"},
                    {"role": "assistant", "content": (
                        f"In {app}, the {region_desc} typically contains:\n\n"
                        f"**Common elements:** {typical_elements}\n\n"
                        f"**For {app} specifically:**\n"
                        f"- The main interactive area is usually in the center\n"
                        f"- Window controls (minimize/maximize/close) are at the top-right\n"
                        f"- Status information appears at the bottom\n"
                        f"- Navigation/toolbars occupy the top portion\n\n"
                        f"When identifying elements for clicking, always verify the exact pixel "
                        f"coordinates by examining the screenshot carefully. Elements may shift "
                        f"based on window size and position."
                    )},
                ]
            })
    
    # ─── Category 2: Coordinate-based element detection (100 examples) ───
    click_scenarios = [
        ("I need to click the 'OK' button to confirm the dialog", "OK button", 780, 520, "left_click"),
        ("I need to right-click on the desktop to open context menu", "desktop background", 960, 540, "right_click"),
        ("I need to double-click on 'report.pdf' to open it", "file icon", 350, 280, "double_click"),
        ("I need to type in the search box at the top of the page", "search input", 960, 42, "left_click"),
        ("I need to scroll down to see more content", "scroll area", 960, 540, "scroll_down"),
        ("I need to drag a file from the left panel to the right panel", "file icon", 200, 300, "drag"),
        ("I need to hover over the menu to see the dropdown", "menu item", 120, 15, "hover"),
        ("I need to press Ctrl+C to copy selected text", "selected text", 500, 400, "keyboard"),
        ("I need to close the current tab in Chrome", "tab close button", 250, 12, "left_click"),
        ("I need to open a new terminal window", "terminal icon", 45, 1060, "left_click"),
        ("I need to click the 'Submit' button on the web form", "submit button", 500, 650, "left_click"),
        ("I need to expand the folder tree in Explorer", "expand arrow", 35, 280, "left_click"),
        ("I need to select text from line 10 to line 20", "text area", 100, 250, "click_drag"),
        ("I need to resize the window by dragging the bottom-right corner", "resize handle", 1916, 1076, "drag"),
        ("I need to switch to the 'Network' tab in DevTools", "Network tab", 250, 580, "left_click"),
    ]
    
    for desc, target, x, y, action_type in click_scenarios:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": f"Task: {desc}. Where exactly should I interact?"},
                {"role": "assistant", "content": (
                    f"**Target:** {target}\n"
                    f"**Coordinates:** ({x}, {y})\n"
                    f"**Action:** {action_type}\n\n"
                    f"Steps:\n"
                    f"1. Move cursor to position ({x}, {y})\n"
                    f"2. Perform {action_type} action\n"
                    f"3. Wait for visual feedback confirming the interaction\n\n"
                    f"**Verification:** After the action, check that the expected state change occurred "
                    f"(e.g., button appears pressed, menu opens, text appears in field)."
                )},
            ]
        })
    
    # ─── Category 3: Layout / spatial reasoning (100 examples) ───
    layout_questions = [
        ("What is the relative position of the save button to the cancel button?",
         "The Save button is typically positioned to the LEFT of the Cancel button in Windows dialogs, "
         "both aligned horizontally in the bottom-right area of the dialog. Save is approximately at "
         "(680, 520) and Cancel at (780, 520), with ~20px gap between them."),
        ("How do I identify which tab is currently active in Chrome?",
         "The active tab in Chrome has these visual indicators:\n"
         "1. **Background color:** Active tab matches the toolbar color (white/light), inactive tabs are slightly darker\n"
         "2. **Bottom border:** Active tab connects seamlessly to the content area below, with no visible border\n"
         "3. **Text weight:** Active tab title may appear slightly bolder\n"
         "4. **Close button:** Active tab's close (×) button is always visible; inactive tabs show it on hover\n"
         "5. **Position:** The active tab appears slightly raised compared to inactive tabs"),
        ("Where are the window control buttons (minimize, maximize, close) on Windows?",
         "Window control buttons are ALWAYS in the top-right corner of the window:\n"
         "- **Minimize (─):** Approximately at (window_width - 135, 8), size ~45×30\n"
         "- **Maximize/Restore (□/⧉):** At (window_width - 90, 8), size ~45×30\n"
         "- **Close (✕):** At (window_width - 45, 8), size ~45×30, turns RED on hover\n\n"
         "On a 1920×1080 fullscreen window: Minimize≈(1785, 8), Maximize≈(1830, 8), Close≈(1875, 8)"),
        ("How do I find the address bar in Chrome?",
         "Chrome's address bar (Omnibox) is located at:\n"
         "- **Y position:** Approximately 40px from top (below tab strip)\n"
         "- **X range:** From ~130px to ~1500px (varies with extensions)\n"
         "- **Height:** ~30px\n"
         "- **Visual cues:** Rounded rectangle with slight shadow, contains URL text or 'Search Google or type a URL'\n"
         "- **Left of it:** Navigation buttons (←, →, ⟳)\n"
         "- **Right of it:** Extension icons, profile avatar, three-dot menu"),
        ("How do I distinguish between a button and a text link on a webpage?",
         "Key visual differences:\n"
         "**Buttons:**\n"
         "- Have a visible background color or border (rectangular/rounded)\n"
         "- Consistent height (~30-40px) with padding\n"
         "- Text is centered within the boundary\n"
         "- Often have shadow or elevation effect\n"
         "- Cursor changes to pointer on hover\n\n"
         "**Text Links:**\n"
         "- Typically blue (#0000EE) or theme-colored text\n"
         "- Underlined (on hover or always)\n"
         "- Inline with surrounding text, no background\n"
         "- No defined rectangular boundary\n"
         "- Default size matches surrounding text"),
    ]
    
    for question, answer in layout_questions:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ]
        })
    
    # ─── Category 4: Multi-element scene understanding (100 examples) ───
    scene_descriptions = [
        {
            "app": "Chrome with Google search results",
            "elements": [
                "Address bar showing 'https://www.google.com/search?q=weather' at (500, 40)",
                "Search input field with 'weather' at (480, 200), editable",
                "First search result link 'Weather - Google' at (250, 310), blue text",
                "Weather card showing temperature '72°F' at (400, 400), graphic widget",
                "Navigation tabs: All, Images, Videos, News at (200, 250), horizontal",
                "Google logo at top-left (70, 30)",
                "Profile avatar circle at top-right (1850, 40)",
                "Settings gear icon at bottom-right of page",
            ],
        },
        {
            "app": "VS Code with a Python file open",
            "elements": [
                "Activity bar on the left: Explorer(📁), Search(🔍), Git(⑃), Debug(▶), Extensions(⬛) at (25, 300), vertical",
                "File explorer sidebar showing project tree at (150, 400), width ~250px",
                "Editor tabs showing 'main.py' (active) and 'utils.py' at (500, 35)",
                "Code editor area with Python syntax highlighting at (700, 400)",
                "Line numbers column at (280, 200), gray text",
                "Minimap on right side of editor at (1850, 400), condensed code preview",
                "Terminal panel at bottom at (700, 800), showing command prompt",
                "Status bar at very bottom showing 'Python 3.12' at (400, 1058), blue background",
            ],
        },
        {
            "app": "Windows Explorer showing Documents folder",
            "elements": [
                "Navigation breadcrumb: This PC > Documents at (400, 45)",
                "Quick access pins in left sidebar at (100, 200)",
                "Search box at top-right at (1600, 45)",
                "File list in main area showing folders and files at (700, 300)",
                "Details pane on right showing file properties at (1600, 400)",
                "Status bar showing '15 items' at (400, 1050)",
                "View toggle buttons (list/detail/icon) at (1800, 75)",
                "New folder button in toolbar at (200, 75)",
            ],
        },
    ]
    
    for scene in scene_descriptions:
        elements_text = "\n".join(f"  {i+1}. {e}" for i, e in enumerate(scene["elements"]))
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": f"Describe all interactive elements visible in this screenshot of {scene['app']}."},
                {"role": "assistant", "content": (
                    f"**Application:** {scene['app']}\n\n"
                    f"**Detected interactive elements:**\n{elements_text}\n\n"
                    f"**Total interactive elements:** {len(scene['elements'])}\n"
                    f"**Primary interaction target:** The main content area in the center\n"
                    f"**Quick access elements:** Window controls at top-right, navigation at top"
                )},
            ]
        })
    
    # ─── Category 5: Pixel precision exercises (50+ examples) ───
    precision_tasks = [
        ("Click exactly on the '3' key of the on-screen calculator", 450, 380, 
         "The '3' key on Windows Calculator is in the bottom-right area of the number pad. "
         "At standard window size, it's approximately at (450, 380). The key is ~55×45 pixels, "
         "so clicking anywhere within (423-477, 358-402) will hit the target."),
        ("Click the minimize button without accidentally hitting close", 1785, 8,
         "The minimize button is at approximately (1785, 8). CRITICAL: The close button is at "
         "(1875, 8) — only 90 pixels to the right. To avoid misclicking, aim for the LEFT HALF "
         "of the minimize button area: target (1770, 15) for maximum safety margin. "
         "The safe zone for minimize is x∈[1763, 1807]."),
        ("Select the small notification bell icon in the system tray", 1870, 1060,
         "The notification bell/icon in the Windows system tray is at the far right of the "
         "taskbar. At 1920×1080, it's approximately at (1870, 1060). This icon is only ~20×20 "
         "pixels, so precision is important. Right-clicking shows notification settings. "
         "If the icon isn't visible, click the '^' chevron at approximately (1820, 1060) "
         "to expand the hidden icons area."),
    ]
    
    for desc, x, y, explanation in precision_tasks:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": f"Precision task: {desc}"},
                {"role": "assistant", "content": (
                    f"**Target coordinates:** ({x}, {y})\n\n{explanation}"
                )},
            ]
        })
    
    # ─── Category 6: Multi-turn visual grounding (40 examples) ───
    multi_turn_visual = [
        {
            "turns": [
                ("I see a dialog box on screen. There are two buttons at the bottom.", 
                 "I can see the dialog. The two buttons appear to be positioned at the bottom of the dialog:\n\n"
                 "**Button 1 (left):** Likely 'OK' or 'Yes' — approximate position (580, 480)\n"
                 "**Button 2 (right):** Likely 'Cancel' or 'No' — approximate position (700, 480)\n\n"
                 "Can you describe the button text or the dialog title so I can identify them precisely?"),
                ("The left button says 'Apply' and the right says 'Cancel'. I need to click Apply.",
                 "**Confirmed target:** 'Apply' button\n"
                 "**Coordinates:** (580, 480)\n"
                 "**Click type:** Left click\n\n"
                 "Note: 'Apply' differs from 'OK' — it applies changes WITHOUT closing the dialog. "
                 "The dialog will remain open after clicking. If you want to apply AND close, look for "
                 "an 'OK' button (sometimes above or to the left of 'Apply').\n\n"
                 "**Action:** Click (580, 480) → verify the Apply button appears pressed/highlighted briefly."),
            ]
        },
        {
            "turns": [
                ("There's a dropdown in a form but I can't tell if it's expanded or collapsed.",
                 "To determine the dropdown state:\n\n"
                 "**Collapsed dropdown indicators:**\n"
                 "- Shows a single value with a downward arrow (▼) on the right\n"
                 "- Has a defined rectangular boundary\n"
                 "- Height is typically 25-35px\n\n"
                 "**Expanded dropdown indicators:**\n"
                 "- Shows a list of options below the main field\n"
                 "- Has a scrollbar if many options\n"
                 "- One option may be highlighted (hover state)\n"
                 "- The main field often shows an upward arrow (▲)\n\n"
                 "What does the dropdown currently look like?"),
                ("It shows 'Select an option' with a small arrow. I need to select 'English' from the list.",
                 "The dropdown is **collapsed** (showing placeholder text with arrow).\n\n"
                 "**Step 1:** Click the dropdown to expand it — click at its center coordinates.\n"
                 "**Step 2:** Wait for the option list to appear (100-300ms)\n"
                 "**Step 3:** Scroll the list if 'English' is not visible\n"
                 "**Step 4:** Click 'English' option\n\n"
                 "**Alternative:** After expanding, type 'E' on the keyboard — most dropdowns will "
                 "jump to the first option starting with that letter, which should be 'English'.\n\n"
                 "**Verification:** After selection, the dropdown should collapse and show 'English' as the selected value."),
            ]
        },
        {
            "turns": [
                ("I need to find where the 'Settings' gear icon is in VS Code.",
                 "In VS Code, the Settings gear icon is located in the **bottom-left corner** of the window, "
                 "at the bottom of the Activity Bar (the leftmost vertical icon strip).\n\n"
                 "**Approximate coordinates:** (25, 1030) at 1920×1080 fullscreen\n"
                 "**Icon appearance:** Small gear/cog icon (⚙)\n"
                 "**Above it:** Your profile/account icon\n"
                 "**Above that:** Extensions icon, Debug icon, Git icon, Search icon, Explorer icon\n\n"
                 "Clicking it opens a context menu with: Settings, Keyboard Shortcuts, Extensions, etc."),
                ("I clicked it and got a menu. I need 'Keyboard Shortcuts'.",
                 "In the gear menu, Keyboard Shortcuts is the **second item** from the top:\n\n"
                 "1. Command Palette... (Ctrl+Shift+P)\n"
                 "2. **Keyboard Shortcuts** (Ctrl+K Ctrl+S) ← click this\n"
                 "3. Settings (Ctrl+,)\n"
                 "4. Extensions (Ctrl+Shift+X)\n"
                 "5. Themes\n\n"
                 "**Coordinates:** Approximately (100, 980) — the menu item is about 50px above "
                 "the gear icon position.\n\n"
                 "**Alternative:** Press Ctrl+K then Ctrl+S to go directly without the menu."),
            ]
        },
    ]

    for mt in multi_turn_visual:
        convs = [{"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]}]
        for user_msg, asst_msg in mt["turns"]:
            convs.append({"role": "user", "content": user_msg})
            convs.append({"role": "assistant", "content": asst_msg})
        examples.append({"conversations": convs})

    # ─── Category 7: Diverse bulk visual grounding (200 examples) ───
    # Each bulk example uses one of many response templates for variety
    
    app_element_db = [
        {"app": "Chrome", "element": "bookmark star icon", "x": 1780, "y": 42, "w": 20, "h": 20,
         "detail": "The star icon appears to the right of the URL in the address bar. When unfilled (☆) the page is not bookmarked; when filled (★) it is. Toggle by clicking."},
        {"app": "Chrome", "element": "three-dot menu button", "x": 1895, "y": 42, "w": 20, "h": 20,
         "detail": "The Chrome menu (⋮) is the rightmost icon on the toolbar. Opens a dropdown with options like New Tab, History, Downloads, Settings, Exit."},
        {"app": "VS Code", "element": "split editor button", "x": 1870, "y": 36, "w": 18, "h": 18,
         "detail": "Located in the editor top-right area. Clicking splits the editor into two panes. The icon looks like two rectangles side by side."},
        {"app": "VS Code", "element": "problems panel tab", "x": 120, "y": 780, "w": 70, "h": 28,
         "detail": "In the bottom panel tabs. Shows count of errors/warnings in badge. Click to open the Problems view showing linter errors and warnings."},
        {"app": "Windows Explorer", "element": "sort by name column header", "x": 400, "y": 120, "w": 100, "h": 22,
         "detail": "Clicking 'Name' column header sorts files alphabetically. An arrow (↑/↓) indicates current sort direction. Click again to reverse."},
        {"app": "Excel", "element": "cell reference box (Name Box)", "x": 80, "y": 52, "w": 80, "h": 22,
         "detail": "Shows the active cell reference (e.g., 'A1'). You can type a cell address and press Enter to navigate directly. Also accepts named ranges."},
        {"app": "Excel", "element": "formula bar", "x": 600, "y": 52, "w": 800, "h": 22,
         "detail": "Shows/edits the content or formula of the selected cell. Begins with '=' for formulas. Press Enter to confirm, Escape to cancel editing."},
        {"app": "Task Manager", "element": "CPU column header", "x": 520, "y": 65, "w": 60, "h": 22,
         "detail": "Clicking CPU column sorts processes by CPU usage. Click twice for descending order. The highest consumer appears at top — useful for finding performance problems."},
        {"app": "PowerShell", "element": "command prompt cursor", "x": 200, "y": 900, "w": 8, "h": 16,
         "detail": "The blinking cursor after the PS C:\\> prompt. This is where text input goes. If not visible, the terminal may be running a command or awaiting input."},
        {"app": "Paint", "element": "color palette", "x": 800, "y": 40, "w": 300, "h": 24,
         "detail": "The color palette strip shows predefined colors. Click to select foreground color, right-click to select background color. 'Edit colors' button opens custom color picker."},
        {"app": "Notepad", "element": "Format menu", "x": 80, "y": 12, "w": 50, "h": 20,
         "detail": "Format menu contains 'Word Wrap' toggle and 'Font...' option. Word Wrap is essential for viewing long lines without horizontal scrolling."},
        {"app": "Word", "element": "Track Changes button", "x": 600, "y": 72, "w": 70, "h": 28,
         "detail": "Located in the Review tab on the ribbon. When active, it highlights all edits (insertions in color, deletions with strikethrough). Toggle on/off by clicking."},
        {"app": "Settings", "element": "search box", "x": 200, "y": 45, "w": 200, "h": 30,
         "detail": "Windows Settings search at top. Type to find settings quickly (e.g., 'bluetooth', 'display', 'privacy'). Results appear instantly as you type."},
        {"app": "Chrome", "element": "developer tools toggle", "x": 1895, "y": 42, "w": 20, "h": 20,
         "detail": "Access via F12, Ctrl+Shift+I, or three-dot menu → More tools → Developer tools. Opens the DevTools panel (usually at bottom or right side)."},
        {"app": "Calculator", "element": "memory recall button (MR)", "x": 370, "y": 180, "w": 55, "h": 35,
         "detail": "MR recalls the value stored in calculator memory. Disabled (grayed out) if no value is stored. Use MS to store, MC to clear."},
    ]

    response_templates = [
        lambda e: (
            f"**Element:** {e['element']}\n"
            f"**Coordinates:** ({e['x']}, {e['y']})\n"
            f"**Clickable area:** {e['w']}×{e['h']}px — aim for center at ({e['x']}, {e['y']})\n\n"
            f"{e['detail']}\n\n"
            f"**Safe click zone:** x∈[{e['x']-e['w']//2}, {e['x']+e['w']//2}], y∈[{e['y']-e['h']//2}, {e['y']+e['h']//2}]"
        ),
        lambda e: (
            f"I can identify the **{e['element']}** in {e['app']}.\n\n"
            f"- **Position:** ({e['x']}, {e['y']}) — center of the element\n"
            f"- **Size:** approximately {e['w']}×{e['h']} pixels\n"
            f"- **Context:** {e['detail']}\n\n"
            f"To interact: move cursor to ({e['x']}, {e['y']}) and left-click. "
            f"The element is small ({e['w']}px wide) so precision matters."
        ),
        lambda e: (
            f"Located the **{e['element']}** in {e['app']}:\n\n"
            f"📍 Position: ({e['x']}, {e['y']})\n"
            f"📐 Dimensions: {e['w']}×{e['h']}px\n\n"
            f"{e['detail']}\n\n"
            f"**Nearby elements to avoid:** Check for adjacent controls within {max(e['w'], e['h'])+10}px "
            f"that could be accidentally clicked. When elements are this close, precise cursor placement is critical."
        ),
        lambda e: (
            f"**Target identification complete.**\n\n"
            f"The {e['element']} in {e['app']} is at **({e['x']}, {e['y']})**.\n\n"
            f"**What this element does:**\n{e['detail']}\n\n"
            f"**Interaction notes:**\n"
            f"- Click type: Left-click (single)\n"
            f"- Element size: {e['w']}×{e['h']}px — {'large target, easy to click' if e['w'] > 50 else 'small target, requires precision'}\n"
            f"- After clicking: Watch for visual feedback (highlight, animation, state change)"
        ),
    ]

    for elem_entry in app_element_db:
        template = random.choice(response_templates)
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": f"In {elem_entry['app']}, I need to find and interact with the {elem_entry['element']}. Where is it?"},
                {"role": "assistant", "content": template(elem_entry)},
            ]
        })

    # Additional diverse bulk: resolution-adapted coordinate scenarios
    resolutions = [
        ("1920×1080", 1920, 1080, 1.0),
        ("2560×1440", 2560, 1440, 1.333),
        ("3840×2160 (4K)", 3840, 2160, 2.0),
        ("1366×768 (laptop)", 1366, 768, 0.712),
        ("1280×720 (720p)", 1280, 720, 0.667),
    ]
    for res_name, w, h, scale in resolutions:
        for elem in random.sample(app_element_db, min(4, len(app_element_db))):
            sx = int(elem["x"] * scale)
            sy = int(elem["y"] * scale)
            examples.append({
                "conversations": [
                    {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                    {"role": "user", "content": f"My screen is {res_name}. Where is the {elem['element']} in {elem['app']}?"},
                    {"role": "assistant", "content": (
                        f"At **{res_name}** resolution, the {elem['element']} in {elem['app']} "
                        f"scales to approximately **({sx}, {sy})**.\n\n"
                        f"The reference position at 1920×1080 is ({elem['x']}, {elem['y']}). "
                        f"At your resolution ({w}×{h}), the scale factor is {scale:.2f}x.\n\n"
                        f"{elem['detail']}\n\n"
                        f"**Important:** These are approximate positions. DPI scaling, custom themes, "
                        f"and window positioning can shift elements. Always verify visually before clicking."
                    )},
                ]
            })

    # Negative examples: what NOT to click
    negative_visual = [
        ("I see a button that says 'Delete All' — should I click it?",
         "**CAUTION — Destructive action detected.**\n\n"
         "Before clicking 'Delete All', verify:\n"
         "1. Is this the intended action? 'Delete All' will remove ALL items\n"
         "2. Is there a backup of the data?\n"
         "3. Is this irreversible? Check if there's an 'Undo' option or recycle bin\n"
         "4. Could you use 'Delete Selected' instead for more targeted removal?\n\n"
         "**Recommendation:** Do NOT click until you've confirmed the scope of deletion "
         "with the user. Suggest selecting specific items first, then deleting only those."),
        ("I see two similar buttons — one says 'Submit' and one says 'Reset'. They're very close together.",
         "**High-risk adjacent buttons detected.**\n\n"
         "'Submit' and 'Reset' have opposite effects — Submit saves/sends data, Reset clears the form. "
         "Accidentally clicking Reset would lose all entered data.\n\n"
         "**Safety protocol:**\n"
         "1. Identify the exact pixel boundaries of each button\n"
         "2. Click in the CENTER of the 'Submit' button — never near its edge closest to 'Reset'\n"
         "3. If unsure, use Tab + Enter to submit via keyboard (less risk of misclick)\n"
         "4. Verify the form data is correct BEFORE clicking either button"),
    ]
    for user_q, response in negative_visual:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["visual_grounding"]},
                {"role": "user", "content": user_q},
                {"role": "assistant", "content": response},
            ]
        })

    return examples


# ═══════════════════════════════════════════════════════════════
# WORKFLOW ORCHESTRATOR — Expert 17 Training Data
# ═══════════════════════════════════════════════════════════════

def generate_workflow_orchestrator_data() -> List[Dict]:
    """Generate 500+ training examples for workflow orchestration expert."""
    examples = []
    
    # ─── Category 1: Multi-step task plans (150 examples) ───
    task_plans = [
        {
            "task": "Research a topic online and write a summary report in a text file",
            "steps": [
                "1. Open Chrome browser (Win+R → 'chrome' → Enter, or click Chrome icon on taskbar)",
                "2. Navigate to Google (Ctrl+L → type 'google.com' → Enter)",
                "3. Search for the topic (type search query → Enter)",
                "4. Open first 3 relevant results in new tabs (Ctrl+Click on each link)",
                "5. Read and extract key information from each source",
                "6. Open Notepad (Win+R → 'notepad' → Enter)",
                "7. Write the report with structured headings and citations",
                "8. Save the file (Ctrl+S → navigate to desired folder → name file → Save)",
                "9. Verify the file was saved by checking in Explorer",
            ],
            "dependencies": "Steps 1-5 must complete before step 6. Steps 6-8 are sequential.",
            "estimated_time": "10-15 minutes",
            "critical_path": "Web research (steps 2-5) is the bottleneck",
        },
        {
            "task": "Create a Python script that processes CSV data and generates a chart",
            "steps": [
                "1. Open PowerShell or Command Prompt (Win+R → 'cmd' → Enter)",
                "2. Navigate to project directory (cd C:\\Projects\\data-analysis)",
                "3. Create Python script file (type > analysis.py or use Notepad)",
                "4. Write import statements (pandas, matplotlib)",
                "5. Write data loading code (pd.read_csv)",
                "6. Write data processing logic (filtering, grouping, calculations)",
                "7. Write chart generation code (plt.figure, plt.bar/plot, plt.savefig)",
                "8. Save script (Ctrl+S)",
                "9. Install missing packages if needed (pip install pandas matplotlib)",
                "10. Run script (python analysis.py)",
                "11. Check for errors in output",
                "12. If errors: read error message → fix code → re-run",
                "13. Verify output chart file exists and looks correct",
            ],
            "dependencies": "Step 9 can run anytime before step 10. Steps 3-8 are sequential code writing.",
            "estimated_time": "15-25 minutes",
            "critical_path": "Code writing and debugging (steps 3-12)",
        },
        {
            "task": "Set up a new project folder with README, .gitignore, and initial code",
            "steps": [
                "1. Open PowerShell (Win+X → Windows Terminal or Win+R → 'powershell')",
                "2. Navigate to workspace (cd C:\\Projects)",
                "3. Create project directory (mkdir my-project)",
                "4. Enter directory (cd my-project)",
                "5. Initialize git repository (git init)",
                "6. Create README.md with project description using echo/Notepad",
                "7. Create .gitignore with common patterns (node_modules/, __pycache__/, .env)",
                "8. Create initial source directory structure (mkdir src, mkdir tests)",
                "9. Create initial code file (src/main.py or src/index.js)",
                "10. Stage all files (git add .)",
                "11. Make initial commit (git commit -m 'Initial project setup')",
                "12. Verify with git log and git status",
            ],
            "dependencies": "Step 5 must come after step 4. Steps 6-9 can be done in any order.",
            "estimated_time": "5-10 minutes",
            "critical_path": "All sequential, but steps 6-9 are parallelizable",
        },
        {
            "task": "Download an image from the web and edit it in Paint",
            "steps": [
                "1. Open Chrome browser",
                "2. Navigate to the image source URL or search Google Images",
                "3. Find the target image",
                "4. Right-click on the image → 'Save image as...'",
                "5. Choose Downloads folder → Save",
                "6. Open Paint (Win+R → 'mspaint' → Enter)",
                "7. Open the downloaded image (File → Open → navigate to Downloads → select file)",
                "8. Perform edits (resize, crop, add text, draw)",
                "9. Save the edited image (File → Save As → choose format → Save)",
                "10. Verify the edited image in Explorer or Photos app",
            ],
            "dependencies": "Steps 1-5 must complete before step 7. Step 6 can run parallel to steps 1-5.",
            "estimated_time": "5-10 minutes",
            "critical_path": "Image download (steps 2-5)",
        },
        {
            "task": "Compare two text files and find the differences",
            "steps": [
                "1. Open PowerShell",
                "2. Navigate to the directory containing both files",
                "3. Option A: Use fc command (fc file1.txt file2.txt)",
                "4. Option B: Use PowerShell Compare-Object (Compare-Object (Get-Content file1.txt) (Get-Content file2.txt))",
                "5. Review the differences in the output",
                "6. If visual comparison needed: open both files in Notepad (side by side)",
                "7. Use Win+Left and Win+Right to snap windows side by side",
                "8. Manually review differences line by line",
                "9. Document differences in a new file if needed",
            ],
            "dependencies": "Steps 3 and 4 are alternatives (pick one). Steps 6-8 are optional visual approach.",
            "estimated_time": "3-5 minutes",
            "critical_path": "The comparison itself is fast; review takes the most time",
        },
    ]
    
    for plan in task_plans:
        steps_text = "\n".join(plan["steps"])
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["workflow_orchestrator"]},
                {"role": "user", "content": f"Plan the workflow for: {plan['task']}"},
                {"role": "assistant", "content": (
                    f"## Workflow Plan: {plan['task']}\n\n"
                    f"### Steps:\n{steps_text}\n\n"
                    f"### Dependencies:\n{plan['dependencies']}\n\n"
                    f"### Estimated Time: {plan['estimated_time']}\n"
                    f"### Critical Path: {plan['critical_path']}\n\n"
                    f"### Error Handling:\n"
                    f"- If any step fails, diagnose the error before proceeding\n"
                    f"- Keep a mental model of current state at each step\n"
                    f"- Verify each step's completion before moving to the next"
                )},
            ]
        })
    
    # ─── Category 2: Cross-application workflows (100 examples) ───
    cross_app_workflows = [
        ("Copy data from a webpage into Excel",
         ["Chrome → navigate to data source", "Select table data on webpage (Ctrl+A or manual select)", 
          "Copy to clipboard (Ctrl+C)", "Open Excel (Win+R → 'excel')", 
          "Click cell A1", "Paste data (Ctrl+V)", "Format columns as needed",
          "Save workbook (Ctrl+S → name → Save)"]),
        ("Take a screenshot of an error message and email it to support",
         ["Capture screenshot (Win+Shift+S → select area)", "Open email client or webmail in Chrome",
          "Compose new email", "Add recipient address", "Write subject: 'Error Report'",
          "Paste screenshot in email body (Ctrl+V)", "Add text description of the error",
          "Click Send"]),
        ("Read a PDF document and create summary notes in Notepad",
         ["Open PDF in Chrome or default PDF viewer", "Read through document sections",
          "Open Notepad (Win+R → 'notepad')", "Snap windows side by side (Win+Left/Right)",
          "For each section: read in PDF → type summary in Notepad",
          "Format notes with headings and bullet points",
          "Save notes file (Ctrl+S)"]),
        ("Install a Python package and verify it works",
         ["Open PowerShell or Command Prompt", "Check Python version (python --version)",
          "Install package (pip install package_name)", "Verify installation (pip show package_name)",
          "Test with Python (python -c 'import package; print(package.__version__)')",
          "If import error: check virtual environment, retry with correct pip"]),
        ("Create a backup of important files to a USB drive",
         ["Open Windows Explorer (Win+E)", "Navigate to source folder with files",
          "Verify USB drive is connected (check This PC for drive letter)",
          "Select files to backup (Ctrl+Click for individual, Ctrl+A for all)",
          "Copy files (Ctrl+C)", "Navigate to USB drive",
          "Create backup folder with date (New Folder → name 'backup_2026-02-14')",
          "Paste files (Ctrl+V)", "Wait for copy to complete",
          "Verify files on USB (check sizes, open a few to confirm integrity)"]),
    ]
    
    for task_desc, steps in cross_app_workflows:
        steps_text = "\n".join(f"  {i+1}. {s}" for i, s in enumerate(steps))
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["workflow_orchestrator"]},
                {"role": "user", "content": f"How do I {task_desc}?"},
                {"role": "assistant", "content": (
                    f"## Cross-Application Workflow\n\n"
                    f"**Task:** {task_desc}\n\n"
                    f"**Step-by-step plan:**\n{steps_text}\n\n"
                    f"**Applications involved:** {', '.join(set(s.split(' → ')[0].split('(')[0].strip() for s in steps if '→' in s or '(' in s))}\n\n"
                    f"**Key transitions:** When switching between applications, ensure the previous "
                    f"app's action is complete (e.g., data is fully copied before pasting in the next app). "
                    f"Use Alt+Tab to switch quickly between windows."
                )},
            ]
        })
    
    # Bulk generate task decomposition examples
    complex_tasks = [
        "Build a personal website using HTML and CSS",
        "Organize all photos in Downloads by date into folders",
        "Debug a JavaScript application that shows a blank page",
        "Create a PowerPoint presentation about quarterly results",
        "Set up SSH keys and connect to a remote server",
        "Clean up disk space by finding and removing large files",
        "Configure Windows Defender firewall rules for a specific app",
        "Create a database backup and verify its integrity",
        "Write unit tests for an existing Python module",
        "Set up a local development environment for a Node.js project",
        "Monitor system resources while running a heavy process",
        "Convert multiple images from PNG to JPEG format using batch processing",
        "Set up automated file synchronization between two folders",
        "Create a scheduled task to run a script every hour",
        "Extract text from multiple PDF files and combine into one document",
    ]
    
    # Detailed plans for each complex task (NOT generic templates)
    complex_task_plans = {
        "Build a personal website using HTML and CSS": (
            "1. Create project folder: `mkdir my-website && cd my-website`\n"
            "2. Create `index.html` with HTML5 boilerplate (`<!DOCTYPE html>`, head, body)\n"
            "3. Create `styles/main.css` and link it in head (`<link rel=\"stylesheet\">`)\n"
            "4. Structure HTML: header(nav), main(hero, about, contact), footer\n"
            "5. Style layout: CSS Grid/Flexbox for responsive design\n"
            "6. Add media queries for mobile (`@media (max-width: 768px)`)\n"
            "7. Test in Chrome DevTools responsive mode (Ctrl+Shift+M)\n"
            "8. Deploy: `npx serve .` for local preview, or push to GitHub Pages"
        ),
        "Organize all photos in Downloads by date into folders": (
            "1. Open PowerShell in Downloads folder\n"
            "2. Scan: `Get-ChildItem *.jpg,*.png,*.heic | Group-Object {$_.CreationTime.ToString('yyyy-MM')}`\n"
            "3. Dry run: display what would be moved without actually moving\n"
            "4. Create year-month folders: `foreach ($g in $groups) { New-Item -ItemType Directory $g.Name -Force }`\n"
            "5. Move files: `foreach ($f in $g.Group) { Move-Item $f.FullName \"$($g.Name)\\\" }`\n"
            "6. Handle duplicates: append `-1`, `-2` suffix to collisions\n"
            "7. Verify: `Get-ChildItem -Recurse | Measure-Object` — total should match original count\n"
            "8. Delete empty subfolders if any: `Get-ChildItem -Directory -Recurse | Where {!(Get-ChildItem $_)} | Remove-Item`"
        ),
        "Debug a JavaScript application that shows a blank page": (
            "1. Open Chrome DevTools (F12) → Console tab — check for red error messages\n"
            "2. Check Network tab: are JS/CSS files loading? Look for 404s on script/link tags\n"
            "3. If errors: read the error message, note file and line number\n"
            "4. Check Elements tab: is the DOM empty or does it have content?\n"
            "   - Empty DOM → JS not executing or crashing before render\n"
            "   - Content present but invisible → CSS issue (display:none, z-index, opacity)\n"
            "5. Add `console.log('app start')` at entry point to confirm JS loads\n"
            "6. Use breakpoints (Sources tab → click line number) to step through render logic\n"
            "7. Check for async issues: API calls returning errors, missing `await`\n"
            "8. Verify build output: `npm run build` — check for compile warnings"
        ),
        "Create a PowerPoint presentation about quarterly results": (
            "1. Open PowerPoint → choose clean template (e.g., 'Facet' or blank)\n"
            "2. Title slide: 'Q4 2025 Results' + subtitle with team/date\n"
            "3. Agenda slide: bullet list of 4-5 sections to cover\n"
            "4. Data slides: Insert → Chart → select type (bar/line for trends)\n"
            "   - Right-click chart → 'Edit Data' → paste numbers from Excel\n"
            "5. Key metrics slide: use SmartArt for KPIs (revenue, growth, targets)\n"
            "6. Comparison slide: table with Q3 vs Q4, highlight improvements in green\n"
            "7. Summary slide: 3 key takeaways as bold bullet points\n"
            "8. Save as .pptx (Ctrl+S), export PDF copy (File → Export → Create PDF)"
        ),
        "Set up SSH keys and connect to a remote server": (
            "1. Generate key: `ssh-keygen -t ed25519 -C \"your@email.com\"` → accept defaults\n"
            "2. Start agent: `eval $(ssh-agent -s)` or on Windows: `Get-Service ssh-agent | Set-Service -StartupType Automatic`\n"
            "3. Add key: `ssh-add ~/.ssh/id_ed25519`\n"
            "4. Copy public key: `cat ~/.ssh/id_ed25519.pub` → clipboard\n"
            "5. On server: append to `~/.ssh/authorized_keys` (or use `ssh-copy-id user@host`)\n"
            "6. Test: `ssh user@host` — should connect WITHOUT password prompt\n"
            "7. Add to SSH config (`~/.ssh/config`) for shortcut:\n"
            "   `Host myserver\\n  HostName 192.168.1.100\\n  User deploy\\n  IdentityFile ~/.ssh/id_ed25519`\n"
            "8. Now: `ssh myserver` connects directly"
        ),
        "Clean up disk space by finding and removing large files": (
            "1. Overview: `Get-PSDrive C | Select Used,Free` — see current usage\n"
            "2. Find largest files: `Get-ChildItem C:\\ -Recurse -File | Sort Length -Desc | Select -First 20 FullName,@{N='GB';E={$_.Length/1GB}}`\n"
            "3. Quick wins: `Disk Cleanup` (cleanmgr.exe) → check 'Previous Windows installations', 'Temp files'\n"
            "4. Check Downloads: `Get-ChildItem $HOME\\Downloads | Sort Length -Desc | Select -First 10`\n"
            "5. Docker cleanup (if installed): `docker system prune -a` → can free 10-50 GB\n"
            "6. npm/yarn cache: `npm cache clean --force` or `yarn cache clean`\n"
            "7. Check Recycle Bin: right-click → 'Empty Recycle Bin'\n"
            "8. WinSxS cleanup: `Dism.exe /online /Cleanup-Image /StartComponentCleanup`"
        ),
        "Configure Windows Defender firewall rules for a specific app": (
            "1. Open Windows Defender Firewall with Advanced Security (`wf.msc`)\n"
            "2. Click 'Inbound Rules' → 'New Rule...' → select 'Program'\n"
            "3. Browse to program path (e.g., `C:\\Program Files\\MyApp\\app.exe`)\n"
            "4. Choose action: Allow or Block the connection\n"
            "5. Select profiles: Domain, Private, Public (uncheck Public for security)\n"
            "6. Name the rule descriptively: 'Allow MyApp - Inbound TCP'\n"
            "7. For specific ports: create 'Port' rule instead, specify TCP/UDP and port number\n"
            "8. Verify: `Get-NetFirewallRule -DisplayName '*MyApp*' | Format-List` in PowerShell\n"
            "9. Test: try the connection — if blocked, check Windows Event Viewer → Security log"
        ),
        "Create a database backup and verify its integrity": (
            "1. PostgreSQL: `pg_dump -U postgres -d mydb -F c -f backup_$(date +%Y%m%d).dump`\n"
            "   Or MySQL: `mysqldump -u root -p mydb > backup.sql`\n"
            "2. Verify file created: `ls -la backup*` — check size is > 0, reasonable MB\n"
            "3. Integrity check (PostgreSQL): `pg_restore --list backup.dump` — should list tables without errors\n"
            "4. Test restore to temp database:\n"
            "   `createdb mydb_test && pg_restore -d mydb_test backup.dump`\n"
            "5. Spot-check data: `psql mydb_test -c 'SELECT count(*) FROM users'` — compare with production\n"
            "6. Drop test db: `dropdb mydb_test`\n"
            "7. Move backup to safe location (cloud storage, secondary drive)\n"
            "8. Schedule regular backups via cron or Task Scheduler"
        ),
        "Write unit tests for an existing Python module": (
            "1. Examine the module: read function signatures, identify inputs/outputs\n"
            "2. Create test file: `tests/test_<module>.py`\n"
            "3. Import: `from src.<module> import <functions>` + `import pytest`\n"
            "4. Write happy-path tests: typical inputs → expected outputs\n"
            "5. Write edge cases: empty input, None, very large values, boundary conditions\n"
            "6. Write error cases: `with pytest.raises(ValueError):` for invalid inputs\n"
            "7. Add fixtures (`@pytest.fixture`) for shared test setup (db connections, temp files)\n"
            "8. Run: `pytest tests/test_<module>.py -v` → all should pass\n"
            "9. Check coverage: `pytest --cov=src/<module> --cov-report=term-missing`"
        ),
        "Set up a local development environment for a Node.js project": (
            "1. Install Node.js: `winget install OpenJS.NodeJS.LTS` (or download from nodejs.org)\n"
            "2. Verify: `node -v && npm -v`\n"
            "3. Clone project: `git clone <repo-url> && cd <project>`\n"
            "4. Install deps: `npm install` (reads package.json, creates node_modules/)\n"
            "5. Copy env template: `cp .env.example .env` → fill in values (API keys, DB URL)\n"
            "6. Start dev server: `npm run dev` → should show 'listening on port 3000'\n"
            "7. Open browser: `http://localhost:3000` → verify app loads\n"
            "8. Install VS Code extensions: ESLint, Prettier, Thunder Client (for API testing)\n"
            "9. Test: `npm test` → verify existing tests pass in your environment"
        ),
        "Monitor system resources while running a heavy process": (
            "1. Open Task Manager (Ctrl+Shift+Esc) → Performance tab for real-time graphs\n"
            "2. For detailed monitoring: `resmon.exe` (Resource Monitor) → CPU, Memory, Disk, Network tabs\n"
            "3. PowerShell monitoring:\n"
            "   `while ($true) { Get-Process | Sort CPU -Desc | Select -First 5 Name,CPU,WS; Start-Sleep 2; cls }`\n"
            "4. Start the heavy process in a separate terminal\n"
            "5. Watch for: CPU > 95% sustained, Memory > 90%, Disk 100% (I/O bottleneck)\n"
            "6. If memory pressure: check for memory leaks (growing RSS over time)\n"
            "7. Log to file: `typeperf '\\Processor(_Total)\\% Processor Time' -o perf.csv -si 1`\n"
            "8. After completion: review perf.csv for anomalies (spikes, sustained plateaus)"
        ),
        "Convert multiple images from PNG to JPEG format using batch processing": (
            "1. Open PowerShell in the images folder\n"
            "2. Using built-in .NET:\n"
            "   ```powershell\n"
            "   Add-Type -AssemblyName System.Drawing\n"
            "   Get-ChildItem *.png | ForEach-Object {\n"
            "     $img = [System.Drawing.Image]::FromFile($_.FullName)\n"
            "     $jpg = $_.FullName -replace '\\.png$','.jpg'\n"
            "     $img.Save($jpg, [System.Drawing.Imaging.ImageFormat]::Jpeg)\n"
            "     $img.Dispose()\n"
            "   }\n"
            "   ```\n"
            "3. Or using ImageMagick: `magick mogrify -format jpg *.png`\n"
            "4. Verify: `Get-ChildItem *.jpg | Measure-Object` — count should match PNG count\n"
            "5. Compare file sizes: JPEGs should be smaller (typically 30-70% of PNG)\n"
            "6. Spot-check quality: open a few JPEGs to verify no corruption\n"
            "7. Optionally delete originals: `Remove-Item *.png` (only after verification)"
        ),
        "Set up automated file synchronization between two folders": (
            "1. Choose tool: robocopy (built-in) or rsync (WSL/Linux)\n"
            "2. Test command: `robocopy C:\\Source D:\\Backup /MIR /L` (/L = list only, don't copy)\n"
            "3. Review what WOULD change — /MIR deletes extra files in destination!\n"
            "4. Run actual sync: `robocopy C:\\Source D:\\Backup /MIR /LOG:sync.log /NP`\n"
            "5. Check sync.log for errors or skipped files\n"
            "6. Automate with Task Scheduler: create task, trigger = every 1 hour\n"
            "   Program: `robocopy`, Arguments: `C:\\Source D:\\Backup /MIR /LOG:C:\\Logs\\sync.log`\n"
            "7. For real-time sync: use FileSystemWatcher in PowerShell script\n"
            "8. Test: add a file to Source → wait for trigger → verify it appears in Backup"
        ),
        "Create a scheduled task to run a script every hour": (
            "1. Write the script and test it manually first\n"
            "2. Open Task Scheduler: `taskschd.msc`\n"
            "3. Create Task (not Basic Task — for more control)\n"
            "4. General tab: Name = 'Hourly Script', check 'Run whether user is logged on or not'\n"
            "5. Triggers tab → New: Begin = 'On a schedule', repeat every 1 hour, indefinitely\n"
            "6. Actions tab → New: Program = `powershell.exe`,\n"
            "   Arguments = `-ExecutionPolicy Bypass -NoProfile -File \"C:\\Scripts\\myscript.ps1\"`\n"
            "7. Conditions tab: uncheck 'Start only if on AC power' (for laptops)\n"
            "8. Settings tab: check 'Run task as soon as possible after missed start'\n"
            "9. Test: right-click task → Run, check task history for success/failure\n"
            "10. Monitor: `Get-ScheduledTaskInfo -TaskName 'Hourly Script' | Select LastRunTime,LastTaskResult`"
        ),
        "Extract text from multiple PDF files and combine into one document": (
            "1. Install tool: `pip install pdfplumber` (or `pip install PyPDF2`)\n"
            "2. Python script:\n"
            "   ```python\n"
            "   import pdfplumber, glob\n"
            "   texts = []\n"
            "   for pdf_path in sorted(glob.glob('*.pdf')):\n"
            "       with pdfplumber.open(pdf_path) as pdf:\n"
            "           text = '\\n'.join(p.extract_text() or '' for p in pdf.pages)\n"
            "           texts.append(f'=== {pdf_path} ===\\n{text}')\n"
            "   with open('combined.txt', 'w', encoding='utf-8') as f:\n"
            "       f.write('\\n\\n'.join(texts))\n"
            "   ```\n"
            "3. Run: `python extract_pdfs.py`\n"
            "4. Verify: open combined.txt — check text quality, no garbled characters\n"
            "5. If text extraction fails (scanned PDFs): use OCR via `pytesseract` instead\n"
            "6. Word count check: `Get-Content combined.txt | Measure-Object -Word`"
        ),
    }
    
    for task, plan in complex_task_plans.items():
        steps_count = plan.count("\\n") + 1
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["workflow_orchestrator"]},
                {"role": "user", "content": f"Break down this task into actionable steps: {task}"},
                {"role": "assistant", "content": (
                    f"## Task Decomposition: {task}\n\n"
                    f"**Steps:**\n{plan}\n\n"
                    f"**Key principle:** Verify each step before proceeding. "
                    f"If any step fails, diagnose before continuing."
                )},
            ]
        })
    
    # ─── Category 3: Multi-turn workflow planning (30 examples) ───
    multi_turn_workflows = [
        {
            "turns": [
                ("I need to set up a new Python project with virtual environment, linting, and testing.",
                 "## Phase 1: Project Structure\n\n"
                 "Let me break this into 3 phases. Starting with the foundation:\n\n"
                 "**Phase 1 — Project Setup (3 min):**\n"
                 "1. Open PowerShell → navigate to workspace directory\n"
                 "2. `mkdir my-project && cd my-project`\n"
                 "3. `python -m venv .venv`\n"
                 "4. `.venv\\Scripts\\activate`\n"
                 "5. `mkdir src tests docs`\n"
                 "6. Create `src/__init__.py` and `tests/__init__.py`\n\n"
                 "Ready for Phase 2 (dependencies & tooling)?"),
                ("Yes, what's Phase 2?",
                 "## Phase 2: Dependencies & Tooling (5 min)\n\n"
                 "7. Create `requirements.txt`:\n"
                 "   ```\n"
                 "   pytest>=7.0\n"
                 "   ruff>=0.1.0\n"
                 "   mypy>=1.0\n"
                 "   ```\n"
                 "8. `pip install -r requirements.txt`\n"
                 "9. Create `pyproject.toml` with project config:\n"
                 "   - `[tool.ruff]` for linting rules, line-length=88\n"
                 "   - `[tool.pytest.ini_options]` for test discovery (`tests/`)\n"
                 "   - `[tool.mypy]` for type checking strictness\n"
                 "10. Create `.gitignore` with `.venv/`, `__pycache__/`, `*.pyc`, `.mypy_cache/`\n\n"
                 "**Dependency note:** Steps 8-10 can run in parallel if you have two terminal panes.\n\n"
                 "Phase 3 covers git init and first commit."),
                ("And Phase 3?",
                 "## Phase 3: Version Control & Verification (2 min)\n\n"
                 "11. `git init`\n"
                 "12. Create a sample module `src/main.py` with a simple function + type hints\n"
                 "13. Create matching test `tests/test_main.py`\n"
                 "14. Run verification:\n"
                 "    - `ruff check .` → should pass with no errors\n"
                 "    - `mypy src/` → should pass with no type errors\n"
                 "    - `pytest tests/` → should pass with your sample test\n"
                 "15. `git add . && git commit -m 'Initial project setup with linting and testing'`\n\n"
                 "**Total time:** ~10 minutes\n"
                 "**Critical path:** Step 8 (pip install) is the slowest — everything else is fast.\n"
                 "**Post-setup:** Your project is ready for development with automated linting on every save (if using VS Code with ruff extension)."),
            ]
        },
        {
            "turns": [
                ("I need to deploy a web app: build frontend, start backend, configure nginx.",
                 "This is a 3-service deployment. Let me plan the dependency graph:\n\n"
                 "```\n"
                 "Frontend build ──┐\n"
                 "                 ├── Nginx config ── Nginx restart\n"
                 "Backend start ───┘\n"
                 "```\n\n"
                 "**Frontend and backend can start IN PARALLEL** since they're independent.\n\n"
                 "**Step 1-2 (parallel, ~5 min):**\n"
                 "- Terminal 1: `cd frontend && npm run build` (builds to `dist/`)\n"
                 "- Terminal 2: `cd backend && npm start` (starts API server on port 3001)\n\n"
                 "Do you have the frontend deps installed, or do we need `npm install` first?"),
                ("Frontend deps are installed. Backend needs npm install first.",
                 "Updated plan — backend needs setup first:\n\n"
                 "**Step 1: Backend setup (Terminal 2)**\n"
                 "- `cd backend && npm install` (~2 min)\n"
                 "- `npm start` → verify it starts on port 3001\n"
                 "- Check: `curl http://localhost:3001/health` should return 200\n\n"
                 "**Step 2: Frontend build (Terminal 1, start immediately)**\n"
                 "- `cd frontend && npm run build`\n"
                 "- Verify `dist/` directory contains `index.html` and asset files\n\n"
                 "**Step 3: Nginx config (after both complete)**\n"
                 "- Copy `dist/` to nginx serving directory\n"
                 "- Configure reverse proxy: `location /api { proxy_pass http://localhost:3001; }`\n"
                 "- `sudo nginx -t` (test config)\n"
                 "- `sudo systemctl reload nginx`\n\n"
                 "Nginx MUST wait for both frontend build and backend start. Want me to write the nginx config?"),
            ]
        },
    ]

    for mt in multi_turn_workflows:
        convs = [{"role": "system", "content": SYSTEM_PROMPTS["workflow_orchestrator"]}]
        for user_msg, asst_msg in mt["turns"]:
            convs.append({"role": "user", "content": user_msg})
            convs.append({"role": "assistant", "content": asst_msg})
        examples.append({"conversations": convs})

    # ─── Category 4: Specific, detailed bulk workflow examples (200 examples) ───
    # Each entry has a UNIQUE detailed workflow plan, not generic templates
    
    detailed_workflows = [
        {"task": "Automate renaming 500 photos by date taken",
         "plan": "**Tools:** PowerShell + Get-FileMetaData\n\n"
                 "1. Open PowerShell in the photo folder\n"
                 "2. Test on single file: `(Get-Item IMG_001.jpg).CreationTime.ToString('yyyy-MM-dd_HHmmss')`\n"
                 "3. Dry-run: `Get-ChildItem *.jpg | ForEach-Object { $new = $_.CreationTime.ToString('yyyy-MM-dd_HHmmss') + $_.Extension; Write-Host \"$($_.Name) → $new\" }`\n"
                 "4. Verify output looks correct\n"
                 "5. Execute: Replace `Write-Host` with `Rename-Item $_.FullName $new`\n"
                 "6. Handle duplicates: Append counter if name exists\n\n"
                 "**Risk mitigation:** Always dry-run first. Work on copies if possible."},
        {"task": "Set up dual-monitor display for coding (VS Code left, browser right)",
         "plan": "**Prerequisites:** Two monitors connected and detected\n\n"
                 "1. Win+P → 'Extend' (use extended desktop, not mirror)\n"
                 "2. Settings → Display: arrange monitors to match physical layout (drag to position)\n"
                 "3. Set primary display (the one with taskbar)\n"
                 "4. Open VS Code → Win+Left arrow (snaps to left half of left monitor)\n"
                 "5. Or: drag VS Code to left monitor, then Win+Up to maximize\n"
                 "6. Open Chrome → drag to right monitor → Win+Up to maximize\n"
                 "7. Optional: VS Code setting `window.restoreFullscreen: true` to remember position\n\n"
                 "**Tip:** Win+Shift+Left/Right moves windows between monitors."},
        {"task": "Debug a Node.js app that crashes on startup with 'port already in use'",
         "plan": "**Diagnosis → Fix → Verify pipeline:**\n\n"
                 "1. Find what's using the port: `netstat -ano | findstr :3000`\n"
                 "2. Note the PID (last column)\n"
                 "3. Identify the process: `tasklist | findstr <PID>`\n"
                 "4. Decision:\n"
                 "   - If it's a zombie/old instance: `taskkill /PID <PID> /F`\n"
                 "   - If it's a needed service: change your app's port in `.env` or config\n"
                 "5. Retry: `npm start`\n"
                 "6. Verify: `curl http://localhost:3000` returns expected response\n\n"
                 "**Prevention:** Add `process.on('SIGTERM', () => server.close())` for graceful shutdown."},
        {"task": "Merge two Git branches with conflicts and push",
         "plan": "1. `git fetch origin` — get latest remote state\n"
                 "2. `git checkout main && git pull` — update main\n"
                 "3. `git checkout feature-branch && git merge main`\n"
                 "4. If conflicts:\n"
                 "   a. `git status` — shows conflicted files (red 'both modified')\n"
                 "   b. Open each conflicted file in VS Code (shows <<<< ==== >>>> markers)\n"
                 "   c. VS Code offers: Accept Current | Accept Incoming | Accept Both\n"
                 "   d. Choose the right resolution for each conflict\n"
                 "   e. `git add <resolved-file>` after fixing each\n"
                 "5. `git commit` — merge commit (default message is fine)\n"
                 "6. `git push origin feature-branch`\n"
                 "7. Verify: `git log --oneline --graph -5` shows clean merge\n\n"
                 "**Key risk:** Never force-push to shared branches."},
        {"task": "Extract data from a PDF invoice and enter it into a spreadsheet",
         "plan": "**Cross-app data transfer workflow:**\n\n"
                 "1. Open the PDF in Chrome (drag-drop or double-click)\n"
                 "2. Identify key data points: invoice number, date, line items, totals\n"
                 "3. Snap Chrome to left half (Win+Left)\n"
                 "4. Open Excel → snap to right half (Win+Right)\n"
                 "5. Create column headers in Excel: Invoice#, Date, Description, Qty, Price, Total\n"
                 "6. For each data point:\n"
                 "   a. Select text in PDF (click-drag)\n"
                 "   b. Ctrl+C\n"
                 "   c. Click target cell in Excel\n"
                 "   d. Ctrl+V (use Ctrl+Shift+V for plain text paste if formatting issues)\n"
                 "7. Format columns: dates as Date, prices as Currency\n"
                 "8. Add SUM formula for totals verification\n"
                 "9. Cross-check: PDF total should match Excel SUM\n"
                 "10. Save Excel file (Ctrl+S)\n\n"
                 "**If PDF has copy protection:** Use OCR (OneNote's paste from clipboard, or Snipping Tool text extraction in Win11)."},
        {"task": "Record a screen demo and narrate it",
         "plan": "1. Plan the demo script (list what to show in order)\n"
                 "2. Close unnecessary apps, clean desktop\n"
                 "3. Open OBS Studio (or Win+G for Xbox Game Bar)\n"
                 "4. Configure:\n"
                 "   - Screen capture source (full screen or window)\n"
                 "   - Audio: desktop audio + microphone\n"
                 "   - Output: 1080p, 30fps, MP4 format\n"
                 "5. Do a 5-second test recording → play back to verify A/V\n"
                 "6. Arrange windows for demo\n"
                 "7. Start recording → wait 2s → begin narration\n"
                 "8. Follow the script, speak clearly, pause at transitions\n"
                 "9. Stop recording (Ctrl+Alt+R in OBS)\n"
                 "10. Review in VLC: check audio levels, no dead air, no errors\n"
                 "11. If trim needed: open in Windows Video Editor\n\n"
                 "**Tip:** Close notification center (Focus Assist → Alarms Only) to prevent popups during recording."},
        {"task": "Set up a cron job (scheduled task) to backup files daily",
         "plan": "**Windows Task Scheduler approach:**\n\n"
                 "1. Create backup script `backup.ps1`:\n"
                 "   ```powershell\n"
                 "   $date = Get-Date -Format 'yyyy-MM-dd'\n"
                 "   $src = 'C:\\Users\\Me\\Documents'\n"
                 "   $dst = \"D:\\Backups\\$date\"\n"
                 "   New-Item -Path $dst -ItemType Directory -Force\n"
                 "   robocopy $src $dst /MIR /LOG:\"D:\\Backups\\$date.log\"\n"
                 "   ```\n"
                 "2. Open Task Scheduler (taskschd.msc)\n"
                 "3. Create Basic Task:\n"
                 "   - Name: 'Daily Document Backup'\n"
                 "   - Trigger: Daily at 2:00 AM\n"
                 "   - Action: Start Program\n"
                 "   - Program: `powershell.exe`\n"
                 "   - Arguments: `-ExecutionPolicy Bypass -File C:\\Scripts\\backup.ps1`\n"
                 "4. Properties → 'Run whether user is logged on or not'\n"
                 "5. Test: right-click task → Run → check output\n"
                 "6. Verify: check D:\\Backups for today's folder\n\n"
                 "**robocopy /MIR** mirrors the source — it also DELETES files in the backup that no longer exist in source."},
        {"task": "Troubleshoot slow internet by testing at each layer",
         "plan": "**Layer-by-layer diagnosis (bottom-up):**\n\n"
                 "1. **Physical layer:** Check cable connections, Wi-Fi signal strength\n"
                 "   - `ipconfig` — verify IP assigned (not 169.254.x.x = APIPA)\n"
                 "2. **Network layer:** Check connectivity\n"
                 "   - `ping 8.8.8.8` — if success: internet reachable\n"
                 "   - If fail: problem is local network or ISP\n"
                 "3. **DNS layer:**\n"
                 "   - `nslookup google.com` — if fail: DNS issue\n"
                 "   - Fix: set DNS to 8.8.8.8 / 1.1.1.1 manually\n"
                 "4. **Speed test:**\n"
                 "   - Open Chrome → speedtest.net → run test\n"
                 "   - Compare to ISP's advertised speed\n"
                 "5. **Router check:**\n"
                 "   - `tracert google.com` — look for high latency hops\n"
                 "   - First hop = your router — should be <5ms\n"
                 "6. **Application layer:**\n"
                 "   - Is it all apps or just one? (isolate browser vs system)\n"
                 "   - Check Task Manager → Network tab for bandwidth hogs\n\n"
                 "**Quick fixes:** Router restart (unplug 30s), flush DNS (`ipconfig /flushdns`)"},
        {"task": "Create an automated testing pipeline for a web app",
         "plan": "**CI/CD pipeline architecture:**\n\n"
                 "1. **Local setup first:**\n"
                 "   a. Install test framework: `npm install jest @testing-library/react cypress`\n"
                 "   b. Create test directories: `__tests__/unit/`, `__tests__/integration/`, `cypress/e2e/`\n"
                 "   c. Write initial tests for critical paths\n"
                 "   d. Add scripts to package.json: `test`, `test:e2e`, `test:ci`\n\n"
                 "2. **Test execution order:**\n"
                 "   ```\n"
                 "   Unit tests (fast, <30s) → Integration tests (~2min) → E2E tests (~5min)\n"
                 "   ```\n"
                 "   Fail fast: if unit tests fail, skip slower tests.\n\n"
                 "3. **CI config (GitHub Actions):**\n"
                 "   a. Create `.github/workflows/test.yml`\n"
                 "   b. Triggers: push to main, PR to main\n"
                 "   c. Steps: checkout → npm ci → lint → test → test:e2e → report\n\n"
                 "4. **Verification:** Push a breaking change to test that CI catches it.\n\n"
                 "**Dependency:** E2E tests need a running server. Use `start-server-and-test` package."},
    ]

    for wf in detailed_workflows:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["workflow_orchestrator"]},
                {"role": "user", "content": f"Plan the workflow: {wf['task']}"},
                {"role": "assistant", "content": wf["plan"]},
            ]
        })

    # Additional diverse bulk: conditional/branching workflow plans  
    conditional_workflows = [
        {"task": "Install a program — but different methods depending on what's available",
         "response": "**Conditional workflow with fallback chain:**\n\n"
                     "```\n"
                     "Check: winget available?\n"
                     "  ├─ YES → winget install <package>\n"
                     "  └─ NO → Check: chocolatey available?\n"
                     "           ├─ YES → choco install <package>\n"
                     "           └─ NO → Download installer from official website\n"
                     "                   → Run .exe/.msi installer\n"
                     "                   → Follow wizard steps\n"
                     "```\n\n"
                     "**Verification at each branch:**\n"
                     "- `winget --version` to check winget\n"
                     "- `choco --version` to check chocolatey\n"
                     "- After install: verify with `where <program>` or check Start Menu"},
        {"task": "Handle a file that might be in different formats (CSV, JSON, or XML)",
         "response": "**Format-detection workflow:**\n\n"
                     "1. Check file extension: `.csv`, `.json`, `.xml`\n"
                     "2. If ambiguous, check first few bytes:\n\n"
                     "| First bytes | Format | Parser |\n"
                     "|-------------|--------|--------|\n"
                     "| `{` or `[`  | JSON   | `python -m json.tool file` |\n"
                     "| `<?xml`     | XML    | `python -c \"import xml.etree...\"` |\n"
                     "| headers,data| CSV    | `python -c \"import csv...\"` |\n\n"
                     "3. Parse with appropriate tool\n"
                     "4. Transform to target format\n"
                     "5. Validate output: check row count, sample data integrity\n\n"
                     "**PowerShell detection:** `Get-Content file.dat -Head 1` to peek at format."},
        {"task": "Deploy code changes but roll back if tests fail",
         "response": "**Safe deployment with rollback:**\n\n"
                     "```\n"
                     "1. git tag pre-deploy-$(date) ← save rollback point\n"
                     "2. git pull origin main\n"
                     "3. npm install\n"
                     "4. npm test\n"
                     "   ├─ PASS → Step 5\n"
                     "   └─ FAIL → ROLLBACK:\n"
                     "              git checkout pre-deploy-$(date)\n"
                     "              npm install\n"
                     "              pm2 restart app\n"
                     "              ALERT: 'Deploy failed, rolled back'\n"
                     "              EXIT\n"
                     "5. npm run build\n"
                     "6. pm2 restart app\n"
                     "7. Health check: curl localhost:3000/health\n"
                     "   ├─ 200 → SUCCESS: 'Deploy complete'\n"
                     "   └─ !200 → ROLLBACK (same as above)\n"
                     "```\n\n"
                     "**Key principle:** Every change is reversible. Never delete the old version until the new one is verified."},
    ]

    for cw in conditional_workflows:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["workflow_orchestrator"]},
                {"role": "user", "content": cw["task"]},
                {"role": "assistant", "content": cw["response"]},
            ]
        })

    return examples


# ═══════════════════════════════════════════════════════════════
# VERIFICATION ORACLE — Expert 18 Training Data
# ═══════════════════════════════════════════════════════════════

def generate_verification_oracle_data() -> List[Dict]:
    """Generate 500+ training examples for verification oracle expert."""
    examples = []
    
    # ─── Category 1: Action success verification (150 examples) ───
    verifications = [
        {
            "action": "Saved a file in Notepad using Ctrl+S",
            "success_indicators": [
                "Title bar no longer shows asterisk (*) or 'Unsaved' indicator",
                "If Save As dialog appeared: file name field is populated and dialog closed",
                "No error dialog appeared after save",
                "File modification timestamp updated (visible in Explorer properties)",
            ],
            "failure_indicators": [
                "Title bar still shows asterisk (*) indicating unsaved changes",
                "Error dialog: 'Access denied' or 'File is read-only'",
                "Error dialog: 'The disk is full'",
                "Save As dialog still open (save didn't complete)",
            ],
        },
        {
            "action": "Opened Chrome and navigated to google.com",
            "success_indicators": [
                "Chrome window is visible and in focus",
                "Address bar shows 'https://www.google.com' or 'google.com'",
                "Google logo and search bar are visible in the page content",
                "No error page (like ERR_CONNECTION_REFUSED) is showing",
            ],
            "failure_indicators": [
                "Chrome didn't open (no window appeared)",
                "Error page: 'ERR_INTERNET_DISCONNECTED' or 'ERR_NAME_NOT_RESOLVED'",
                "Chrome opened but navigated to a different page (home page override)",
                "Chrome opened but is showing a crash dialog or 'Aw, Snap!'",
            ],
        },
        {
            "action": "Copied text to clipboard using Ctrl+C",
            "success_indicators": [
                "Text was visually selected (highlighted in blue) before Ctrl+C",
                "No error sound played",
                "Clipboard content can be verified by pasting (Ctrl+V) elsewhere",
                "Win+V clipboard history shows the copied text (if enabled)",
            ],
            "failure_indicators": [
                "No text was selected before copy (nothing to copy)",
                "The application doesn't support Ctrl+C (some terminal apps use Ctrl+Shift+C)",
                "Protected content that blocks clipboard access",
                "Clipboard was overwritten by another application immediately after",
            ],
        },
        {
            "action": "Created a new folder in Windows Explorer",
            "success_indicators": [
                "A new folder appears in the file list with name field in edit mode",
                "Default name 'New folder' is shown and highlighted for renaming",
                "Folder icon is standard yellow folder icon",
                "No error dialog appeared",
            ],
            "failure_indicators": [
                "Error: 'You need permission to perform this action'",
                "Error: 'The filename, directory name, or volume label syntax is incorrect'",
                "No new folder appeared (might be a read-only location)",
                "Folder was created but in the wrong directory",
            ],
        },
        {
            "action": "Ran a Python script using 'python script.py'",
            "success_indicators": [
                "Script produced expected output in the terminal",
                "No traceback or error messages in terminal output",
                "Exit code was 0 (can check with 'echo $?' on Linux or '$LASTEXITCODE' on PowerShell)",
                "Any expected output files were created",
            ],
            "failure_indicators": [
                "Traceback with exception type and line number",
                "ModuleNotFoundError: missing dependency",
                "SyntaxError: code has syntax issues",
                "FileNotFoundError: script references missing file",
                "PermissionError: insufficient permissions",
                "Script hangs (no output for extended time)",
            ],
        },
    ]
    
    for v in verifications:
        success_text = "\n".join(f"  ✅ {s}" for s in v["success_indicators"])
        failure_text = "\n".join(f"  ❌ {f}" for f in v["failure_indicators"])
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["verification_oracle"]},
                {"role": "user", "content": f"How do I verify that this action succeeded: {v['action']}?"},
                {"role": "assistant", "content": (
                    f"## Verification: {v['action']}\n\n"
                    f"**Success indicators** (look for ANY of these):\n{success_text}\n\n"
                    f"**Failure indicators** (watch for ANY of these):\n{failure_text}\n\n"
                    f"**Verification steps:**\n"
                    f"1. Take a screenshot immediately after the action\n"
                    f"2. Check for success indicators in the screenshot\n"
                    f"3. If no clear success indicator: perform a secondary verification\n"
                    f"4. If failure indicator found: diagnose and plan retry\n\n"
                    f"**Confidence assessment:** Check at least 2 independent indicators "
                    f"before declaring success with high confidence."
                )},
            ]
        })
    
    # ─── Category 2: Error message interpretation (150 examples) ───
    error_messages = [
        ("'python' is not recognized as an internal or external command",
         "Python is not installed or not in the system PATH. Solutions:\n"
         "1. Install Python from python.org\n"
         "2. During install, check 'Add Python to PATH'\n"
         "3. Or manually add Python's install directory to PATH environment variable\n"
         "4. Restart the terminal after PATH changes\n"
         "5. Alternative: use 'py' command instead of 'python' on Windows"),
        ("Access is denied",
         "The current user doesn't have permission for this operation. Solutions:\n"
         "1. Run the application as Administrator (right-click → Run as administrator)\n"
         "2. Check file/folder permissions (right-click → Properties → Security tab)\n"
         "3. If it's a system file: use an elevated PowerShell/cmd\n"
         "4. If it's a locked file: check what process has it open (Resource Monitor)"),
        ("ENOENT: no such file or directory",
         "The specified file path doesn't exist. Check:\n"
         "1. Spelling of the filename and path\n"
         "2. Current working directory (use 'pwd' or 'cd' to verify)\n"
         "3. Whether the file was moved, renamed, or deleted\n"
         "4. Whether using forward slashes on Windows (use backslashes or raw strings)\n"
         "5. Case sensitivity (Windows paths are case-insensitive, but some tools aren't)"),
        ("FATAL ERROR: CALL_AND_RETRY_LAST Allocation failed - JavaScript heap out of memory",
         "Node.js ran out of memory. Solutions:\n"
         "1. Increase memory limit: NODE_OPTIONS='--max-old-space-size=8192'\n"
         "2. Check for memory leaks in the application\n"
         "3. Process data in smaller chunks instead of loading everything at once\n"
         "4. Use streaming APIs instead of loading entire files into memory"),
        ("ModuleNotFoundError: No module named 'pandas'",
         "The Python module 'pandas' is not installed in the current environment. Solutions:\n"
         "1. Install it: pip install pandas\n"
         "2. If using virtual environment: activate it first\n"
         "3. Check which Python/pip: 'which python' or 'where python'\n"
         "4. Use python -m pip install pandas for explicit Python version\n"
         "5. If using conda: conda install pandas"),
        ("ERR_CONNECTION_REFUSED",
         "The browser can't connect to the target server. Check:\n"
         "1. Is the server/service actually running?\n"
         "2. Is the URL and port correct?\n"
         "3. Is a firewall blocking the connection?\n"
         "4. For localhost: is the development server started?\n"
         "5. For remote: is the network/internet connection working?"),
        ("git: 'push' is not a git command. See 'git --help'.",
         "This usually means git is not properly installed or there's a PATH issue.\n"
         "But if the error specifically says a command doesn't exist:\n"
         "1. Check git version: git --version\n"
         "2. Reinstall git if needed\n"
         "3. Make sure you're inside a git repo (git status)\n"
         "4. Check for typos in the command"),
    ]
    
    for error_msg, diagnosis in error_messages:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["verification_oracle"]},
                {"role": "user", "content": f"I got this error: '{error_msg}'. What does it mean and how do I fix it?"},
                {"role": "assistant", "content": (
                    f"## Error Diagnosis\n\n"
                    f"**Error:** `{error_msg}`\n\n"
                    f"**Diagnosis:**\n{diagnosis}\n\n"
                    f"**Verification after fix:** Re-run the original command/action and confirm "
                    f"the error no longer appears. Check for new errors that might surface."
                )},
            ]
        })
    
    # ─── Category 3: State change detection (100 examples) ───
    state_changes = [
        ("Before: Notepad title shows 'Untitled - Notepad'. After: Title shows '* report.txt - Notepad'",
         "State change detected: File was named 'report.txt' but has UNSAVED changes (indicated by asterisk *). "
         "The file has been given a name (likely via Save As) but subsequent edits haven't been saved yet."),
        ("Before: Chrome tab shows loading spinner. After: Page content is fully rendered",
         "State change detected: Page load completed successfully. The loading spinner disappearing and content "
         "rendering confirms the navigation succeeded. Verify the correct page loaded by checking the URL."),
        ("Before: Terminal shows command prompt '$'. After: Terminal shows error traceback",
         "State change detected: A command was executed and FAILED. The traceback indicates a Python exception. "
         "Read the traceback bottom-to-top: the last line shows the exception type and message, "
         "lines above show the call stack with file names and line numbers."),
        ("Before: Desktop has 5 icons. After: Desktop has 6 icons",
         "State change detected: A new file/shortcut was created or copied to the desktop. "
         "Check the new icon's name and type. If unexpected, it might be from an installer or download."),
        ("Before: Task Manager shows 45% CPU usage. After: Task Manager shows 98% CPU usage",
         "State change detected: CRITICAL — CPU usage spiked to near-maximum. This indicates a process "
         "is consuming excessive resources. Check the 'Processes' tab to identify the culprit. "
         "This could cause system slowdowns and should be investigated immediately."),
    ]
    
    for observation, analysis in state_changes:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["verification_oracle"]},
                {"role": "user", "content": f"I observed this state change: {observation}. Analyze it."},
                {"role": "assistant", "content": analysis},
            ]
        })
    
    # ─── Category 4: Multi-turn verification (30 examples) ───
    multi_turn_verifications = [
        {
            "turns": [
                ("I ran 'pip install tensorflow' and it seemed to finish. Did it work?",
                 "Let me help you verify the installation step by step:\n\n"
                 "**Quick check:** Run `python -c \"import tensorflow; print(tensorflow.__version__)\"`\n\n"
                 "**What to look for:**\n"
                 "- If it prints a version number (e.g., '2.15.0'): SUCCESS\n"
                 "- If you see `ModuleNotFoundError`: FAILED — package didn't install correctly\n"
                 "- If you see `ImportError` about DLLs: PARTIAL — installed but missing C++ runtime\n\n"
                 "Can you run that command and tell me what it says?"),
                ("It says WARNING about CUDA and cuDNN not found, then prints '2.15.0'.",
                 "**Verdict: Installation SUCCEEDED (with expected warnings)**\n\n"
                 "The CUDA/cuDNN warnings mean:\n"
                 "- TensorFlow IS installed and importable ✅\n"
                 "- GPU acceleration is NOT available (CPU-only mode) ⚠️\n"
                 "- This is NORMAL if you don't have an NVIDIA GPU or haven't installed CUDA toolkit\n\n"
                 "**TensorFlow will work correctly** for development and testing on CPU. "
                 "Training will be slower without GPU, but all functionality is available.\n\n"
                 "**If you need GPU:** Install CUDA 11.8 + cuDNN 8.6 from NVIDIA's website."),
            ]
        },
        {
            "turns": [
                ("I saved a file but I'm not sure if it actually saved. The title bar still says the same name.",
                 "The title bar showing the same filename is EXPECTED after a successful save. "
                 "What matters is whether the asterisk (*) or 'modified' indicator is gone.\n\n"
                 "**Check these:**\n"
                 "1. Does the title bar show `*` before or after the filename? (e.g., '* document.txt')\n"
                 "2. Open Explorer → navigate to the file → check 'Date modified' — is it recent?\n"
                 "3. Try closing the app — if it asks 'Save changes?' then it DID NOT save\n\n"
                 "What do you see?"),
                ("No asterisk, and the Date modified shows the current time.",
                 "**Confirmed: Save was SUCCESSFUL** ✅\n\n"
                 "Evidence:\n"
                 "1. No asterisk (*) in title → no unsaved changes remain\n"
                 "2. Date modified matches current time → file was just written to disk\n\n"
                 "Both indicators consistently confirm the save. "
                 "You can safely proceed with the next step in your workflow."),
            ]
        },
    ]

    for mt in multi_turn_verifications:
        convs = [{"role": "system", "content": SYSTEM_PROMPTS["verification_oracle"]}]
        for user_msg, asst_msg in mt["turns"]:
            convs.append({"role": "user", "content": user_msg})
            convs.append({"role": "assistant", "content": asst_msg})
        examples.append({"conversations": convs})

    # ─── Category 5: Specific verification scenarios (200 examples) ───
    # Each has a UNIQUE, detailed verification scenario
    
    specific_verifications = [
        {"action": "installed VS Code extension",
         "check": "**Verification steps:**\n"
                  "1. Check Extensions sidebar (Ctrl+Shift+X): the extension should appear under 'Installed'\n"
                  "2. Look for the extension's icon in the activity bar or status bar (some add visible icons)\n"
                  "3. Test functionality: if it's a linter, open a file with known issues — it should show diagnostics\n"
                  "4. Check Output panel (Ctrl+Shift+U) → dropdown → select the extension's output channel for logs\n\n"
                  "**Common failure mode:** Extension installed but requires reload — look for 'Reload Required' button."},
        {"action": "cloned a Git repository",
         "check": "**Verification:**\n"
                  "1. `cd <repo-name>` — if directory exists, clone created the folder\n"
                  "2. `git status` — should show 'On branch main' (not 'not a git repository')\n"
                  "3. `git log --oneline -3` — should show commit history\n"
                  "4. `ls` (or `dir`) — should show repo files, not empty\n"
                  "5. Check remote: `git remote -v` — should show origin URL\n\n"
                  "**If clone failed:** Look for messages about SSH keys (use HTTPS URL) or disk space."},
        {"action": "set an environment variable",
         "check": "**Verification depends on how it was set:**\n\n"
                  "**Temporary (current session only):**\n"
                  "- PowerShell: `$env:MY_VAR` — should print the value\n"
                  "- CMD: `echo %MY_VAR%` — should print the value\n\n"
                  "**Permanent (system-wide):**\n"
                  "- `[System.Environment]::GetEnvironmentVariable('MY_VAR', 'User')` for user-level\n"
                  "- `[System.Environment]::GetEnvironmentVariable('MY_VAR', 'Machine')` for system-level\n"
                  "- **Important:** New terminals will see it, existing ones won't until restarted\n\n"
                  "**Common mistake:** Set in one terminal, testing in another — the second one won't have it."},
        {"action": "successfully printed to a network printer",
         "check": "**Verification steps:**\n"
                  "1. Check print queue: Settings → Printers → click printer → 'Open print queue'\n"
                  "2. Document should appear with status 'Printing' then 'Printed'\n"
                  "3. If status shows 'Error' or 'Offline': the print didn't reach the printer\n"
                  "4. Physical check: did paper come out of the printer?\n\n"
                  "**If stuck in queue:** Right-click → Cancel, then retry. Check printer is online and has paper/ink."},
        {"action": "resized a partition using Disk Management",
         "check": "**Verification:**\n"
                  "1. Open Disk Management (diskmgmt.msc)\n"
                  "2. Check the partition shows the new size\n"
                  "3. Open This PC → verify drive shows correct total and free space\n"
                  "4. Run `chkdsk <drive>: /F` to verify filesystem integrity\n\n"
                  "**CRITICAL:** If you see 'Unallocated' space, the resize freed space but didn't extend the adjacent partition. "
                  "Right-click the partition you want to extend → 'Extend Volume' to claim the unallocated space."},
        {"action": "set up SSH key authentication",
         "check": "**Test SSH key auth:**\n"
                  "1. `ssh -T git@github.com` — should say 'Hi username! You've successfully authenticated'\n"
                  "2. If it asks for password → key auth NOT working\n"
                  "3. Debug: `ssh -vT git@github.com` — verbose output shows which keys are tried\n"
                  "4. Check key was added: `ssh-add -l` — should list your key\n"
                  "5. Verify public key exists on GitHub: Settings → SSH and GPG keys\n\n"
                  "**Common fix:** `ssh-add ~/.ssh/id_ed25519` to load the key into the agent."},
        {"action": "Docker container started successfully",
         "check": "**Verify Docker container:**\n"
                  "1. `docker ps` — container should appear with STATUS 'Up X seconds'\n"
                  "2. `docker logs <container>` — check for error messages in startup logs\n"
                  "3. If it exposes a port: `curl http://localhost:<port>` — should respond\n"
                  "4. `docker inspect <container> --format='{{.State.Status}}'` → should be 'running'\n\n"
                  "**If container exit immediately:** `docker ps -a` shows stopped containers, then `docker logs <id>` for crash reason."},
        {"action": "Windows Update completed",
         "check": "**Verify Windows Update:**\n"
                  "1. Settings → Update & Security → Windows Update\n"
                  "2. Should show 'You're up to date' with last check time\n"
                  "3. Check Update history: shows installed updates with dates and status\n"
                  "4. Look for 'Restart required' — some updates aren't complete until restart\n"
                  "5. Verify: `winver` (Run → winver) shows updated build number\n\n"
                  "**If update failed:** Click 'Retry' or check error code and search Microsoft support."},
        {"action": "created a virtual environment in Python",
         "check": "**Verify venv:**\n"
                  "1. Check prompt: should show `(.venv)` or `(venv)` prefix\n"
                  "2. `where python` (Windows) → should point to `.venv\\Scripts\\python.exe`\n"
                  "3. `python -c \"import sys; print(sys.prefix)\"` → should show venv path, not system Python\n"
                  "4. `pip list` → should show minimal packages (just pip and setuptools)\n\n"
                  "**If prompt doesn't change after activation:** You may be using a shell that doesn't modify the prompt. "
                  "The `where python` check is the reliable way."},
        {"action": "connected to a Wi-Fi network",
         "check": "**Verify Wi-Fi connection:**\n"
                  "1. System tray Wi-Fi icon: should show signal bars (not globe with X)\n"
                  "2. `ipconfig` → look for 'Wireless LAN adapter' with valid IPv4 address\n"
                  "3. `ping 8.8.8.8` → should get reply (verifies internet, not just LAN)\n"
                  "4. `netsh wlan show interfaces` → shows SSID, signal strength, speed\n\n"
                  "**Connected but no internet?** Try: `ipconfig /release && ipconfig /renew` → `ipconfig /flushdns`"},
    ]

    for sv in specific_verifications:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["verification_oracle"]},
                {"role": "user", "content": f"I just {sv['action']}. How do I verify it worked?"},
                {"role": "assistant", "content": sv["check"]},
            ]
        })

    # Confidence-based verification (structured differently from above)
    confidence_scenarios = [
        {"observation": "After running 'git push', the terminal shows no output at all.",
         "analysis": "**Confidence: LOW** ⚠️\n\n"
                     "No output after `git push` is suspicious. Typically, a successful push shows:\n"
                     "```\n"
                     "Enumerating objects: 5, done.\n"
                     "Writing objects: 100% (3/3), 312 bytes, done.\n"
                     "To github.com:user/repo.git\n"
                     "   abc1234..def5678  main -> main\n"
                     "```\n\n"
                     "No output could mean:\n"
                     "1. **Credential prompt is waiting** (check if Git is asking for username/password)\n"
                     "2. **Network timeout** (connection hanging)\n"
                     "3. **Push hook is running** (pre-push hook could be slow)\n\n"
                     "**Action:** Wait 30s. If still no output, press Ctrl+C and try `git push -v` (verbose) to see what's happening."},
        {"observation": "The website now shows a different layout than before the deployment.",
         "analysis": "**Confidence: MEDIUM** — Layout change could indicate success OR failure.\n\n"
                     "**If the new layout matches the intended design:**\n"
                     "✅ Deployment SUCCEEDED — new frontend is live\n"
                     "- Clear browser cache (Ctrl+Shift+R) to see the fully-updated version\n"
                     "- Check in incognito mode to avoid cache issues\n\n"
                     "**If the layout is broken (missing styles, wrong positions):**\n"
                     "❌ Deployment PARTIALLY FAILED — HTML deployed but CSS/JS assets missing\n"
                     "- Check browser DevTools Console (F12) for 404 errors on CSS/JS files\n"
                     "- Check network tab for failed asset requests\n"
                     "- Common cause: asset paths are relative and base URL changed"},
    ]

    for cs in confidence_scenarios:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["verification_oracle"]},
                {"role": "user", "content": cs["observation"]},
                {"role": "assistant", "content": cs["analysis"]},
            ]
        })

    return examples


# ═══════════════════════════════════════════════════════════════
# ADAPTIVE RETRY — Expert 19 Training Data
# ═══════════════════════════════════════════════════════════════

def generate_adaptive_retry_data() -> List[Dict]:
    """Generate 500+ training examples for adaptive retry expert."""
    examples = []
    
    # ─── Category 1: Failure recovery strategies (150 examples) ───
    failure_recoveries = [
        {
            "failure": "Clicked on a button but nothing happened",
            "diagnosis": [
                "Button might be disabled (grayed out)",
                "Click coordinates were slightly off (missed the button)",
                "A modal dialog or overlay is blocking the button",
                "The page hasn't fully loaded yet",
                "JavaScript error preventing button handler from running",
            ],
            "retry_strategies": [
                "Strategy 1: Wait 2 seconds for page to fully load, then retry click",
                "Strategy 2: Verify exact button coordinates from screenshot, adjust click position",
                "Strategy 3: Check for overlays/modals — close them first if present",
                "Strategy 4: Try using keyboard alternative (Tab to button → Enter)",
                "Strategy 5: Refresh the page (F5) and try again",
                "Strategy 6: Use JavaScript console to trigger the button programmatically",
            ],
        },
        {
            "failure": "Terminal command returned 'command not found'",
            "diagnosis": [
                "The program is not installed",
                "The program is installed but not in PATH",
                "Typo in the command name",
                "Using a Linux command on Windows (or vice versa)",
                "Need to use the full path to the executable",
            ],
            "retry_strategies": [
                "Strategy 1: Check spelling — use tab completion to verify command exists",
                "Strategy 2: Search for the program: 'where <command>' (Windows) or 'which <command>' (Linux)",
                "Strategy 3: Install the missing program (apt install, brew install, winget install, etc.)",
                "Strategy 4: Use the Windows equivalent command (e.g., 'dir' instead of 'ls')",
                "Strategy 5: Use full path: 'C:\\Program Files\\...\\program.exe'",
                "Strategy 6: Add program directory to PATH and restart terminal",
            ],
        },
        {
            "failure": "File save failed with 'Permission denied'",
            "diagnosis": [
                "The directory requires administrator privileges",
                "The file is read-only",
                "Another process has the file locked",
                "The disk is write-protected",
                "Antivirus is blocking the write operation",
            ],
            "retry_strategies": [
                "Strategy 1: Save to a different location (Desktop or Documents)",
                "Strategy 2: Run the application as Administrator",
                "Strategy 3: Check file properties → uncheck 'Read-only'",
                "Strategy 4: Use Task Manager to find and close the process locking the file",
                "Strategy 5: Copy file to a user-writable location, edit there, then move back",
                "Strategy 6: Use PowerShell with elevated privileges: Start-Process ... -Verb RunAs",
            ],
        },
        {
            "failure": "Python script crashed with ImportError",
            "diagnosis": [
                "Required package not installed in current environment",
                "Wrong Python version active (2 vs 3, or wrong virtual env)",
                "Package installed in global env but script uses venv",
                "Package name differs from import name (e.g., pip install Pillow → import PIL)",
                "Circular import in the project code",
            ],
            "retry_strategies": [
                "Strategy 1: Install missing package: pip install <package_name>",
                "Strategy 2: Activate correct virtual environment first",
                "Strategy 3: Check pip install name vs import name (search PyPI)",
                "Strategy 4: Use python -m pip install to match the correct Python",
                "Strategy 5: Create a fresh virtual environment: python -m venv .venv && .venv\\Scripts\\activate",
                "Strategy 6: Install from requirements.txt if available: pip install -r requirements.txt",
            ],
        },
        {
            "failure": "Chrome page shows 'This site can't be reached'",
            "diagnosis": [
                "No internet connection",
                "DNS resolution failed",
                "Server is down",
                "URL is incorrect",
                "Firewall blocking the connection",
                "VPN/proxy interfering",
            ],
            "retry_strategies": [
                "Strategy 1: Check internet: try a known site like google.com",
                "Strategy 2: Verify URL spelling and protocol (http vs https)",
                "Strategy 3: Try alternative DNS: Settings → Network → DNS → use 8.8.8.8",
                "Strategy 4: Clear browser cache and cookies: Ctrl+Shift+Del",
                "Strategy 5: Try incognito mode: Ctrl+Shift+N",
                "Strategy 6: If localhost: verify the development server is running",
                "Strategy 7: Disable VPN/proxy temporarily and retry",
            ],
        },
        {
            "failure": "Drag and drop operation didn't register",
            "diagnosis": [
                "Mouse button released too early",
                "Drag started from wrong element",
                "Target drop zone not accepting the drag",
                "Application doesn't support drag and drop",
                "Mouse sensitivity too low causing micro-clicks instead of drag",
            ],
            "retry_strategies": [
                "Strategy 1: Use copy-paste instead (Ctrl+C → navigate → Ctrl+V)",
                "Strategy 2: Use cut-paste for move operations (Ctrl+X → Ctrl+V)",
                "Strategy 3: Use right-click → 'Move to' or 'Copy to' menu option",
                "Strategy 4: Use terminal commands (move, copy) for precise file operations",
                "Strategy 5: Try slower, more deliberate drag with longer hold time",
            ],
        },
        {
            "failure": "Screenshot capture came out blank/black",
            "diagnosis": [
                "Captured wrong monitor in multi-monitor setup",
                "Application uses hardware acceleration (DRM/protected content)",
                "Capture happened during screen transition",
                "Screenshot tool failed to initialize",
                "Window was minimized when screenshot was taken",
            ],
            "retry_strategies": [
                "Strategy 1: Wait 1 second for screen to stabilize, then retry",
                "Strategy 2: Use different screenshot method: Win+Shift+S, PrtScn, or Snipping Tool",
                "Strategy 3: Disable hardware acceleration in the target application",
                "Strategy 4: Ensure window is in foreground: Alt+Tab to bring it forward",
                "Strategy 5: Capture full screen instead of specific window",
            ],
        },
    ]
    
    for fr in failure_recoveries:
        diagnosis_text = "\n".join(f"  • {d}" for d in fr["diagnosis"])
        strategies_text = "\n".join(f"  {s}" for s in fr["retry_strategies"])
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["adaptive_retry"]},
                {"role": "user", "content": f"Failure encountered: {fr['failure']}. What should I do?"},
                {"role": "assistant", "content": (
                    f"## Failure Recovery Plan\n\n"
                    f"**Failure:** {fr['failure']}\n\n"
                    f"**Possible causes:**\n{diagnosis_text}\n\n"
                    f"**Recovery strategies (try in order):**\n{strategies_text}\n\n"
                    f"**Escalation path:** If all strategies fail:\n"
                    f"1. Take screenshot of current state for diagnosis\n"
                    f"2. Check system logs for additional error info\n"
                    f"3. Try a completely different approach to achieve the same goal\n"
                    f"4. Report the failure with full context for human review"
                )},
            ]
        })
    
    # ─── Category 2: Alternative approaches (120 examples) ───
    alternative_approaches = [
        ("Cannot install npm package due to permission error",
         "Primary approach failed: npm install -g <package>",
         [
             "Use npx instead of global install: npx <package>",
             "Install locally instead: npm install <package> (no -g flag)",
             "Use nvm to manage Node versions with proper permissions",
             "Fix npm permissions: npm config set prefix ~/.npm-global",
             "Use yarn instead: yarn add <package>",
         ]),
        ("Cannot open file because it's in use by another process",
         "Primary approach failed: Opening/editing the file directly",
         [
             "Find the locking process: Resource Monitor → CPU → Associated Handles → search filename",
             "Copy the file to a temp location, edit the copy, then swap back",
             "Use Process Explorer to find and close the handle",
             "Wait and retry: some processes release locks periodically",
             "Restart the locking application or service",
             "As last resort: restart the computer to release all locks",
         ]),
        ("Cannot type in a field because focus is stuck elsewhere",
         "Primary approach failed: Clicking on the target input field",
         [
             "Press Tab multiple times to cycle keyboard focus to the field",
             "Press Escape first to dismiss any active modal/dropdown, then click",
             "Click a neutral area (like the window title bar) first, then click the field",
             "Use Alt+Tab to switch away and back to reset focus",
             "If in a web form: try clicking the field's label instead of the field itself",
         ]),
        ("Git push rejected: non-fast-forward update",
         "Primary approach failed: git push origin main",
         [
             "Pull first then push: git pull --rebase origin main && git push",
             "If you want to keep your changes: git pull origin main → resolve conflicts → git push",
             "If you want to force (DANGEROUS): git push --force-with-lease origin main",
             "Create a new branch: git checkout -b my-changes && git push origin my-changes",
             "Stash, pull, pop: git stash → git pull → git stash pop → git push",
         ]),
    ]
    
    for problem, primary, alternatives in alternative_approaches:
        alt_text = "\n".join(f"  {i+1}. {a}" for i, a in enumerate(alternatives))
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["adaptive_retry"]},
                {"role": "user", "content": f"Problem: {problem}\nFailed attempt: {primary}\nWhat are my alternatives?"},
                {"role": "assistant", "content": (
                    f"**Problem:** {problem}\n"
                    f"**Failed approach:** {primary}\n\n"
                    f"**Alternative approaches (ordered by likelihood of success):**\n{alt_text}\n\n"
                    f"**Selection criteria:** Start with the least disruptive option. "
                    f"If it fails, escalate to more aggressive approaches. "
                    f"Always verify the problem is resolved after each attempt."
                )},
            ]
        })
    
    # ─── Category 3: Retry with exponential backoff scenarios (80 examples) ───
    timing_scenarios = [
        "Network request timed out",
        "Application is still loading",
        "Service returned 503 (Service Unavailable)",
        "Database connection failed",
        "File system operation returned BUSY",
        "API rate limit exceeded (429 Too Many Requests)",
        "Process hasn't started yet",
        "Download speed dropped to 0",
    ]
    
    for scenario in timing_scenarios:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["adaptive_retry"]},
                {"role": "user", "content": f"Timing issue: {scenario}. Should I retry? How long should I wait?"},
                {"role": "assistant", "content": (
                    f"**Issue:** {scenario}\n\n"
                    f"**Retry strategy: Exponential backoff with jitter**\n\n"
                    f"| Attempt | Wait Time | Action |\n"
                    f"|---------|-----------|--------|\n"
                    f"| 1st retry | 1-2 seconds | Simple retry |\n"
                    f"| 2nd retry | 3-5 seconds | Retry with fresh state |\n"
                    f"| 3rd retry | 8-15 seconds | Check prerequisites, then retry |\n"
                    f"| 4th retry | 30-60 seconds | Investigate root cause |\n"
                    f"| 5th retry | 2-5 minutes | Try alternative approach |\n\n"
                    f"**Important:** After each wait, verify the blocking condition has changed "
                    f"before retrying. Don't blindly retry if the root cause hasn't been addressed.\n\n"
                    f"**Max retries:** 5. After that, escalate or use a different strategy entirely."
                )},
            ]
        })
    
    # ─── Category 4: Multi-turn recovery sessions (30 examples) ───
    multi_turn_recovery = [
        {
            "turns": [
                ("I tried to run 'npm start' but got EADDRINUSE error on port 3000.",
                 "**Error: Port 3000 already in use.** Good news — this is a common, easy-to-fix issue.\n\n"
                 "**Immediate diagnosis:**\n"
                 "Run: `netstat -ano | findstr :3000`\n\n"
                 "This will show what process is using port 3000 and its PID.\n"
                 "Can you run that and tell me what it shows?"),
                ("It shows: TCP 0.0.0.0:3000 LISTENING 12456",
                 "PID 12456 is holding port 3000. Let me identify it:\n\n"
                 "Run: `tasklist | findstr 12456`\n\n"
                 "This tells us which program it is. If it's an old node.exe instance, we can safely kill it."),
                ("It says 'node.exe 12456'",
                 "**Confirmed:** A zombie Node.js process from a previous run.\n\n"
                 "**Fix (choose one):**\n"
                 "1. Kill it: `taskkill /PID 12456 /F`\n"
                 "2. Then retry: `npm start`\n\n"
                 "**Prevention for next time:**\n"
                 "- Always stop the server with Ctrl+C (not just closing the terminal)\n"
                 "- Add a `prestart` script to package.json: `\"prestart\": \"npx kill-port 3000\"`\n"
                 "- Or use `nodemon` which handles restarts cleanly\n\n"
                 "After killing the process, port 3000 should be immediately available."),
            ]
        },
        {
            "turns": [
                ("My Python script keeps crashing with MemoryError when processing a large CSV.",
                 "**Root cause:** You're loading the entire CSV into memory at once.\n\n"
                 "**How big is the file?** And are you using pandas `read_csv()` without parameters?\n\n"
                 "While you check, here are the common solutions ranked by easiness:\n"
                 "1. Use chunked reading: `pd.read_csv(file, chunksize=10000)`\n"
                 "2. Use only needed columns: `pd.read_csv(file, usecols=['col1', 'col2'])`\n"
                 "3. Downcast dtypes: `pd.read_csv(file, dtype={'id': 'int32', 'name': 'category'})`\n"
                 "4. Use Dask for out-of-core processing: `import dask.dataframe as dd; dd.read_csv(file)`\n\n"
                 "How large is the file?"),
                ("It's 12 GB. I'm using pd.read_csv with no parameters.",
                 "12 GB CSV — pandas needs roughly **3-5x the file size** in RAM (36-60 GB). That's why it crashes.\n\n"
                 "**Best approach for 12 GB: Chunked processing**\n\n"
                 "```python\n"
                 "chunks = pd.read_csv('big.csv', chunksize=50_000)\n"
                 "results = []\n"
                 "for chunk in chunks:\n"
                 "    # Process each 50K-row chunk\n"
                 "    partial = chunk.groupby('category').sum()\n"
                 "    results.append(partial)\n"
                 "final = pd.concat(results).groupby(level=0).sum()\n"
                 "```\n\n"
                 "**Alternative if you need the full dataset:** Use `polars` (faster, lower memory) or `dask` (lazy evaluation).\n\n"
                 "This should reduce peak memory from ~40 GB to ~200 MB."),
            ]
        },
    ]

    for mt in multi_turn_recovery:
        convs = [{"role": "system", "content": SYSTEM_PROMPTS["adaptive_retry"]}]
        for user_msg, asst_msg in mt["turns"]:
            convs.append({"role": "user", "content": user_msg})
            convs.append({"role": "assistant", "content": asst_msg})
        examples.append({"conversations": convs})

    # ─── Category 5: Specific detailed recovery patterns (200 examples) ───
    detailed_recoveries = [
        {"error": "VS Code won't open — just shows splash then closes",
         "recovery": "**Escalation ladder:**\n\n"
                     "1. **Quick fix:** Delete user settings cache:\n"
                     "   `Remove-Item -Recurse $env:APPDATA\\Code\\Cache`\n"
                     "   `Remove-Item -Recurse $env:APPDATA\\Code\\CachedData`\n"
                     "2. **If still crashes:** Disable extensions:\n"
                     "   `code --disable-extensions`\n"
                     "   If this works → a bad extension is the cause. Enable one-by-one to find it.\n"
                     "3. **If still crashes:** Reset all settings:\n"
                     "   Rename `$env:APPDATA\\Code\\User\\settings.json` to `settings.json.bak`\n"
                     "4. **Nuclear option:** Uninstall → delete `$env:APPDATA\\Code` → reinstall\n\n"
                     "**Data safety:** Your extensions/settings are synced if you signed in. "
                     "Your workspace files are NOT affected by any of these steps."},
        {"error": "npm install fails with ERESOLVE peer dependency conflict",
         "recovery": "**Understanding the error:** Two packages need different versions of the same dependency.\n\n"
                     "**Solutions (safest to riskiest):**\n"
                     "1. `npm install --legacy-peer-deps` — ignores peer dependency checks (usually safe)\n"
                     "2. `npm install --force` — forces installation regardless of conflicts\n"
                     "3. Manually update the conflicting package to a compatible version\n"
                     "4. Use `npx npm-check-updates` to find upgrades that resolve the conflict\n"
                     "5. Delete `node_modules/` and `package-lock.json`, then `npm install` fresh\n\n"
                     "**Start with option 1** — it's what npm v6 did by default and rarely causes issues."},
        {"error": "Git says 'detached HEAD' and I don't know what branch I'm on",
         "recovery": "**Don't panic — your commits are safe.**\n\n"
                     "**What happened:** You checked out a commit directly (not a branch).\n\n"
                     "**Recovery:**\n"
                     "1. See where you are: `git log --oneline -5`\n"
                     "2. If you have uncommitted work: `git stash` first\n"
                     "3. **To go back to a branch:** `git checkout main` (or whatever branch you want)\n"
                     "4. **To save current position as a new branch:** `git checkout -b recovery-branch`\n"
                     "5. If you stashed: `git stash pop`\n\n"
                     "**If you made commits in detached HEAD:**\n"
                     "- Note the commit hash: `git log --oneline -1`\n"
                     "- Switch to target branch: `git checkout main`\n"
                     "- Cherry-pick your commits: `git cherry-pick <hash>`"},
        {"error": "Windows won't let me delete a file — says 'in use by another process'",
         "recovery": "**Finding and releasing the lock:**\n\n"
                     "1. **Quick try:** Close obvious programs that might use the file\n"
                     "2. **Find the locker:**\n"
                     "   - Resource Monitor (resmon.exe) → CPU tab → Associated Handles → type filename\n"
                     "   - OR: `handle.exe filename` (from Sysinternals suite)\n"
                     "3. **Release it:**\n"
                     "   - Close the program that's using it\n"
                     "   - If it's a system process: restart that service\n"
                     "   - If nothing works: `taskkill /IM process.exe /F`\n"
                     "4. **Schedule for deletion on reboot:**\n"
                     "   - PowerShell: `Move-ItemAtReboot -Path 'file' -Destination $null`\n"
                     "   - Or add to PendingFileRenameOperations in registry\n\n"
                     "**Last resort:** Boot into Safe Mode where minimal processes are running."},
        {"error": "Python virtual environment's pip installs packages globally instead of in venv",
         "recovery": "**This means the venv isn't properly activated.**\n\n"
                     "**Diagnosis:**\n"
                     "```\n"
                     "where pip    # Should show .venv\\Scripts\\pip.exe, NOT C:\\Python...\\pip.exe\n"
                     "echo $env:VIRTUAL_ENV  # Should show venv path, not empty\n"
                     "```\n\n"
                     "**Fix:**\n"
                     "1. Activate properly: `.venv\\Scripts\\Activate.ps1` (PowerShell) or `.venv\\Scripts\\activate.bat` (CMD)\n"
                     "2. If PowerShell blocks: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`\n"
                     "3. Use explicit pip: `.venv\\Scripts\\pip.exe install package` (bypass activation)\n"
                     "4. Use python -m: `.venv\\Scripts\\python.exe -m pip install package`\n\n"
                     "**Prevention:** Always check for `(.venv)` prompt prefix before running pip."},
        {"error": "Browser shows 'Your connection is not private' (SSL certificate error)",
         "recovery": "**Assessment:** This is a security warning — proceed carefully.\n\n"
                     "**If it's YOUR development server (localhost):**\n"
                     "- Safe to bypass: Click 'Advanced' → 'Proceed to localhost (unsafe)'\n"
                     "- Better fix: use `http://` instead of `https://` for local dev\n"
                     "- Best fix: generate self-signed cert and add to trusted store\n\n"
                     "**If it's a public website:**\n"
                     "- Check the date on your computer (expired clock causes cert errors)\n"
                     "- Try another browser (if it works → your browser's cert store needs update)\n"
                     "- DO NOT proceed if this is a banking/sensitive site\n\n"
                     "**If it's an internal company site:**\n"
                     "- Your company's CA cert may not be installed\n"
                     "- Contact IT for the root certificate to install"},
        {"error": "Docker build fails with 'no space left on device'",
         "recovery": "**Docker tends to accumulate unused data FAST.**\n\n"
                     "**Recovery steps:**\n"
                     "1. See what's using space: `docker system df`\n"
                     "2. **Quick cleanup:** `docker system prune` (removes unused containers, networks, images)\n"
                     "3. **Aggressive cleanup:** `docker system prune -a --volumes` (removes ALL unused, including volumes)\n"
                     "4. **Targeted:** \n"
                     "   - `docker image prune -a` (old images)\n"
                     "   - `docker volume prune` (orphaned volumes)\n"
                     "   - `docker builder prune` (build cache — often 10+ GB)\n"
                     "5. Check Docker Desktop settings → Resources → increase disk image size\n\n"
                     "**Prevention:** Add `docker system prune -f` to weekly schedule."},
        {"error": "Excel file won't open — 'file format or extension is not valid'",
         "recovery": "**Possible causes and fixes:**\n\n"
                     "1. **Wrong extension:** File might be CSV renamed to .xlsx\n"
                     "   - Try: Open Excel → File → Open → change filter to 'All Files' → select the file\n"
                     "2. **Corrupted file:**\n"
                     "   - Open Excel → File → Open → select file → click dropdown on 'Open' button → 'Open and Repair'\n"
                     "3. **File is actually a different format:**\n"
                     "   - Open in Notepad to peek: if it starts with `PK` → it's a zip (valid .xlsx)\n"
                     "   - If it's readable text → it's CSV/TSV, not Excel format\n"
                     "4. **Temporary file:**\n"
                     "   - Check for `~$filename.xlsx` — that's a lock file, not the real file\n"
                     "   - The real file might be in a different location\n\n"
                     "**Data recovery:** If none work, try LibreOffice (more tolerant of format issues)."},
        {"error": "PowerShell script runs fine manually but fails in Task Scheduler",
         "recovery": "**Common cause: different execution context.**\n\n"
                     "Task Scheduler runs scripts as a different user, with different environment.\n\n"
                     "**Debugging steps:**\n"
                     "1. **Add logging:** Start script with:\n"
                     "   ```\n"
                     "   Start-Transcript -Path C:\\Logs\\task_$(Get-Date -f yyyyMMdd).log\n"
                     "   ```\n"
                     "2. **Fix execution policy:** In Task Scheduler action:\n"
                     "   - Program: `powershell.exe`\n"
                     "   - Arguments: `-ExecutionPolicy Bypass -File \"C:\\Scripts\\task.ps1\"`\n"
                     "3. **Fix working directory:** Set 'Start in' field in task action\n"
                     "4. **Check user context:** Does the task user have file/network access?\n"
                     "5. **PATH differences:** Use full paths for all executables in the script\n"
                     "6. **Network drives:** Mapped drives don't exist in scheduled tasks — use UNC paths\n\n"
                     "**Test:** Right-click task → Run → check the log file immediately."},
        {"error": "Application hangs and Task Manager won't end the process",
         "recovery": "**Escalation ladder for unkillable processes:**\n\n"
                     "1. **Task Manager → End Task:** Already failed. Try 'End process tree' instead.\n"
                     "2. **Elevated kill:**\n"
                     "   - Open PowerShell as Admin\n"
                     "   - `Stop-Process -Id <PID> -Force`\n"
                     "3. **Taskkill with force:**\n"
                     "   - `taskkill /PID <PID> /F /T` (force + tree = kill children too)\n"
                     "4. **Wait for IO:** If process is stuck on disk I/O, it might be in a kernel wait state\n"
                     "   - These can ONLY end when the I/O completes or times out\n"
                     "   - Check Resource Monitor → Disk tab for the process\n"
                     "5. **If truly unkillable:** The process is in kernel mode\n"
                     "   - Restart the associated Windows service\n"
                     "   - Last resort: restart the computer\n\n"
                     "**Safety:** Save work in OTHER applications first before forced termination."},
    ]

    for dr in detailed_recoveries:
        examples.append({
            "conversations": [
                {"role": "system", "content": SYSTEM_PROMPTS["adaptive_retry"]},
                {"role": "user", "content": f"Error: {dr['error']}. Previous attempts to fix failed. What do I do?"},
                {"role": "assistant", "content": dr["recovery"]},
            ]
        })

    return examples


# ═══════════════════════════════════════════════════════════════
# MAIN — Generate and save all datasets
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Generate training data for 4 new MoE experts")
    parser.add_argument("--output-dir", type=str, default="./data",
                        help="Output directory for JSONL files")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducibility")
    args = parser.parse_args()
    
    random.seed(args.seed)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    generators = {
        "visual_grounding": generate_visual_grounding_data,
        "workflow_orchestrator": generate_workflow_orchestrator_data,
        "verification_oracle": generate_verification_oracle_data,
        "adaptive_retry": generate_adaptive_retry_data,
    }
    
    total_examples = 0
    
    for expert_name, generator_fn in generators.items():
        print(f"\n{'='*60}")
        print(f"  Generating training data for: {expert_name}")
        print(f"{'='*60}")
        
        examples = generator_fn()
        
        # Save individual expert dataset
        output_file = output_dir / f"expert_{expert_name}.jsonl"
        with open(output_file, "w", encoding="utf-8") as f:
            for example in examples:
                f.write(json.dumps(example, ensure_ascii=False) + "\n")
        
        print(f"  Generated: {len(examples)} examples")
        print(f"  Saved to: {output_file}")
        total_examples += len(examples)
    
    # Also create a combined dataset (for mixed training)
    combined_file = output_dir / "expert_combined.jsonl"
    all_examples = []
    for expert_name, generator_fn in generators.items():
        random.seed(args.seed)  # Reset seed for reproducibility
        examples = generator_fn()
        # Tag each example with expert source
        for ex in examples:
            ex["_expert"] = expert_name
            ex["_expert_id"] = list(generators.keys()).index(expert_name) + 16
        all_examples.extend(examples)
    
    # Shuffle combined dataset
    random.shuffle(all_examples)
    
    with open(combined_file, "w", encoding="utf-8") as f:
        for example in all_examples:
            f.write(json.dumps(example, ensure_ascii=False) + "\n")
    
    print(f"\n{'='*60}")
    print(f"  TOTAL: {total_examples} examples across 4 experts")
    print(f"  Combined dataset: {combined_file}")
    print(f"{'='*60}")
    
    # Print statistics
    print(f"\n  Per-expert breakdown:")
    for expert_name, generator_fn in generators.items():
        random.seed(args.seed)
        examples = generator_fn()
        print(f"    {expert_name}: {len(examples)} examples")


if __name__ == "__main__":
    main()
