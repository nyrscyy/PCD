# PCD Kelompok 8 — Reproduksi Laporan Akhir
**Analisis Sebaran dan Luas Kandidat Genangan Banjir Deli Tua Menggunakan Citra Sentinel-1 GRD**  
Institut Teknologi Kalimantan | PCD A | Semester Gasal 2026/2027

Seluruh analisis dihitung ulang dari tujuh array NPY asli menggunakan blok kode Python yang sama (`src/analisis_lengkap.py`, dipisahkan penanda `# %%`).

## A. Jalankan dengan VS Code (Windows)

1. Ekstrak ZIP ini. Buka **folder root proyek** yang berisi `src/`, `data/`, `output/`, dan `requirements.txt` di VS Code (File → Open Folder).
2. Buka Terminal → New Terminal. Periksa Python: `python --version`. Python 3.10 atau lebih baru.
3. Instal pustaka dan jalankan (PowerShell / Command Prompt):
   ```powershell
   python -m pip install -r requirements.txt
   python src/cek_sinkron.py
   python src/main.py
   ```
   Alternatif: klik dua kali `run_project.bat` setelah instalasi pustaka.
4. Hasil baru berada di **`output/`**:
   - `output/tabel_laporan/` — 21 CSV tabel siap pakai (Tabel 2.1–A.1).
   - `output/gambar/` — semua PNG plot.
   - `output/validasi/` — titik validasi, titik proxy, dan titik independen.
   - `output/bukti/` — bukti reproduksi, manifest, ringkasan, dan metadata.
   - `arsip/geotiff/` — 14 GeoTIFF rekonstruksi; `arsip/data_mentah_ekstraksi/` — fitur/kontur mentah.
5. Lihat `output/bukti/verifikasi_kesesuaian_laporan.txt`, `output/bukti/hasil_pengujian_colab.txt`, dan `output/bukti/indeks_output_laporan.csv`. Jika ada error, kirim pesan error lengkap. Jangan mengubah angka keluaran secara manual.

Jika muncul `Could not open requirements file`, pastikan terminal berada di folder root yang berisi `requirements.txt` (jalankan `dir`). Tidak perlu token Copernicus atau GPU untuk analisis offline.

## B. Catatan Google Colab

Versi Colab (bila notebook disertakan terpisah) menjalankan blok kode Python yang sama dan menghitung ulang dari tujuh NPY asli. Jalankan **Runtime → Run all**, unggah paket data saat diminta, dan biarkan semua sel selesai. Jangan mengisi variabel `agreements` atau nilai hasil dengan angka buatan; semua hasil harus berasal dari tahap sebelumnya.

## C. Struktur proyek
- `src/main.py`: peluncur versi VS Code/terminal (memanggil seluruh script).
- `src/analisis_lengkap.py`: seluruh kode penelitian; bagian dipisahkan penanda `# %%`.
- `src/cek_sinkron.py`: memverifikasi SHA-256 tujuh NPY dan sinkronisasi notebook bila tersedia.
- `src/cek_data.py`: membuat ulang gambar dinamika multitemporal 4 fase.
- `src/buat_titik_validasi.py`: membuat ulang 150 titik validasi proxy dan peta sebarannya.
- `data/`: tujuh NPY asli; metadata dataset, BBox, data peta Natural Earth, dan manifest sumber.
- `output/`:
  - `tabel_laporan/`: 21 CSV tabel siap dimasukkan ke laporan (nilai penuh; gunakan pembulatan sesuai laporan).
  - `gambar/`: semua PNG plot, termasuk `gambar_2_1_dinamika_banjir.png` dan `sebaran_titik_validasi.png`.
  - `validasi/`: `titik_validasi.csv`, `titik_proxy.geojson`, `titik_independen*`, dan template validasi.
  - `bukti/`: `BUKTI_*.csv`, `BUKTI_REPRODUKSI.txt`, manifest SHA-256, `ringkasan_*.md`, `diskusi_kuantitatif.md`, metadata, dan tabel pendukung.
- `arsip/`: file lama/cadangan.
  - `geotiff/`: 14 file `.tif` rekonstruksi (opsional untuk Word).
  - `data_mentah_ekstraksi/`: `signature_kontur.csv`, `kontur_objek.geojson`, `deskriptor_fourier.csv`, `kode_rantai_kontur.csv`, `fitur_objek.csv`.
  - `copy_of_colab_banjir_sumut.py`: skrip lama.
- `output/bukti/indeks_output_laporan.csv`: pemetaan setiap gambar dan tabel kuantitatif laporan ke file yang menghasilkannya.

