from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd  # jika belum ada: pip install pandas

BASE = Path(__file__).resolve().parent.parent
DATA_DIR = BASE / 'data'
OUT_DIR = BASE / 'output'
VALIDASI_DIR = OUT_DIR / 'validasi'
GAMBAR_DIR = OUT_DIR / 'gambar'
VALIDASI_DIR.mkdir(parents=True, exist_ok=True)
GAMBAR_DIR.mkdir(parents=True, exist_ok=True)

# 1. Muat citra sebelum (25 Okt) dan puncak banjir (31 Okt) lalu ubah ke dB
sebelum = np.load(DATA_DIR / 'sebelum_20261025.npy')[:, :, 0]
banjir = np.load(DATA_DIR / 'banjir_20261031.npy')[:, :, 0]
kering = np.load(DATA_DIR / 'kering_20260913.npy')[:, :, 0]

to_db = lambda arr: 10 * np.log10(np.clip(arr, 1e-6, None))
sebelum_db = to_db(sebelum)
banjir_db = to_db(banjir)
kering_db = to_db(kering)

# Hitung selisih backscatter (banjir - sebelum)
selisih_db = banjir_db - sebelum_db

# 2. Ambil kandidat acak terstratifikasi (75 banjir, 75 bukan banjir)
np.random.seed(42)  # Supaya hasil acaknya konsisten jika dijalankan ulang

# Kandidat genangan baru: gelap saat banjir (<-14 dB), turun >3 dB dari sebelum, dan bukan sungai permanen (kering >-14 dB)
kandidat_banjir = np.argwhere(
    (banjir_db < -14.0) & (selisih_db < -3.0) & (kering_db > -14.0)
)
# Kandidat bukan genangan: tidak mengalami penurunan drastis (selisih > -1.5 dB)
kandidat_non_banjir = np.argwhere(selisih_db > -1.5)

idx_b = kandidat_banjir[
    np.random.choice(len(kandidat_banjir), 75, replace=False)
]
idx_nb = kandidat_non_banjir[
    np.random.choice(len(kandidat_non_banjir), 75, replace=False)
]

# 3. Gabungkan ke tabel DataFrame dan simpan ke CSV
data_titik = []
for i, (r, c) in enumerate(idx_b, start=1):
  data_titik.append({
      'id_titik': f'B_{i:02d}',
      'baris_y': r,
      'kolom_x': c,
      'db_sebelum': round(float(sebelum_db[r, c]), 2),
      'db_banjir': round(float(banjir_db[r, c]), 2),
      'selisih_db': round(float(selisih_db[r, c]), 2),
      'label_validasi': 1,  # 1 = Genangan Banjir
  })

for i, (r, c) in enumerate(idx_nb, start=1):
  data_titik.append({
      'id_titik': f'NB_{i:02d}',
      'baris_y': r,
      'kolom_x': c,
      'db_sebelum': round(float(sebelum_db[r, c]), 2),
      'db_banjir': round(float(banjir_db[r, c]), 2),
      'selisih_db': round(float(selisih_db[r, c]), 2),
      'label_validasi': 0,  # 0 = Bukan Genangan
  })

df = pd.DataFrame(data_titik)
output_csv = VALIDASI_DIR / 'titik_validasi.csv'
df.to_csv(output_csv, index=False)
print(f'Berhasil membuat 150 titik validasi di file: {output_csv}')

# 4. Visualisasikan sebaran 150 titik di atas citra puncak banjir untuk verifikasi manual
plt.figure(figsize=(8, 7))
plt.imshow(banjir_db, cmap='gray', vmin=-25, vmax=0)
plt.scatter(
    idx_b[:, 1], idx_b[:, 0], c='cyan', s=18, label='Genangan Banjir (1) [n=75]'
)
plt.scatter(
    idx_nb[:, 1],
    idx_nb[:, 0],
    c='yellow',
    s=18,
    label='Bukan Genangan (0) [n=75]',
)
plt.title('Sebaran 150 Titik Sampel Validasi pada Citra Puncak Banjir')
plt.legend(loc='upper right')
output_png = GAMBAR_DIR / 'sebaran_titik_validasi.png'
plt.savefig(output_png, dpi=150, bbox_inches='tight')
print(f'Peta sebaran titik disimpan sebagai: {output_png}')