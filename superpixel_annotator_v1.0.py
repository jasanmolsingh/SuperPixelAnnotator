# SUPERPIXEL SEMANTIC ANNOTATOR FOR MIXED FORAGE CROP SPECIES
# --------- Use Python 3.11.9 ------------

#Originally saved by author as superpixel_annotator_v3.py
# In this version, we added Dead Crop label. 


# 1. IMPORTS
import os
import cv2
import numpy as np
import matplotlib.pyplot as plt
import tkinter as tk
from skimage.segmentation import slic



# 2. GLOBAL CONFIG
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

SLIC_N_SEGMENTS = 1200
SLIC_COMPACTNESS = 15
SLIC_SIGMA = 1

last_popup_position = "+100+100"


# 3. CLASS SELECTION POPUP (RELIABLE: create/destroy Tk each time)
def choose_class():
    """
    Shows a class selection popup.
    Returns selected class id, or -1 if closed.
    """
    global last_popup_position

    root = tk.Tk()
    root.withdraw()  # hide the root window

    win = tk.Toplevel(root)
    win.title("Select Class")
    win.geometry(last_popup_position)

    # bring to front
    win.lift()
    win.attributes("-topmost", True)
    win.after(50, lambda: win.attributes("-topmost", False))
    win.focus_force()
    win.grab_set()  # modal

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

    # Wait until user closes this popup, without starting a full mainloop
    win.wait_window()

    val = selected.get()
    root.destroy()
    return val


# 4. VISUALIZATION HELPERS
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
    # Reserve space at bottom for legend strip
    fig.subplots_adjust(bottom=0.16)

    cids = sorted(label_map.keys())
    entries = [f"{cid}: {label_map[cid]}" for cid in cids]
    colors = [np.array(color_map[cid], dtype=np.float32) / 255.0 for cid in cids]

    n = len(entries)
    xs = np.linspace(0.08, 0.92, n)  # figure coordinates
    y = 0.06                          # legend baseline

    for x, text, col in zip(xs, entries, colors):
        fig.text(
            x, y, text,
            ha="center", va="center",
            fontsize=10,
            color=col,
            family="sans-serif",
            weight="bold"
        )


