"""Used by `ravan init`, `ravan agents` and `ravan login`: which AI researchers are installed and signed in?

With --login, offers to start each installed-but-signed-out tool's OWN sign-in command in this window (it opens
the provider's sign-in page in your browser). RAVAN never sees your password or tokens.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.providers import PROVIDERS  # noqa: E402

HINTS = {"codex": "install the Codex app, or: npm install -g @openai/codex",
         "claude": "irm https://claude.ai/install.ps1 | iex",
         "antigravity": "optional (not used for searches yet); install Antigravity"}


def report():
    rows = []
    for p in PROVIDERS.values():
        info = p.check_availability()
        if not info["installed"]:
            state = "not installed. " + HINTS.get(p.id, "")
        elif info["authenticated"] is True:
            state = f"signed in ({info['executable']})"
        elif info["authenticated"] is False:
            state = "installed but NOT signed in"
        else:
            state = f"installed; RAVAN can't check its sign-in ({info['executable']})"
        mark = "ok" if info["authenticated"] is True else ("--" if not info["installed"] else "!!")
        print(f"  [{mark}] {p.name}: {state}")
        rows.append((p, info))
    return rows


def login(rows, ask=True):
    todo = [(p, i) for p, i in rows if i["installed"] and i["authenticated"] is False]
    if not todo:
        return
    for p, _ in todo:
        if ask and input(f"\n  Sign in to {p.name} now? It opens their sign-in page in your browser. [Y/n] ").strip().lower() in ("n", "no"):
            continue
        print(f"  Starting {p.name}'s own sign-in. Finish it in the browser, then come back here.\n")
        subprocess.run(p.login_argv())  # interactive, in this window
    print("\n  After signing in:")
    report()


if __name__ == "__main__":
    rows = report()
    if "--login" in sys.argv:
        if not any(i["installed"] and i["authenticated"] is False for _, i in rows):
            print("\n  Nothing to sign in: no installed AI researcher is signed out."
                  + ("\n  (Antigravity has no sign-in check; if it asks you to sign in, run: agy)"
                     if any(p.id == "antigravity" and i["installed"] for p, i in rows) else ""))
        login(rows)
    elif any(i["installed"] and i["authenticated"] is False for _, i in rows):
        print("\n  To sign in: ravan login")
