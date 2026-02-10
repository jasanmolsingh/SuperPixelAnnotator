![Python](https://img.shields.io/badge/Python-3.11-blue.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

# 🌿 SuperPixelAnnotator — Label your images by just clicking

Welcome! 👋
This repository contains a **superpixel-based semantic annotation tool** designed to help you quickly create **segmentation masks** for mixed forage crop species.

Instead of labeling every pixel manually (which is extremely slow 😩), this tool divides images into small regions called **superpixels**. You simply click a region and assign a class — fast, efficient, and practical for building deep learning datasets.

This guide explains **everything you need**, even if you are using a tool like this for the first time.

---

# ⚡ Quick Start

* git clone https://github.com/jasanmolsingh/SuperPixelAnnotator.git

* cd SuperPixelAnnotator

* pip install -r requirements.txt

* python superpixel_annotator_v3.py

---

# 🎯 What This Tool Does

👉 You give the tool a folder of images.
👉 It opens them one by one.
👉 Each image is automatically split into hundreds of small regions.
👉 You click a region → choose a label → the tool saves a mask.

Each pixel in the saved mask contains a **class ID**.

Example:

```
Original Image → IMG_001.jpg
Generated Mask → IMG_001.png
```

The mask is a **grayscale PNG**, where:

* Each pixel value = class ID
* Unlabeled pixels = **255** (IGNORE)

---

# 🏷️ Available Classes

| ID | Class        |
| -: | ------------ |
|  0 | Background   |
|  1 | Soil         |
|  2 | Alfalfa      |
|  3 | White Clover |
|  4 | Tall Fescue  |
|  5 | Weed         |
|  6 | Dead Crop    |

---

# ✅ BEFORE YOU START

## ✔️ Requirement 1 — Python Version

Use:

```
Python 3.11.9
```

Check your version:

```bash
python --version
```

If you see `Python 3.11.x` → you're good 👍

---

# 🚀 FULL INSTALLATION (STEP-BY-STEP)

## Step 1 — Download the Repository

Open a terminal and run:

```bash
git clone https://github.com/jasanmolsingh/SuperPixelAnnotator.git
cd SuperPixelAnnotator
```

Now you are inside the project folder.

---

## Step 2 — Install Python Libraries

Run:

```bash
pip install -r requirements.txt
```

This installs:

* opencv-python → image reading/writing
* numpy → fast array operations
* matplotlib → display images + detect clicks
* scikit-image → generates superpixels

⚠️ One more dependency is required: **tkinter** (used for popup label selection).

---

# 🖥️ Install tkinter (IMPORTANT)

Many users skip this and the tool won’t open popups without it.

---

## 🪟 Windows

Good news — tkinter usually comes bundled with Python ✅
No extra steps needed.

---

## 🐧 Linux

Install tkinter using your package manager.

### Ubuntu / Debian

```bash
sudo apt-get update
sudo apt-get install python3-tk
```

### Fedora

```bash
sudo dnf install python3-tkinter
```

### Arch

```bash
sudo pacman -S tk
```

---

## 🍎 macOS

If you installed Python from **python.org**, tkinter typically works out of the box ✅

If using Homebrew Python, install Tcl/Tk:

```bash
brew install tcl-tk
```

If tkinter still fails, the easiest solution is installing Python directly from python.org.

---

# 📁 VERY IMPORTANT — Dataset Setup

This repository is intentionally **code-only**.
Your dataset must be placed locally.

Inside the repository folder, create this EXACT structure:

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
            └── superpixels_labels/
```

### ✅ How to set this up quickly

Inside the repo folder:

```bash
mkdir -p dataset/images/train
mkdir -p dataset/masks/train/superpixels_labels
```

Now copy your training images into:

```
dataset/images/train/
```

⚠️ Leave the `superpixels_labels` folder empty — the tool fills it automatically.

---

# ▶️ HOW TO RUN THE TOOL

From inside the repo folder:

```bash
python superpixel_annotator_v3.py
```

That’s it — the annotator window will open 🎉

---

# 🖼️ What Happens When You Run It

The script will:

1️⃣ Read images from:

```
dataset/images/train
```

2️⃣ Generate superpixels automatically.

3️⃣ Check if a mask already exists:

```
dataset/masks/train/superpixels_labels/<image>.png
```

* If YES → it loads your previous progress
* If NO → it creates a blank mask

4️⃣ Show the image with a color legend.

Now you can start labeling.

---

# 🕹️ HOW TO LABEL (Controls)

## 🖱️ Mouse Controls

### ✅ Left Click

* Click any region.
* A popup appears.
* Choose a class.
* The entire superpixel gets labeled.

### ✅ Right Click

Erases the label for that region.

(sets pixel values back to **255 / IGNORE**)

---

## ⌨️ Keyboard Shortcuts

| Key           | What it does                |
| ------------- | --------------------------- |
| **S**         | 💾 Save mask immediately    |
| **U**         | ↩️ Undo last action         |
| **R**         | 💾 Save + reload SAME image |
| **Q / N / D** | Close the image             |

⚠️ The display does NOT auto-refresh after each click (to prevent lag).
Press **R** if you want a clean refreshed view.

---

# ✅ After You Close an Image

A popup will ask what you want to do next.

### 🔁 Refresh current image

Reopens the same image with saved progress.

Great when:

* you want a cleaner view
* undo stack should reset

---

### ⏭️ Skip this image

The tool writes the filename into:

```
skipped_log_superpixels.txt
```

You will NOT see this image again.

---

### 🛑 Stop now (save & resume later)

Safely saves progress and exits.

Next time you run the script — it resumes automatically 👍

---

### ✅ Save & Mark Done

Adds the image name to:

```
processed_log_superpixels.txt
```

That image is considered finished and won't reopen.

---

# 🧾 How Resume Works (Very Useful Feature)

Two log files track progress:

### ✔️ Completed Images

```
dataset/masks/train/processed_log_superpixels.txt
```

### ✔️ Skipped Images

```
dataset/masks/train/skipped_log_superpixels.txt
```

You can stop anytime without losing work.

---

# 🧠 Important Things To Know

✅ Unlabeled pixels = **255**
✅ Masks are grayscale PNG files
✅ Each pixel stores a class ID
✅ Existing masks automatically reload
✅ Dataset is intentionally NOT stored in this repo

---

# 🆘 Common Problems (Quick Fixes)

## ❌ Popup not appearing

👉 tkinter is probably missing → install it.

---

## ❌ "Could not read image"

Check:

```
dataset/images/train/
```

Also verify extensions:

```
.jpg  .jpeg  .png
```

---

## ❌ Nothing happens when clicking

Make sure you clicked INSIDE the image window.

Sometimes popups appear behind other windows — check your taskbar.

---


## 🙌 Acknowledgement

The research work and data collection for this project was conducted in the KAMS Lab (Dept. of Agricultural Sciences, Clemson University). 

KAMS Lab (https://bulent931.wixsite.com/bulent/kams-lab)

---


## 👤 Author
Jasanmol Singh, M.Sc.

Ph.D. Student | Clemson University, Clemson, SC, USA

[Email](jasanms@clemson.edu) | [Personal Website](https://sites.google.com/view/jasanmolsingh/about)

---



If this tool helps your research, consider ⭐ starring the repository!
