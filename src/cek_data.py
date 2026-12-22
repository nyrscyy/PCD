from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / 'data'
GAMBAR_DIR = BASE / 'output' / 'gambar'
GAMBAR_DIR.mkdir(parents=True, exist_ok=True)

# 1. Memuat data array dari file .npy (pastikan nama file surut_20261106.npy)
kering = np.load(DATA_DIR / 'kering_20260913.npy')[:, :, 0]
sebelum = np.load(DATA_DIR / 'sebelum_20261025.npy')[:, :, 0]
banjir = np.load(DATA_DIR / 'banjir_20261031.npy')[:, :, 0]
surut = np.load(DATA_DIR / 'surut_20261106.npy')[:, :, 0]

# 2. Konversi skala linear ke desibel (dB) untuk visualisasi
to_db = lambda arr: 10 * np.log10(np.clip(arr, 1e-6, None))
citra_list = [
    ('Kondisi Kering (13 Sep 2026)', to_db(kering)),
    ('Sebelum Banjir (25 Okt 2026)', to_db(sebelum)),
    ('Puncak Banjir (31 Okt 2026)', to_db(banjir)),
    ('Kondisi Surut (06 Nov 2026)', to_db(surut)),
]

# 3. Simpan gambar perbandingan 4 fase
fig, axes = plt.subplots(1, 4, figsize=(16, 4.5))
for ax, (judul, img) in zip(axes, citra_list):
  im = ax.imshow(img, cmap='gray', vmin=-25, vmax=0)
  ax.set_title(judul, fontsize=10)
  ax.axis('off')

fig.colorbar(im, ax=axes.ravel().tolist(), label='Backscatter VV (dB)', shrink=0.8)
plt.suptitle(
    'Dinamika Multitemporal Banjir Kecamatan Deli Tua (Sentinel-1'
    ' GRD)\nContains modified Copernicus Sentinel data 2026',
    fontsize=11,
)
output_png = GAMBAR_DIR / 'gambar_2_1_dinamika_banjir.png'
plt.savefig(output_png, dpi=300, bbox_inches='tight')
print(f'Berhasil disimpan: {output_png}')