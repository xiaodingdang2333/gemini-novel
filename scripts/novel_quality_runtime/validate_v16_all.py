from __future__ import annotations
import subprocess
import sys
from pathlib import Path

def run(script: str, root: Path) -> None:
    subprocess.run([sys.executable, str(Path(__file__).with_name(script)), str(root)], check=True)

def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    run("validate_v16_project_state.py", root)
    run("validate_v16_chapter_pipeline.py", root)
    print("V16_ALL_VALIDATIONS_PASS")

if __name__ == "__main__":
    main()
