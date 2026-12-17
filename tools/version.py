#!/usr/bin/env python3
"""Read/bump version.txt (1.0.0 -> ... -> 1.0.9 -> 1.1.0 -> ... -> 1.9.9 -> 2.0.0) and export it for GitHub Actions."""
import os
import sys

bump = len(sys.argv) > 1 and sys.argv[1].strip().lower() == "true"
major, minor, patch = (int(x) for x in open("version.txt").read().strip().lstrip("vV").split("."))

if bump:
    patch += 1
    if patch > 9:
        patch = 0
        minor += 1
    if minor > 9:
        minor = 0
        major += 1
    with open("version.txt", "w") as f:
        f.write("%d.%d.%d\n" % (major, minor, patch))

name = "%d.%d.%d" % (major, minor, patch)
code = major * 10000 + minor * 100 + patch
print("version %s (code %d)%s" % (name, code, " [bumped]" if bump else ""))
out = os.environ.get("GITHUB_OUTPUT")
if out:
    with open(out, "a") as f:
        f.write("name=%s\ncode=%d\n" % (name, code))
