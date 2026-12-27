# YaxStudio — Autonomous Multi-Style 2.5D Video Production Skill

Skill kit untuk **Google Antigravity** guna memproduksi video storytelling *faceless* bergaya sinematik **2.5D Motion Painting & Multi-Style Explainer** (*zero-extra-cost*) dari ide cerita hingga video final siap unggah (**Reels/TikTok 9:16**, **YouTube 16:9**, **Feed 1:1**, **Cinema 21:9**).

Didukung oleh **Google Flow (Google AI Pro)**, multi-engine narator lokal (**`edge_tts`**, **`studio_vo`** Broadcast Mastering, & **NVIDIA GPU OpenVoice v2**), renderer GPU **PyTorch CUDA 2.5D + FFmpeg (`h264_nvenc` / `h264_mf`)**, generator **Cover Thumbnail 9:16 otomatis**, eksportir **CapCut Desktop Draft** (Visual + VO + BGM + Subtitle), dan **Gen-2 Remotion Studio Engine**.

---

## 10 Gaya Visual (*Art Direction*)

Dikonfigurasi di `config/visual_styles.json` (otomatis mengatur *art DNA*, *motion DNA*, *negative constraints*, serta apakah tekstur kertas Xuan diterapkan saat render):

1. `shuimo_ink_wash` — Modern Shuimo Ink-Wash (*Shuimo Dongtai Man*)
2. `dark_cinematic_documentary` — Dark Cinematic Documentary
3. `3d_visual_explainer` — 3D Stylized Visual Explainer
4. `anime_metaphor` — Anime-Metaphor
5. `minimalist_sketch_explainer` — Minimalist Sketch & Paper-Cut
6. `whimsical_crayon_storybook` — Whimsical Crayon Storybook
7. `cobalt_riso_editorial` — Cobalt Riso Editorial
8. `kawaii_ink_doodle` — Kawaii Ink Doodle
9. `pastel_papercraft_diorama` — Pastel Papercraft Diorama
10. `custom` — Custom Visual Style (bebas tulis sendiri)

---

## Struktur Folder

```text
yaxstudio/
├── SKILL.md                    # Instruksi agen otonom Antigravity (/yaxstudio)
├── README.md                   # Dokumentasi penggunaan
├── config/
│   ├── visual_styles.json      # 10 preset gaya visual + kontrol paper_overlay
│   ├── persona.json            # Core Shuimo visual DNA, kamera, pencahayaan & audio
│   ├── thumbnail_persona.json  # Persona Viral Story Hook & Visual Director (Editorial/Storybook/Cinema/Netflix)
│   ├── presets.json            # 5 tema dunia cerita & 4 rasio platform
│   └── alt_styles_2026.json    # Arsip katalog referensi gaya visual alternatif 2026
├── scripts/
│   ├── generate_prompts.py     # Generator prompt pack Google Flow (Imagen + Veo) & cue sheet
│   ├── generate_vo.py          # Multi-engine VO lokal (edge_tts, studio_vo, openvoice_lib, openvoice_clone)
│   ├── render_video.py         # GPU CUDA 2.5D + FFmpeg NVENC/MFT hybrid Veo + .ass subtitle + chunking
│   ├── generate_thumbnail.py   # Generator Cover Thumbnail adaptif (Editorial, Storybook, Cinema 16:9, Netflix Key-Art)
│   ├── export_capcut.py        # Export ke CapCut Desktop Draft (visual, VO, BGM & subtitle)
│   └── sync_remotion.py        # Sinkronisasi storyboard.json & aset ke Remotion (style-aware FX)
└── remotion-engine/            # Gen-2 Remotion Studio Engine (React + TypeScript)
    ├── package.json
    ├── remotion.config.ts
    ├── tsconfig.json
    └── src/
        ├── index.ts
        ├── Root.tsx
        ├── YaxStudioVideo.tsx
        └── components/
            ├── InkParticles.tsx
            └── KineticCaption.tsx
```

---

## Prasyarat

- **Python 3.10+** (`edge-tts`, `Pillow`, `numpy`)
- **FFmpeg & FFprobe** tersedia di `PATH`
- *(Opsional — GPU Acceleration & Voice Cloning)* PyTorch CUDA + skill pendamping `/yaxstudio-openvoice` untuk `Cuda25DRenderer`, `studio_vo`, `openvoice_lib`, dan `openvoice_clone`
- *(Opsional — Remotion Engine)* **Node.js 18+/20+** (`npm install` di dalam `remotion-engine/`)

