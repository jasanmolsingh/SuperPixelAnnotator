# 🌿 SuperPixelAnnotator

A **superpixel-based semantic annotation tool** for **mixed forage crop species** using **SLIC superpixels** + a fast click-to-label workflow.

✅ This version includes **Dead Crop** label.

---

## ✨ Features
- 🧩 **SLIC superpixels** for quick region labeling
- 🖱️ **Left click** → select a class and label a superpixel
- 🧽 **Right click** → erase label (set to IGNORE / 255)
- ↩️ Undo support
- 💾 Save masks anytime
- 🔁 Refresh same image quickly
- 🧾 Keeps track of **done** and **skipped** images using log files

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

---

## 🧰 Requirements
- Python **3.11.9**
- Dependencies in `requirements.txt`
- ✅ `tkinter` required (GUI)

---

## ⚙️ Installation

### 1) Clone the repository
```bash
git clone https://github.com/jasanmolsingh/SuperPixelAnnotator.git
cd SuperPixelAnnotator
