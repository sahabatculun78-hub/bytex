# Bytex sweep — pra-registrasi (ditulis SEBELUM run, 24 Des 2026)

## Fakta awal (engine asli, reproduksi persis 2x)

- Base PSAR+Supertrend+CMO session: valid, return **−1,6779%**,
  108 posisi, win rate 27,8%, profit factor 0,838.
- Baseline EMA resmi: **−0,30%**. Base kita lebih buruk → jangan PR
  dengan angka ini.
- Data: sample catalog deterministik 20.000 bar 1-menit SIM BTCUSDT
  (seed 7), sama persis untuk semua varian. Ini data sintetis pendek
  (~13,9 hari): hasil sweep adalah bukti ketahanan relatif antar
  varian, bukan bukti profitabilitas live. Klaim README harus sejujur itu.

## Grid (28 varian, satu faktor sekali jalan + 4 kombinasi terdeklarasi)

Daftar persis ada di `gen_variants.py` (VARIANTS) dan tercetak ke
`manifest.json` saat run. Keluarga: control; CMO threshold
(−20/+10/+25 vs base 0); sesi (all-day/US/EU vs 07–21 UTC);
stop/target (1/1.5, 1.5/2, 3/3, 2/1.5 vs 2/2.5); sizing (10/40 vs 20,
cek skala); PSAR (slow/fast); Supertrend (7/2, 14/4, 10/2 vs 10/3);
CMO period (7/21 vs 14); risk (cooldown 0, daily-loss 5%,
time-stop 240); 4 kombinasi hipotesis tetap; 1 eksperimen
dua-arah (cermin short — di instrumen spot SIM validator diperkirakan
memblokir SHORT_ON_SPOT; kegagalannya dicatat di CSV sebagai bukti,
bukan disembunyikan).

Grid TIDAK diperluas setelah melihat hasil. Menambah titik di sekitar
pemenang sesudah run = overfit ke 20.000 bar sintetis yang sama.

## Kriteria pilih (mekanis, diterapkan summarize.py)

Varian layak (eligible) hanya bila SEMUA terpenuhi:

1. posisi ≥ 30 (bukan menang karena 2 trade);
2. profit factor ≥ 1,0;
3. return > 0;
4. **median return keluarganya** (tetangga satu-faktornya) > −0,30%
   (mengalahkan baseline EMA secara median, bukan sendirian).

Peringkat layak: median keluarga tertinggi → PF tertinggi → max
drawdown % terendah. Return tunggal terbaik yang keluarganya kalah
= rapuh, dilaporkan apa adanya, TIDAK dipilih.

## Keputusan sesudah run

- Ada yang layak → rerun varian terpilih 2x (angka result.json harus
  reproduksi persis), paketkan varian itu sebagai entri community
  (README jujur termasuk hasil sweep + keterbatasan data sintetis),
  PR, lalu DoraHacks sebelum 6 Jan 2027 22:30 WIB.
- Tidak ada yang layak → jangan PR angka rugi. Laporkan sweep jujur,
  pivot: hipotesis keluarga baru (mis. mean-reversion beda dari
  z-score #2426/EMA-reclaim #2655) atau track lain. Bukan grid lebih rapat.
- Control v00 harus mereproduksi −1,6779% (108 posisi, PF 0,838);
  bila tidak, seluruh run dicurigai (catalog/engine berubah) dan
  dibandingkan ulang sebelum kesimpulan apa pun.
