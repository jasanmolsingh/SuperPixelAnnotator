# SUPERPIXEL SEMANTIC ANNOTATOR FOR MIXED FORAGE CROP SPECIES
# --------- Use Python 3.11.9 ------------
# v2.1 is v5 in author's database
# v2.1: vegetation-first + texture-aware SLIC superpixels (species-friendly)
#     + 2-stage labeling workflow:
#       Stage A: vegetation-only view (non-veg black & non-labelable)
#       Stage B: full view (veg + non-veg labelable)
#
#     + NEW: 3x3 tiled annotation (zoom via tiles)
#       - Annotate one tile at a time (enlarged)
#       - Overview panel shows full image with 3x3 grid and active tile highlight
#       - Progress is auto-saved tile-by-tile (mask + tile index state)

import os
import cv2
import numpy as np
import matplotlib.pyplot as plt
import tkinter as tk
from skimage.segmentation import slic
from matplotlib.patches import Rectangle


# 1) LABELS / COLORS
label_map = {
    6: "Dead Crop",
    5: "Weed",
    4: "Tall Fescue",
    3: "White Clover",
    2: "Alfalfa",
    1: "Soil",
    0: "Background"
}

color_map = {
    0: (0, 0, 0),
    1: (139, 69, 19),
    2: (128, 0, 128),
    3: (128, 128, 128),
    4: (255, 165, 0),
    5: (255, 192, 203),
    6: (203, 192, 255)
}

IGNORE_LABEL = 255


# 2) SUPERPIXEL PARAMS (FIELD + SPECIES-FRIENDLY)
SLIC_N_SEGMENTS_VEG = 2200
SLIC_N_SEGMENTS_NONVEG = 600

SLIC_COMPACTNESS_VEG = 9
SLIC_COMPACTNESS_NONVEG = 15

SLIC_SIGMA = 0

TEXTURE_WEIGHT_VEG = 1.8
TEXTURE_WEIGHT_NONVEG = 0.6


# 3) TILING PARAMS
GRID_ROWS, GRID_COLS = 3, 3


# 4) UI STATE
last_popup_position = "+100+100"


# -------------------------------
# POPUPS
# -------------------------------
def choose_class():
    """
    Shows a class selection popup.
    Returns selected class id, or -1 if closed.
    """
    global last_popup_position

    root = tk.Tk()
    root.withdraw()

    win = tk.Toplevel(root)
    win.title("Select Class")
    win.geometry(last_popup_position)

    # bring to front
    win.lift()
    win.attributes("-topmost", True)
    win.after(50, lambda: win.attributes("-topmost", False))
    win.focus_force()
    win.grab_set()

    selected = tk.IntVar(value=-1)

    tk.Label(win, text="Assign class to superpixel").pack(pady=10)

    def select_and_close(class_id):
        global last_popup_position
        selected.set(class_id)
        last_popup_position = f"+{win.winfo_x()}+{win.winfo_y()}"
        win.destroy()

    for cid, name in label_map.items():
        tk.Button(
            win,
            text=f"{cid}: {name}",
            width=30,
            height=2,
            command=lambda c=cid: select_and_close(c)
        ).pack(pady=4)

    win.protocol("WM_DELETE_WINDOW", win.destroy)
    win.wait_window()

    val = selected.get()
    root.destroy()
    return val


