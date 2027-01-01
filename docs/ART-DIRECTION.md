# Throw Shroom for Animals — Art Direction (dari referensi ChatGPT)

Referensi utama: concept sheet "stud toy" dari riset ChatGPT (gambar contoh, 15 Apr).
Status: arah gaya diasumsikan cocok; belum ada aset final.

## Ciri gaya
- Mainan blok / brick stud: semua objek dari balok tebal ber-bevel dengan **stud persegi**
  di permukaan atas/samping (gaya classic Roblox / brick toy).
- Warna cerah pastel-hangat: krem, cokelat kayu, hijau daun, aksen merah/kuning/ungu/biru/pink/emas.
- Shading: plastik/clay lembut, AO halus, tanpa tekstur realistis.
- Gather: bentuk simple, detail minimal, terbaca jelas dari kamera ~15–25 stud.
- Karakter: muka lucu simple (mata hitam + highlight, pipi pink, mulut kecil).

## Palet perkiraan (dari gambar, kira-kira)
- Krem badan/panel: `#FFEBD0` / `#FFF4DC`
- Krem gelap/bayangan: `#E8CFA8`
- Pink telinga/pipi: `#F2A0A0`
- Hijau daun terang: `#93D24E`, hijau sedang `#7FC241`, hijau tua `#5EA92F`
- Cokelat kayu: `#B5662F`, gelap `#7A4520`
- Emas/glow: `#FFCF4A`, kilau pucat `#FFF3B0`
- Jamur tier: merah `#E5443A`, kuning `#FFC02E`, ungu `#9B4FD1`,
  biru `#2E9BE0`, pink `#F073B4`, emas `#FFE066`

## Mapping ke game
- **Kelinci Briar**: kelinci krem blok + tunas daun hijau di punggung/samping.
  Versi normal: tanpa daun. Versi mutasi: daun tumbuh (animasi tween).
- **Jamur 6 tier** (cocok dengan tier yang sudah ada):
  Spore = merah, Sprout = kuning, Mycelial = ungu, Biolume = biru, Fungal Lord = pink,
  Primordial = emas glow.
- **Map props**: pohon hijau/kuning/pink, semak bunga/beri, rumput, bunga putih/kuning/pink,
  papan tanda kayu, pagar kayu, peti harta (bisa untuk hadiah/klaim harian nanti).
- **VFX**: kilau emas (bintang + titik) untuk koleksi/mutasi berhasil.
- **UI**:
  - Panel utama: bingkai kayu stud + bagian dalam krem, aksen daun hijau di sudut.
  - Tombol: rounded-rect hijau dengan stud di sudut.
  - Card: kartu krem outline cokelat, area ikon + label di bawah.
  - Ikon: tile krem rounded — jamur, muka kelinci, tunas, kilau, keranjang.
  - Palet UI: krem + cokelat kayu + hijau daun + emas.

## Catatan build
- Gambar referensi adalah konsep AI, bukan aset siap pakai. Harus dibangun ulang
  di Roblox: Model dari Part/stud textur untuk map & karakter, ImageLabel/Button
  vektor untuk UI, ParticleEmitter untuk kilau.
- Ukuran ikut skala stud di `docs/GAME-THEME.md` (kelinci ~4 stud, jamur ~2–2,5,
  papan 12×7).
- Lisensi aset itch.io dicek terpisah sebelum dipakai.
