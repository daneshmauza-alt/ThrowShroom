# Riset Aset — daftar dari ChatGPT (20 Des 2026)

Status: kandidat. Belum ada yang diimpor ke place. Link dicek 200 OK (20 Des).

## UI & font
| Aset | Pembuat | Harga & lisensi | Catatan |
|---|---|---|---|
| [Simulator UI Kit LITE for Roblox Studio](https://devforum.roblox.com/t/free-simulator-ui-kit-lite-for-roblox-studio-glossy-buttons-panels-stat-bars-rarity-tags-icons-pngsvg-9-slice-values/5031140) | ClermontPixelCo | Gratis; boleh di game sendiri termasuk monetisasi; dilarang bagikan/jual ulang file | Tombol, panel, bar, rarity tag, ikon; PNG/SVG 9-slice. Gaya glossy — cek cocok dengan arah kayu-krem |
| [Game UI Icon Pack – 25 Icons – Free](https://create.roblox.com/store/asset/120805418386773/Game-UI-Icon-Pack-25-Icons-Free) | Asprekt | Gratis Creator Store; lisensi ikut Creator Store (bukan CC0) | Ikon kartun Roblox-native. Ada script di model — periksa, hapus yang tidak perlu |
| [Quicksand](https://create.roblox.com/store/asset/12187371324/Quicksand) | Andrew Paglinawan / Roblox | Gratis; SIL Open Font License 1.1 | Font membulat, ramah; cocok untuk HUD/angka |

## Map & VFX
| Aset | Pembuat | Harga & lisensi | Catatan |
|---|---|---|---|
| [Forest Pack](https://create.roblox.com/store/asset/6432306802/Forest-Pack) | Roblox | Gratis Creator Store (bukan CC0) | Pohon, semak, tanaman, bunga, batu, kayu, detail tanah. Cek skala stud; berat untuk mobile kalau dipakai semua |
| [Yuruzuu's Open Source VFX](https://devforum.roblox.com/t/yuruzuus-open-source-vfx/1840021) | Yuruzuu | Gratis; kredit tidak wajib, jangan mengaku pembuat | ParticleEmitter (healing dll). Bukan khusus spora — ganti warna/buat ulang |
| [Free Roblox Nature Game Kit](https://forja.us/marketplace/free-assets/kits/nature) | Koleksi 4 kreator, kurasi Forja | Kit gratis; lisensi per aset berbeda | `.rbxl`/`.rbxm`; tidak menjamin skala stud (target kelinci ~4, jamur ~2, papan 12×7) |

## Audio — catatan riset lokal

Paket mentah Cozy Sound Sampler dan Simulator UI Kit LITE disimpan di luar Git. Berkas Lily juga dikecualikan sampai hak redistribusinya jelas. Build Rojo tidak memerlukan ketiganya.
### Cozy Sound Sampler (Free) — Badgertainment
- Sumber: `D:\cozy-sound-sampler-free-full.zip` → diekstrak ke `assets/audio/CozySoundSamplerFree/`.
- Isi: 50 SFX OGG (+ WAV 24-bit), 5 music loop OGG, `LICENSE.txt`, `README.txt`, `sounds.csv`, `tracks.csv`.
- Lisensi: boleh untuk proyek pribadi & komersial (game, app, video, stream), modifikasi boleh, kredit dihargai. **Dilarang menjual/membagikan file audio apa adanya atau sebagai bagian pack/library lain.**
- Catatan lisensi: audio di-generate dengan Stable Audio 3 (Stability AI Community License, komersial untuk pendapatan < USD 1 juta/tahun).
- Kualitas: SFX one-shot peak -1 dBFS; ambience ~-20 LUFS; musik ~-18 LUFS. Musik punya intro 2 bar lalu loop dari `loop_start_s` di `tracks.csv`.

Contoh pemetaan ke game:
| Kejadian | File |
|---|---|
| Panen jamur | `SFX/OGG/Farming/farm_crop_pop.ogg` |
| Tombol UI | `SFX/OGG/UI/ui_click_soft.ogg`, `ui_confirm.ogg` |
| Lempar (lepas) | `SFX/OGG/Magic/spell_cast_soft.ogg` |
| Spora kena | `SFX/OGG/Magic/sparkle_collect.ogg` |
| Meleset | `SFX/OGG/Fishing/bobber_plop.ogg` |
| Mutasi masuk koleksi | `SFX/OGG/Magic/level_up.ogg` + `Critters/fantasy_creature_happy.ogg` |
| Jalan rumput / kayu | `Footsteps/step_grass_walk.ogg`, `step_wood_walk.ogg` |
| Ambience | `Ambience/amb_spring_day.ogg` (loop, OGG saja) |
| Musik | `Music/OGG/spring_blossom_walk.ogg`, `village_morning_square.ogg`, `title_hearth_and_home.ogg` |

Catatan gaya: suara cozy realistis/lembut, bukan chiptune/stud toy. Bisa cocok dengan mood, tapi beda karakter dengan gaya brick.

### Lily-Paddling Down the Stream.wav
- Disalin ke `assets/audio/Lily-Paddling Down the Stream.wav`.
- Format: WAV PCM 44.1 kHz, stereo, 24-bit, durasi 56,0 dtk, 14,8 MB.
- **Sumber dan lisensi belum diketahui** — perlu dicek sebelum dipakai/diunggah.
- Format OGG lebih aman untuk upload audio Roblox; WAV 24-bit kemungkinan perlu dikonversi.

## Status unduhan (20 Des 2026)

| Aset | Status | Lokasi di ssets/ | Catatan |
|---|---|---|---|
| Cozy Sound Sampler (Free) | Terunduh + ekstrak | `audio/CozySoundSamplerFree/` | 50 SFX + 5 musik loop OGG (+ WAV), license & CSV ikut |
| Lily-Paddling Down the Stream.wav | Tersalin | `audio/Lily-Paddling Down the Stream.wav` | Lisensi belum diketahui |
| Simulator UI Kit LITE | Terunduh + ekstrak | `ui/simulator_ui_kit_lite/Clermont-Pixel-Co-Simulator-UI-Kit-LITE-v3.2/Roblox-Simulator-UI-Kit-LITE/` | Zip v3, Free, v3.2 tersimpan. Isi: 87 PNG, 38 SVG, icon set, 9-slice JSON/CSV, `Roblox-Studio/Native-Starter/SimulatorUI-Native-Starter-v3.2-Sunny.rbxm` + panduan. Lisensi: boleh monetisasi & modifikasi, dilarang redistribusi file mentah / upload ke Creator Store / training AI |
| Game UI Icon Pack 25 Icons | GAGAL — butuh akun Roblox | — | `assetdelivery` balas 401 "Authentication required". Unduh lewat Studio/Toolbox yang sudah login |
| Forest Pack | Terunduh | `research/store/ForestPack.rbxm` | 893 KB, binary rbxm; 83 MeshPart, 153.252 triangle, 13 script. Import lewat Studio lalu cek skala & hapus script tak perlu |
| Quicksand | Terunduh | `fonts/Quicksand-*.ttf` (Light/Regular/Medium/SemiBold/Bold) + `Quicksand-FontFamily.json` | TTF valid (magic 00 01 00 00), SIL OFL 1.1 |
| Yuruzuu's Open Source VFX | GAGAL — link mati | — | Semua 9 link Discord CDN balas 404. Thread JSON tersimpan di `research/raw/yuruzuu_vfx_full.json`; tidak ada mirror |
| Free Roblox Nature Game Kit (Forja) | GAGAL — butuh akun Forja | — | Halaman bilang "Free with a Forja account, no card needed"; tidak ada link langsung tanpa login |
