# higanbana-ascii

Animasi 3D ASCII bunga **Red Spider Lily (*Higanbana*)** menggunakan Python (`tkinter`, `numpy`, dan `Pillow`).

Menampilkan 6 tangkai bunga *Higanbana* dengan kelopak merah melengkung yang disusun dari teks `"higanbana "`, benang sari panjang berujung emas, efek *glitch-reveal* saat mekar, *neon bloom*, serta animasi kamera 3D yang berputar dan *zoom-in* secara otomatis.

## Persyaratan

- Python 3.9+ (dengan modul bawaan `tkinter`)
- `numpy`
- `Pillow`

## Cara Pakai

1. **Clone repository ini:**
   ```bash
   git clone https://github.com/AdhaRafi/higanbana-ascii.git
   cd higanbana-ascii
   ```

2. **Install library yang dibutuhkan:**
   ```bash
   pip install numpy pillow
   ```
   *(Catatan untuk pengguna Linux: jika `tkinter` belum ada, install juga `sudo apt install python3-tk`.)*

3. **Jalankan animasi:**
   ```bash
   python higanbana.py
   ```

## Kontrol & Kustomisasi

- **Keluar dari jendela animasi:** Tekan tombol `Esc` atau klik tombol tutup (`X`) pada jendela.
- **Mengganti teks pada kelopak bunga:** Buka `higanbana.py` lalu ubah variabel `MESSAGE` di bagian atas kode:
  ```python
  MESSAGE = "higanbana "
  ```
