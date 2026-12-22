
### Interpretasi berdasarkan hasil aktual
- Pada 31 Oktober, Difference menghasilkan **8.95 ha**, Otsu **76.64 ha** kandidat.
- Otsu: sebelum 42.09 ha → pengamatan 76.64 ha (82.09%) → pasca 31.47 ha (-58.94%).
- Pada acuan kering, rata-rata Otsu masih 29.61 ha. Ini menunjukkan kandidat gelap tidak selalu terkait banjir.
- IoU antar-mask: 1.35%; hasil berbeda secara spasial.
- Diagnosis: noise dan respons radar terhadap vegetasi/permukaan/bangunan dapat memengaruhi intensitas. Perubahan parameter dan morfologi mengubah luas kandidat; tabel diagnostik menunjukkan jumlah piksel terhapus. Tanpa ground truth, penyebab galat terbesar **tidak dapat ditetapkan** sebagai fakta. Recall proxy rendah menunjukkan banyak titik proxy positif tidak terdeteksi; periksa dengan data independen.
- Area nominal dan koordinat berasal dari grid rekonstruksi, bukan pengukuran resmi; 31 Oktober di luar rentang puncak proposal.
