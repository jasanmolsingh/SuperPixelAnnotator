# SUPERPIXEL SEMANTIC ANNOTATOR WITH PERSISTENT SIDEBAR & LIVE PROGRESS TRACKING
# --------- Use Python 3.11.9 ------------

import os
import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.widgets import Slider
from skimage.segmentation import slic, find_boundaries
from scipy.ndimage import find_objects
from collections import deque

# -------------------------------------------------------------
# DEFINE YOUR MAIN GREENHOUSE DIRECTORY HERE
# -------------------------------------------------------------
MAIN_DATA_DIR = r"J:\Greenhouse 2026\Session_20260705_162753"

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

# -------------------------------------------------------------
# KEYBOARD SHORTCUTS FOR EACH LABEL (B, S, C, F, W, A, D)
# -------------------------------------------------------------
key_to_label_map = {
    "b": 0,  # Background
    "s": 1,  # Soil
    "a": 2,  # Alfalfa
    "c": 3,  # White Clover
    "f": 4,  # Tall Fescue
    "w": 5,  # Weed
    "d": 6   # Dead Crop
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
GRID_ROWS, GRID_COLS = 3, 3


def rgb_to_hex(rgb_tuple):
    return f"#{rgb_tuple[0]:02x}{rgb_tuple[1]:02x}{rgb_tuple[2]:02x}"


# Fast vectorized color lookup. Index 255 remains black and is never applied.
COLOR_LUT = np.zeros((256, 3), dtype=np.uint8)
for _class_id, _rgb in color_map.items():
    COLOR_LUT[_class_id] = _rgb


def compute_exg_veg_mask(rgb_uint8: np.ndarray) -> np.ndarray:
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
    rgb_smooth = cv2.bilateralFilter(rgb_uint8, d=7, sigmaColor=35, sigmaSpace=35)
    lab = cv2.cvtColor(rgb_smooth, cv2.COLOR_RGB2LAB).astype(np.float32)
    a, b = lab[..., 1], lab[..., 2]

    def grad_mag(ch):
        gx = cv2.Sobel(ch, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(ch, cv2.CV_32F, 0, 1, ksize=3)
        return cv2.magnitude(gx, gy)

    g = 0.5 * grad_mag(a) + 0.5 * grad_mag(b)
    g = (g - g.min()) / (g.max() - g.min() + 1e-6)
    return g.astype(np.float32)


class AnnotationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Greenhouse Phenotyping Superpixel Annotator v3.0")
        self.root.geometry("1650x950")
        
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.root.configure(bg="#2d2d2d")
        
        self.mask_dir = os.path.join(MAIN_DATA_DIR, "Annotation_Results")
        os.makedirs(self.mask_dir, exist_ok=True)
        
        self.log_file = os.path.join(self.mask_dir, "processed_images_log.txt")
        self.prog_file = os.path.join(self.mask_dir, "in_progress_images_log.txt")
        
        self.done_set = self.load_log(self.log_file)
        self.prog_set = self.load_log(self.prog_file)
        
        self.records = []
        self.current_index = -1
        self.annotator = None
        self.show_4k = True
        
        self.scan_directory()
        self.build_ui()
        
        if self.records:
            self.load_image_record(0)

    def load_log(self, filepath):
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                return set(line.strip() for line in f if line.strip())
        return set()

    def write_log(self, filepath, dataset_set):
        # One write call is faster than many small writes, especially on mapped drives.
        content = "\n".join(sorted(dataset_set))
        if content:
            content += "\n"
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

    def scan_directory(self):
        if not os.path.exists(MAIN_DATA_DIR):
            return

        all_files = os.listdir(MAIN_DATA_DIR)
        file_lookup = {name.lower(): name for name in all_files}
        for f in sorted(all_files):
            if not f.lower().endswith("_rgb_720p.png"):
                continue

            prefix = f[:-13]
            match_4k = file_lookup.get(f"{prefix}_rgb_4k.jpg".lower())
            if match_4k is None:
                continue

            mask_path = os.path.join(self.mask_dir, f"{prefix}_mask.png")
            self.records.append({
                "prefix": prefix,
                "f_720p": f,
                "f_4k": match_4k,
                "mask_path": mask_path,
                # Cache this filesystem check instead of repeating it on every refresh.
                "has_mask": os.path.exists(mask_path),
            })

    def build_ui(self):
        self.sidebar = ttk.Frame(self.root, width=380, padding=10)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        
        self.workspace = ttk.Frame(self.root, padding=5)
        self.workspace.pack(side="right", fill="both", expand=True)
        
        ttk.Label(self.sidebar, text="Greenhouse Records", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=3)
        
        # High-contrast status legend
        leg_f = ttk.LabelFrame(self.sidebar, text=" Record Status Legend ", padding=5)
        leg_f.pack(fill="x", pady=4)
        ttk.Label(leg_f, text="● New", foreground="#ff5252", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, padx=6)
        ttk.Label(leg_f, text="● In Progress", foreground="#ffd740", font=("Segoe UI", 9, "bold")).grid(row=0, column=1, padx=6)
        ttk.Label(leg_f, text="● Done", foreground="#00e676", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, padx=6)
        
        # Listbox with clean dark theme
        self.listbox = tk.Listbox(
            self.sidebar,
            font=("Consolas", 10, "bold"),
            bg="#181818",
            selectbackground="#0284c7",
            selectforeground="#ffffff",
            highlightthickness=1,
            highlightbackground="#444444",
            height=12
        )
        self.listbox.pack(fill="x", pady=4)
        self.listbox.bind("<<ListboxSelect>>", self.on_listbox_select)
        
        # Label & Key Legend Frame
        class_frame = ttk.LabelFrame(self.sidebar, text=" Class Labels & Hotkeys ", padding=6)
        class_frame.pack(fill="both", expand=True, pady=6)
        
        lbl_to_key = {v: k.upper() for k, v in key_to_label_map.items()}
        for class_id in sorted(label_map.keys()):
            name = label_map[class_id]
            key_val = lbl_to_key.get(class_id, "-")
            color_hex = rgb_to_hex(color_map[class_id])
            
            row_frame = tk.Frame(class_frame, bg="#2d2d2d")
            row_frame.pack(fill="x", pady=2)
            
            swatch = tk.Label(row_frame, text="    ", bg=color_hex, relief="solid", bd=1)
            swatch.pack(side="left", padx=4)
            
            text_str = f"Key [{key_val}]: {name}"
            lbl = tk.Label(row_frame, text=text_str, bg="#2d2d2d", fg="#ffffff", font=("Segoe UI", 9, "bold"))
            lbl.pack(side="left", padx=4)

        self.refresh_sidebar_display()
        
        btn_bar = ttk.Frame(self.workspace, padding=5)
        btn_bar.pack(side="top", fill="x")
        
        self.lbl_mode = ttk.Label(btn_bar, text="MODE: VEGETATION ONLY", font=("Segoe UI", 10, "bold"), foreground="#38bdf8")
        self.lbl_mode.pack(side="left", padx=10)
        
        self.btn_toggle_mode = ttk.Button(btn_bar, text="Switch to Full Image Mode", command=self.toggle_image_mode)
        self.btn_toggle_mode.pack(side="left", padx=4)

        self.btn_toggle_bounds = ttk.Button(btn_bar, text="Hide Boundaries [H]", command=self.toggle_boundaries)
        self.btn_toggle_bounds.pack(side="left", padx=4)
        
        ttk.Button(btn_bar, text="Save (Ctrl+S)", command=self.save_active_changes).pack(side="left", padx=4)
        ttk.Button(btn_bar, text="Mark Whole Image Done", command=self.mark_active_done).pack(side="left", padx=4)
        
        self.fig = Figure(figsize=(12, 7))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.workspace)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def _sidebar_item(self, rec):
        pref = rec["prefix"]
        if pref in self.done_set:
            return f" ● [DONE] {pref}", "#00e676"
        if pref in self.prog_set or rec.get("has_mask", False):
            return f" ● [PROG] {pref}", "#ffd740"
        return f" ● [NEW]  {pref}", "#ff5252"

    def refresh_sidebar_display(self):
        self.listbox.delete(0, tk.END)
        for idx, rec in enumerate(self.records):
            text, color = self._sidebar_item(rec)
            self.listbox.insert(tk.END, text)
            self.listbox.itemconfig(idx, fg=color)

    def update_sidebar_item(self, idx):
        if not (0 <= idx < len(self.records)):
            return
        text, color = self._sidebar_item(self.records[idx])
        self.listbox.delete(idx)
        self.listbox.insert(idx, text)
        self.listbox.itemconfig(idx, fg=color)
        if idx == self.current_index:
            self.listbox.selection_set(idx)
            self.listbox.see(idx)

    def on_listbox_select(self, event):
        selection = self.listbox.curselection()
        if selection:
            target_idx = selection[0]
            if target_idx != self.current_index:
                if self.annotator:
                    self.save_active_changes(force=False)
                self.load_image_record(target_idx)

    def update_mode_ui_elements(self, mode):
        if mode == "veg_only":
            self.lbl_mode.config(text="MODE: VEGETATION ONLY")
            self.btn_toggle_mode.config(text="Switch to Full Image Mode")
        else:
            self.lbl_mode.config(text="MODE: FULL IMAGE")
            self.btn_toggle_mode.config(text="Switch to Vegetation Only Mode")

    def update_boundary_button_text(self):
        if self.annotator:
            if self.annotator.show_boundaries:
                self.btn_toggle_bounds.config(text="Hide Boundaries [H]")
            else:
                self.btn_toggle_bounds.config(text="Show Boundaries [H]")

    def toggle_boundaries(self):
        if self.annotator:
            self.annotator.show_boundaries = not self.annotator.show_boundaries
            self.update_boundary_button_text()
            self.annotator.redraw(update_title=True)

    def load_image_record(self, idx):
        self.current_index = idx
        rec = self.records[idx]
        
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(idx)
        self.listbox.see(idx)
        
        mode = "full" if rec["prefix"] in self.done_set else "veg_only"
        self.update_mode_ui_elements(mode)
        
        if rec["prefix"] not in self.done_set and rec["prefix"] not in self.prog_set:
            self.prog_set.add(rec["prefix"])
            self.write_log(self.prog_file, self.prog_set)
            self.update_sidebar_item(idx)

        if self.annotator is not None:
            self.annotator.dispose()

        self.annotator = CoreSuperpixelProcessor(
            img_720p_path=os.path.join(MAIN_DATA_DIR, rec["f_720p"]),
            img_4k_path=os.path.join(MAIN_DATA_DIR, rec["f_4k"]),
            mask_path=rec["mask_path"],
            mode=mode,
            fig=self.fig,
            canvas=self.canvas,
            app=self
        )
        self.update_boundary_button_text()
        self.annotator.mount_interactive_elements()

    def save_active_changes(self, force=True):
        if not self.annotator:
            return

        saved = self.annotator.save(force=force)
        rec = self.records[self.current_index]
        pref = rec["prefix"]
        status_changed = False

        if saved:
            rec["has_mask"] = True
        if pref not in self.done_set and pref not in self.prog_set:
            self.prog_set.add(pref)
            self.write_log(self.prog_file, self.prog_set)
            status_changed = True

        if saved or status_changed:
            self.update_sidebar_item(self.current_index)

    def toggle_image_mode(self):
        if self.annotator:
            new_mode = "full" if self.annotator.mode == "veg_only" else "veg_only"
            self.annotator.mode = new_mode
            self.update_mode_ui_elements(new_mode)
            self.annotator.active_superpixel = None
            self.annotator.redraw(update_title=True)

    def mark_active_done(self):
        if self.current_index != -1:
            pref = self.records[self.current_index]["prefix"]
            if self.annotator:
                if self.annotator.save(force=True):
                    self.records[self.current_index]["has_mask"] = True
            
            if pref in self.prog_set:
                self.prog_set.remove(pref)
                self.write_log(self.prog_file, self.prog_set)
                
            self.done_set.add(pref)
            self.write_log(self.log_file, self.done_set)
            self.update_sidebar_item(self.current_index)
            
            if self.current_index + 1 < len(self.records):
                self.load_image_record(self.current_index + 1)
            else:
                messagebox.showinfo("Session End", "All scanned target directory records evaluated successfully.")


class CoreSuperpixelProcessor:
    def __init__(self, img_720p_path, img_4k_path, mask_path, mode, fig, canvas, app=None):
        self.img_720p_path = img_720p_path
        self.img_4k_path = img_4k_path
        self.mask_path = mask_path
        self.mode = mode
        self.fig = fig
        self.canvas = canvas
        self.app = app
        self.tile_index = 0
        self.show_4k = app.show_4k if app is not None else True
        self.show_boundaries = True
        self._event_cids = []
        self._last_title_state = None
        self.dirty = False

        self.n_segments_veg = 3000
        self.n_segments_nonveg = 3000
        self.compactness_veg = 9.0
        self.compactness_nonveg = 15.0

        img_bgr = cv2.imread(img_720p_path, cv2.IMREAD_COLOR)
        if img_bgr is None:
            raise FileNotFoundError(f"Could not read 720p image: {img_720p_path}")
        self.image = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        self.h, self.w = self.image.shape[:2]

        # Load 4K only while the 4K panel is enabled. If the user hides it,
        # subsequent records avoid the expensive full JPEG decode.
        self.image_4k = None
        self.h4k = self.w4k = 0
        if self.show_4k:
            self._load_4k_image()

        self.x_bounds = [int(round(i * self.w / GRID_COLS)) for i in range(GRID_COLS + 1)]
        self.y_bounds = [int(round(i * self.h / GRID_ROWS)) for i in range(GRID_ROWS + 1)]

        self.veg_mask = compute_exg_veg_mask(self.image)
        self.nonveg_mask = ~self.veg_mask
        self.has_veg = bool(self.veg_mask.any())
        self.has_nonveg = bool(self.nonveg_mask.any())
        texture = compute_texture_channel(self.image)
        self._build_slic_features(texture)
        del texture

        self.seg_veg = None
        self.seg_nonveg = None
        self.segments = None
        self.boundaries = None
        self.segment_slices = []
        self.undo_stack = deque(maxlen=100)
        self.active_superpixel = None
        self.compute_superpixels(recompute_veg=True, recompute_nonveg=True)

        loaded_mask = cv2.imread(mask_path, cv2.IMREAD_GRAYSCALE)
        if loaded_mask is not None and loaded_mask.shape[:2] == (self.h, self.w):
            self.mask = loaded_mask
            self.mask_exists = True
        else:
            self.mask = np.full((self.h, self.w), IGNORE_LABEL, np.uint8)
            self.mask_exists = False

    def _load_4k_image(self):
        if self.image_4k is not None:
            return True
        img_bgr = cv2.imread(self.img_4k_path, cv2.IMREAD_COLOR)
        if img_bgr is None:
            return False
        self.image_4k = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        self.h4k, self.w4k = self.image_4k.shape[:2]
        return True

    def _build_slic_features(self, texture):
        # Convert RGB only once. The original code repeated this conversion and
        # rebuilt both large feature tensors on every slider release.
        rgb_float = self.image.astype(np.float32) / 255.0
        shape = (self.h, self.w, 4)
        self.feat_veg = np.empty(shape, dtype=np.float32)
        self.feat_nonveg = np.empty(shape, dtype=np.float32)
        self.feat_veg[..., :3] = rgb_float
        self.feat_nonveg[..., :3] = rgb_float
        np.multiply(texture, 1.8, out=self.feat_veg[..., 3])
        np.multiply(texture, 0.6, out=self.feat_nonveg[..., 3])

    def compute_superpixels(self, recompute_veg=True, recompute_nonveg=True):
        if recompute_veg:
            if self.has_veg:
                self.seg_veg = slic(
                    self.feat_veg,
                    n_segments=int(self.n_segments_veg),
                    compactness=self.compactness_veg,
                    sigma=0,
                    start_label=0,
                    channel_axis=2,
                    mask=self.veg_mask,
                )
            else:
                self.seg_veg = np.full((self.h, self.w), -1, dtype=np.int32)

        if recompute_nonveg:
            if self.has_nonveg:
                self.seg_nonveg = slic(
                    self.feat_nonveg,
                    n_segments=int(self.n_segments_nonveg),
                    compactness=self.compactness_nonveg,
                    sigma=0,
                    start_label=0,
                    channel_axis=2,
                    mask=self.nonveg_mask,
                )
            else:
                self.seg_nonveg = np.full((self.h, self.w), -1, dtype=np.int32)

        segments = np.full((self.h, self.w), -1, dtype=np.int32)
        if self.has_veg:
            segments[self.veg_mask] = self.seg_veg[self.veg_mask]
            max_veg = int(self.seg_veg[self.veg_mask].max())
        else:
            max_veg = -1

        if self.has_nonveg:
            segments[self.nonveg_mask] = self.seg_nonveg[self.nonveg_mask] + (max_veg + 1)

        self.segments = segments

        # These do not change during annotation. Compute them once per SLIC run,
        # not on every key press/redraw.
        self.boundaries = find_boundaries(self.segments)
        self.segment_slices = find_objects(self.segments + 1)
        self.active_superpixel = None
        self.undo_stack.clear()

    def tile_bounds_720p(self):
        r = self.tile_index // GRID_COLS
        c = self.tile_index % GRID_COLS
        return self.x_bounds[c], self.x_bounds[c + 1], self.y_bounds[r], self.y_bounds[r + 1]

    def crop_4k_tile(self):
        if self.image_4k is None:
            return np.zeros((100, 100, 3), dtype=np.uint8)
        r = self.tile_index // GRID_COLS
        c = self.tile_index % GRID_COLS
        x0_4k = int(round(c * self.w4k / GRID_COLS))
        x1_4k = int(round((c + 1) * self.w4k / GRID_COLS))
        y0_4k = int(round(r * self.h4k / GRID_ROWS))
        y1_4k = int(round((r + 1) * self.h4k / GRID_ROWS))
        return self.image_4k[y0_4k:y1_4k, x0_4k:x1_4k]

    def render_720p_tile(self) -> np.ndarray:
        # Crop first. The original implementation processed the entire 720p
        # frame and discarded eight ninths of the result on every redraw.
        x0, x1, y0, y1 = self.tile_bounds_720p()
        rendered = self.image[y0:y1, x0:x1].copy()
        mask_tile = self.mask[y0:y1, x0:x1]

        if self.mode == "veg_only":
            active = self.veg_mask[y0:y1, x0:x1]
            rendered[~active] = 0
            labeled = (mask_tile != IGNORE_LABEL) & active
        else:
            labeled = mask_tile != IGNORE_LABEL

        rendered[labeled] = COLOR_LUT[mask_tile[labeled]]

        if self.show_boundaries:
            rendered[self.boundaries[y0:y1, x0:x1]] = [255, 255, 0]

        return rendered

    def mount_interactive_elements(self):
        self.fig.clear()

        self.ax_720p = self.fig.add_axes([0.04, 0.25, 0.44, 0.68])
        self.ax_4k = self.fig.add_axes([0.52, 0.25, 0.44, 0.68])
        self.ax_720p.set_axis_off()
        self.ax_4k.set_axis_off()

        ax_sl_vseg = self.fig.add_axes([0.15, 0.12, 0.25, 0.03])
        ax_sl_vcom = self.fig.add_axes([0.15, 0.06, 0.25, 0.03])
        ax_sl_nseg = self.fig.add_axes([0.60, 0.12, 0.25, 0.03])
        ax_sl_ncom = self.fig.add_axes([0.60, 0.06, 0.25, 0.03])

        self.sl_vseg = Slider(ax_sl_vseg, "Veg Segments", 100, 3000, valinit=self.n_segments_veg, valstep=100, valfmt="%d")
        self.sl_vcom = Slider(ax_sl_vcom, "Veg Compact", 1.0, 100.0, valinit=self.compactness_veg, valstep=1.0)
        self.sl_nseg = Slider(ax_sl_nseg, "Non-veg Segments", 100, 3000, valinit=self.n_segments_nonveg, valstep=50, valfmt="%d")
        self.sl_ncom = Slider(ax_sl_ncom, "Non-veg Compact", 1.0, 100.0, valinit=self.compactness_nonveg, valstep=1.0)

        self.sl_vseg.eventson = False
        self.sl_vcom.eventson = False
        self.sl_nseg.eventson = False
        self.sl_ncom.eventson = False

        self.im_720p = self.ax_720p.imshow(self.render_720p_tile(), interpolation="nearest")
        self.im_4k = self.ax_4k.imshow(self.crop_4k_tile(), interpolation="nearest")

        self._event_cids = [
            self.fig.canvas.mpl_connect("button_release_event", self.on_slider_release),
            self.fig.canvas.mpl_connect("button_press_event", self.onclick),
            self.fig.canvas.mpl_connect("motion_notify_event", self.on_mouse_move),
            self.fig.canvas.mpl_connect("key_press_event", self.onkey),
        ]

        self.redraw(update_4k=True, update_layout=True, update_title=True, immediate=True)

    def dispose(self):
        for cid in self._event_cids:
            self.fig.canvas.mpl_disconnect(cid)
        self._event_cids.clear()

    def _update_title(self):
        visible_4k = self.show_4k and self.image_4k is not None
        state = (self.tile_index, self.show_boundaries, visible_4k)
        if state == self._last_title_state:
            return
        self._last_title_state = state
        tr, tc = self.tile_index // GRID_COLS, self.tile_index % GRID_COLS
        self.ax_720p.set_title(
            f"Tile: {self.tile_index + 1}/9 | Row {tr + 1} Col {tc + 1} | "
            f"Bounds: {'ON' if self.show_boundaries else 'OFF'} | "
            f"4K Display: {'ON' if visible_4k else 'OFF'}\n"
            "Hover/Click + [B/S/A/C/F/W/D] = Label | H = Toggle Bounds | "
            "RightClick = Erase | [ & ] = Move Tiles | Ctrl+S = Save",
            fontsize=9,
            weight="bold",
        )

    def redraw(self, update_4k=False, update_layout=False, update_title=False, immediate=False):
        self.im_720p.set_data(self.render_720p_tile())
        visible_4k = self.show_4k and self.image_4k is not None

        if update_layout:
            self.ax_4k.set_visible(visible_4k)
            if visible_4k:
                self.ax_720p.set_position([0.04, 0.25, 0.44, 0.68])
            else:
                self.ax_720p.set_position([0.15, 0.25, 0.70, 0.68])

        if update_4k and visible_4k:
            self.im_4k.set_data(self.crop_4k_tile())

        if update_title:
            self._update_title()

        full_redraw = update_4k or update_layout or update_title
        if full_redraw:
            if immediate:
                self.canvas.draw()
            else:
                self.canvas.draw_idle()
            return

        # Mask edits only change the left image. Blit that axes instead of
        # redrawing the whole Matplotlib figure and the static 4K panel.
        try:
            self.ax_720p.draw_artist(self.im_720p)
            self.canvas.blit(self.ax_720p.bbox)
        except (AttributeError, RuntimeError):
            self.canvas.draw_idle()

    def on_slider_release(self, event):
        slider_axes = [self.sl_vseg.ax, self.sl_vcom.ax, self.sl_nseg.ax, self.sl_ncom.ax]
        if event.inaxes not in slider_axes:
            return

        new_vseg = int(self.sl_vseg.val)
        new_vcom = float(self.sl_vcom.val)
        new_nseg = int(self.sl_nseg.val)
        new_ncom = float(self.sl_ncom.val)

        veg_changed = new_vseg != int(self.n_segments_veg) or new_vcom != self.compactness_veg
        nonveg_changed = new_nseg != int(self.n_segments_nonveg) or new_ncom != self.compactness_nonveg
        if not veg_changed and not nonveg_changed:
            return

        self.n_segments_veg = new_vseg
        self.compactness_veg = new_vcom
        self.n_segments_nonveg = new_nseg
        self.compactness_nonveg = new_ncom
        self.compute_superpixels(recompute_veg=veg_changed, recompute_nonveg=nonveg_changed)
        self.redraw()

    def _point_is_active(self, x, y):
        if x < 0 or x >= self.w or y < 0 or y >= self.h:
            return False
        return self.mode != "veg_only" or bool(self.veg_mask[y, x])

    def on_mouse_move(self, e):
        if e.inaxes != self.ax_720p or e.xdata is None or e.ydata is None:
            return
        x0, _, y0, _ = self.tile_bounds_720p()
        xg, yg = x0 + int(e.xdata), y0 + int(e.ydata)

        if self._point_is_active(xg, yg):
            self.active_superpixel = int(self.segments[yg, xg])
        else:
            self.active_superpixel = None

    def _segment_region(self, seg):
        if seg < 0 or seg >= len(self.segment_slices):
            return None
        region_slice = self.segment_slices[seg]
        if region_slice is None:
            return None
        local_region = self.segments[region_slice] == seg
        return region_slice, local_region

    def _apply_segment_label(self, seg, label):
        region_info = self._segment_region(seg)
        if region_info is None:
            return
        region_slice, local_region = region_info
        mask_view = self.mask[region_slice]
        previous = mask_view[local_region].copy()
        if previous.size == 0 or np.all(previous == label):
            return

        self.undo_stack.append((region_slice, local_region, previous))
        mask_view[local_region] = label
        self.dirty = True
        self.redraw()

    def onclick(self, e):
        if e.inaxes != self.ax_720p or e.xdata is None or e.ydata is None:
            return
        x0, _, y0, _ = self.tile_bounds_720p()
        xg, yg = x0 + int(e.xdata), y0 + int(e.ydata)

        if not self._point_is_active(xg, yg):
            return
        seg = int(self.segments[yg, xg])
        self.active_superpixel = seg

        if e.button == 3:
            self._apply_segment_label(seg, IGNORE_LABEL)

    def onkey(self, e):
        if not e.key:
            return

        key_lower = e.key.lower()

        if e.key in ("ctrl+s", "control+s"):
            if self.app is not None:
                self.app.save_active_changes(force=True)
            else:
                self.save(force=True)
            return

        if key_lower in key_to_label_map and self.active_superpixel is not None:
            self._apply_segment_label(self.active_superpixel, key_to_label_map[key_lower])
            return

        if key_lower == "h":
            if self.app:
                self.app.toggle_boundaries()
            else:
                self.show_boundaries = not self.show_boundaries
                self.redraw(update_title=True)
        elif key_lower == "v":
            self.show_4k = not self.show_4k
            if self.show_4k and self.image_4k is None:
                self.show_4k = self._load_4k_image()
            if self.app is not None:
                self.app.show_4k = self.show_4k
            self.redraw(update_4k=True, update_layout=True, update_title=True)
        elif key_lower == "u" and self.undo_stack:
            region_slice, local_region, previous = self.undo_stack.pop()
            mask_view = self.mask[region_slice]
            mask_view[local_region] = previous
            self.dirty = True
            self.redraw()
        elif e.key == "]":
            self.save(force=False)
            new_index = min(self.tile_index + 1, GRID_ROWS * GRID_COLS - 1)
            if new_index != self.tile_index:
                self.tile_index = new_index
                self.active_superpixel = None
                self.redraw(update_4k=True, update_title=True)
        elif e.key == "[":
            self.save(force=False)
            new_index = max(self.tile_index - 1, 0)
            if new_index != self.tile_index:
                self.tile_index = new_index
                self.active_superpixel = None
                self.redraw(update_4k=True, update_title=True)

    def save(self, force=False):
        if not self.dirty and not force:
            return False
        ok = cv2.imwrite(
            self.mask_path,
            self.mask,
            [cv2.IMWRITE_PNG_COMPRESSION, 1],
        )
        if ok:
            self.dirty = False
            self.mask_exists = True
        return bool(ok)


if __name__ == "__main__":
    tk_engine = tk.Tk()
    app = AnnotationApp(tk_engine)
    tk_engine.mainloop()
