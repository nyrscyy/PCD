# Ringkasan hasil analisis PCD Kelompok 8

**Bukan luas genangan banjir terkonfirmasi.**

- Ruang lingkup: Bingkai BBox (belum poligon administratif)
- Grid: 404 × 459, nominal 10 m.
- Piksel valid bersama: 185,436
- Ambang Difference: -3.00 dB; Otsu: -6.5024 dB.
- Ukuran minimum objek: 20 piksel.

## Luas kandidat

| Fase | Metode | Luas ha | Jumlah objek |
|---|---|---:|---:|
| kering_20260808 | Backscatter Difference | 2.15 | 8 |
| kering_20260808 | Otsu air baru | 38.37 | 119 |
| kering_20260820 | Backscatter Difference | 0.00 | 0 |
| kering_20260820 | Otsu air baru | 23.61 | 77 |
| kering_20260901 | Backscatter Difference | 0.84 | 2 |
| kering_20260901 | Otsu air baru | 36.26 | 111 |
| kering_20260913 | Backscatter Difference | 0.47 | 2 |
| kering_20260913 | Otsu air baru | 20.21 | 72 |
| sebelum_20261025 | Backscatter Difference | 10.54 | 13 |
| sebelum_20261025 | Otsu air baru | 42.09 | 135 |
| banjir_20261031 | Backscatter Difference | 8.95 | 18 |
| banjir_20261031 | Otsu air baru | 76.64 | 211 |
| surut_20261106 | Backscatter Difference | 11.61 | 13 |
| surut_20261106 | Otsu air baru | 31.47 | 107 |

## Evaluasi titik proxy (BUKAN akurasi independen)

| Metode | n | Accuracy | Precision | Recall | IoU | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Backscatter Difference | 150 | 52.00% | 80.00% | 5.33% | 5.26% | 10.00% |
| Otsu air baru | 150 | 48.00% | 33.33% | 4.00% | 3.70% | 7.14% |

IoU antara dua mask pada citra 31 Oktober: 1.35%. Ini hanya kesepakatan antarmetode.

## Validasi independen
- Titik manual: 0 label terisi.
- Mask referensi: belum tersedia.
- Tanpa referensi independen, ketepatan banjir aktual tidak dapat ditentukan.
- BBox tidak sama dengan batas administratif. Metadata produk dan georeferensi asli perlu diverifikasi.
- 31 Oktober berada setelah rentang puncak 27–30 Oktober pada proposal.

Contains modified Copernicus Sentinel data 2026.
