"""Keep the project-local virtual environment usable after moving OpenDub."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
cfg = root / ".venv" / "pyvenv.cfg"
if cfg.is_file():
    lines = cfg.read_text(encoding="utf-8-sig").splitlines()
    home = "home = " + str(Path(sys.executable).resolve().parent)
    for i, line in enumerate(lines):
        if line.partition("=")[0].strip() == "home":
            if line != home:
                lines[i] = home
                cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
            break
