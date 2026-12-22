"""Periksa bahwa notebook dan VS Code berisi kode yang identik, serta data asli utuh.
Jalankan: python cek_sinkron.py (tidak memerlukan pustaka tambahan).
"""
import hashlib, json, re
from pathlib import Path
base=Path(__file__).resolve().parent
nb=json.loads((base/"PCD_Kel8_Colab_Sesuai_Laporan.ipynb").read_text(encoding="utf-8"))
py=(base/"analisis_lengkap.py").read_text(encoding="utf-8")
py_cells=[s.strip() for s in re.split(r"^# %% .*$",py,flags=re.M)[1:]]
nb_cells=["".join(c["source"]).strip() for c in nb["cells"] if c["cell_type"]=="code"]
if py_cells!=nb_cells:raise SystemExit("GAGAL: Sumber kode VS Code dan notebook berbeda.")
print(f"LULUS: {len(py_cells)} blok kode VS Code = {len(nb_cells)} sel kode Colab.")
metadata=json.loads((base/"data/metadata_dataset.json").read_text(encoding="utf-8"))
for r in metadata["records"]:
    p=base/"data"/r["file"]
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=r["sha256"]:raise SystemExit("GAGAL SHA-256: "+p.name)
    print("LULUS SHA-256:",p.name,h)
print("Selesai. Jalankan python main.py untuk menghitung ulang semua hasil.")
