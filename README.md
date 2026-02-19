![Python](https://img.shields.io/badge/Python-3.11-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

# 🌿 SuperPixelAnnotator — Label Images by Just Clicking

Welcome! 👋  
This repository provides a superpixel-based semantic annotation tool to help you quickly create segmentation masks for mixed forage crop species.

Instead of labeling every pixel manually (which is extremely slow 😩), this tool divides images into small regions called superpixels. You simply click a region, choose a class, and the mask is saved.

If this tool helps your research, consider ⭐ starring the repository and citing it using the `CITATION.cff` file!

---

# 🧭 Versions — Which One Should You Use?

This repository contains three annotator versions.

## ✅ v2.1 — Recommended (Tiled + Two-Stage Workflow)

Use this if you are starting a new dataset or want the fastest workflow.

**What’s new in v2.1**
- Vegetation-first + texture-aware superpixels
- 2-stage workflow  
  Stage A: vegetation-only view (non-veg is black & not clickable)  
  Stage B: full image (veg + non-veg labelable)
- NEW: 3×3 tiled annotation
  - Annotate one enlarged tile at a time
  - Overview panel shows full image with 3×3 grid + active tile highlight
  - Progress auto-saves tile-by-tile (mask + tile index)

Run it with:

```bash
python superpixel_annotator_v2.1.py
```

---

## 🌱 v2.0 — Two-Stage Workflow (No tiling)

Run it with:

```bash
python superpixel_annotator_v2.0.py
```

---

## 🧩 v1.0 — Classic Annotator (Kept for Reproducibility)

Run it with:

```bash
python superpixel_annotator_v1.0.py
```

---

# ⚡ Quick Start

### 1️⃣ Clone the repo

```bash
git clone https://github.com/jasanmolsingh/SuperPixelAnnotator.git
cd SuperPixelAnnotator
```

### 2️⃣ Install requirements

```bash
pip install -r requirements.txt
```

### 3️⃣ Run (recommended)

```bash
python superpixel_annotator_v2.1.py
```

---

# 🐍 Python Requirement

Use **Python 3.11.9**

Check:

```bash
python --version
```

---

# ⚠️ Install tkinter (Popup Dependency)

### Windows  
Usually included with Python

### Ubuntu / Debian

```bash
sudo apt-get install python3-tk
```

### Fedora

```bash
sudo dnf install python3-tkinter
```

### macOS (Homebrew Python)

```bash
brew install tcl-tk
```

---

# 📁 Dataset Setup (VERY IMPORTANT)

This repository is code-only. You must place your dataset locally.

Create this structure:

```text
SuperPixelAnnotator/
└── dataset/
    ├── images/
    │   └── train/
    │       ├── image1.jpg
    │       ├── image2.png
    │       └── ...
    └── masks/
        └── train/
            ├── superpixels_labels/
            ├── superpixels_labels_v2/
            └── superpixels_labels_v2o1_tiles/
```

Create folders quickly:

```bash
mkdir -p dataset/images/train
mkdir -p dataset/masks/train/superpixels_labels
mkdir -p dataset/masks/train/superpixels_labels_v2
mkdir -p dataset/masks/train/superpixels_labels_v2o1_tiles
```

Copy your training images into:

```text
dataset/images/train/
```

Leave the mask folders empty — the tool fills them automatically.

---

# 🧠 What Happens When You Run the Tool?

The script will:

- Read images from `dataset/images/train`
- Generate superpixels automatically
- Load existing masks if present
- Resume progress if you stopped earlier
- Display a color legend
- Let you label by clicking

Unlabeled pixels are saved as **255 (IGNORE)**.

---

# 🏷️ Classes

| ID | Class |
|----|-------|
| 0  | Background |
| 1  | Soil |
| 2  | Alfalfa |
| 3  | White Clover |
| 4  | Tall Fescue |
| 5  | Weed |
| 6  | Dead Crop |

---

# 🖱️ Controls

## Mouse

- Left Click → label superpixel  
- Right Click → erase label  

## Keyboard (v2.1)

| Key | Action |
|-----|--------|
| S | Save |
| U | Undo |
| R | Save + reload |
| [ | Previous tile |
| ] | Next tile |
| Q / N / D / Esc | Close |

## Keyboard (v1.0 / v2.0)

| Key | Action |
|-----|--------|
| S | Save |
| U | Undo |
| R | Save + reload |
| Q / N / D | Close |

---

# ✅ After Closing an Image

A popup will ask:

- Refresh current image  
- Skip  
- Stop (resume later)  
- Done  
- Switch to full stage (only in vegetation mode)

Progress is tracked automatically inside:

```text
dataset/masks/train/
```

---

# 🌱 Two-Stage Workflow (v2.x)

**Stage A — Vegetation Only**  
Non-vegetation is black and not clickable.

**Stage B — Full Image**  
Label soil, background, dead crop, remaining regions.

The tool remembers your stage automatically.

---

# 🧩 Tiled Annotation (v2.1)

- Large panel → active tile  
- Small panel → full image + grid  
- Tile position is saved automatically  

---

# 💾 Output

```text
IMG_001.jpg → IMG_001.png
```

v1:

```text
dataset/masks/train/superpixels_labels/
```

v2:

```text
dataset/masks/train/superpixels_labels_v2/
```

v2.1:

```text
dataset/masks/train/superpixels_labels_v2o1_tiles/
```

---

# 🆘 Common Problems

Popup not appearing → install tkinter  
Could not read image → check `dataset/images/train`  
Clicking does nothing → you are in vegetation stage and clicked non-veg  

---

# 🙌 Acknowledgement

The research work and data collection for this project was conducted in the **KAMS Lab**  
Department of Agricultural Sciences, Clemson University  

https://bulent931.wixsite.com/bulent/kams-lab

---

# 👤 Author

**Jasanmol Singh, M.Sc.**  
Ph.D. Student | Clemson University  

Email: jasanms@clemson.edu  
Website: https://sites.google.com/view/jasanmolsingh/about  

⭐ If this tool helps your research, please star the repository and cite it!
