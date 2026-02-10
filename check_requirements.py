"""
Run once before using superpixel_annotator.py

Checks for required packages and installs missing ones.
Safe to re-run.
"""

import importlib
import subprocess
import sys
import platform



REQUIRED_PACKAGES = {
    "numpy": "numpy",
    "cv2": "opencv-python",
    "matplotlib": "matplotlib",
    "skimage": "scikit-image",
    "tqdm": "tqdm",
}

def print_compute_info():
    print("===== Compute / System Info =====")
    print(f"OS: {platform.system()} {platform.release()} ({platform.version()})")
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")

    # ---- Try PyTorch if installed (best way to detect CUDA/MPS cleanly) ----
    try:
        import torch
        print(f"PyTorch: {torch.__version__}")
        # CUDA
        if torch.cuda.is_available():
            idx = torch.cuda.current_device()
            name = torch.cuda.get_device_name(idx)
            cap = torch.cuda.get_device_capability(idx)
            print("Compute device selected: CUDA (NVIDIA GPU)")
            print(f"CUDA runtime version (torch): {torch.version.cuda}")
            print(f"GPU: {name}")
            print(f"Compute capability: {cap[0]}.{cap[1]}")
        # Apple Silicon Metal (MPS)
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            print("Compute device selected: MPS (Apple Metal GPU)")
            print("MPS is available via PyTorch backend.")
        else:
            print("Compute device selected: CPU (no CUDA/MPS detected via PyTorch)")

    except ImportError:
        print("PyTorch not installed -> cannot query CUDA/MPS via torch.")
        print("Compute device selected: CPU")

    # ---- CPU details ----
    try:
        import psutil
        print(f"CPU cores (logical): {psutil.cpu_count(logical=True)}")
        print(f"CPU cores (physical): {psutil.cpu_count(logical=False)}")
    except ImportError:
        print("psutil not installed -> skipping CPU core details.")

    # ---- NVIDIA details via nvidia-smi (only exists on CUDA machines) ----
    try:
        out = subprocess.check_output(["nvidia-smi"], stderr=subprocess.STDOUT, text=True)
        print("\n--- nvidia-smi ---")
        # Print just the first ~15 lines so it doesn't spam
        print("\n".join(out.splitlines()[:15]))
    except Exception:
        pass


def install(package):
    print(f"📦 Installing {package}...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])

def main():
    print("🔍 Checking requirements...\n")
    for module, pip_name in REQUIRED_PACKAGES.items():
        try:
            importlib.import_module(module)
            print(f"✅ {module} OK")
        except ImportError:
            print(f"❌ {module} missing")
            install(pip_name)

    print("\n✅ All requirements satisfied.")
    
    print_compute_info()

if __name__ == "__main__":
    main()
