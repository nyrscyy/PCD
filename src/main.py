"""Entrypoint VS Code / terminal: gunakan seluruh kode yang sama dengan notebook."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().with_name("analisis_lengkap.py")), run_name="__main__")
