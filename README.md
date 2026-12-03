# YaxStudio — Autonomous Multi-Style 2.5D Video Production Skill

Skill kit untuk **Google Antigravity** guna memproduksi video storytelling *faceless* bergaya sinematik **2.5D Motion Painting & Multi-Style Explainer** (*zero-extra-cost*) dari ide cerita hingga video final siap unggah (**Reels/TikTok 9:16**, **YouTube 16:9**, **Feed 1:1**, **Cinema 21:9**).

Didukung oleh **Google Flow (Google AI Pro)**, narator gratis **`edge-tts`**, renderer lokal **Python + FFmpeg**, eksportir **CapCut Desktop Draft**, dan **Gen-2 Remotion Studio Engine**.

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
├── SKILL.md                  # Instruksi agen otonom Antigravity (/yaxstudio)
├── README.md                 # Dokumentasi penggunaan
├── config/
│   ├── visual_styles.json    # 10 preset gaya visual + kontrol paper_overlay
│   ├── persona.json          # Core Shuimo visual DNA, kamera, pencahayaan & audio
│   ├── presets.json          # 5 tema dunia cerita & 4 rasio platform
│   └── alt_styles_2026.json  # Katalog referensi gaya visual alternatif 2026
├── scripts/
│   ├── generate_prompts.py   # Generator prompt pack Google Flow (Imagen + Veo) & cue sheet
│   ├── generate_vo.py        # Narator neural gratis via edge-tts + auto-sync durasi shot
│   ├── render_video.py       # Native FFmpeg 2.5D Ken Burns/Parallax + Veo hybrid + .ass subtitle
│   ├── export_capcut.py      # Export ke CapCut Desktop Draft (draft_content.json)
│   └── sync_remotion.py      # Sinkronisasi storyboard.json & aset ke Remotion Engine
└── remotion-engine/          # Gen-2 Remotion Studio Engine (React + TypeScript)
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
- **Node.js 20+** *(opsional, khusus untuk Gen-2 Remotion Studio Engine)*

Instalasi dependensi Python:
```bash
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

## Alur Produksi Cepat (CLI)

1. **Generate Prompt Pack (Google Flow Imagen + Veo):**
   ```powershell
   python scripts/generate_prompts.py --storyboard project/storyboard.json --out output/prompts
   ```
2. **Generate Voice-Over Gratis (`edge-tts`) & Auto-Sync Durasi:**
   ```powershell
   python scripts/generate_vo.py --storyboard project/storyboard.json --assets assets --voice id_male_epic
   ```
   *(Jalankan `--list-presets` untuk melihat 10 preset suara gratis: Native ID, Multilingual, EN, ZH.)*
3. **Generate Visual di Google Flow (`https://flow.google.com/`):**
   Simpan gambar diam di `assets/images/shot_01.png` (`.jpg`/`.webp`) atau klip Veo di `assets/clips/shot_01.mp4`.
4. **Render Video Final Native (FFmpeg):**
   ```powershell
   python scripts/render_video.py --storyboard project/storyboard.json --assets assets --out output/final.mp4 --subtitle-style outline
   ```
   - Gunakan `--reuse-video` untuk mempercepat re-render saat mengubah subtitle, VO, atau BGM.
   - Untuk video panjang YouTube 5–10+ menit, gunakan `--fast --workers 2 --chunk-size 10`.
5. **Opsional — Export CapCut Desktop Draft:**
   ```powershell
   python scripts/export_capcut.py --storyboard project/storyboard.json --assets assets --out output/capcut_draft
   ```
6. **Opsional — Gen-2 Remotion Studio Engine:**
   ```powershell
   cd remotion-engine
   npm install
   npm run studio   # Preview interaktif di browser
   npm run render   # Render final via Remotion
   ```
