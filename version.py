#!/usr/bin/env python3
"""Simple version bumper for TAPO Live Viewer."""
import re
from pathlib import Path

VERSION_FILE = Path(__file__).parent / "VERSION"

def get_version():
    if VERSION_FILE.exists():
        return VERSION_FILE.read_text().strip()
    return "1.20"

def bump_version(part="patch"):
    ver = get_version()
    parts = ver.split(".")
    if len(parts) == 2:
        major, minor = parts
        patch = "0"
    else:
        major, minor, patch = (parts + ["0"])[:3]
    if part == "major":
        major = str(int(major) + 1)
        minor = "0"
        patch = "0"
    elif part == "minor":
        minor = str(int(minor) + 1)
        patch = "0"
    else:
        patch = str(int(patch) + 1)
    new = f"{major}.{minor}" if patch == "0" else f"{major}.{minor}.{patch}"
    # Keep two-part style like 1.21 if patch is 0, else three
    if patch == "0":
        new = f"{major}.{minor}"
    else:
        new = f"{major}.{minor}.{patch}"
    VERSION_FILE.write_text(new + "\n")
    return new

if __name__ == "__main__":
    import sys
    part = sys.argv[1] if len(sys.argv) > 1 else "patch"
    print(bump_version(part))
