# Trainer Resident Evil 4 (2005) Steam for Windows

Trainer offline untuk `bio4.exe`, dengan UI bergaya Windows 11. **Vibe coded** dengan bantuan Claude (AI).

> Status: diuji di game.

## Fitur (hotkey Numpad 1-7)
- **Pemain:** HP penuh (Leon, Ashley), anti cengkeraman*, ubah HP maksimum
- **Item & Uang:** peluru/item tidak berkurang, set PTAS
- **Musuh:** sekali serang mati*, Ganado tidak mendeteksi*
- **Statistik:** bekukan waktu bermain, ubah jumlah save

\* eksperimental

## Quickstart
1. Download .exe file di Release page Github
2. Jalankan saat game berjalan

## Build
1. Install Python (centang "Add Python to PATH").
2. Jalankan `build.bat`.
3. Ambil `dist\RE4Trainer.exe`. Hasil build berupa satu file portable; folder `dist\RE4Trainer` dan module Python tidak diperlukan.
4. Jalankan `dist\RE4Trainer.exe` saat game berjalan.

Build memakai PyInstaller mode `onefile`. Dependensi Python dan aset UI dibundel ke dalam `.exe`, jadi `.exe` boleh dipindahkan ke folder lain atau komputer Windows lain tanpa membawa folder module di sampingnya.

## Kredit
- Signature dan offset memori: [nipkownix/re4_tweaks](https://github.com/nipkownix/re4_tweaks)
- UI: [QFluentWidgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)

## Lisensi
GPL-3.0. Proyek tidak resmi, tidak berafiliasi dengan Capcom. Gunakan dengan risiko sendiri.
