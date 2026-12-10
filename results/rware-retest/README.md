# Uji ulang penugasan sadar kepadatan pada RWARE

Pada skenario T6, kebijakan sadar kepadatan dengan α = 4 dan radius 3 menaikkan throughput rata-rata dari 0,13319 menjadi 0,14731 pesanan per langkah (+10,6%). Usulan mencapai target pada 20 dari 20 episode, dibanding 18 dari 20 pada baseline. Pada saat yang sama, rata-rata waktu penyelesaian per pesanan, langkah terhambat, dan jarak tempuh meningkat. Interval bootstrap berpasangan mencakup nol, sehingga hasil ini menunjukkan keunggulan rata-rata pada pengujian T6 dan masih menyisakan ketidakpastian tentang besar efeknya.

## Desain percobaan

Kedua kebijakan memakai simulator dan aturan gerak yang sama pada kode awal commit `11c2aab873e32449501245061535bc5d69afbf50`. Baseline memilih rak dengan skor `D`. Usulan menambahkan penalti posisi robot di sekitar lintasan dengan skor `D + αH`. Setiap pasangan episode memakai seed yang sama untuk layout, posisi awal, dan antrean awal. Antrean berikutnya masih dapat berbeda karena pembaruan permintaan bergantung pada rak yang sudah dikirim.

Masing-masing skenario memakai 18 rak fisik, target 20 pesanan, dan batas 1.000 langkah. Tiny berukuran 10 × 11 dan Small 10 × 20.

| Skenario | Layout | Robot | Permintaan aktif | Titik pengantaran |
|---|---|---:|---:|---:|
| S1 | Tiny | 2 | 2 | 10 |
| S2 | Tiny | 4 | 2 | 10 |
| S0 | Tiny | 4 | 4 | 10 |
| S3 | Small | 4 | 2 | 10 |
| S4 | Small | 4 | 4 | 10 |
| T6 | Tiny | 6 | 6 | 1 |
| S6 | Small | 6 | 6 | 1 |

T6 dan S6 memusatkan pengantaran di kolom berindeks 4 pada baris bawah. Karena jumlah robot, permintaan aktif, dan titik pengantaran berubah bersamaan, desain ini menguji kombinasi kondisi tersebut. Untuk mengisolasi pengaruh masing-masing faktor diperlukan pengujian terpisah.

- **Pemilihan parameter, seed 42–51.** Uji α ∈ {0,5; 1; 2; 4} dan radius ∈ {1, 2, 3}. Untuk tiap skenario, pilih kombinasi berdasarkan rata-rata jumlah pesanan selesai, lalu throughput. Jika seri, pilih α terkecil dan kemudian radius terkecil. Tahap ini mencakup 910 episode termasuk baseline.
- **Pengujian, seed 100–119.** Bandingkan baseline, usulan awal (α = 2, radius 2), dan usulan yang disetel. Kombinasi parameter telah ditetapkan sebelum tahap ini dijalankan. Totalnya 420 episode.

## Hasil pengujian pada seed 100–119

Setiap baris merangkum 20 episode per kebijakan. Kolom terakhir menggunakan selisih throughput usulan yang disetel dikurangi baseline, dengan interval bootstrap persentil 95% dari 10.000 pengambilan ulang pasangan seed. Interval disajikan secara deskriptif per skenario.

| Skenario | α dan radius terpilih | Baseline | Usulan awal | Usulan disetel | Δ usulan disetel [interval 95%] |
|---|---:|---:|---:|---:|---:|
| S1 | 1 dan 3 | 0,07225 | 0,06957 | 0,06952 | −0,00273 [−0,00828, 0,00026] |
| S2 | 2 dan 2 | 0,09846 | 0,09846 | 0,09846 | 0 [0, 0] |
| S0 | 4 dan 2 | 0,14630 | 0,14685 | 0,14672 | +0,00042 [−0,00252, 0,00323] |
| S3 | 0,5 dan 1 | 0,07012 | 0,07012 | 0,07012 | 0 [0, 0] |
| S4 | 4 dan 3 | 0,10749 | 0,10738 | 0,10424 | −0,00325 [−0,00762, 0,00102] |
| T6 | 4 dan 3 | 0,13319 | 0,14370 | 0,14731 | +0,01412 [−0,00282, 0,03624] |
| S6 | 1 dan 1 | 0,09885 | 0,11169 | 0,09421 | −0,00464 [−0,01744, 0,00276] |

