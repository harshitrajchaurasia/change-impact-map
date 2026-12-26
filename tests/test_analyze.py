import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from analyze import build, tokens  # noqa: E402


def make_repo(root):
    def git(*a):
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", *a], check=True, capture_output=True)

    def commit(message, **files):
        for name, text in files.items():
            path = root / "src/shop" / f"{name}.py"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        git("add", "-A")
        git("commit", "-qm", message)

    git("init", "-q")
    commit("Start", __init__="", cart="def total(): pass\n", tax="def rate(): pass\n", pay="from .cart import total\nfrom . import tax\n")
    commit("Round the cart price\n\nCo-authored-by: Zelda <zelda@example.com>", cart="def total(): return 1\n", tax="def rate(): return 1\n")
    commit("Newest: currency", cart="def total(): return 2\n")


def test_map(tmp_path):
    make_repo(tmp_path)
    m = build(tmp_path, "shop", hold_out=1)
    paths = [f["path"].rpartition("/")[2] for f in m["files"]]
    pairs = {(paths[a], paths[b]) for a, b in m["imports"]}
    assert ("pay.py", "cart.py") in pairs and ("pay.py", "tax.py") in pairs
    assert ["cart.py", "tax.py", 2] in [[paths[a], paths[b], n] for a, b, n in m["together"]]
    assert m["commits"] == 2 and m["tests"][0]["message"] == "Newest: currency"
    assert "zelda" not in m["idf"], "co-authors must stay out of the map"
    assert "currency" not in m["idf"], "held-out commits must not leak into the map"


def test_tokens_split_names():
    assert tokens("SessionCookies get_session") == ["session", "cookie", "get", "session"]
