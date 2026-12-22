"""Periksa data asli utuh (SHA-256) dan sinkronisasi notebook bila tersedia.
Jalankan: python src/cek_sinkron.py (tidak memerlukan pustaka tambahan).
"""
import hashlib, json, re
from pathlib import Path

base = Path(__file__).resolve().parent.parent
src_dir = base / "src"
nb = src_dir / "PCD_Kel8_Colab_Sesuai_Laporan.ipynb"
py = src_dir / "analisis_lengkap.py"
if nb.is_file():
    nb_cells = ["".join(c["source"]).strip() for c in json.loads(nb.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
    py_cells = [s.strip() for s in re.split(r"^# %% .*$", py.read_text(encoding="utf-8"), flags=re.M)[1:]]
    if py_cells != nb_cells:
        raise SystemExit("GAGAL: Sumber kode VS Code dan notebook berbeda.")
    print(f"LULUS: {len(py_cells)} blok kode VS Code = {len(nb_cells)} sel kode Colab.")
else:
    print("Info: notebook Colab tidak ada; pemeriksaan sinkronisasi notebook dilewati.")

metadata = json.loads((base / "data" / "metadata_dataset.json").read_text(encoding="utf-8"))
for r in metadata["records"]:
    p = base / "data" / r["file"]
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != r["sha256"]:
        raise SystemExit("GAGAL SHA-256: " + p.name)
    print("LULUS SHA-256:", p.name, h)
print("Selesai. Jalankan python src/main.py untuk menghitung ulang semua hasil.")