# 5. SUPERPIXEL ANNOTATOR CLASS
class SuperpixelAnnotator:

    def __init__(self, image_path: str, mask_path: str):
        self.image_path = image_path
        self.mask_path = mask_path

        self.image_bgr = cv2.imread(image_path)
        if self.image_bgr is None:
            raise RuntimeError(f"Could not read image: {image_path}")

        self.image = cv2.cvtColor(self.image_bgr, cv2.COLOR_BGR2RGB)
        self.h, self.w = self.image.shape[:2]

        self.segments = slic(
            self.image,
            n_segments=SLIC_N_SEGMENTS,
            compactness=SLIC_COMPACTNESS,
            sigma=SLIC_SIGMA,
            start_label=0
        )

        if os.path.exists(mask_path):
            self.mask = cv2.imread(mask_path, 0)
        else:
            self.mask = np.full((self.h, self.w), IGNORE_LABEL, np.uint8)

        self.undo_stack = []
        self.exit_action = None  # set by hotkey 'r' to auto-refresh same image

    def save(self):
        os.makedirs(os.path.dirname(self.mask_path), exist_ok=True)
        cv2.imwrite(self.mask_path, self.mask)
        print(f"💾 Saved: {self.mask_path}")

    def assign(self, seg_id: int, class_id: int):
        region = self.segments == seg_id
        self.undo_stack.append((seg_id, self.mask[region].copy()))
        self.mask[region] = class_id

    def erase(self, seg_id: int):
        region = self.segments == seg_id
        self.undo_stack.append((seg_id, self.mask[region].copy()))
        self.mask[region] = IGNORE_LABEL

    def undo(self):
        if not self.undo_stack:
            return
        seg_id, prev = self.undo_stack.pop()
        self.mask[self.segments == seg_id] = prev

    def superpixel_progress(self):
        """
        Returns (labeled_superpixels, total_superpixels).
        A superpixel counts as labeled if it contains any pixel with mask != IGNORE_LABEL.
        """
        total = int(self.segments.max()) + 1
        labeled_pixels = (self.mask != IGNORE_LABEL)
        if not np.any(labeled_pixels):
            return 0, total

        labeled_seg_ids = np.unique(self.segments[labeled_pixels])
        labeled = int(labeled_seg_ids.size)
        return labeled, total

    def print_superpixel_progress(self, prefix: str = ""):
        labeled_sp, total_sp = self.superpixel_progress()
        remaining_sp = total_sp - labeled_sp
        pct = (100.0 * labeled_sp / total_sp) if total_sp > 0 else 0.0
        print(f"{prefix}Superpixels labeled: {labeled_sp}/{total_sp} | left: {remaining_sp} | {pct:.1f}%")

    def render(self) -> np.ndarray:
        overlay = mask_to_rgb(self.mask)
        blended = blend(self.image, overlay, self.mask)
        return blended

    def run(self):
        # Per your request: we do NOT auto-refresh the Matplotlib view while labeling.
        fig, ax = plt.subplots(figsize=(8, 9))  # a bit taller to fit legend text
        ax.imshow(self.render())
        ax.axis("off")

        # Legend below image (outside axes)
        add_label_legend_below(fig)

        image_name = os.path.basename(self.image_path)
        ax.set_title(
            f"{image_name} | S: Save Image | U: Undo | R: Save+Refresh_Now | Q/N/D: Quit",
            fontsize=10
        )

        def onclick(e):
            if e.xdata is None or e.ydata is None:
                return

            x, y = int(e.xdata), int(e.ydata)
            seg = int(self.segments[y, x])

            if e.button == 1:
                c = choose_class()
                if c != -1:
                    self.assign(seg, c)
            elif e.button == 3:
                self.erase(seg)

        def onkey(e):
            if e.key == "s":
                self.save()
            elif e.key == "u":
                self.undo()
            elif e.key == "r":
                # Save + close + auto-refresh same image
                self.save()
                self.exit_action = "refresh"
                plt.close(fig)
            elif e.key in ["n", "d", "q"]:
                plt.close(fig)

        fig.canvas.mpl_connect("button_press_event", onclick)
        fig.canvas.mpl_connect("key_press_event", onkey)
        plt.show(block=True)

        return self.exit_action


# -------- After You Close The Image --------
def ask_after_close_action():
    """
    Returns one of: "refresh", "skip", "stop", "done"
    Option A: refresh reloads from disk (undo resets).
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

    win.protocol("WM_DELETE_WINDOW", win.destroy)
    win.wait_window()

    val = choice["val"]
    root.destroy()
    return val


# 6. MAIN LOOP
def main():
    image_dir = "dataset/images/train"
    mask_dir = "dataset/masks/train/superpixels_labels"
    log_file = "dataset/masks/train/processed_log_superpixels.txt"
    skip_file = "dataset/masks/train/skipped_log_superpixels.txt"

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

        annotator = SuperpixelAnnotator(image_path, mask_path)

        print("\n" + "=" * 80)
        print(f"🖼️  Image: {name}")
        annotator.print_superpixel_progress(prefix="➡️  BEFORE: ")

        if not legend_printed:
            print_label_legend()
            legend_printed = True

        print("=" * 80)

        exit_action = annotator.run()

        annotator.print_superpixel_progress(prefix="✅ AFTER:  ")
        print("=" * 80)

        # R hotkey triggers immediate refresh (no popup)
        if exit_action == "refresh":
            print(f"🔄 Refreshing (R shortcut): {name}")
            continue

        action = ask_after_close_action()

        if action == "refresh":
            print(f"🔄 Refreshing: {name} (saving progress and reopening)")
            annotator.save()
            continue

        if action == "skip":
            print(f"⏭️ Skipped: {name}")
            # Do NOT save progress when skipping.
            with open(skip_file, "a") as f:
                f.write(name + "\n")
            skipped.add(name)
            i += 1
            continue

        if action == "stop":
            print("🛑 Stopping now. Saving progress so you can resume later.")
            annotator.save()
            break

        if action == "done":
            print(f"✅ Marked done: {name}")
            annotator.save()
            with open(log_file, "a") as f:
                f.write(name + "\n")
            done.add(name)
            i += 1
            continue


if __name__ == "__main__":
    main()



