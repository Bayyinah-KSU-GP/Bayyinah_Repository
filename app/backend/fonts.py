"""Reference fonts required by the v18 extraction.

The extraction restores Arabic glyphs by matching them against the original fonts. These are standard
Windows fonts; they are copied locally into reference_fonts/ and are not committed (license).

    python fonts.py        copy the fonts from the Windows fonts folder and report what is missing
"""

import os
import shutil
import sys
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent / "reference_fonts"
REQUIRED = [
    "arial.ttf", "arialbd.ttf", "majalla.ttf", "majallab.ttf", "segoeui.ttf",
    "segoeuib.ttf", "times.ttf", "timesbd.ttf", "trado.ttf",
]
SYSTEM_DIRS = [
    Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts",
]


def missing() -> list:
    return [name for name in REQUIRED if not (FONTS_DIR / name).exists()]


def copy_from_system() -> list:
    """Copies the missing fonts from the system fonts folders; returns the ones still missing."""
    FONTS_DIR.mkdir(exist_ok=True)
    for name in missing():
        for folder in SYSTEM_DIRS:
            for candidate in (folder / name, folder / name.upper()):
                if candidate.exists():
                    shutil.copyfile(candidate, FONTS_DIR / name)
                    break
            if (FONTS_DIR / name).exists():
                break
    return missing()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    still_missing = copy_from_system()
    print(f"fonts: {len(REQUIRED) - len(still_missing)}/{len(REQUIRED)}")
    if still_missing:
        print("missing:", ", ".join(still_missing))
        sys.exit(1)