## D. Pemetaan keluaran paling penting
| Laporan akhir | File |
|---|---|
| Gambar 2.1 | `output/gambar/lokasi_aoi.png` |
| Gambar 2.2 | `output/gambar/titik_validasi_proxy.png` |
| Gambar 3.1 | `output/gambar/alur_pipeline.png` (diagram konsep metode) |
| Gambar 3.2–3.4 | `output/gambar/histogram_backscatter.png`, `komposit_temporal_rgb.png`, `citra_multitemporal.png` |
| Gambar 3.5 | `output/gambar/preprocessing_perbandingan.png` |
| Gambar 3.6–3.8 | `output/gambar/peta_selisih_db.png`, `segmentasi_event.png`, `morfologi_label.png` |
| Gambar 3.9 | `output/gambar/representasi_lengkap.png` |
| Gambar 4.1–4.2 | `output/gambar/perbandingan_segmentasi.png`, `grafik_luas.png` |
| Gambar 5.1 | `output/gambar/galat_proxy.png` |
| Gambar B.1 | `output/gambar/peta_kesepakatan_metode.png` |
| Gambar C.1–C.2 | `output/gambar/grafik_sensitivitas.png`, `peta_titik_independen.png` |
| Tabel 3.3 | `output/bukti/statistik_citra.csv` / `output/tabel_laporan/Tabel_3_3_statistik_VV.csv` |
| Tabel 4.1–4.4 | `output/tabel_laporan/Tabel_4_*.csv` |
| Tabel 5.1–5.3 | `output/tabel_laporan/Tabel_5_*.csv` |
| Lampiran B | 14 GeoTIFF di `arsip/geotiff/`, mask/label & tabel lengkap di `output/bukti/`, kontur di `arsip/data_mentah_ekstraksi/` |

Catatan Gambar 3.5: panel ketiga PNG asli laporan adalah komposit 4 citra kering, bukan gambar residu. PNG asli dipertahankan agar sama dengan PDF. `residu_preprocessing.png` menampilkan residu raw dikurangi median yang sebenarnya; angka simpangan baku residu berasal dari diagnostik asli. Banner cover adalah dekorasi template, bukan hasil analisis.

## E. Sumber dan integritas
- Repositori yang disebut dalam laporan: https://github.com/Reiyya10/PCD-Kel8 dan repo awal https://github.com/LVLLVLV/PCD-Kel8.
- Tujuh masukan identik byte demi byte dengan file asli kelompok dari arsip GitHub main yang sebelumnya disediakan. SHA-256 setiap input tertulis di `data/metadata_dataset.json`; `data/sumber_data.json` mencatat URL dokumentasi, parameter permintaan, hash peta dan batas.
- Data citra tercatat sebagai Sentinel-1 GRD VV + dataMask (daya linear). ID produk, waktu aktual dan georeferensi GeoTIFF asli **belum tersedia**; tanggal berasal dari nama NPY. Resolusi 10 m nominal, luas BBox 18,5436 km². Peta koordinat UTM dan GeoTIFF memakai rekonstruksi BBox, bukan batas resmi Kecamatan Deli Tua.
- Natural Earth Admin 0 Countries 1:110 juta, sumber dan hash tercatat di manifest. Hanya sebagai peta konteks nasional, bukan poligon resmi AOI.
- Kode akuisisi CDSE Process API (tahap 1.1) tersedia lengkap di `arsip/copy_of_colab_banjir_sumut.py`; default **tidak mengunduh ulang**. Bila ingin mengunduh lagi, siapkan kredensial CDSE milik sendiri melalui environment atau Colab Secrets `CDSE_ID` dan `CDSE_SECRET`, instal `requirements-acquisition.txt`, aktifkan `UNDUH_ULANG_CDSE=True`. Berkas unduhan baru disimpan terpisah, bukan mengganti input laporan tanpa pemeriksaan. Jam permintaan 23:00–23:30 UTC bukan jam produk aktual.

## F. Hasil default (sesuai laporan)
- Grid 404 × 459, tujuh scene, 185.436 piksel valid.
- Median 5 × 5, komposit empat kering, Difference −3 dB, Otsu −6,5024 dB, minimum komponen 20 piksel.
- 31 Oktober 2026: Difference 8,95 ha / 18 objek; Otsu 76,64 ha / 211 objek.
- 888 objek total, 947 loop kontur, 113.664 sampel signature, 14 GeoTIFF rekonstruksi.
- IoU dua mask saat pengamatan 1,35%; evaluasi terhadap 150 **proxy**: IoU 5,26% (Difference) dan 3,70% (Otsu). Bukan ukuran akurasi banjir aktual.
- Tes internal dan pembanding laporan menguji reproduksi komputasi, **bukan** validasi kenyataan banjir.

## G. Validasi independen (belum tersedia)
Template 150 titik independen dibuat tanpa label di `output/validasi/`. Untuk evaluasi sebenarnya, isi `label_verifikasi` dan `sumber_referensi` berdasarkan rujukan independen, cek georeferensi lebih dahulu, lalu set `FILE_VALIDASI`. Opsi `FILE_MASK_REFERENSI` dengan `SUMBER_MASK_REFERENSI` untuk mask independen. Jangan isi dari mask program. Mode ADMIN hanya jika sudah ada poligon resmi dan sumber sah. Parameter yang diubah akan menghasilkan angka berbeda dari laporan.

## H. Lingkungan uji
Uji lokal dijalankan pada Python dan pustaka yang tercatat di `output/tabel_laporan/Tabel_3_1_lingkungan_kerja.csv`. Presisi desimal sangat kecil, kompresi GeoTIFF dan render PNG dapat berbeda antarversi pustaka/sistem/font; yang harus cocok adalah angka pada presisi laporan, mask dan isi data.

## I. Anggota Kelompok
- Diva Rajes Tiadi - 11221015 (Bab - )
- Fazly Pasha Pahlevi - 11241029 (Bab - )
- Jasmine Aishwarya Wandha - 11241037 (Bab - )
- Nur Muhammad Wahyu Ramadhan - 11241072 (Bab - )




