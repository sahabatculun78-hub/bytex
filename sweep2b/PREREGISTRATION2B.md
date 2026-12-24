# Bytex sweep2b — hipotesis exit lebar + robustness katalog (pra-registrasi, SEBELUM run, 24 Des 2026)

## Fakta awal (sweep1 CI run 51453825344, SELECTED none, 0 eligible)
- Kontrol base stop2/tgt2.5: -1,67792%, 108 posisi, PF CSV 0,649144
  (PF 0,838 di laporan awal beda definisi; CSV engine yang dipakai).
- Sinyal mekanisme: v09 stop3/tgt3 +1,78916% PF1,4228 73 posisi;
  v26 stop3/tgt3+CMO-20 +1,94489% PF1,47322 72 posisi. Stop ketat
  runtuh (1/1.5 -5,46%; 1.5/2 -3,58%). Median keluarga sweep1 gagal
  karena tercemar titik ketat -> hipotesis keluarga baru: exit lebar
  memberi ruang tren PSAR/Supertrend+CMO+sesi.
- Sweep2 (18 varian, katalog 20k saja) sudah ter-dispatch terpisah;
  sweep2b ini menambah yang belum ada: target 4R, varian trail/time-stop,
  dan robustness lintas panjang katalog. Grid dikunci di sini sebelum
  run sweep2b; tidak diperluas sesudah hasil.

## Grid tetap: 20 konfigurasi x 3 katalog = 60 backtest, satu run CI
Katalog sample deterministik SIM BTCUSDT: 10.000 / 20.000 / 40.000 bar.
CATATAN JUJUR: katalog bersarang (10k = awalan, 40k = perpanjangan
seed sama), BUKAN out-of-sample independen. Mayoritas positif =
ketahanan terhadap panjang jendela, bukan bukti profit live. Simbol
lain tidak didukung write-sample-catalog yang terverifikasi.

Konfigurasi (gen_variants.py CONFIGS, semua CMO>0 sesi 07-21 UTC
kecuali disebut):
1. Grid penuh stop {2.5,3,3.5,4} ATR x target {2.5,3,4} R (12).
2. CMO-20 di 3/3 (=v26), 3.5/3, 3/4 (3).
3. Trail/time di 3/3: trail off; trail ATRx2 sesudah 1R; trail
   breakeven sesudah 2R; time-stop 240; time-stop 1440 (5).
   Base trail = breakeven sesudah 1R, time-stop 720.

Anchor wajib reproduksi di katalog 20k: cfg 3/3 CMO0 = +1,78916%
73 posisi; cfg 3/3 CMO-20 = +1,94489% 72 posisi. Bila beda material,
run dinyatakan tidak valid (katalog/engine berubah), jangan simpulkan.

## Kriteria robust (mekanis, summarize.py, dikunci sebelum run)
Konfigurasi eligible hanya bila SEMUA terpenuhi:
1. return > 0 DAN profit factor > 1 di minimal 2 dari 3 katalog
   (mayoritas katalog, bukan spike satu jendela);
2. median return lintas 3 katalog > 0;
3. posisi >= 30 di katalog 20k DAN 40k (10k dilaporkan, tidak
   menggugurkan karena jendela separuh);
4. median return keluarga grid-20k (12 titik stop/target) > -0,30%
   (baseline EMA resmi) — keluarga lebar harus menang median,
   bukan satu titik.
Peringkat eligible: median return katalog tertinggi -> PF minimum
lintas katalog tertinggi -> maxDD% 20k terendah.

## Keputusan sesudah run
- Ada eligible -> rerun konfigurasi terpilih 2x katalog 20k (angka
  result.json reproduksi persis), paketkan jujur (termasuk keterbatasan
  katalog sintetis bersarang), PR upstream, submit DoraHacks FADIA
  sebelum 6 Jan 2027 22:30 WIB. Peluang $50 tetap kasar 10-25%.
- Tidak ada eligible -> JANGAN PR. Pivot hipotesis keluarga lain /
  track lain; bukan grid lebih rapat di data yang sama.
