import cv2
import numpy as np

mask = cv2.imread("dataset_mixture/masks/train/superpixels_labels/2025_0617_082336_864.png", cv2.IMREAD_GRAYSCALE)
print(np.unique(mask))
