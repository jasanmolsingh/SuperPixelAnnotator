# SuperPixelAnnotator

A lightweight **superpixel-based semantic annotation tool** for mixed forage crop species imagery.
It uses **SLIC superpixels** and an interactive UI (Matplotlib + Tkinter) to label superpixels quickly and save pixel masks.

## Features
- SLIC superpixel segmentation (skimage)
- Left-click to assign a class to a superpixel (popup menu)
- Right-click to erase a superpixel label (set to IGNORE=255)
- Undo support
- Save masks to disk
- Progress stats: labeled superpixels vs total
- Labels include: Background, Soil, Alfalfa, White Clover, Tall Fescue, Weed, **Dead Crop**

## Label Map
| ID | Class |
|---:|------|
| 0 | Background |
| 1 | Soil |
| 2 | Alfalfa |
| 3 | White Clover |
| 4 | Tall Fescue |
| 5 | Weed |
| 6 | Dead Crop |
| 255 | Ignore (unlabeled) |

## Repository Structure (expected)
This script expects the following relative paths:

dataset_mixture/
├─ images/
│ └─ train/
│ ├─ image1.jpg
│ ├─ image2.jpg
│ └─ ...
└─ masks/
└─ train/
└─ superpixels_labels/
├─ image1.png
├─ image2.png
└─ ...
