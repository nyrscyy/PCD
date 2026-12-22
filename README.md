# PCD Kelompok 8 — Reproduksi Laporan Akhir
**Analisis Sebaran dan Luas Kandidat Genangan Banjir Deli Tua Menggunakan Citra Sentinel-1 GRD**  
Institut Teknologi Kalimantan | PCD A | Semester Gasal 2026/2027

Versi VS Code dan Google Colab benar-benar memakai **22 blok/sel kode Python yang sama**. Notebook bukan versi dummy; kedua jalur menghitung ulang dari tujuh array NPY asli.

## A. Jalankan dengan VS Code (Windows)

1. Ekstrak ZIP ini. Buka **folder yang langsung berisi** `main.py`, `requirements.txt` dan `data/` di VS Code (File → Open Folder).
2. Buka Terminal → New Terminal. Periksa Python: `python --version`. Python 3.10 atau lebih baru.
3. Instal pustaka dan jalankan (PowerShell / Command Prompt):
   ```powershell
   python -m pip install -r requirements.txt
   python cek_sinkron.py
   python main.py
   ```
   Alternatif: klik dua kali `run_project.bat` setelah instalasi pustaka.
4. Hasil baru berada di **`hasil_analisis_bbox/`**. ZIP keluaran `hasil_analisis_bbox.zip` juga dibuat otomatis.
5. Lihat `verifikasi_kesesuaian_laporan.txt`, `hasil_pengujian_colab.txt`, dan `indeks_output_laporan.csv`. Jika ada error, kirim pesan error lengkap. Jangan mengubah angka keluaran secara manual.

Jika muncul `Could not open requirements file`, pastikan terminal berada di folder yang berisi `requirements.txt` (jalankan `dir`). Tidak perlu token Copernicus atau GPU untuk analisis offline.

## B. Jalankan dengan Google Colab
1. Buka https://colab.research.google.com/ → File → Upload notebook. Pilih `PCD_Kel8_Colab_Sesuai_Laporan.ipynb`.
2. Pilih **Runtime → Run all / Jalankan semua**. Saat diminta unggah, pilih **`PCD_Kel8_Data_Colab_Sesuai_Laporan.zip`** yang disertakan, bukan ZIP proyek dan bukan ZIP hasil.
3. Biarkan semua sel berjalan dari awal hingga akhir. File output dihitung ulang ke `/content/PCD_Kel8_final/hasil_analisis_bbox/`.
4. ZIP hasil akan ditawarkan untuk diunduh di akhir. Jika unduhan otomatis tidak muncul, klik ikon folder Files, buka folder `PCD_Kel8_final` dan unduh `hasil_analisis_bbox.zip`.
5. Bila runtime terputus/sel terakhir dijalankan sendirian, jalankan kembali **Run all**. Jangan mengisi variabel `agreements` atau nilai hasil dengan angka buatan. Semua hasil harus berasal dari tahap sebelumnya.

## C. Struktur proyek
- `main.py`: peluncur versi VS Code (memanggil seluruh script).
- `analisis_lengkap.py`: seluruh kode penelitian; bagian dipisahkan penanda `# %%`.
- `PCD_Kel8_Colab_Sesuai_Laporan.ipynb`: sel kode yang identik dengan blok script, sudah berisi output dari eksekusi IPython lokal.
- `cek_sinkron.py`: membandingkan sel dengan blok Python dan memverifikasi SHA-256 tujuh NPY.
- `data/`: tujuh NPY asli; metadata dataset, BBox, data peta Natural Earth, dan manifest sumber.
- `PCD_Kel8_Data_Colab_Sesuai_Laporan.zip`: paket 11 sumber yang sama untuk Colab.
- `hasil_analisis_bbox/`: contoh hasil yang benar-benar dihitung melalui `python main.py`, akan diperbarui ketika menjalankan program.
- `hasil_analisis_bbox/indeks_output_laporan.csv`: pemetaan setiap gambar dan tabel kuantitatif laporan ke file yang menghasilkannya.
- `hasil_analisis_bbox/tabel_laporan/`: tabel siap dibuka di Excel atau disalin ke laporan; nilai penuh, gunakan pembulatan sesuai laporan.
- `BUKTI_SUMBER_DATA.csv` dan `BUKTI_REPRODUKSI.txt`: pemeriksaan arsip asli dan uji dua jalur eksekusi.