def ask_after_close_action(current_mode: str):
    """
    Returns one of: "refresh", "skip", "stop", "done", "switch_full"
    If current_mode == "veg_only", we offer "switch_full".
    """
    root = tk.Tk()
    root.withdraw()

    win = tk.Toplevel(root)
    win.title("What next?")
    win.geometry("+300+300")

    win.lift()
    win.attributes("-topmost", True)
    win.after(50, lambda: win.attributes("-topmost", False))
    win.focus_force()
    win.grab_set()

    choice = {"val": "stop"}

    tk.Label(win, text="Choose what to do with this image:", font=("Arial", 11)).pack(padx=15, pady=10)

    def set_choice(v):
        choice["val"] = v
        win.destroy()

    tk.Button(win, text="1) Refresh current image (reload progress)", width=44,
              command=lambda: set_choice("refresh")).pack(pady=6)

    tk.Button(win, text="2) Skip this image (do not label)", width=44,
              command=lambda: set_choice("skip")).pack(pady=6)

    tk.Button(win, text="3) Stop now (save & resume later)", width=44,
              command=lambda: set_choice("stop")).pack(pady=6)

    tk.Button(win, text="4) Save & Mark Done", width=44,
              command=lambda: set_choice("done")).pack(pady=6)

    if current_mode == "veg_only":
        tk.Button(win, text="5) Switch to non-vegetative stage (full image)", width=44,
                  command=lambda: set_choice("switch_full")).pack(pady=6)

    win.protocol("WM_DELETE_WINDOW", win.destroy)
    win.wait_window()

    val = choice["val"]
    root.destroy()
    return val


# -------------------------------
# VIS HELPERS
# -------------------------------
def mask_to_rgb(mask: np.ndarray) -> np.ndarray:
    rgb = np.zeros((*mask.shape, 3), dtype=np.uint8)
    for k, v in color_map.items():
        rgb[mask == k] = v
    return rgb


def blend(image: np.ndarray, overlay: np.ndarray, mask: np.ndarray, alpha: float = 0.5) -> np.ndarray:
    out = image.astype(np.float32)
    m = mask != IGNORE_LABEL
    out[m] = (1 - alpha) * out[m] + alpha * overlay[m]
    return out.astype(np.uint8)


def print_label_legend():
    print("🎨 Label legend (mask colors):")
    for cid in sorted(label_map.keys()):
        color = color_map.get(cid, (0, 0, 0))
        print(f"   {cid}: {label_map[cid]:<15} → RGB {color}")


def add_label_legend_below(fig):
    """
    Draw a legend BELOW the image as colored text, outside the axes.
    Each text uses the exact class RGB color.
    """
    fig.subplots_adjust(bottom=0.18)

    cids = sorted(label_map.keys())
    entries = [f"{cid}: {label_map[cid]}" for cid in cids]
    colors = [np.array(color_map[cid], dtype=np.float32) / 255.0 for cid in cids]

    n = len(entries)
    xs = np.linspace(0.08, 0.92, n)
    y = 0.06

    for x, text, col in zip(xs, entries, colors):
        fig.text(
            x, y, text,
            ha="center", va="center",
            fontsize=10,
            color=col,
            family="sans-serif",
            weight="bold"
        )


# -------------------------------
# STAGE STATE (veg_only vs full)
# -------------------------------
def load_stage_map(stage_file: str) -> dict:
    stage = {}
    if os.path.exists(stage_file):
        with open(stage_file, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split(",")]
                if len(parts) == 2:
                    stage[parts[0]] = parts[1]
    return stage


def save_stage_map(stage_file: str, stage_map: dict):
    os.makedirs(os.path.dirname(stage_file), exist_ok=True)
    with open(stage_file, "w") as f:
        for name, st in stage_map.items():
            f.write(f"{name},{st}\n")


# -------------------------------
# TILE STATE (tile index per image)
# -------------------------------
def load_tile_map(tile_file: str) -> dict:
    """
    Returns dict: {image_name: tile_index_int}
    """
    m = {}
    if os.path.exists(tile_file):
        with open(tile_file, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split(",")]
                if len(parts) == 2:
                    name, idx = parts[0], parts[1]
                    try:
                        m[name] = int(idx)
                    except ValueError:
                        continue
    return m


def save_tile_map(tile_file: str, tile_map: dict):
    os.makedirs(os.path.dirname(tile_file), exist_ok=True)
    with open(tile_file, "w") as f:
        for name, idx in tile_map.items():
            f.write(f"{name},{int(idx)}\n")


