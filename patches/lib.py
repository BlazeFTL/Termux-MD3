import os
import re
import shutil
import sys

ROOT = os.path.abspath(os.environ.get("TERMUX_ROOT", os.getcwd()))
FILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "files")


def path(rel):
    return os.path.join(ROOT, rel)


def read(rel):
    with open(path(rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, text):
    full = path(rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def die(msg):
    print("PATCH ERROR: " + msg, file=sys.stderr)
    sys.exit(1)


def sub(rel, old, new, count=1):
    """Replace exact text. Idempotent: skips if `new` already present and `old` absent."""
    s = read(rel)
    if new in s:
        print("  skip (applied): " + rel)
        return
    if old not in s:
        die("anchor not found in %s:\n%s" % (rel, old[:200]))
    if count == 0:
        s = s.replace(old, new)
    else:
        s = s.replace(old, new, count)
    write(rel, s)
    print("  patched: " + rel)


def rsub(rel, pattern, repl, flags=0, count=1, must=True):
    s = read(rel)
    new, n = re.subn(pattern, repl, s, count=0 if count == 0 else count, flags=flags)
    if n == 0:
        if must and repl not in s:
            die("regex not found in %s: %s" % (rel, pattern[:200]))
        print("  skip (applied/none): " + rel)
        return
    write(rel, new)
    print("  patched: " + rel)


def insert_after(rel, anchor, text):
    s = read(rel)
    if text in s:
        print("  skip (applied): " + rel)
        return
    i = s.find(anchor)
    if i < 0:
        die("anchor not found in %s:\n%s" % (rel, anchor[:200]))
    i += len(anchor)
    write(rel, s[:i] + text + s[i:])
    print("  patched: " + rel)


def insert_before(rel, anchor, text):
    s = read(rel)
    if text in s:
        print("  skip (applied): " + rel)
        return
    i = s.find(anchor)
    if i < 0:
        die("anchor not found in %s:\n%s" % (rel, anchor[:200]))
    write(rel, s[:i] + text + s[i:])
    print("  patched: " + rel)


def copy_files():
    """Copy everything under patches/files into the repo root, same relative paths."""
    n = 0
    for base, _, names in os.walk(FILES):
        for name in names:
            src = os.path.join(base, name)
            rel = os.path.relpath(src, FILES)
            dst = path(rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            n += 1
    print("  copied %d new files" % n)


def env(name, default):
    v = os.environ.get(name)
    return v if v not in (None, "") else default
