"""Read a Git repository of Python code and write the map the web page and impact.js use.

Usage: python analyze.py path/to/repo docs/map.json [--name "Flask"] [--hold-out 100]

It uses three things, no AI model needed:
  1. which files changed together in past commits,
  2. which files import which,
  3. the words in commit messages, function names and class names of each file.
--hold-out N leaves the newest N usable commits out of the map and saves them as test cases.
"""
import argparse
import ast
import json
import math
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

STOP = set("""a an and are as at be but by can do does for from has have if in into is it its merge pull request branch main
not of on or pr so that the then this to use used uses using was when will with make makes made fix fixes fixed add adds added remove removed
update updated change changed changes self test tests testing def class return none true false issue version bump release py""".split())
MAX_FILES = 15  # commits that touch more files are clean-ups and say little about impact


def tokens(text):
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    found = (w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w
             for w in re.findall(r"[a-z][a-z0-9]+", text.lower().replace("_", " ")))
    return [w for w in found if len(w) > 2 and w not in STOP]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout.decode("utf-8", "replace")


def commits(repo, files):
    """[(short id, message, [files that still exist])], newest first. Follows no merges and no renames."""
    out = []
    for block in git(repo, "log", "--no-merges", "--name-only", "--format=%x01%h%x02%B%x02").split("\x01")[1:]:
        cid, message, names = block.split("\x02")
        # names and addresses of co-authors say nothing about the code, and are nobody's business
        message = re.sub(r"(?im)^\s*[\w-]+-by:.*$|\S+@\S+", "", message)
        touched = [n for n in names.split("\n") if n in files]
        if 1 <= len(touched) <= MAX_FILES:
            out.append((cid, message.strip(), touched))
    return out


def modules(files):
    """{dotted module name: file}, with and without a leading src folder."""
    names = {}
    for f in files:
        parts = list(PurePosixPath(f).with_suffix("").parts)
        if parts[0] == "src":
            parts = parts[1:]
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            names[".".join(parts)] = f
    return names


def imports(source, me, names):
    found = set()
    here = next((m for m, f in names.items() if f == me), "")
    package = here if me.endswith("__init__.py") else here.rpartition(".")[0]
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            wanted = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                up = package.split(".")[:len(package.split(".")) - node.level + 1]
                base = ".".join(up + ([base] if base else []))
            wanted = [f"{base}.{a.name}" for a in node.names] + [base]
        else:
            continue
        for w in wanted:
            if w in names:
                found.add(names[w])
    return found - {me}


def build(repo, name, hold_out=0):
    files = {f for f in git(repo, "ls-files", "*.py").split("\n") if f and "/_vendor/" not in f}
    names, history = modules(files), commits(repo, files)
    held, used = history[:hold_out], history[hold_out:]

    words, count, pairs = defaultdict(Counter), Counter(), Counter()
    for _, message, touched in used:
        for f in touched:
            count[f] += 1
            words[f].update(set(tokens(message)))
        pairs.update((a, b) for a in touched for b in touched if a < b)

    edges, about = [], {}
    for f in sorted(files):
        source = (Path(repo) / f).read_text(encoding="utf-8")
        edges += [(f, g) for g in sorted(imports(source, f, names))]
        tree = ast.parse(source)
        parts = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        about[f] = [p for p in parts if not p.startswith("_") and not p.startswith("test_")][:12]
        for w in tokens(" ".join(parts)):
            words[f][w] += 1
        for w in tokens(f):
            words[f][w] += 6  # a file name says a lot

    seen = Counter(w for c in words.values() for w in c)
    idf = {w: math.log((1 + len(files)) / (1 + n)) + 1 for w, n in seen.items()}
    vectors = {}
    for f, c in words.items():
        v = {w: (1 + math.log(n)) * idf[w] for w, n in c.items()}
        size = math.sqrt(sum(x * x for x in v.values())) or 1
        vectors[f] = {w: round(x / size, 4) for w, x in sorted(v.items(), key=lambda p: -p[1])[:160]}

    order = sorted(files)
    at = {f: i for i, f in enumerate(order)}
    return {
        "name": name, "commits": len(used),
        "files": [{"path": f, "commits": count[f], "parts": about[f], "words": vectors.get(f, {})} for f in order],
        "idf": {w: round(x, 3) for w, x in idf.items()},
        "imports": [[at[a], at[b]] for a, b in edges],
        "together": [[at[a], at[b], n] for (a, b), n in sorted(pairs.items()) if n > 1],
        "tests": [{"id": c, "message": m.split("\n")[0], "files": [at[f] for f in t]} for c, m, t in held],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo")
    p.add_argument("out")
    p.add_argument("--name")
    p.add_argument("--hold-out", type=int, default=0)
    a = p.parse_args()
    result = build(a.repo, a.name or Path(a.repo).resolve().name, a.hold_out)
    Path(a.out).write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    print(f"{a.out}: {len(result['files'])} files, {result['commits']} commits, {len(result['imports'])} imports, "
          f"{len(result['together'])} pairs that changed together")
