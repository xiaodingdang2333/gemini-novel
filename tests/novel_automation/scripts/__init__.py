"""Import shim for the repository's direct test-file command contract."""

from pathlib import Path

__path__ = [str(Path(__file__).resolve().parents[3] / "scripts")]