# -------------------------------
# VEG MASK + TEXTURE CHANNEL
# -------------------------------
def compute_exg_veg_mask(rgb_uint8: np.ndarray) -> np.ndarray:
    """
    Field-friendly vegetation mask.
    Uses Excess Green (ExG) + Otsu threshold, then light morphology cleanup.
    Returns boolean mask: True = vegetation-like.
    """
    img = rgb_uint8.astype(np.float32)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]

    exg = 2 * g - r - b
    exg_norm = (exg - exg.min()) / (exg.max() - exg.min() + 1e-6)
    exg_u8 = (exg_norm * 255).astype(np.uint8)

    _, th = cv2.threshold(exg_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    mask = th.astype(bool)

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask_u8 = mask.astype(np.uint8) * 255
    mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_OPEN, k, iterations=1)
    mask_u8 = cv2.morphologyEx(mask_u8, cv2.MORPH_CLOSE, k, iterations=1)

    return (mask_u8 > 0)


def compute_texture_channel(rgb_uint8: np.ndarray) -> np.ndarray:
    """
    Texture/structure channel that helps separate species in green vegetation.
    Gradient magnitude on Lab chroma channels (a,b) which is less sensitive to brightness.
    Returns float32 in [0,1].
    """
    rgb_smooth = cv2.bilateralFilter(rgb_uint8, d=7, sigmaColor=35, sigmaSpace=35)

    lab = cv2.cvtColor(rgb_smooth, cv2.COLOR_RGB2LAB).astype(np.float32)
    a = lab[..., 1]
    b = lab[..., 2]

    def grad_mag(ch):
        gx = cv2.Sobel(ch, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(ch, cv2.CV_32F, 0, 1, ksize=3)
        return cv2.magnitude(gx, gy)

    g = 0.5 * grad_mag(a) + 0.5 * grad_mag(b)
    g = (g - g.min()) / (g.max() - g.min() + 1e-6)
    return g.astype(np.float32)


def build_slic_features(rgb_uint8: np.ndarray, texture: np.ndarray, texture_weight: float) -> np.ndarray:
    rgbf = rgb_uint8.astype(np.float32) / 255.0
    tex = (texture * texture_weight)[..., None]
    feat = np.concatenate([rgbf, tex], axis=2)
    return feat


# -------------------------------
# SUPERPIXEL ANNOTATOR
# -------------------------------
class SuperpixelAnnotator:
    def __init__(
        self,
        image_path: str,
        mask_path: str,
        mode: str = "veg_only",
        tile_rows: int = GRID_ROWS,
        tile_cols: int = GRID_COLS,
        tile_index: int = 0,
        image_key: str | None = None,
        tile_state_file: str | None = None,
    ):
        """
        mode: "veg_only" or "full"
        tile_index: 0..(tile_rows*tile_cols-1)
        tile_state_file/image_key: optional - enables auto-saving current tile index on navigation
        """
        self.image_path = image_path
        self.mask_path = mask_path
        self.mode = mode

        self.tile_rows = int(tile_rows)
        self.tile_cols = int(tile_cols)
        self.n_tiles = self.tile_rows * self.tile_cols
        self.tile_index = int(np.clip(tile_index, 0, self.n_tiles - 1))

        self.image_key = image_key
        self.tile_state_file = tile_state_file

        self.image_bgr = cv2.imread(image_path)
        if self.image_bgr is None:
            raise RuntimeError(f"Could not read image: {image_path}")

        self.image = cv2.cvtColor(self.image_bgr, cv2.COLOR_BGR2RGB)
        self.h, self.w = self.image.shape[:2]

        # Precompute tile boundaries for stable mapping
        self.x_bounds = [int(round(i * self.w / self.tile_cols)) for i in range(self.tile_cols + 1)]
        self.y_bounds = [int(round(i * self.h / self.tile_rows)) for i in range(self.tile_rows + 1)]
        self.x_bounds[-1] = self.w
        self.y_bounds[-1] = self.h

        # Vegetation mask + texture channel
        self.veg_mask = compute_exg_veg_mask(self.image)
        self.nonveg_mask = ~self.veg_mask
        texture = compute_texture_channel(self.image)
        feat_veg = build_slic_features(self.image, texture, TEXTURE_WEIGHT_VEG)
        feat_nonveg = build_slic_features(self.image, texture, TEXTURE_WEIGHT_NONVEG)

        # SLIC on vegetation area
        seg_veg = slic(
            feat_veg,
            n_segments=SLIC_N_SEGMENTS_VEG,
            compactness=SLIC_COMPACTNESS_VEG,
            sigma=SLIC_SIGMA,
            start_label=0,
            channel_axis=2,
            mask=self.veg_mask
        )

        # SLIC on non-veg area
        seg_nonveg = slic(
            feat_nonveg,
            n_segments=SLIC_N_SEGMENTS_NONVEG,
            compactness=SLIC_COMPACTNESS_NONVEG,
            sigma=SLIC_SIGMA,
            start_label=0,
            channel_axis=2,
            mask=self.nonveg_mask
        )

        # Merge labels to one map with unique ids
        self.segments = np.full((self.h, self.w), -1, dtype=np.int32)
        self.segments[self.veg_mask] = seg_veg[self.veg_mask]
        max_veg = int(self.segments[self.veg_mask].max()) if np.any(self.veg_mask) else -1
        offset = max_veg + 1
        self.segments[self.nonveg_mask] = seg_nonveg[self.nonveg_mask] + offset

        # Load existing semantic mask (labels) or initialize
        if os.path.exists(mask_path):
            self.mask = cv2.imread(mask_path, 0)
            if self.mask is None or self.mask.shape[:2] != (self.h, self.w):
                self.mask = np.full((self.h, self.w), IGNORE_LABEL, np.uint8)
        else:
            self.mask = np.full((self.h, self.w), IGNORE_LABEL, np.uint8)

        self.undo_stack = []
        self.exit_action = None

    # ---------- tile helpers ----------
    def tile_rc(self):
        r = self.tile_index // self.tile_cols
        c = self.tile_index % self.tile_cols
        return int(r), int(c)

    def tile_bounds(self, tile_index: int | None = None):
        if tile_index is None:
            tile_index = self.tile_index
        tile_index = int(np.clip(tile_index, 0, self.n_tiles - 1))
        r = tile_index // self.tile_cols
        c = tile_index % self.tile_cols
        x0, x1 = self.x_bounds[c], self.x_bounds[c + 1]
        y0, y1 = self.y_bounds[r], self.y_bounds[r + 1]
        return x0, x1, y0, y1

    def tile_global_xy(self, x_tile: int, y_tile: int):
        x0, x1, y0, y1 = self.tile_bounds()
        xg = x0 + int(x_tile)
        yg = y0 + int(y_tile)
        if xg < x0 or xg >= x1 or yg < y0 or yg >= y1:
            return None
        return xg, yg

    # ---------- stage helpers ----------
    def active_mask(self) -> np.ndarray:
        if self.mode == "veg_only":
            return self.veg_mask
        return np.ones((self.h, self.w), dtype=bool)

    def save(self):
        os.makedirs(os.path.dirname(self.mask_path), exist_ok=True)
        cv2.imwrite(self.mask_path, self.mask)
        print(f"💾 Saved mask: {self.mask_path}")

    def _autosave_tile_state(self):
        """
        Writes current tile index into tile_state_file if configured.
        """
        if not self.tile_state_file or not self.image_key:
            return
        tile_map = load_tile_map(self.tile_state_file)
        tile_map[self.image_key] = int(self.tile_index)
        save_tile_map(self.tile_state_file, tile_map)

    def assign(self, seg_id: int, class_id: int):
        if seg_id < 0:
            return
        region = self.segments == seg_id
        self.undo_stack.append((seg_id, self.mask[region].copy()))
        self.mask[region] = class_id

    def erase(self, seg_id: int):
        if seg_id < 0:
            return
        region = self.segments == seg_id
        self.undo_stack.append((seg_id, self.mask[region].copy()))
        self.mask[region] = IGNORE_LABEL

    def undo(self):
        if not self.undo_stack:
            return
        seg_id, prev = self.undo_stack.pop()
        self.mask[self.segments == seg_id] = prev

    def superpixel_progress(self):
        valid = self.segments >= 0
        if not np.any(valid):
            return 0, 0

        seg_ids = np.unique(self.segments[valid])
        total = int(seg_ids.size)

        labeled_pixels = (self.mask != IGNORE_LABEL) & valid
        if not np.any(labeled_pixels):
            return 0, total

        labeled_seg_ids = np.unique(self.segments[labeled_pixels])
        labeled = int(labeled_seg_ids.size)
        return labeled, total

    def tile_progress(self):
        """
        Counts unique superpixels that intersect the current tile AND are in active region,
        and how many of those are labeled.
        """
        active = self.active_mask()
        x0, x1, y0, y1 = self.tile_bounds()
        seg_tile = self.segments[y0:y1, x0:x1]
        mask_tile = self.mask[y0:y1, x0:x1]
        active_tile = active[y0:y1, x0:x1]

        valid = (seg_tile >= 0) & active_tile
        if not np.any(valid):
            return 0, 0

        seg_ids = np.unique(seg_tile[valid])
        total = int(seg_ids.size)

        labeled_pixels = (mask_tile != IGNORE_LABEL) & valid
        if not np.any(labeled_pixels):
            return 0, total

        labeled_seg_ids = np.unique(seg_tile[labeled_pixels])
        labeled = int(labeled_seg_ids.size)
        return labeled, total

    def print_superpixel_progress(self, prefix: str = ""):
        labeled_sp, total_sp = self.superpixel_progress()
        remaining_sp = total_sp - labeled_sp
        pct = (100.0 * labeled_sp / total_sp) if total_sp > 0 else 0.0
        print(f"{prefix}Superpixels labeled: {labeled_sp}/{total_sp} | left: {remaining_sp} | {pct:.1f}%")

    # ---------- rendering ----------
    def render_full(self) -> np.ndarray:
        active = self.active_mask()

        base = self.image.copy()
        if self.mode == "veg_only":
            base[~active] = 0  # black out non-veg

        overlay = mask_to_rgb(self.mask)
        overlay[~active] = 0

        temp_mask = self.mask.copy()
        temp_mask[~active] = IGNORE_LABEL

        blended = blend(base, overlay, temp_mask)
        return blended

    def render_tile(self) -> np.ndarray:
        full = self.render_full()
        x0, x1, y0, y1 = self.tile_bounds()
        return full[y0:y1, x0:x1]

    def run(self):
        # Big tile view + small overview
        fig = plt.figure(figsize=(11, 11))
        ax = fig.add_axes([0.05, 0.18, 0.90, 0.78])  # main tile
        ax.set_axis_off()

        ax_over = fig.add_axes([0.74, 0.80, 0.22, 0.16])  # overview inset
        ax_over.set_axis_off()

        add_label_legend_below(fig)

        image_name = os.path.basename(self.image_path)

        # matplotlib artists (we update them)
        im_main = ax.imshow(self.render_tile())
        im_over = ax_over.imshow(self.image)

        # grid + highlight in overview
        grid_lines = []
        for xb in self.x_bounds[1:-1]:
            ln = ax_over.plot([xb, xb], [0, self.h - 1], linewidth=1)[0]
            grid_lines.append(ln)
        for yb in self.y_bounds[1:-1]:
            ln = ax_over.plot([0, self.w - 1], [yb, yb], linewidth=1)[0]
            grid_lines.append(ln)

        active_rect = Rectangle((0, 0), 1, 1, fill=False, linewidth=2)
        ax_over.add_patch(active_rect)

        def update_overview():
            x0, x1, y0, y1 = self.tile_bounds()
            active_rect.set_xy((x0, y0))
            active_rect.set_width(x1 - x0)
            active_rect.set_height(y1 - y0)

        def update_title():
            tr, tc = self.tile_rc()
            t_labeled, t_total = self.tile_progress()
            t_pct = (100.0 * t_labeled / t_total) if t_total > 0 else 0.0

            labeled_sp, total_sp = self.superpixel_progress()
            pct = (100.0 * labeled_sp / total_sp) if total_sp > 0 else 0.0

            ax.set_title(
                f"{image_name} | MODE: {self.mode} | TILE: {self.tile_index+1}/{self.n_tiles} (r{tr+1},c{tc+1}) "
                f"| Tile: {t_labeled}/{t_total} ({t_pct:.1f}%) | All: {labeled_sp}/{total_sp} ({pct:.1f}%)\n"
                f"LeftClick=Label | RightClick=Erase | S=Save | U=Undo | [ / ] = Prev/Next Tile | R=Save+Refresh | Q/N/D=Close",
                fontsize=9
            )

        def redraw():
            im_main.set_data(self.render_tile())
            update_overview()
            update_title()
            fig.canvas.draw_idle()

        update_overview()
        update_title()

        def go_to_tile(new_idx: int):
            new_idx = int(np.clip(new_idx, 0, self.n_tiles - 1))
            if new_idx == self.tile_index:
                return
            # Auto-save on tile navigation (tile-by-tile saving)
            self.save()
            self.tile_index = new_idx
            self._autosave_tile_state()
            redraw()

        def onclick(e):
            # only accept clicks in the main tile axes
            if e.inaxes != ax:
                return
            if e.xdata is None or e.ydata is None:
                return

            x_tile, y_tile = int(e.xdata), int(e.ydata)
            xy = self.tile_global_xy(x_tile, y_tile)
            if xy is None:
                return
            xg, yg = xy

            active = self.active_mask()
            if not active[yg, xg]:
                return

            seg = int(self.segments[yg, xg])

            if e.button == 1:
                c = choose_class()
                if c != -1:
                    self.assign(seg, c)
                    redraw()
            elif e.button == 3:
                self.erase(seg)
                redraw()

        def onkey(e):
            if e.key == "s":
                self.save()
                self._autosave_tile_state()
            elif e.key == "u":
                self.undo()
                redraw()
            elif e.key == "r":
                self.save()
                self._autosave_tile_state()
                self.exit_action = "refresh"
                plt.close(fig)
            elif e.key == "]":
                go_to_tile(self.tile_index + 1)
            elif e.key == "[":
                go_to_tile(self.tile_index - 1)
            elif e.key in ["n", "d", "q", "escape"]:
                # On close, do NOT force save; popup will decide next,
                # but we do persist tile index so resume is accurate.
                self._autosave_tile_state()
                plt.close(fig)

        fig.canvas.mpl_connect("button_press_event", onclick)
        fig.canvas.mpl_connect("key_press_event", onkey)
        plt.show(block=True)

        return self.exit_action


# -------------------------------
# MAIN LOOP
# -------------------------------
def main():
    image_dir = "dataset_mixture/images/train"

    # v2.1 outputs (new folder so you don't overwrite old masks)
    mask_dir = "dataset_mixture/masks/train/superpixels_labels_v2o1_tiles"
    log_file = "dataset_mixture/masks/train/processed_log_superpixels_v2o1_tiles.txt"
    skip_file = "dataset_mixture/masks/train/skipped_log_superpixels_v2o1_tiles.txt"
    stage_file = "dataset_mixture/masks/train/stage_log_superpixels_v2o1_tiles.txt"
    tile_file = "dataset_mixture/masks/train/tile_log_superpixels_v2o1_tiles.txt"

    os.makedirs(mask_dir, exist_ok=True)
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    done = set()
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            done = set(line.strip() for line in f if line.strip())

    skipped = set()
    if os.path.exists(skip_file):
        with open(skip_file, "r") as f:
            skipped = set(line.strip() for line in f if line.strip())

    stage_map = load_stage_map(stage_file)
    tile_map = load_tile_map(tile_file)

    files = [f for f in sorted(os.listdir(image_dir)) if f.lower().endswith((".png", ".jpg", ".jpeg"))]
    i = 0
    legend_printed = False

    while i < len(files):
        fname = files[i]
        name = os.path.splitext(fname)[0]

        if name in done or name in skipped:
            i += 1
            continue

        image_path = os.path.join(image_dir, fname)
        mask_path = os.path.join(mask_dir, f"{name}.png")

        mode = stage_map.get(name, "veg_only")  # default stage is vegetation-only
        start_tile = int(tile_map.get(name, 0))

        annotator = SuperpixelAnnotator(
            image_path,
            mask_path,
            mode=mode,
            tile_rows=GRID_ROWS,
            tile_cols=GRID_COLS,
            tile_index=start_tile,
            image_key=name,
            tile_state_file=tile_file,
        )

        print("\n" + "=" * 80)
        print(f"🖼️  Image: {name} | MODE: {mode} | Start tile: {start_tile+1}/{GRID_ROWS*GRID_COLS}")
        annotator.print_superpixel_progress(prefix="➡️  BEFORE: ")

        if not legend_printed:
            print_label_legend()
            legend_printed = True

        print("=" * 80)

        exit_action = annotator.run()

        annotator.print_superpixel_progress(prefix="✅ AFTER:  ")
        print("=" * 80)

        # ensure tile index is persisted even if they closed without navigating
        tile_map[name] = int(annotator.tile_index)
        save_tile_map(tile_file, tile_map)

        # R hotkey triggers immediate refresh (no popup)
        if exit_action == "refresh":
            print(f"🔄 Refreshing (R shortcut): {name}")
            continue

        action = ask_after_close_action(annotator.mode)

        if action == "refresh":
            print(f"🔄 Refreshing: {name} (saving progress and reopening)")
            annotator.save()
            tile_map[name] = int(annotator.tile_index)
            save_tile_map(tile_file, tile_map)
            continue

        if action == "switch_full":
            print(f"➡️ Switching {name} to FULL stage (veg + non-veg labelable).")
            annotator.save()
            stage_map[name] = "full"
            save_stage_map(stage_file, stage_map)
            # keep the same tile index when switching stage
            tile_map[name] = int(annotator.tile_index)
            save_tile_map(tile_file, tile_map)
            continue

        if action == "skip":
            print(f"⏭️ Skipped: {name}")
            with open(skip_file, "a") as f:
                f.write(name + "\n")
            skipped.add(name)
            # keep tile_map so you could revisit later if you unskip manually (optional)
            i += 1
            continue

        if action == "stop":
            print("🛑 Stopping now. Saving progress so you can resume later.")
            annotator.save()
            save_stage_map(stage_file, stage_map)
            tile_map[name] = int(annotator.tile_index)
            save_tile_map(tile_file, tile_map)
            break

        if action == "done":
            print(f"✅ Marked done: {name}")
            annotator.save()
            with open(log_file, "a") as f:
                f.write(name + "\n")
            done.add(name)

            # Once done, force stage to full (or delete entry)
            stage_map[name] = "full"
            save_stage_map(stage_file, stage_map)

            # Optional: remove from tile_map since it's complete
            if name in tile_map:
                del tile_map[name]
                save_tile_map(tile_file, tile_map)

            i += 1
            continue


if __name__ == "__main__":
    main()

