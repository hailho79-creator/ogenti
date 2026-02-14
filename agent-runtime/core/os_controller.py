"""
OS Controller - Wraps pyautogui and other OS interaction libraries.
Handles mouse, keyboard, app management, and system commands.

v3 — Smart App Intelligence:
- Resolution-independent coordinate normalization (0.0-1.0 relative coords)
- Dynamic DPI/scaling awareness
- Cross-platform compatibility (Windows, macOS, Linux)
- Session isolation for concurrent multi-user support
- Headless mode for server/CI environments
- Smart app name resolution (e.g., "chrome" → actual Chrome executable)
- Fuzzy window title matching
- Unicode text input support via clipboard-paste
- Window state tracking
"""

import os
import sys
import time
import subprocess
import threading
import ctypes
from typing import Any, Optional
from loguru import logger

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1
    HAS_PYAUTOGUI = True
except ImportError:
    HAS_PYAUTOGUI = False
    logger.warning("pyautogui not available — OS control disabled (headless mode)")

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


# ═══════════════════════════════════════════════════════════════════════
# SMART APP INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════
# Maps common app names/aliases to actual Windows executables and
# provides multiple fallback strategies for opening them.

APP_LAUNCH_INTELLIGENCE = {
    # Browsers (MOST IMPORTANT — agents need these for research)
    "chrome": {
        "exe_names": ["chrome.exe"],
        "search_paths": [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        ],
        "start_cmd": "chrome",
        "fallback": "msedge",
        "window_hints": ["Chrome", "Google Chrome"],
    },
    "google chrome": {  # alias
        "redirect": "chrome",
    },
    "msedge": {
        "exe_names": ["msedge.exe"],
        "search_paths": [
            os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
            os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        ],
        "start_cmd": "msedge",
        "window_hints": ["Edge", "Microsoft Edge"],
    },
    "edge": {"redirect": "msedge"},
    "microsoft edge": {"redirect": "msedge"},
    "firefox": {
        "exe_names": ["firefox.exe"],
        "search_paths": [
            os.path.expandvars(r"%ProgramFiles%\Mozilla Firefox\firefox.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe"),
        ],
        "start_cmd": "firefox",
        "window_hints": ["Firefox", "Mozilla Firefox"],
    },
    "browser": {"redirect": "chrome"},  # Generic "browser" → Chrome
    
    # Text Editors
    "notepad": {
        "exe_names": ["notepad.exe"],
        "search_paths": [r"C:\Windows\notepad.exe", r"C:\Windows\System32\notepad.exe"],
        "start_cmd": "notepad",
        "window_hints": ["Notepad", "메모장", "Untitled - Notepad"],
    },
    "메모장": {"redirect": "notepad"},
    "wordpad": {
        "exe_names": ["wordpad.exe"],
        "start_cmd": "wordpad",
        "window_hints": ["WordPad"],
    },
    
    # IDEs
    "code": {
        "exe_names": ["Code.exe"],
        "search_paths": [
            os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe"),
        ],
        "start_cmd": "code",
        "window_hints": ["Visual Studio Code"],
    },
    "vscode": {"redirect": "code"},
    "visual studio code": {"redirect": "code"},
    
    # Terminals
    "terminal": {
        "exe_names": ["WindowsTerminal.exe", "wt.exe"],
        "start_cmd": "wt",
        "fallback": "cmd",
        "window_hints": ["Terminal", "Windows Terminal"],
    },
    "wt": {"redirect": "terminal"},
    "cmd": {
        "exe_names": ["cmd.exe"],
        "start_cmd": "cmd",
        "window_hints": ["Command Prompt", "cmd.exe"],
    },
    "powershell": {
        "exe_names": ["powershell.exe"],
        "start_cmd": "powershell",
        "window_hints": ["PowerShell"],
    },
    
    # File Management
    "explorer": {
        "exe_names": ["explorer.exe"],
        "start_cmd": "explorer",
        "window_hints": ["File Explorer", "탐색기", "Explorer"],
    },
    "file explorer": {"redirect": "explorer"},
    "탐색기": {"redirect": "explorer"},
    
    # Office
    "word": {
        "exe_names": ["WINWORD.EXE"],
        "start_cmd": "winword",
        "window_hints": ["Word", "Microsoft Word"],
    },
    "excel": {
        "exe_names": ["EXCEL.EXE"],
        "start_cmd": "excel",
        "window_hints": ["Excel", "Microsoft Excel"],
    },
    "powerpoint": {
        "exe_names": ["POWERPNT.EXE"],
        "start_cmd": "powerpnt",
        "window_hints": ["PowerPoint"],
    },
    
    # Utilities
    "calculator": {
        "exe_names": ["Calculator.exe"],
        "start_cmd": "calc",
        "window_hints": ["Calculator", "계산기"],
    },
    "calc": {"redirect": "calculator"},
    "paint": {
        "exe_names": ["mspaint.exe"],
        "start_cmd": "mspaint",
        "window_hints": ["Paint"],
    },
    "snipping tool": {
        "start_cmd": "SnippingTool",
        "window_hints": ["Snipping Tool"],
    },
}


