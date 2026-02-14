![Python](https://img.shields.io/badge/Python-3.11-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

# 🌿 SuperPixelAnnotator - Label Images by Just Clicking

Welcome! 👋  
This repository provides a **superpixel-based semantic annotation tool** to help you quickly create segmentation masks for mixed forage crop species.

Instead of labeling every pixel manually (which is extremely slow 😩), this tool divides images into small regions called **superpixels**. You simply click a region, choose a class, and the mask is saved automatically.

Even if you have never used an annotation tool before — this guide will walk you through everything step-by-step.

If this tool helps your research, consider ⭐ starring the repository and citing it using the `CITATION.cff` file!

---

# 🆕 Two Versions — Which One Should You Use?

This repository contains **two annotator versions**.

## 🌱 v2.0 — Recommended for All New Annotations

Use this if you are starting a new dataset.

**Why?**

- ✅ Generates smarter superpixels designed for vegetation  
- ✅ Separates plant regions more effectively  
- ✅ Uses a **2-stage workflow** to make labeling easier  
- ✅ Reduces mistakes when labeling soil vs vegetation  

Run it with:

```
python superpixel_annotator_v2.0.py
```

---

## 🧩 v1.0 — Classic Annotator (Kept for Reproducibility)

This is the original version of the tool.

Use it only if:

- You need to reproduce older experiments  
- You already started labeling with v1  

Run it with:

```
python superpixel_annotator_v1.0.py
```

No setup changes are required between versions — both run almost the same way 👍

---

# ⚡ Quick Start (Takes ~2 Minutes)

### 1️⃣ Download the Repository

```
git clone https://github.com/jasanmolsingh/SuperPixelAnnotator.git
cd SuperPixelAnnotator
```

### 2️⃣ Install Required Libraries

```
pip install -r requirements.txt
```

### 3️⃣ Run the Annotator (Recommended)

```
python superpixel_annotator_v2.0.py
```

That’s it — the labeling window should open 🎉

---

# 🐍 Python Requirement

Use **Python 3.11.9**

Check your version:

```
python --version
```

If you see Python 3.11.x → you're good 👍

---

# ⚠️ IMPORTANT — Install tkinter (Popup Dependency)

The class selection window uses **tkinter**.

### 🪟 Windows  
Usually comes bundled with Python ✅

### 🐧 Linux (Ubuntu/Debian)

```
sudo apt-get update
sudo apt-get install python3-tk
```

### 🐧 Fedora

```
sudo dnf install python3-tkinter
```

### 🍎 macOS

If using Homebrew Python:

```
brew install tcl-tk
```

If tkinter fails, installing Python from python.org typically fixes it.

---

# 📁 Dataset Setup (VERY IMPORTANT)

This repository is intentionally **code-only**.  
You must place your dataset locally.

Create this structure:

```
SuperPixelAnnotator/
└── dataset/
    ├── images/
    │   └── train/
    │       ├── image1.jpg
    │       ├── image2.png
    │       └── ...
    └── masks/
        └── train/
            ├── superpixels_labels/        ← v1 output
            └── superpixels_labels_v2/     ← v2 output
```

Create folders quickly:

```
mkdir -p dataset/images/train
mkdir -p dataset/masks/train/superpixels_labels
mkdir -p dataset/masks/train/superpixels_labels_v2
```

Now copy your training images into:

```
dataset/images/train/
```

Leave the mask folders empty — the tool fills them automatically ✅

---

# 🧠 What Happens When You Run the Tool?

The script will:

- ✅ Read images from `dataset/images/train`  
- ✅ Generate superpixels automatically  
- ✅ Load existing masks if present  
- ✅ Resume progress if you stopped earlier  
- ✅ Display a color legend  
- ✅ Let you label by clicking  

Each pixel in the saved mask stores a **class ID**.

Example:

Original Image → `IMG_001.jpg`  
Generated Mask → `IMG_001.png`  

Unlabeled pixels are saved as **255 (IGNORE)**.

---

# 🏷️ Available Classes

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

# 🖱️ How To Label (Controls)

## Mouse

- **Left Click** → choose class → labels the entire superpixel  
- **Right Click** → erase label (sets pixels back to 255)

## Keyboard

| Key | Action |
|-----|--------|
| S | 💾 Save mask |
| U | ↩️ Undo |
| R | 💾 Save + reload SAME image |
| Q / N / D | Close the image |

⚠️ The display does NOT auto-refresh after each click (to prevent lag).  
Press **R** whenever you want a clean refreshed view.

---

# ✅ After You Close an Image

A popup will ask what you want to do next:

- 🔄 Refresh current image — reload with saved progress  
- ⏭️ Skip — image will not appear again  
- 🛑 Stop — safely exit and resume later  
- ✅ Done — mark image as completed  

Progress is tracked automatically using log files inside `dataset/masks/train/`.

You can stop anytime without losing work 👍

---

# 🌱 What Makes v2 Better? (Simple Explanation)

v1 labels everything at once.

v2 guides you through labeling in a smarter way.

### Stage A — Vegetation Only 🌿
- Non-vegetation areas appear black  
- They are NOT clickable  
- You focus only on plants  

### Stage B — Full Image 🖼️
After finishing plants, switch to full mode.

Now you can label:
- Soil  
- Background  
- Dead crop  
- Remaining regions  

v2 remembers your stage automatically — so you can stop and resume anytime.

---

# 💾 Output Files

Each labeled image creates a grayscale PNG mask with the same name.

Example:  
`IMG_001.jpg` → `IMG_001.png`

v1 saves masks to:

```
dataset/masks/train/superpixels_labels/
```

v2 saves masks to:

```
dataset/masks/train/superpixels_labels_v2/
```

---

# 🆘 Common Problems

### Popup not appearing  
👉 tkinter is likely missing — install it.

### "Could not read image"  
Check that images exist in `dataset/images/train`  
Supported formats: `.jpg`, `.jpeg`, `.png`

### Clicking does nothing in v2  
You are probably clicking a black region — those are non-vegetation areas during Stage A.

Switch to full mode when ready.

---

# 🙌 Acknowledgement

The research work and data collection for this project was conducted in the **KAMS Lab**  
Department of Agricultural Sciences, Clemson University  

KAMS Lab:  
https://bulent931.wixsite.com/bulent/kams-lab

---

# 👤 Author

**Jasanmol Singh, M.Sc.**  
Ph.D. Student | Clemson University, Clemson, SC, USA  

Email: jasanms@clemson.edu  
Website: https://sites.google.com/view/jasanmolsingh/about  

---

⭐ If this tool helps your research, please star the repository and cite it!