## D. Pemetaan keluaran paling penting
| Laporan akhir | File |
|---|---|
| Gambar 2.1 | `lokasi_aoi.png` |
| Gambar 2.2 | `titik_validasi_proxy.png` |
| Gambar 3.1 | `alur_pipeline.png` (diagram konsep metode) |
| Gambar 3.2–3.4 | `histogram_backscatter.png`, `komposit_temporal_rgb.png`, `citra_multitemporal.png` |
| Gambar 3.5 | `preprocessing_perbandingan.png` |
| Gambar 3.6–3.8 | `peta_selisih_db.png`, `segmentasi_event.png`, `morfologi_label.png` |
| Gambar 3.9 | `representasi_lengkap.png` |
| Gambar 4.1–4.2 | `perbandingan_segmentasi.png`, `grafik_luas.png` |
| Gambar 5.1 | `galat_proxy.png` |
| Gambar B.1 | `peta_kesepakatan_metode.png` |
| Gambar C.1–C.2 | `grafik_sensitivitas.png`, `peta_titik_independen.png` |
| Tabel 3.3 | `statistik_citra.csv` / `tabel_laporan/Tabel_3_3_statistik_VV.csv` |
| Tabel 4.1–4.4 | `tabel_laporan/Tabel_4_*.csv` |
| Tabel 5.1–5.3 | `tabel_laporan/Tabel_5_*.csv` |
| Lampiran B | 14 GeoTIFF, mask/label, tabel lengkap, kontur, metadata, hasil pengujian |

Catatan Gambar 3.5: panel ketiga PNG asli laporan adalah komposit 4 citra kering, bukan gambar residu. PNG asli dipertahankan agar sama dengan PDF. `residu_preprocessing.png` menampilkan residu raw dikurangi median yang sebenarnya; angka simpangan baku residu berasal dari diagnostik asli. Banner cover adalah dekorasi template, bukan hasil analisis.

## E. Sumber dan integritas
- Repositori yang disebut dalam laporan: https://github.com/Reiyya10/PCD-Kel8 dan repo awal https://github.com/LVLLVLV/PCD-Kel8.
- Tujuh masukan identik byte demi byte dengan file asli kelompok dari arsip GitHub main yang sebelumnya disediakan. SHA-256 setiap input tertulis di `data/metadata_dataset.json`; `data/sumber_data.json` mencatat URL dokumentasi, parameter permintaan, hash peta dan batas.
- Data citra tercatat sebagai Sentinel-1 GRD VV + dataMask (daya linear). ID produk, waktu aktual dan georeferensi GeoTIFF asli **belum tersedia**; tanggal berasal dari nama NPY. Resolusi 10 m nominal, luas BBox 18,5436 km². Peta koordinat UTM dan GeoTIFF memakai rekonstruksi BBox, bukan batas resmi Kecamatan Deli Tua.
- Natural Earth Admin 0 Countries 1:110 juta, sumber dan hash tercatat di manifest. Hanya sebagai peta konteks nasional, bukan poligon resmi AOI.
- Kode akuisisi CDSE Process API (tahap 1.1) tersedia lengkap; default **tidak mengunduh ulang**. Bila ingin mengunduh lagi, siapkan kredensial CDSE milik sendiri melalui environment atau Colab Secrets `CDSE_ID` dan `CDSE_SECRET`, instal `requirements-acquisition.txt`, aktifkan `UNDUH_ULANG_CDSE=True`. Berkas unduhan baru disimpan terpisah, bukan mengganti input laporan tanpa pemeriksaan. Jam permintaan 23:00–23:30 UTC bukan jam produk aktual.

## F. Hasil default (sesuai laporan)
- Grid 404 × 459, tujuh scene, 185.436 piksel valid.
- Median 5 × 5, komposit empat kering, Difference −3 dB, Otsu −6,5024 dB, minimum komponen 20 piksel.
- 31 Oktober 2026: Difference 8,95 ha / 18 objek; Otsu 76,64 ha / 211 objek.
- 888 objek total, 947 loop kontur, 113.664 sampel signature, 14 GeoTIFF rekonstruksi.
- IoU dua mask saat pengamatan 1,35%; evaluasi terhadap 150 **proxy**: IoU 5,26% (Difference) dan 3,70% (Otsu). Bukan ukuran akurasi banjir aktual.
- Tes internal dan pembanding laporan menguji reproduksi komputasi, **bukan** validasi kenyataan banjir.

## G. Validasi independen (belum tersedia)
Template 150 titik independen dibuat tanpa label. Untuk evaluasi sebenarnya, isi `label_verifikasi` dan `sumber_referensi` berdasarkan rujukan independen, cek georeferensi lebih dahulu, lalu set `FILE_VALIDASI`. Opsi `FILE_MASK_REFERENSI` dengan `SUMBER_MASK_REFERENSI` untuk mask independen. Jangan isi dari mask program. Mode ADMIN hanya jika sudah ada poligon resmi dan sumber sah. Parameter yang diubah akan menghasilkan angka berbeda dari laporan.

## H. Lingkungan uji
Uji lokal dijalankan pada Python dan pustaka yang tercatat di `hasil_analisis_bbox/tabel_laporan/Tabel_3_1_lingkungan_kerja.csv`. Presisi desimal sangat kecil, kompresi GeoTIFF dan render PNG dapat berbeda antarversi pustaka/sistem/font; yang harus cocok adalah angka pada presisi laporan, mask dan isi data. Notebook diuji urut dari awal sampai akhir menggunakan IPython lokal, bukan sesi cloud Colab atau Windows milikmu.