### Rincian T6

| Metrik | Baseline | Usulan awal | Usulan disetel |
|---|---:|---:|---:|
| Pesanan selesai per episode | 18,15 | 20,00 | 20,00 |
| Episode yang mencapai target | 18/20 | 20/20 | 20/20 |
| Waktu penyelesaian per pesanan selesai (langkah) | 32,18 | 35,45 | 34,75 |
| Aksi maju terhambat per episode | 6,80 | 9,10 | 7,55 |
| Jarak tempuh per episode (sel) | 415,70 | 460,00 | 455,95 |
| Throughput (pesanan per langkah) | 0,13319 | 0,14370 | 0,14731 |

Pada T6, throughput usulan yang disetel lebih tinggi pada 8 seed, sama pada 2, dan lebih rendah pada 10. Dua episode baseline tidak tuntas, sedangkan seluruh episode usulan tuntas. Jarak total perlu dibaca bersama jumlah pesanan selesai dan waktu per pesanan hanya dihitung dari pesanan yang tuntas. Pada S6, penyetelan pada seed 42–51 menghasilkan throughput yang lebih rendah daripada baseline pada seed baru. Hasil S6 menunjukkan bahwa kombinasi parameter yang dipilih pada satu kelompok seed belum tentu bertahan pada kelompok lain.

## Pemeriksaan dan batas klaim untuk poin 3

Semua 18 pengujian repositori lulus. Pada pemeriksaan tambahan dengan α = 0, ketujuh metrik identik untuk baseline dan jalur kode usulan pada sembilan pasangan (S4, T6, dan S6 dengan seed 100–102). Lima skenario lama pada seed 42–51 juga menghasilkan kembali angka throughput laporan sebelumnya sampai empat angka desimal. CSV diperiksa untuk memastikan pasangan lengkap, seed antar-tahap terpisah, dan throughput sesuai jumlah pesanan selesai dibagi langkah episode.

Salah satu batasan metode ini adalah kepadatan dihitung dari posisi robot saat penugasan. Robot yang dekat dengan jalur saat itu bisa sudah berpindah ketika robot yang ditugaskan lewat. Hasil T6 mendukung klaim bahwa usulan dapat menaikkan throughput rata-rata dan peluang menuntaskan pesanan pada konfigurasi tersebut. Hasil tujuh skenario belum menunjukkan peningkatan yang konsisten atau penurunan hambatan secara umum.

## Reproduksi

Jalankan dari root repositori dengan Python 3.12 dan dependensi evaluasi berikut. Commit RWARE mengikuti `requirements.txt` proyek.

```bash
python -m pip install 'rware @ git+https://github.com/uoe-agents/robotic-warehouse.git@43018983b5e42cd8050481a871eca0baf556ac7e' 'gymnasium==1.4.0' 'numpy==2.3.5' 'networkx==3.7'
python -m scripts.retest_density --workers 4
```

- [Konfigurasi dan parameter terpilih](config.json)
- [Data per episode pemilihan parameter](calibration_episodes.csv) dan [ringkasannya](calibration_summary.csv)
- [Data per episode pengujian](test_episodes.csv) dan [ringkasan semua metrik](test_summary.csv)
- [Selisih berpasangan dan interval throughput](paired_throughput.csv)
- [Data pemeriksaan ablasi](ablation_episodes.csv)
- [Skrip eksperimen](../../scripts/retest_density.py)
