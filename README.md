# 🌿 SuperPixelAnnotator (Mixed Forage Crop Semantic Labeling)

A simple **superpixel-based semantic annotation tool** for **mixed forage crop species** using **SLIC superpixels** + a fast click-to-label workflow.

✅ Includes label support for **Dead Crop** + multiple forage species.

---

## ✨ Features
- 🧩 **SLIC superpixels** for fast region labeling
- 🖱️ **Left click** → choose a class to assign to a superpixel
- 🧽 **Right click** → erase label (set to IGNORE / 255)
- ↩️ **Undo** support
- 💾 Save masks anytime
- 🔁 Refresh same image quickly (hotkey)
- 🧾 Tracks completed and skipped images using logs

---

## 🏷️ Classes (Label Map)

| ID | Class |
|---:|------|
| 0 | Background |
| 1 | Soil |
| 2 | Alfalfa |
| 3 | White Clover |
| 4 | Tall Fescue |
| 5 | Weed |
| 6 | Dead Crop |

Each class is also visualized with a mask color overlay 🎨.

---

## 📦 Requirements
- Python **3.11.9**
- Packages:
  - opencv-python
  - numpy
  - matplotlib
  - scikit-image

✅ `tkinter` is required (usually bundled with Python on Windows/macOS).

---

## ⚙️ Installation

```bash
git clone https://github.com/jasanmolsingh/SuperPixelAnnotator.git
cd SuperPixelAnnotator
pip install -r requirements.txt
