"""
Set-of-Mark (SoM) Engine — UI element detection and numbered overlay system.

Core Innovation:
Instead of asking LLMs to guess raw pixel coordinates (typical error: 50-200px),
this module detects visible UI elements on screen, assigns numbers to each,
and draws labeled overlays on the screenshot. The LLM then says
"click_element 5" and we resolve element #5 to its exact center coordinates.

Detection Pipeline:
  1. Capture screenshot at full resolution
  2. Convert to grayscale → Gaussian blur → edge detection
  3. Downsample edge image to grid using PIL BOX resize (fast cell averaging)
  4. Threshold → mark cells with significant edges
  5. BFS flood-fill → cluster adjacent active cells
  6. Filter clusters by size / aspect-ratio → classify as button/input/icon/region
  7. Merge overlapping bounding boxes
  8. Sort top→bottom, left→right; cap at MAX_ELEMENTS
  9. Draw numbered badges + colored borders on screenshot
  10. Return annotated image + element map

Performance: <100ms per capture (PIL-native, no OpenCV/numpy dependency)
"""

import io
import math
from typing import Optional
from dataclasses import dataclass
from loguru import logger

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import mss
    HAS_MSS = True
except ImportError:
    HAS_MSS = False


# ── Data Structures ──────────────────────────────────────────

@dataclass
class SoMElement:
    """A detected UI element with position, size, and classification."""
    id: int
    x: int          # bounding-box top-left x
    y: int          # bounding-box top-left y
    w: int          # width
    h: int          # height
    cx: int         # center x
    cy: int         # center y
    type: str = "region"   # button | input | icon | region
    score: float = 0.0     # detection confidence


@dataclass
class SoMResult:
    """Result from a SoM capture operation."""
    annotated_image: Optional[bytes]       # JPEG with numbered overlays
    elements: list[SoMElement]             # all detected elements
    element_map: dict[int, SoMElement]     # id → element (fast lookup)
    description: str                       # compact text listing for LLM
    raw_image: Optional[bytes] = None      # original screenshot (no overlay)


# ── Detection Constants ──────────────────────────────────────

CELL_SIZE = 28              # analysis grid cell (px); smaller = more precise, slower
EDGE_THRESHOLD = 28         # min avg edge intensity per cell to mark "active"
MIN_CLUSTER_CELLS = 2       # min grid-cells per cluster
MIN_ELEMENT_W = 20          # min element width
MIN_ELEMENT_H = 16          # min element height
MAX_ELEMENT_FRAC = 0.55     # max element dimension as fraction of screen
MAX_ELEMENTS = 45           # cap on labeled elements (prevents clutter)

# ── Visual Overlay Constants ─────────────────────────────────

LABEL_FONT_SIZE = 14
BORDER_WIDTH = 2
COLORS = {
    "button": (52, 152, 219),     # Blue
    "input":  (46, 204, 113),     # Green
    "icon":   (231, 76, 60),      # Red
    "region": (155, 89, 182),     # Purple
}


