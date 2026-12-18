#!/bin/bash
echo "Bumping version..."
python3 version.py ${1:-patch}
echo "New version: $(cat VERSION)"
echo "Remember to update CHANGELOG.md if needed."