def _resolve_app_name(name: str) -> dict:
    """
    Resolve an app name to its launch configuration.
    Follows redirect chains and returns the final config.
    """
    name_lower = name.lower().strip()
    visited = set()
    
    while name_lower in APP_LAUNCH_INTELLIGENCE and len(visited) < 5:
        config = APP_LAUNCH_INTELLIGENCE[name_lower]
        if "redirect" in config:
            visited.add(name_lower)
            name_lower = config["redirect"]
            continue
        return config
    
    # Not found in intelligence map — return minimal config
    return {
        "exe_names": [],
        "start_cmd": name_lower,
        "window_hints": [name],
    }


def _smart_open_app(name: str) -> str:
    """
    Intelligent app opening with multiple fallback strategies.
    
    CRITICAL FIX: The old 'start "" "appname"' pattern causes Windows to open
    File Explorer when the app name isn't recognized as an executable. This version
    uses a more robust multi-strategy approach:
    
    1. Try direct executable path from known locations (fastest, most reliable)
    2. Try 'where' command to find the executable in PATH
    3. Try 'start' command WITHOUT quoting the app name
    4. For browsers: fallback to opening a URL (always opens default browser)
    5. Check if already running and focus that window
    6. Try registered fallback app
    """
    config = _resolve_app_name(name)
    name_lower = name.lower().strip()
    is_browser = name_lower in ("chrome", "msedge", "edge", "firefox", "browser", "google chrome", "microsoft edge")
    
    # Strategy 1: Try known executable paths (MOST RELIABLE)
    for path in config.get("search_paths", []):
        if os.path.exists(path):
            try:
                subprocess.Popen([path])
                logger.info(f"Opened {name} via direct path: {path}")
                time.sleep(2.0)
                # After launch, try to focus the new window
                _post_launch_focus(config.get("window_hints", []))
                return f"Opened: {name} (via {os.path.basename(path)})"
            except Exception as e:
                logger.debug(f"Direct path failed for {path}: {e}")
    
    # Strategy 2: Use 'where' command to find executable in PATH
    for exe_name in config.get("exe_names", []):
        try:
            result = subprocess.run(
                f'where {exe_name}', shell=True, capture_output=True, 
                text=True, timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                exe_path = result.stdout.strip().split('\n')[0].strip()
                if os.path.exists(exe_path):
                    subprocess.Popen([exe_path])
                    logger.info(f"Opened {name} via 'where': {exe_path}")
                    time.sleep(2.0)
                    _post_launch_focus(config.get("window_hints", []))
                    return f"Opened: {name} (via where → {exe_path})"
        except Exception as e:
            logger.debug(f"'where' lookup failed for {exe_name}: {e}")
    
    # Strategy 3: Check if already running and just focus it
    if HAS_PYAUTOGUI:
        for hint in config.get("window_hints", []):
            try:
                windows = pyautogui.getWindowsWithTitle(hint)
                if windows:
                    try:
                        windows[0].activate()
                    except Exception:
                        # Error code 0 means success on Windows
                        pass
                    try:
                        if hasattr(windows[0], 'restore') and windows[0].isMinimized:
                            windows[0].restore()
                    except Exception:
                        pass
                    logger.info(f"{name} already open — focused window: {hint}")
                    return f"Already open — focused: {hint}"
            except Exception:
                pass
    
    # Strategy 4: Try 'start' command — WITHOUT QUOTING the app name
    # CRITICAL: 'start "" "chrome"' can open File Explorer on some Windows configs
    # Use 'start appname' without quotes around appname to trigger App Paths registry
    start_cmd = config.get("start_cmd", name_lower)
    try:
        # Use 'start /b' to prevent opening a new cmd window, no quotes around app name
        subprocess.Popen(f'start {start_cmd}', shell=True)
        logger.info(f"Opened {name} via start command: {start_cmd}")
        time.sleep(2.0)
        _post_launch_focus(config.get("window_hints", []))
        return f"Opened: {name} (via start '{start_cmd}')"
    except Exception as e:
        logger.debug(f"Start command failed for {start_cmd}: {e}")
    
    # Strategy 5: For BROWSERS — open a URL to force default browser open
    if is_browser:
        try:
            subprocess.Popen('start "" "https://www.google.com"', shell=True)
            logger.info(f"Opened browser via URL launch (default browser)")
            time.sleep(2.5)
            return f"Opened: default browser (via URL launch)"
        except Exception as e:
            logger.debug(f"URL launch failed: {e}")
    
    # Strategy 6: Try fallback app
    fallback = config.get("fallback")
    if fallback:
        logger.info(f"{name} not found — trying fallback: {fallback}")
        return _smart_open_app(fallback)
    
    # Last resort: use cmd /c start with the raw name
    try:
        subprocess.Popen(['cmd', '/c', 'start', name_lower], shell=False)
        time.sleep(1.5)
        return f"Opened: {name} (cmd /c start)"
    except Exception as e:
        return f"Failed to open: {name} — {e}"


def _post_launch_focus(window_hints: list[str]):
    """After launching an app, try to bring its window to the foreground."""
    if not HAS_PYAUTOGUI or not window_hints:
        return
    for hint in window_hints:
        try:
            windows = pyautogui.getWindowsWithTitle(hint)
            if windows:
                try:
                    windows[0].activate()
                except Exception:
                    pass  # Error code 0 = success on Windows
                try:
                    if hasattr(windows[0], 'restore') and windows[0].isMinimized:
                        windows[0].restore()
                except Exception:
                    pass
                return
        except Exception:
            pass


def _smart_focus_window(title: str) -> str:
    """
    Smart window focusing with fuzzy title matching and robust error handling.
    
    Windows pyautogui.activate() often returns "Error code from Windows: 0"
    which actually means SUCCESS (error code 0 = no error). We handle this gracefully.
    
    Strategies: exact match → window hints → substring match → word match → Alt+Tab
    """
    if not HAS_PYAUTOGUI:
        return f"[headless] focus window: {title}"
    
    def _try_activate(window):
        """Activate a window, handling Windows error code 0 as success."""
        try:
            # If minimized, restore first
            if hasattr(window, 'isMinimized') and window.isMinimized:
                try:
                    window.restore()
                    time.sleep(0.3)
                except Exception:
                    pass
            window.activate()
            return True
        except Exception as e:
            error_msg = str(e)
            # Error code 0 actually means SUCCESS on Windows
            if "0" in error_msg or "작업을 완료했습니다" in error_msg:
                return True
            logger.debug(f"Window activate failed: {e}")
            return False
    
    try:
        # Strategy 1: Exact title match
        windows = pyautogui.getWindowsWithTitle(title)
        if windows:
            if _try_activate(windows[0]):
                return f"Focused window: {title}"
        
        # Strategy 2: Try window hints from app intelligence
        name_lower = title.lower()
        config = _resolve_app_name(name_lower)
        for hint in config.get("window_hints", []):
            windows = pyautogui.getWindowsWithTitle(hint)
            if windows:
                if _try_activate(windows[0]):
                    return f"Focused window: {hint} (matched from '{title}')"
        
        # Strategy 3: Partial/substring match across all windows
        all_windows = pyautogui.getAllWindows()
        title_lower = title.lower()
        for w in all_windows:
            if w.title and title_lower in w.title.lower():
                if _try_activate(w):
                    return f"Focused window: {w.title} (partial match for '{title}')"
        
        # Strategy 4: Try matching just the first word
        first_word = title.split()[0].lower() if title.split() else ""
        if first_word:
            for w in all_windows:
                if w.title and first_word in w.title.lower():
                    if _try_activate(w):
                        return f"Focused window: {w.title} (word match for '{first_word}')"
        
        # Strategy 5: For common app names, try opening the app (it may focus the existing instance)
        if name_lower in APP_LAUNCH_INTELLIGENCE:
            return _smart_open_app(name_lower)
        
        return f"Window not found: {title}"
    except Exception as e:
        return f"Focus failed: {e}"


class OSController:
    """Cross-platform OS controller with resolution-independent operation.
    
    Supports:
    - Absolute pixel coordinates (legacy)
    - Normalized coordinates (0.0-1.0) via rel_x, rel_y params
    - Automatic DPI scaling detection
    - Thread-safe execution for concurrent sessions
    """

    def __init__(self):
        self.enabled = HAS_PYAUTOGUI
        self._lock = threading.Lock()  # Thread safety for concurrent sessions
        
        if self.enabled:
            self.screen_width, self.screen_height = pyautogui.size()
            self._dpi_scale = self._detect_dpi_scale()
            logger.info(f"OS Controller initialized: {self.screen_width}x{self.screen_height} (DPI scale: {self._dpi_scale}x)")
        else:
            self.screen_width = 1920
            self.screen_height = 1080
            self._dpi_scale = 1.0
            logger.warning("OS Controller running in headless mode")

    def _detect_dpi_scale(self) -> float:
        """Detect display DPI scaling factor for resolution independence."""
        try:
            if sys.platform == "win32":
                import ctypes
                try:
                    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-monitor DPI aware
                except Exception:
                    try:
                        ctypes.windll.user32.SetProcessDPIAware()
                    except Exception:
                        pass
                # Get logical vs physical resolution
                user32 = ctypes.windll.user32
                logical_w = user32.GetSystemMetrics(0)
                if logical_w > 0 and self.screen_width > 0:
                    scale = self.screen_width / logical_w
                    if 0.5 <= scale <= 4.0:
                        return scale
            elif sys.platform == "darwin":
                result = subprocess.run(
                    ["system_profiler", "SPDisplaysDataType"],
                    capture_output=True, text=True, timeout=5
                )
                if "Retina" in result.stdout:
                    return 2.0
        except Exception as e:
            logger.debug(f"DPI detection fallback: {e}")
        return 1.0

    def refresh_screen_info(self):
        """Refresh screen dimensions — call if display changes."""
        if self.enabled:
            self.screen_width, self.screen_height = pyautogui.size()
            self._dpi_scale = self._detect_dpi_scale()
            logger.info(f"Screen refreshed: {self.screen_width}x{self.screen_height}")

    def _resolve_coordinates(self, params: dict) -> dict:
        """Resolve coordinates — support both absolute and relative (0.0-1.0).
        
        If rel_x/rel_y are provided, converts to absolute pixels.
        If x/y are provided, clamps to screen bounds.
        This makes actions work regardless of display resolution.
        """
        resolved = dict(params)
        
        # Relative coordinates (resolution-independent)
        if "rel_x" in params or "rel_y" in params:
            rel_x = params.get("rel_x", 0.5)
            rel_y = params.get("rel_y", 0.5)
            resolved["x"] = int(max(0, min(1.0, rel_x)) * self.screen_width)
            resolved["y"] = int(max(0, min(1.0, rel_y)) * self.screen_height)
            resolved.pop("rel_x", None)
            resolved.pop("rel_y", None)
        
        # Clamp absolute coordinates to screen bounds
        if "x" in resolved:
            resolved["x"] = max(0, min(int(resolved["x"]), self.screen_width - 1))
        if "y" in resolved:
            resolved["y"] = max(0, min(int(resolved["y"]), self.screen_height - 1))
        
        # Handle start/end coordinates for drag
        for prefix in ("startX", "endX"):
            if prefix in resolved:
                resolved[prefix] = max(0, min(int(resolved[prefix]), self.screen_width - 1))
        for prefix in ("startY", "endY"):
            if prefix in resolved:
                resolved[prefix] = max(0, min(int(resolved[prefix]), self.screen_height - 1))
                
        return resolved

    def execute_action(self, action_type: str, params: dict) -> dict[str, Any]:
        """Execute an OS action thread-safely with resolution-independent coords."""
        action_map = {
            "click": self._click,
            "double_click": self._double_click,
            "right_click": self._right_click,
            "type_text": self._type_text,
            "type_text_fast": self._type_text,  # alias — same as type_text
            "press_key": self._press_key,
            "hotkey": self._hotkey,
            "move_mouse": self._move_mouse,
            "scroll": self._scroll,
            "drag": self._drag,
            "open_app": self._open_app,
            "close_app": self._close_app,
            "screenshot": self._screenshot_action,
            "wait": self._wait,
            "get_window_list": self._get_window_list,
            "focus_window": self._focus_window,
            "run_command": self._run_command,
            "clipboard_copy": self._clipboard_copy,
            "clipboard_set": self._clipboard_copy,  # alias
            "clipboard_paste": self._clipboard_paste,
            "clipboard_get": self._clipboard_get,
        }

        # Resolve *_element suffix → base action (SoM fallback when element coords not resolved)
        if action_type.endswith("_element"):
            base_type = action_type.replace("_element", "")
            if base_type in action_map:
                if "id" in params and "x" not in params and "y" not in params and "rel_x" not in params and "rel_y" not in params:
                    return {"success": False, "error": f"Unresolved element action: {action_type} requires coordinates (SoM element id={params.get('id')})"}
                logger.warning(f"SoM unavailable — '{action_type}' resolved to '{base_type}'.")
                action_type = base_type

        handler = action_map.get(action_type)
        if not handler:
            return {"success": False, "error": f"Unknown action: {action_type}"}

        # Resolve coordinates (relative → absolute, clamp to screen)
        resolved_params = self._resolve_coordinates(params)

        try:
            with self._lock:  # Thread-safe: one OS action at a time
                result = handler(resolved_params)

            # Action-specific success semantics
            if action_type == "run_command":
                returncode = None
                if isinstance(result, dict):
                    returncode = result.get("returncode")
                if returncode is None and isinstance(result, str) and result.startswith("Exit "):
                    try:
                        returncode = int(result.split(":", 1)[0].replace("Exit", "").strip())
                    except Exception:
                        returncode = None
                success = (returncode == 0) if returncode is not None else False
                return {"success": success, "result": result, "returncode": returncode}

            return {"success": True, "result": result}
        except Exception as e:
            if HAS_PYAUTOGUI and hasattr(pyautogui, 'FailSafeException') and isinstance(e, pyautogui.FailSafeException):
                return {"success": False, "error": "Failsafe triggered (mouse moved to corner)"}
            logger.error(f"Action {action_type} failed: {e}")
            return {"success": False, "error": str(e)}

    # === Mouse Actions ===

    def _click(self, params: dict) -> str:
        x = params.get("x", 0)
        y = params.get("y", 0)
        button = params.get("button", "left")
        clicks = params.get("clicks", 1)
        
        if not self.enabled:
            return f"[headless] click at ({x}, {y})"
        
        # Clamp coordinates
        x = max(0, min(x, self.screen_width - 1))
        y = max(0, min(y, self.screen_height - 1))
        
        pyautogui.click(x=x, y=y, button=button, clicks=clicks)
        return f"Clicked at ({x}, {y}) with {button} button"

    def _double_click(self, params: dict) -> str:
        x = params.get("x", 0)
        y = params.get("y", 0)
        
        if not self.enabled:
            return f"[headless] double-click at ({x}, {y})"
        
        pyautogui.doubleClick(x=x, y=y)
        return f"Double-clicked at ({x}, {y})"

    def _right_click(self, params: dict) -> str:
        x = params.get("x", 0)
        y = params.get("y", 0)
        
        if not self.enabled:
            return f"[headless] right-click at ({x}, {y})"
        
        pyautogui.rightClick(x=x, y=y)
        return f"Right-clicked at ({x}, {y})"

    def _move_mouse(self, params: dict) -> str:
        x = params.get("x", 0)
        y = params.get("y", 0)
        duration = params.get("duration", 0.3)
        
        if not self.enabled:
            return f"[headless] move mouse to ({x}, {y})"
        
        pyautogui.moveTo(x=x, y=y, duration=duration)
        return f"Moved mouse to ({x}, {y})"

    def _drag(self, params: dict) -> str:
        startX = params.get("startX", 0)
        startY = params.get("startY", 0)
        endX = params.get("endX", 0)
        endY = params.get("endY", 0)
        duration = params.get("duration", 0.5)
        
        if not self.enabled:
            return f"[headless] drag from ({startX}, {startY}) to ({endX}, {endY})"
        
        pyautogui.moveTo(startX, startY)
        pyautogui.drag(endX - startX, endY - startY, duration=duration)
        return f"Dragged from ({startX}, {startY}) to ({endX}, {endY})"

    def _scroll(self, params: dict) -> str:
        clicks = params.get("clicks", -3)
        x = params.get("x")
        y = params.get("y")
        
        if not self.enabled:
            return f"[headless] scroll {clicks}"
        
        if x is not None and y is not None:
            pyautogui.scroll(clicks, x=x, y=y)
        else:
            pyautogui.scroll(clicks)
        return f"Scrolled {clicks} clicks"

    # === Keyboard Actions ===

    @staticmethod
    def _win_clipboard_get_text() -> str:
        if sys.platform != "win32":
            return ""
        try:
            CF_UNICODETEXT = 13
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            if not user32.OpenClipboard(None):
                return ""
            try:
                handle = user32.GetClipboardData(CF_UNICODETEXT)
                if not handle:
                    return ""
                locked = kernel32.GlobalLock(handle)
                if not locked:
                    return ""
                try:
                    text = ctypes.wstring_at(locked)
                    return text or ""
                finally:
                    kernel32.GlobalUnlock(handle)
            finally:
                user32.CloseClipboard()
        except Exception:
            return ""

    @staticmethod
    def _win_clipboard_set_text(text: str) -> bool:
        if sys.platform != "win32":
            return False
        try:
            CF_UNICODETEXT = 13
            GMEM_MOVEABLE = 0x0002
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32

            if not user32.OpenClipboard(None):
                return False
            try:
                user32.EmptyClipboard()

                if text is None:
                    text = ""
                data = (text + "\x00").encode("utf-16-le")
                h_global = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
                if not h_global:
                    return False
                locked = kernel32.GlobalLock(h_global)
                if not locked:
                    kernel32.GlobalFree(h_global)
                    return False
                try:
                    ctypes.memmove(locked, data, len(data))
                finally:
                    kernel32.GlobalUnlock(h_global)

                if not user32.SetClipboardData(CF_UNICODETEXT, h_global):
                    kernel32.GlobalFree(h_global)
                    return False

                # Ownership transferred to system.
                return True
            finally:
                user32.CloseClipboard()
        except Exception:
            return False

    def _paste_text_via_clipboard(self, text: str) -> bool:
        """Paste text with minimal IME interference.

        Returns True if clipboard-paste was used successfully.
        """
        if not self.enabled:
            return False
        if text is None:
            text = ""

        old_clipboard = ""
        restored = False

        try:
            try:
                import pyperclip  # type: ignore
                try:
                    old_clipboard = pyperclip.paste() or ""
                except Exception:
                    old_clipboard = ""
                pyperclip.copy(text)
                pyautogui.hotkey("ctrl", "v")
                time.sleep(0.15)
                try:
                    pyperclip.copy(old_clipboard)
                    restored = True
                except Exception:
                    pass
                return True
            except ImportError:
                if sys.platform == "win32":
                    old_clipboard = self._win_clipboard_get_text()
                    if not self._win_clipboard_set_text(text):
                        return False
                    pyautogui.hotkey("ctrl", "v")
                    time.sleep(0.15)
                    if old_clipboard:
                        try:
                            self._win_clipboard_set_text(old_clipboard)
                            restored = True
                        except Exception:
                            pass
                    return True
                return False
        finally:
            _ = restored

    def _type_text(self, params: dict) -> str:
        text = params.get("text", "")
        interval = params.get("interval", 0.02)
        
        if not self.enabled:
            return f"[headless] type: {text[:50]}"
        
        # Smart text typing with Unicode support
        if not text:
            return "Nothing to type (empty text)"

        if not self._paste_text_via_clipboard(text):
            # Fallback when clipboard is unavailable
            if text.isascii():
                pyautogui.typewrite(text, interval=interval)
            else:
                pyautogui.write(text)
        
        return f"Typed: {text[:80]}{'...' if len(text) > 80 else ''} ({len(text)} chars)"

    def _press_key(self, params: dict) -> str:
        key = params.get("key", "")
        presses = params.get("presses", 1)
        
        if not self.enabled:
            return f"[headless] press: {key}"
        
        pyautogui.press(key, presses=presses)
        return f"Pressed: {key} ({presses}x)"

    def _hotkey(self, params: dict) -> str:
        keys = params.get("keys", [])
        
        if not self.enabled:
            return f"[headless] hotkey: {'+'.join(keys)}"
        
        lowered = [str(k).lower() for k in keys] if isinstance(keys, list) else []
        # Hangul/English IME toggle (Korean keyboard) — fall back to Alt+Shift
        if lowered == ["hangul"] or lowered == ["han_eng"] or lowered == ["ko_en"]:
            try:
                pyautogui.press("hangul")
                return "Hotkey: hangul"
            except Exception:
                pyautogui.hotkey("alt", "shift")
                return "Hotkey: alt+shift (hangul fallback)"

        pyautogui.hotkey(*keys)
        return f"Hotkey: {'+'.join([str(k) for k in keys])}"

    # === App Management ===

    def _open_app(self, params: dict) -> str:
        name = params.get("name", "")
        path = params.get("path", "")
        
        if path:
            # Direct path provided — use it
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-a", path])
            else:
                subprocess.Popen([path])
            time.sleep(1)
            return f"Opened: {path}"
        
        if sys.platform == "win32":
            # Use smart app intelligence for Windows
            result = _smart_open_app(name)
            time.sleep(1.5)  # Give app time to start
            return result
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-a", name])
        else:
            subprocess.Popen([name])
        
        time.sleep(1)
        return f"Opened: {name}"

    def _close_app(self, params: dict) -> str:
        name = params.get("name", "")
        
        if not HAS_PSUTIL:
            return "psutil not available"
        
        killed = 0
        for proc in psutil.process_iter(['name']):
            try:
                if name.lower() in proc.info['name'].lower():
                    proc.terminate()
                    killed += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        return f"Closed {killed} processes matching '{name}'"

    def _screenshot_action(self, params: dict) -> str:
        return "Screenshot captured (use screenshot module)"

    def _wait(self, params: dict) -> str:
        seconds = params.get("seconds", 1)
        time.sleep(min(seconds, 30))  # Cap at 30s
        return f"Waited {seconds}s"

    def _get_window_list(self, params: dict) -> str:
        if not self.enabled:
            return "[]"
        
        try:
            windows = pyautogui.getAllWindows()
            # Filter out empty titles and provide more useful info
            window_info = []
            for w in windows:
                if w.title.strip():
                    window_info.append({
                        "title": w.title,
                        "visible": w.isActive or w.visible if hasattr(w, 'visible') else True,
                    })
            # Return sorted by title, limit to 30
            titles = [w["title"] for w in window_info[:30]]
            return str(titles)
        except Exception:
            return "Window list not available"

    def _focus_window(self, params: dict) -> str:
        title = params.get("title", "")
        
        if not self.enabled:
            return f"[headless] focus window: {title}"
        
        # Use smart window focusing with fuzzy matching
        return _smart_focus_window(title)

    def _run_command(self, params: dict) -> str:
        command = params.get("command", "")
        timeout = min(params.get("timeout", 30), 60)  # Increased default to 30s
        
        if not command:
            return "No command provided"
        
        # Safety: block dangerous commands
        dangerous = [
            "rm -rf /", "format c:", "del /s /q c:\\", "mkfs",
            ":(){" , "shutdown", "reboot", "rd /s /q c:\\",
        ]
        cmd_lower = command.lower()
        if any(d in cmd_lower for d in dangerous):
            return "Blocked: potentially dangerous command"
        
        try:
            result = subprocess.run(
                command, shell=True, capture_output=True, text=True,
                timeout=timeout, encoding="utf-8", errors="replace",
            )
            stdout = result.stdout.strip() if result.stdout else ""
            stderr = result.stderr.strip() if result.stderr else ""
            
            # Return more output (2000 chars instead of 500)
            output_parts = []
            if stdout:
                output_parts.append(f"STDOUT:\n{stdout[:2000]}")
            if stderr:
                output_parts.append(f"STDERR:\n{stderr[:1000]}")
            
            output = "\n".join(output_parts) if output_parts else "(no output)"
            
            return {
                "returncode": result.returncode,
                "stdout": stdout[:2000],
                "stderr": stderr[:1000],
                "output": output,
            }
        except subprocess.TimeoutExpired:
            return f"Command timed out after {timeout}s"
        except Exception as e:
            return f"Command failed: {e}"

    # === Clipboard ===

    def _clipboard_copy(self, params: dict) -> str:
        text = params.get("text", "")
        
        if not self.enabled:
            return f"[headless] clipboard copy: {text[:50]}"
        
        import pyperclip
        pyperclip.copy(text)
        return "Copied to clipboard"

    def _clipboard_paste(self, params: dict) -> str:
        if not self.enabled:
            return "[headless] clipboard paste"
        
        pyautogui.hotkey("ctrl", "v")
        return "Pasted from clipboard"

    def _clipboard_get(self, params: dict) -> str:
        try:
            import pyperclip
            text = pyperclip.paste()
            return f"Clipboard: {text[:200]}"
        except Exception:
            return "Clipboard not available"

    # === Utilities ===

    def get_mouse_position(self) -> tuple[int, int]:
        if not self.enabled:
            return (0, 0)
        pos = pyautogui.position()
        return (pos[0], pos[1])

    def get_screen_size(self) -> tuple[int, int]:
        return (self.screen_width, self.screen_height)