class SoMEngine:
    """
    Set-of-Mark Engine.

    Detects visible UI elements in a screenshot, numbers them,
    and draws a labeled overlay. The LLM uses element IDs to specify
    click targets instead of guessing raw pixel coordinates.
    """

    def __init__(self, quality: int = 92, max_width: int = 1920):
        self.quality = quality
        self.max_width = max_width
        self.enabled = HAS_PIL and HAS_MSS
        if not self.enabled:
            logger.warning("SoMEngine disabled: mss or PIL not available")

    # ── Public API ───────────────────────────────────────────

    def capture_som(self, monitor_index: int = 1) -> Optional[SoMResult]:
        """
        Full SoM pipeline: capture → detect → annotate → return.

        Returns SoMResult with annotated image (JPEG bytes), element list,
        element map (id → SoMElement), and text description.
        """
        if not self.enabled:
            return None
        try:
            # 1. Capture screenshot
            with mss.mss() as sct:
                mons = sct.monitors
                mon = mons[monitor_index] if monitor_index < len(mons) else mons[0]
                raw = sct.grab(mon)
                img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

            full_w, full_h = img.size

            # 2. Save raw (un-annotated) image
            raw_copy = img.copy()
            if raw_copy.width > self.max_width:
                r = self.max_width / raw_copy.width
                raw_copy = raw_copy.resize(
                    (self.max_width, int(raw_copy.height * r)), Image.LANCZOS
                )
            raw_buf = io.BytesIO()
            raw_copy.save(raw_buf, format="JPEG", quality=self.quality, optimize=True)

            # 3. Detect UI elements
            elements = self._detect_elements(img, full_w, full_h)

            # 4. Draw overlay on a copy
            annotated = img.copy()
            if elements:
                annotated = self._draw_overlay(annotated, elements)
            if annotated.width > self.max_width:
                r = self.max_width / annotated.width
                annotated = annotated.resize(
                    (self.max_width, int(annotated.height * r)), Image.LANCZOS
                )
            ann_buf = io.BytesIO()
            annotated.save(ann_buf, format="JPEG", quality=self.quality, optimize=True)

            # 5. Build description + element map
            element_map = {el.id: el for el in elements}
            desc = self._build_description(elements, full_w, full_h)

            return SoMResult(
                annotated_image=ann_buf.getvalue(),
                elements=elements,
                element_map=element_map,
                description=desc,
                raw_image=raw_buf.getvalue(),
            )
        except Exception as e:
            logger.error(f"SoM capture failed: {e}")
            return None

    def get_element_center(
        self, element_id: int, result: SoMResult
    ) -> Optional[tuple[int, int]]:
        """Look up an element's center coordinates by its numbered ID."""
        el = result.element_map.get(element_id)
        return (el.cx, el.cy) if el else None

    # ── Detection Pipeline ───────────────────────────────────

    def _detect_elements(
        self, img: Image.Image, full_w: int, full_h: int
    ) -> list[SoMElement]:
        """Edge-based grid clustering → bounding boxes → classified elements."""

        # --- Edge detection ---
        gray = img.convert("L")
        gray = gray.filter(ImageFilter.GaussianBlur(radius=1))
        edges = gray.filter(ImageFilter.FIND_EDGES)

        # --- Grid analysis (fast: PIL BOX resize computes cell averages) ---
        grid_cols = max(1, full_w // CELL_SIZE)
        grid_rows = max(1, full_h // CELL_SIZE)
        cell_avg = edges.resize((grid_cols, grid_rows), Image.BOX)
        cell_values = list(cell_avg.getdata())

        # Mark cells above threshold
        active = [v > EDGE_THRESHOLD for v in cell_values]

        # --- BFS flood-fill clustering ---
        visited = [False] * len(active)
        clusters: list[list[tuple[int, int]]] = []

        for idx in range(len(active)):
            if not active[idx] or visited[idx]:
                continue
            cluster: list[tuple[int, int]] = []
            queue = [idx]
            visited[idx] = True
            while queue:
                ci = queue.pop(0)
                cr = ci // grid_cols
                cc = ci % grid_cols
                cluster.append((cr, cc))
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = cr + dr, cc + dc
                    ni = nr * grid_cols + nc
                    if 0 <= nr < grid_rows and 0 <= nc < grid_cols:
                        if not visited[ni] and active[ni]:
                            visited[ni] = True
                            queue.append(ni)
            if len(cluster) >= MIN_CLUSTER_CELLS:
                clusters.append(cluster)

        # --- Convert clusters to bounding boxes ---
        max_w = int(full_w * MAX_ELEMENT_FRAC)
        max_h = int(full_h * MAX_ELEMENT_FRAC)
        raw_elements: list[dict] = []

        for cells in clusters:
            min_r = min(r for r, _ in cells)
            max_r = max(r for r, _ in cells)
            min_c = min(c for _, c in cells)
            max_c = max(c for _, c in cells)

            ex = min_c * CELL_SIZE
            ey = min_r * CELL_SIZE
            ew = min((max_c - min_c + 1) * CELL_SIZE, full_w - ex)
            eh = min((max_r - min_r + 1) * CELL_SIZE, full_h - ey)

            if ew < MIN_ELEMENT_W or eh < MIN_ELEMENT_H:
                continue
            if ew > max_w or eh > max_h:
                continue

            # Compactness & intensity scoring
            n_cells = len(cells)
            bbox_cells = (max_r - min_r + 1) * (max_c - min_c + 1)
            compactness = n_cells / bbox_cells if bbox_cells else 0
            avg_edge = sum(cell_values[r * grid_cols + c] for r, c in cells) / n_cells

            # Classify by shape
            aspect = ew / eh if eh else 1.0
            el_type = "region"
            if ew < 70 and eh < 70 and 0.5 < aspect < 2.0:
                el_type = "icon"
            elif eh <= 56 and aspect >= 2.0:
                el_type = "button"
            elif eh <= 44 and aspect >= 4.0:
                el_type = "input"

            area = ew * eh
            area_score = max(0.0, 1.0 - abs(area - 5000) / 50000)
            score = compactness * 0.3 + (avg_edge / 255) * 0.4 + area_score * 0.3

            raw_elements.append({
                "x": ex, "y": ey, "w": ew, "h": eh,
                "cx": ex + ew // 2, "cy": ey + eh // 2,
                "type": el_type, "area": area, "score": score,
            })

        # --- Merge overlapping boxes ---
        merged = self._merge_overlapping(raw_elements)

        # --- Sort & cap ---
        row_bin = CELL_SIZE * 2
        merged.sort(key=lambda e: (e["y"] // row_bin, e["x"]))

        if len(merged) > MAX_ELEMENTS:
            merged.sort(key=lambda e: e["score"], reverse=True)
            merged = merged[:MAX_ELEMENTS]
            merged.sort(key=lambda e: (e["y"] // row_bin, e["x"]))

        # --- Assign IDs ---
        return [
            SoMElement(
                id=i,
                x=el["x"], y=el["y"], w=el["w"], h=el["h"],
                cx=el["cx"], cy=el["cy"],
                type=el["type"], score=el["score"],
            )
            for i, el in enumerate(merged, start=1)
        ]

    # ── Overlap Merging ──────────────────────────────────────

    def _merge_overlapping(self, elements: list[dict]) -> list[dict]:
        """Greedy merge: larger elements absorb smaller ones with >40 % overlap."""
        if len(elements) <= 1:
            return list(elements)

        elements.sort(key=lambda e: e["area"], reverse=True)
        merged: list[dict] = []
        used: set[int] = set()

        for i, a in enumerate(elements):
            if i in used:
                continue
            cur = a.copy()
            for j in range(i + 1, len(elements)):
                if j in used:
                    continue
                b = elements[j]
                if self._iou_smaller(cur, b) > 0.4:
                    # expand bounding box
                    nx = min(cur["x"], b["x"])
                    ny = min(cur["y"], b["y"])
                    nr = max(cur["x"] + cur["w"], b["x"] + b["w"])
                    nb = max(cur["y"] + cur["h"], b["y"] + b["h"])
                    cur.update(
                        x=nx, y=ny, w=nr - nx, h=nb - ny,
                        cx=nx + (nr - nx) // 2,
                        cy=ny + (nb - ny) // 2,
                        area=(nr - nx) * (nb - ny),
                        score=max(cur["score"], b["score"]),
                    )
                    used.add(j)
            merged.append(cur)
            used.add(i)
        return merged

    @staticmethod
    def _iou_smaller(a: dict, b: dict) -> float:
        """Intersection area / smaller element's area."""
        ix = max(0, min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]))
        iy = max(0, min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]))
        inter = ix * iy
        smaller = min(a["area"], b["area"])
        return inter / smaller if smaller > 0 else 0.0

    # ── Overlay Drawing ──────────────────────────────────────

    def _draw_overlay(
        self, img: Image.Image, elements: list[SoMElement]
    ) -> Image.Image:
        """Draw numbered badges and thin borders on each detected element."""
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        font = self._load_font(LABEL_FONT_SIZE)

        for el in elements:
            color = COLORS.get(el.type, COLORS["region"])

            # Thin coloured border
            draw.rectangle(
                [el.x, el.y, el.x + el.w, el.y + el.h],
                outline=(*color, 180),
                width=BORDER_WIDTH,
            )

            # Number badge
            label = str(el.id)
            tw, th = self._text_size(font, label)
            pad_x, pad_y = 4, 2
            bw = tw + pad_x * 2
            bh = th + pad_y * 2

            bx = el.x
            by = el.y - bh - 1
            if by < 0:
                by = el.y + 1                  # inside top-left if no room

            draw.rectangle([bx, by, bx + bw, by + bh], fill=(*color, 220))
            draw.text(
                (bx + pad_x, by + pad_y), label,
                fill=(255, 255, 255, 255), font=font,
            )

        rgba = img.convert("RGBA")
        composited = Image.alpha_composite(rgba, overlay)
        return composited.convert("RGB")

    # ── Description Builder ──────────────────────────────────

    @staticmethod
    def _build_description(
        elements: list[SoMElement], sw: int, sh: int
    ) -> str:
        """
        Rich element listing for the LLM prompt.
        
        v2: Now includes element type, size category, and position zone.
        This helps the LLM understand WHAT each element is (button, input, icon, etc.)
        and WHERE it is on screen (top-left, center, bottom-right, etc.).
        """
        if not elements:
            return "No numbered elements detected. Use raw coordinates for clicking."

        # Active window detection
        active_window_hint = ""
        try:
            import pyautogui
            win = pyautogui.getActiveWindow()
            if win and win.title:
                active_window_hint = f"Active window: {win.title}"
        except Exception:
            pass

        parts = [
            f"[SoM] {len(elements)} UI elements detected on screen ({sw}x{sh}).",
            f"Use: ACTION: click_element  PARAMS: {{\"id\": N}}  to click element #N.",
        ]
        if active_window_hint:
            parts.append(active_window_hint)
        parts.append("")

        # Position zone helpers
        def get_zone(cx: int, cy: int) -> str:
            h_zone = "left" if cx < sw * 0.33 else ("right" if cx > sw * 0.67 else "center")
            v_zone = "top" if cy < sh * 0.33 else ("bottom" if cy > sh * 0.67 else "middle")
            return f"{v_zone}-{h_zone}"

        def get_size_category(w: int, h: int) -> str:
            area = w * h
            if area < 1000:
                return "tiny"
            elif area < 5000:
                return "small"
            elif area < 20000:
                return "medium"
            elif area < 80000:
                return "large"
            return "very-large"

        # Type emoji mapping
        TYPE_EMOJI = {
            "button": "🔘",
            "input": "📝",
            "icon": "🔷",
            "region": "📦",
        }

        for el in elements:
            zone = get_zone(el.cx, el.cy)
            size_cat = get_size_category(el.w, el.h)
            emoji = TYPE_EMOJI.get(el.type, "📦")
            parts.append(
                f"  [{el.id}] {emoji} {el.type:7s} at ({el.cx:4d},{el.cy:4d})  "
                f"{el.w}x{el.h} {size_cat:10s} zone={zone}"
            )

        parts.append("")
        parts.append("TIP: Buttons are likely clickable. Inputs can be typed into after clicking.")
        parts.append("TIP: Use click_element for accuracy. Raw coordinates may miss the target.")

        return "\n".join(parts)

    # ── Helpers ──────────────────────────────────────────────

    @staticmethod
    def _load_font(size: int):
        """Try loading a TTF font; fall back to Pillow default."""
        for path in ("arial.ttf", "C:/Windows/Fonts/arial.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(path, size)
            except (IOError, OSError):
                continue
        return ImageFont.load_default()

    @staticmethod
    def _text_size(font, text: str) -> tuple[int, int]:
        try:
            bbox = font.getbbox(text)
            return bbox[2] - bbox[0], bbox[3] - bbox[1]
        except AttributeError:
            return len(text) * 8, 14
