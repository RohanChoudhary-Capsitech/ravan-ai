"""Used by `ravan init` / `ravan agents`: which AI researchers can RAVAN find on this computer?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.providers import PROVIDERS  # noqa: E402

HINTS = {"codex": "install the Codex app, or: npm install -g @openai/codex   then: codex login",
         "claude": "irm https://claude.ai/install.ps1 | iex   then run: claude",
         "antigravity": "optional (not used for searches yet); install Antigravity, then run: agy"}
found = 0
for p in PROVIDERS.values():
    exe = p.executable()
    found += bool(exe)
    print(f"  [{'ok' if exe else '--'}] {p.name}: " + (exe or "not found. " + HINTS.get(p.id, "")))
if not found:
    print("\n  No AI researcher found. RAVAN opens, but searches need at least one (Codex or Claude).")