Instalasi dependensi dasar Python:
```powershell
python -m pip install edge-tts pillow numpy
```

---

## Instalasi sebagai Skill Antigravity

Clone repository ini ke folder skills Antigravity:

**Windows (PowerShell):**
```powershell
git clone https://github.com/husainaw/yaxstudio-kit.git "$env:USERPROFILE\.gemini\config\skills\yaxstudio"
```

**macOS / Linux:**
```bash
git clone https://github.com/husainaw/yaxstudio-kit.git ~/.gemini/config/skills/yaxstudio
```

Setelah terpasang, panggil langsung di Antigravity dengan `/yaxstudio`.

---

## Alur Produksi Cepat (CLI — Windows PowerShell 5.1 Compatible)

1. **Generate Prompt Pack (Google Flow Imagen + Veo):**
   ```powershell
   python scripts/generate_prompts.py --storyboard project/storyboard.json --out output/prompts
   ```
2. **Generate Voice-Over Lokal & Auto-Sync Durasi:**
   ```powershell
   python scripts/generate_vo.py --list-presets
   # Standar edge_tts:
   python scripts/generate_vo.py --storyboard project/storyboard.json --assets assets --engine edge_tts --voice id_male_epic
   # Broadcast mastering (studio_vo) atau OpenVoice v2 GPU (openvoice_lib / openvoice_clone):
   # python scripts/generate_vo.py --storyboard project/storyboard.json --assets assets --engine studio_vo --voice andrew_warm
   # python scripts/generate_vo.py --storyboard project/storyboard.json --assets assets --engine openvoice_lib --voice brahma_gravelly
   ```
3. **Siapkan Aset Visual dari Google Flow (`https://flow.google.com/`):**
   Simpan gambar diam di `assets/images/shot_01.png` (`.jpg`/`.jpeg`/`.webp` juga didukung) atau klip Veo di `assets/clips/shot_01.mp4`.
4. **Render Video Final Native (GPU CUDA + NVENC/MFT + FFmpeg):**
   ```powershell
   python scripts/render_video.py --storyboard project/storyboard.json --assets assets --out output/final.mp4 --subtitle-style outline
   ```
   - Mode cepat (`--fast`) aktif secara default; gunakan `--no-fast` untuk 2x oversampling.
   - Akselerasi otomatis: `--gpu-motion auto` (PyTorch CUDA → CPU) dan `--encoder auto` (`h264_nvenc` → Windows `h264_mf` → `libx264`).
   - Mode uji cepat tanpa aset manual: tambahkan `--demo`.
   - Iterasi cepat subtitle/audio tanpa render ulang video: tambahkan `--reuse-video`.
   - Video panjang YouTube 5–10+ menit: gunakan `--workers 2 --chunk-size 10`.
5. **Generate Cover Thumbnail Adaptif (Auto: Editorial / Storybook / Cinema 16:9, atau `--mode netflix`):**
   ```powershell
   python scripts/generate_thumbnail.py --storyboard project/storyboard.json --mode auto --image assets/images/shot_01.jpg --out output/thumbnail_9x16.png --eyebrow "DIARY · KALAMANA BERCERITA" --line1 "HOOK BARIS 1," --line2 "HOOK BARIS 2" --highlight "KATA KUNCI."
   # Atau gaya Poster Film Netflix (9:16 / 16:9):
   # python scripts/generate_thumbnail.py --mode netflix --ratio 16:9 --image assets/images/shot_13.jpg --out output/thumbnail_netflix.png --line1 "DOA MALAM" --highlight "PULANGKAN IBU"
   # Atau gaya YouTube Viral Clean High-CTR (16:9 / 9:16):
   # python scripts/generate_thumbnail.py --mode youtube_viral --ratio 16:9 --image assets/images/shot_04.jpg --out output/thumbnail_yt_viral.png --line1 "SATU PAGI" --line2 "KETIKA TAKUT" --highlight "JADI BERANI!"
   ```
6. **Opsional — Export CapCut Desktop Draft:**
   ```powershell
   python scripts/export_capcut.py --storyboard project/storyboard.json --assets assets --out output/capcut_draft
   ```
7. **Opsional — Gen-2 Remotion Studio Engine:**
   ```powershell
   python scripts/sync_remotion.py --storyboard project/storyboard.json --assets assets --subtitle-style outline
   cd remotion-engine
   npm install
   npm run studio   # Preview interaktif di browser
   npm run render   # Render final via Remotion
   ```
