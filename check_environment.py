"""
Environment and Dependency Verification Script.

Checks whether the current Python runtime is Python 3.13 and verifies that all
required libraries can be imported cleanly, displaying their installed versions.
"""

import sys
import importlib

CORE_PACKAGES = [
    ("streamlit", "streamlit"),
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("scikit-learn", "sklearn"),
    ("matplotlib", "matplotlib"),
    ("seaborn", "seaborn"),
    ("plotly", "plotly"),
    ("joblib", "joblib"),
    ("nltk", "nltk"),
    ("imbalanced-learn", "imblearn"),
    ("fpdf2", "fpdf"),
    ("shap", "shap"),
    ("pytest", "pytest"),
]

OPTIONAL_PACKAGES = [
    ("xgboost", "xgboost"),
]


def check_python_version() -> bool:
    """Verify that Python 3.13 is being used."""
    major, minor, micro = sys.version_info.major, sys.version_info.minor, sys.version_info.micro
    version_str = f"{major}.{minor}.{micro}"
    print(f"Current Python Interpreter: {version_str} ({sys.executable})")

    if major == 3 and minor == 13:
        print("  [OK] Running on targeted Python 3.13 runtime.\n")
        return True
    elif major == 3 and minor == 14:
        print("  [WARNING] Detected Python 3.14. Please use Python 3.13 as requested.\n")
        return False
    else:
        print(f"  [NOTE] Target runtime is Python 3.13 (Current: {version_str}).\n")
        return True


def check_dependencies() -> bool:
    """Inspect and report on required packages."""
    print("=" * 65)
    print(" Verifying Core ML & Application Dependencies")
    print("=" * 65)

    all_passed = True
    installed_count = 0

    for display_name, module_name in CORE_PACKAGES:
        try:
            mod = importlib.import_module(module_name)
            version = getattr(mod, "__version__", "unknown")
            print(f"  [OK] {display_name:<20} | Version: {version}")
            installed_count += 1
        except ImportError:
            print(f"  [MISSING] {display_name:<16} | (Not installed)")
            all_passed = False

    print("-" * 65)
    print(" Optional Supplementary Engines:")
    for display_name, module_name in OPTIONAL_PACKAGES:
        try:
            mod = importlib.import_module(module_name)
            version = getattr(mod, "__version__", "unknown")
            print(f"  [OK] {display_name:<20} | Version: {version}")
        except ImportError:
            print(f"  [OPTIONAL] {display_name:<16} | (Not installed - champion GradientBoost active)")

    print("=" * 65)
    print(f" Summary: {installed_count}/{len(CORE_PACKAGES)} core packages installed.")
    print("=" * 65)

    if all_passed:
        print("\nAll core dependencies are successfully installed and ready for production!")
    else:
        print("\nSome core packages are missing. Please activate your virtual environment (.venv)")
        print("and run: python -m pip install -r requirements.txt")

    return all_passed


if __name__ == "__main__":
    check_python_version()
    success = check_dependencies()
    sys.exit(0 if success else 1)

