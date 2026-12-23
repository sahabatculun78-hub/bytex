# Bytex sweep2 wide-stop — pra-registrasi (SEBELUM run, 24 Des 2026 05:41 WIB)

## Fakta awal (sweep1 run 51453825344, SELECTED none)
- Kontrol base -1,67792% 108 posisi PF 0,649 (anchor cocok).
- Dua varian stop lebar 3ATR/target3R positif: v09 +1,789% PF1,423
  73 pos; v26 (CMO-20) +1,945% PF1,473 72 pos. Stop ketat runtuh
  (1/1.5: -5,46%; 1.5/2: -3,58%). Hipotesis keluarga BARU (bukan
  perluasan grid sweep1): exit lebar memberi ruang tren PSAR/ST;
  median keluarga stop_target sweep1 tercemar titik ketat.
- Data sama: katalog sintetis 20.000 bar SIM; bukti relatif saja.

## Grid tetap 18 varian (gen_variants.py sweep2)
Anchor w00 stop3/tgt3 (wajib reproduksi +1,789% 73pos, bila beda
run batal disimpulkan); grid penuh stop {2.5,3,3.5,4} x target
{2.5,3,3.5} CMO0 (11 titik baru); tetangga terdeklarasi: CMO-20 di
3/2.5, 3/3, 3/3.5, 3.5/3; sesi US 3/3; size10 3/3. Semua family
wide_stop kecuali anchor control.

## Kriteria pilih (mekanis, summarize.py sama)
Eligible: posisi>=30, PF>=1, return>0, median family wide_stop
> -0,30% (baseline EMA). Peringkat: median keluarga, PF, maxDD.
SELECTED none -> jangan PR angka ini; pivot track lain. Grid tidak
diperluas sesudah hasil. Bila SELECTED: rerun 2x reproduksi persis
via bytex-evidence, paketkan jujur (data sintetis), PR+DoraHacks
FADIA < 6 Jan 2027 22:30 WIB.
