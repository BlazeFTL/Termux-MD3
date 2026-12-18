#!/usr/bin/env python3
"""Generate release notes from git history since the previous v* tag."""
import argparse
import hashlib
import re
import subprocess


def git(*args):
    return subprocess.run(["git"] + list(args), capture_output=True, text=True).stdout.strip()


ap = argparse.ArgumentParser()
ap.add_argument("--version", required=True)
ap.add_argument("--repo", default="")
ap.add_argument("--abi", default="")
ap.add_argument("--optimized", default="")
ap.add_argument("--apk", nargs="*", default=[])
ap.add_argument("--cert", default="")
a = ap.parse_args()

tag = "v" + a.version
tags = [t for t in git("tag", "--list", "v*", "--sort=-v:refname").splitlines() if t and t != tag]
prev = tags[0] if tags else ""
rng = (prev + "..HEAD") if prev else "HEAD"
log = git("log", rng, "--no-merges", "--pretty=format:%s|%h", "-n", "200").splitlines()

groups = [
    ("New", ("feat", "add", "new")),
    ("Improved", ("ui", "style", "perf", "improve", "refactor")),
    ("Fixed", ("fix", "bug", "hotfix")),
]
buckets = {"New": [], "Improved": [], "Fixed": [], "Other": []}
for line in log:
    if "|" not in line:
        continue
    subject, sha = line.rsplit("|", 1)
    if subject.startswith("chore: bump version") or "[skip ci]" in subject:
        continue
    m = re.match(r"^(\w+)(?:\([^)]*\))?!?:\s*(.+)$", subject)
    key, text = (m.group(1).lower(), m.group(2)) if m else ("", subject)
    text = text[0].upper() + text[1:] if text else text
    placed = False
    for title, keys in groups:
        if key in keys:
            buckets[title].append("- %s (`%s`)" % (text, sha))
            placed = True
            break
    if not placed:
        buckets["Other"].append("- %s (`%s`)" % (text, sha))

out = ["## Termux MD3 v%s" % a.version, ""]
for title in ("New", "Improved", "Fixed", "Other"):
    if buckets[title]:
        out += ["### " + title] + buckets[title] + [""]
if not any(buckets.values()):
    out += ["No code changes since the previous release.", ""]

out += ["### Build"]
out.append("- Package: `com.termux` (signed with the Termux MD3 key; uninstall other Termux builds first)")
if a.abi:
    out.append("- ABI: `%s`" % a.abi)
if a.optimized:
    out.append("- Optimized (R8, resource shrink, PNG crush): %s" % ("yes" if a.optimized == "1" else "no"))
for apk in a.apk:
    h = hashlib.sha256(open(apk, "rb").read()).hexdigest()
    out.append("- `%s` SHA-256: `%s`" % (apk.split("/")[-1], h))
if a.cert:
    out.append("- Signing cert SHA-256: `%s`" % a.cert)
out.append("")
if prev and a.repo:
    out.append("**Full changelog:** https://github.com/%s/compare/%s...%s" % (a.repo, prev, tag))
print("\n".join(out))
