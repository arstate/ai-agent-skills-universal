---
name: figma-motion-morph
description: "Autonomous Figma Motion Morph Engine (/figma-motion-morph): Mandatory Ask-First super-detailed Discovery Gate -> 5-phase gated pipeline from 1-frame-1-image prep, BiRefNet-HRSOD object segmentation + SVG vectorization (1 solid fill layer), visual crop QA, native Figma Motion draft choreography, to anti-ghosting silky morph polish & automated keyframe QA."
---

# `figma-motion-morph` — Autonomous Photo-to-Silhouette Motion Morph in Figma

Skill spesialis untuk membuat animasi transisi **Dot → Solid Object Silhouette → Masked Photo Reveal → Full-Frame Organic Expand → Seamless Reverse Loop** langsung di **Figma Motion** via `figma-bridge` (`ws://127.0.0.1:4395/server`).

> **Prinsip Utama:**
> 1. **WAJIB TANYA DETAIL DULU (Fase 0 — Ask-First Gate)** sebelum menyentuh canvas/vektor/motion! Inspeksi Figma selection sekilas, lalu pakai tool tanya user (`question` di OpenCode / `ask_question` di Antigravity) menanyakan semua parameter penting secara terstruktur.
> 2. **Autonomous End-to-End Loop**: Setelah user menjawab brief di Fase 0, eksekusi **Fase 1 → Fase 5** secara otonom berurutan melewati **3 Gate QA** sampai hasil final terverifikasi mulus (`issues: []`) tanpa berhenti di tengah kecuali ada kendala visual kritis.
> 3. **Harness-Adaptive Execution:**
>    - **Read/Inspect gambar & file:** gunakan `read` (OpenCode), `read_file` (Antigravity), atau `Read` (Claude/Cursor).
>    - **Figma Bridge:** pakai Code Mode (`execute` -> `tools["figma-bridge"].*`) jika namespace `figma-bridge` tersedia, atau WebSocket relay `ws://127.0.0.1:4395/server` (`bun -e`) untuk payload ekspor besar / Plugin API penuh (`applyManualKeyframeTrack`, `createNodeFromSvg`).
>    - **Temp Folder:** gunakan `TMP_VEC_DIR="${TMPDIR:-/tmp/antigravity}/morph_vec"` (buat via `mkdir -p "$TMP_VEC_DIR"`).

---

## 0. Fase 0 — Mandatory Ask-First Discovery Gate (WAJIB SEBELUM EKSEKUSI)

**DILARANG keras langsung membuat frame, mengekspor gambar, atau memasang animasi sebelum user menjawab pertanyaan detail di bawah ini.**

Langkah Fase 0:
1. Cek koneksi `figma-bridge` + `get_selection` + `get_basic_info` (read-only) agar tahu jumlah gambar/frame yang sedang di-select user dan ukuran eksistingnya.
2. Jika selection kosong atau plugin offline, minta user buka `figma-bridge` dan select gambar/frame target dulu.
3. Panggil tool pertanyaan interaktif (`question` / `ask_question`) dengan pertanyaan lengkap mencakup **7 aspek wajib** di bawah (boleh dalam 1–2 batch, masing-masing opsi jelas + rekomendasi):

| No | Aspek yang Wajib Ditanyakan | Opsi / Detail Pertanyaan ke User |
|---|---|---|
| 1 | **Ukuran & Rasio Frame** | Ikuti frame selection (`W×H`), `1080×1440` (IG Feed 3:4), `1080×1920` (Reels/TikTok 9:16), `1920×1080` (Landscape 16:9), `1080×1080` (Square 1:1), atau custom. |
| 2 | **Subjek Utama & Isolasi Objek** | Objek apa yang mau dimorph? (Mobil/Produk/Orang/Makanan/Hewan/Arsitektur). Fokus **1 objek tunggal terbesar** (`--keep-components 1`), atau **multi-objek/aksesoris** (`--keep-components 2+`), plus bagian detail tipis yang wajib dijaga (spion, sayap, rambut, tali, dll). |
| 3 | **Gaya Warna Siluet Vektor** | **Auto-sample warna dominan subjek** tiap frame, **1 warna seragam brand** (mis. hijau `#1F8A3B` ala referensi *Adi*, putih, kuning, dll), atau **warna kustom per frame**. |
| 4 | **Background Kanvas & Susunan** | Warm Cream `#EAE7DA` (default gaya *Adi*), Putih `#FFFFFF`, Hitam/Dark `#0D1321`, atau hex custom; plus apakah perlu tetap simpan frame satuan (`Frame 1..N`) selain `Master Morph Frame`. |
| 5 | **Tempo, Durasi, & Personality Motion** | **Super Smooth / Luxury** (`2.6s/scene` — default paling halus), **Balanced** (`2.0s/scene`), **Snappy / TikTok Fast** (`1.4s–1.8s/scene`), atau durasi custom. |
| 6 | **Detail Efek Morph & Kamera** | Pakai **Full Polish Package** (`Dot -> Liquid Stretch -> Blur 6px -> Masked Reveal -> Expand -> Subtle Ken Burns 1.028x -> Seamless Bridge Loop`), **Minimal Clean** (tanpa rotasi/blur), atau tambah efek ekstra (rotasi lebih kuat / hold lebih lama). |
| 7 | **Mode Eksekusi Loop** | **Full Auto sampai Final (`issues: []`)** tanpa jeda (direkomendasikan setelah brief clear), atau **Pause di Gate 2** (cek vektor & warna dulu sebelum lanjut motion). |

4. Setelah user menjawab, rangkum singkat **Brief Spec Final** di awal langkah lalu langsung jalankan **Agent Execution Loop (Fase 1 → Fase 5)** sampai tuntas!

---

## 1. Prasyarat & Engine Rules (Verified)

1. **Koneksi `figma-bridge`**: Pastikan relay `127.0.0.1:4395` & plugin Figma aktif (`get_basic_info` / `get_selection`). Gunakan `await figma.getNodeByIdAsync(id)` (JANGAN pakai `figma.getNodeById` karena `documentAccess: dynamic-page` melempar error).
2. **Ekspor & Payload Besar**: Tool MCP `export_node` atau `get_screenshot` bisa mengembalikan `null` jika payload gambar besar. **Wajib** kirim via WebSocket client (`bun -e` ke `ws://127.0.0.1:4395/server`) atau baca file PNG lokal hasil export sebelum inspeksi dengan native file-read (`read` / `read_file`).
3. **Kemampuan & Batasan Native Figma Motion API**:
   - Timeline dipasang di top-level frame: `master.setTimelineDuration(master.id, totalDur)` dan `master.playbackSettings = { autoplay: true, loop: true, muted: false }`.
   - Track keyframe dipasang dengan: `node.applyManualKeyframeTrack({ type: "PROPERTY", name }, { baseValue, keyframes })`.
   - `PROPERTY` valid: `OPACITY`, `SCALE_XY`, `TRANSLATION_XY`, `ROTATION`, `CORNER_RADIUS`, `WIDTH`, `HEIGHT`, `PATH_TRIM_START`, `PATH_TRIM_END`.
   - `effects` blur valid: `{ type: "INDEXED_ITEM", collection: "effects", index: 0, field: "RADIUS" }` (node wajib sudah punya `{ type: "LAYER_BLUR", radius: 0, visible: true }`).
   - `easing.type` valid: `HOLD`, `LINEAR`, `EASE_IN`, `EASE_OUT`, `EASE_IN_AND_OUT`, `EASE_OUT_BACK`, `CUSTOM_CUBIC_BEZIER`. *(Note: `STEP` invalid; `fills` color track belum didukung di runtime -> atasi dengan `Bridge_Dot`)*.
   - `baseValue` **WAJIB object** (`{ type: "FLOAT", value: 1 }` atau `{ type: "VECTOR", value: { x: 1, y: 1 } }`), jangan angka/array mentah.
   - **TIDAK ADA vertex-path morph (`vectorNetwork`)** di Figma Motion -> efek morph dicapai lewat koordinasi `Car_Solid_Morph` (`TRANSLATION_XY` + asymmetric `SCALE_XY` + `ROTATION` + `LAYER_BLUR`) + `Morph_Dot`/`Bridge_Dot` + Mask Z-Order.

## 1A. Adaptasi Otomatis ke Subjek & Rasio Apapun (Generalization Rules)

Skill ini **tidak terikat ke mobil atau ukuran `1080×1440`**. Agent wajib menyesuaikan otomatis berdasarkan input user:

1. **Resolusi & Rasio Frame**:
   - Baca `W = template.width`, `H = template.height` langsung dari frame selection user (`1080×1440` IG/TikTok, `1080×1920` Reels/Shorts, `1920×1080` YouTube, `1080×1080` Square, dll).
   - Hitung `ANCHOR_X`, `ANCHOR_Y` otomatis dari **rata-rata pusat massa `(cx, cy)`** seluruh objek di scene (bukan hardcode `540, 805`).
   - Hitung `expandMaxScale` dinamis agar `Expand_Mask_Shape` selalu menutup 4 sudut kanvas `W×H` (formula aman: `Math.max(5.5, Math.ceil(Math.hypot(W, H) / Math.min(expW, expH) * 2.2))`).
2. **Jenis Subjek & Penamaan Layer**:
   - Bekerja untuk objek apapun: **produk, sepatu, orang/model, makanan, bangunan/gerbang, hewan, kendaraan**.
   - Pakai penamaan generik rapi: `Subject_Vector_Silhouette`, `Subject_Solid_Morph_{i}`, `Group_Photo_Subject_Masked_{i}` (atau spesifik konteks user).
   - Untuk subjek dengan banyak detail terpisah (mis. manusia + tas, atau 2 objek berdampingan), cek apakah perlu `--keep-top-k` komponen terbesar, atau cukup 1 komponen terbesar kalau latar ramai.
3. **Palet Warna & Mood**:
   - Default background kanvas: Warm Cream `#EAE7DA` (bisa override sesuai brief user, mis. `#0D1321` untuk dark luxury atau warna brand).
   - Default warna vektor: auto-sample warna dominan subjek (bisa override seragam 1 warna brand, mis. semua hijau `#1F8A3B` seperti gaya asli *Adi*).
4. **Tempo / Personality Motion**:
   - **Snappy / Reels** (`1.8s/scene`): `0.25s` morph in → `0.70s` hold → `0.30s` collapse.
   - **Super Smooth / Luxury** (`2.6s/scene`, default): `0.38s` morph in → `0.50s` expand → `0.48s` hold → `0.62s` collapse.

---

## 2. Alur Eksekusi Wajib (5 Fase Berurutan)

### Fase 1 — Prep Kanvas (`1 Frame = 1 Image`) & Ekspor
1. Cek selection user via `get_selection` (`figma-bridge`).
2. Jika masih terpisah antara template frame & gambar, klon frame target (mis. `1080×1440`, `clipsContent = true`) sejajar horizontal (`gap: 80px`), masukkan **tepat 1 image per frame** (`x=0, y=0`, `resize(W, H)`, `scaleMode: "FILL"`).
3. **Wajib Audit Duplikat**: Cek `frame.children` setiap frame. Jika `template.clone()` ikut menggandakan child dari frame pertama, hapus layer duplikat agar **1 frame = 1 image bersih**.
4. Export semua frame ke PNG `scale: 1` via `ws://127.0.0.1:4395/server` (`export_node`) ke `"${TMPDIR:-/tmp/antigravity}/morph_vec/frame{i}.png"`.

**Gate 1:** Semua frame punya `childrenCount === 1` dan file PNG lokal tersimpan valid.

---

### Fase 2 — Segmentasi, Vektorisasi (1 Fill Layer), & Sampling Warna
Jalankan `scripts/segment_and_vectorize.py` **per-frame + `gc.collect()`** (menghindari OOM `Exit 137` pada `birefnet-hrsod`):

1. **Segmentasi**: Gunakan `rembg` (`new_session("birefnet-hrsod")`).
2. **Inspeksi Mask Overlay**: Buat preview overlay (mask hijau + contour merah di-crop ke bounding box objek) dan cek dengan `read` / `read_file`.
   - **Fallback Area Tipis/Gelap**: Jika bagian tipis (mis. rear wing gelap/bercampur latar ramai) terpotong, crop ketat area objek + jalankan `cv2.grabCut` di ROI yang terpotong lalu gabungkan kembali ke komponen utama.
   - **Auto-Retry Loop**: Jika di preview mask ada bagian wajib (sesuai jawaban user di Fase 0) yang masih terpotong atau ada noise ikut masuk, **perbaiki mask otomatis & re-generate SVG** sebelum lanjut ke Fase 3.
3. **Anti-Noise Exterior**: Jalankan `cv2.connectedComponentsWithStats` → pertahankan top-K komponen sesuai brief Fase 0 (`--keep-components`, default `1` untuk membuang cone jalan, tiang, atau kendaraan latar).
4. **Vectorization (`1 Layer, 1 Solid Fill, 0 Stroke`)**:
   - `cv2.GaussianBlur(clean_alpha, (3, 3), 0.6)` → `skimage.measure.find_contours(0.5)` → filter `area >= 150` (menjaga lubang internal valid seperti kolong spoiler).
   - `cv2.approxPolyDP(eps=0.55)` → konversi ke 1 SVG `<path fill-rule="evenodd" clip-rule="evenodd">` dengan kurva Cubic Bezier (`tension=0.22`) dan deteksi sudut tajam (`cos_a < 0.78` pakai `L`).
   - Sekalian generate **`expanded` mask** (`cv2.dilate` ellipse `191×191`, `eps=8.0`) untuk animasi pembuka latar.
5. **Color Sampling Dominan**:
   - Cek rasio body putih (`S < 38 & V > 195`): jika `> 24%` foreground, ambil persentil ke-65 (`white_body`), atau jika objek punya aksen warna spesifik yang diminta user (mis. stripe biru), filter rentang Hue HSV aksen tersebut.
   - Selain itu, ambil cluster Hue paling dominan pada pixel cat terang (`S > 80 & V > 125`), lalu ambil median bagian sunlit (`V >= percentile 55`) agar warna vektor cerah sesuai cat asli (tidak kusam karena bayangan/ban).

---

### Fase 3 — Import Vektor ke Figma & Visual QA 2
1. Import SVG per frame dengan `figma.createNodeFromSvg(svg)`.
2. Ambil **1 node `VECTOR` saja** (`imported.findOne(n => n.type === "VECTOR")`), masukkan ke frame sumber pada `(x, y)` eksak, set `fills = [{ type: "SOLID", color, opacity: 1 }]`, `strokes = []`, lalu `imported.remove()`.
3. **Gate 2 (Wajib Visual Check)**: Export ulang frame yang sudah berisi vektor (`scale: 1`), buat grid crop `batch_verify.png`, lalu baca lewat `read` / `read_file`. Pastikan:
   - Kontur luar presisi mengikuti subjek (bagian detail wajib dari Fase 0 masuk utuh).
   - Tidak ada objek luar/noise ikut ter-vektor.
   - Warna fill sesuai pilihan user di Fase 0.
   - Jika ada cacat kontur/warna, **loop perbaiki otomatis & re-verify** sampai bersih. Jika user memilih *"Pause di Gate 2"* di Fase 0, tampilkan hasil ke user untuk ACC; jika memilih *"Full Auto sampai Final"*, langsung lanjut ke Fase 4 & 5.

---

### Fase 4 — Draft Native Figma Motion Choreography
Buat 1 top-level master frame baru (mis. `StopMotion_Morph_{N}Items`, `1080×1440`, background warm cream `#EAE7DA` / `{ r: 0.9176, g: 0.9059, b: 0.8549 }`).
Susun `N` child frame `Scene_{i}` (masing-masing `1080×1440`, `clipsContent = true`) dengan timeline `N * sceneDur`.

**Aturan Wajib Draft Motion:**
- **Anchor Bersama**: Semua titik masuk/keluar memakai 1 titik anchor tengah yang sama (mis. `ANCHOR_X = 540, ANCHOR_Y = 805`) agar transisi antar-scene tidak melompat ke posisi berbeda.
- **Keyframe `t = 0` Wajib**: Semua layer yang baru muncul di `t0 > 0` **wajib** memiliki keyframe awal di `t = 0` dengan nilai start-state + easing `HOLD` supaya tidak berkedip di frame pertama.
- **Scene Visibility Gate**: `Scene_{i}` memakai `OPACITY` `HOLD`: `0 → 1` di `t0`, `1 → 0` di `tEnd`.

---

### Fase 5 — Anti-Ghosting Polish ("Super Smooth" Spec) & Gate 3 QA
Jika draft terasa patah/berbayang (*ghosting*), terapkan **5 Hukum Super Smooth** (`2.6s/scene`):

1. **Single Silhouette Only (Zero Double-Ghosting)**:
   - **DILARANG** crossfade 2 vektor berbeda bentuk (mis. `Blob_Morph` ke `Car_Solid_Morph`) saat skala sedang membesar.
   - Gunakan **1 `Car_Solid_Morph` tunggal** yang meluncur dari `ANCHOR` dengan `TRANSLATION_XY: (dx, dy) → (0, 0)`, asymmetric liquid stretch `SCALE_XY: (0.025, 0.025) → (0.78, 0.88) → (1.0, 1.0)`, `ROTATION: -3° → 0°`, dan `LAYER_BLUR: 6px → 0px`.
2. **Z-Order Mask Anti-Seam (Urutan Layer Bawah ke Atas)**:
   1. `Group_Photo_Full_Masked` (bawah) — foto full dimask oleh `Expand_Mask_Shape` (`SCALE_XY: 0.72 → 5.2` dengan bezier `0.22, 1, 0.36, 1`).
   2. `Group_Photo_Car_Masked` (tengah) — foto di dalam siluet mobil eksak, **wajib sync `SCALE_XY: 1.0 → 1.028 → 1.0`** persis sama dengan `Photo_Full` di bawahnya agar tepi mobil tidak bergeser saat background terbuka.
   3. `Car_Solid_Morph` (atas) — tetap `OPACITY: 1` sampai `Group_Photo_Car_Masked` aktif `100%` (`0.34s`), baru dissolve halus (`0.34s → 0.60s`) supaya tidak ada celah transparan tembus background krem.
   4. `Morph_Dot` — dot awal di `ANCHOR` (`SCALE_XY: 0.55 → 1.35`, fade out di `0.14s`).
   5. `Bridge_Dot` — dot warna scene berikutnya yang crossfade masuk di `0.16s` terakhir tiap scene (`tEnd - 0.16 → tEnd`) sehingga loop `N → 1` mulus tanpa kedip warna.
3. **Kurva Easing Halus**: Gunakan `CUSTOM_CUBIC_BEZIER`:
   - `SILK_OUT`: `(0.22, 1, 0.36, 1)`
   - `EXPO_OUT`: `(0.16, 1, 0.3, 1)`
   - `SINE_IO`: `(0.45, 0, 0.55, 1)`
   - `FLUID_IO`: `(0.65, 0, 0.35, 1)`
4. **Gate 3 — Audit Keyframe Otomatis (Self-Heal Loop)**: Jalankan script inspeksi `manualKeyframeTracks` pada seluruh scene & layer. Jika ada `issues.length > 0`, **perbaiki otomatis dan ulangi audit** sampai `issues.length === 0`:
   - Setiap scene punya `5` layer wajib (`Group_Photo_Full_Masked`, `Group_Photo_Car_Masked`, `Car_Solid_Morph`, `Morph_Dot`, `Bridge_Dot`).
   - Semua track memiliki keyframe di `t = 0`.
   - `Expand_Mask_Shape` max scale mencukupi menutup 4 sudut kanvas `W×H` (formula dinamis `>= 5.2`).
   - `master.timelines[0].duration === N * sceneDur` dan `playbackSettings.loop === true`.

---

## 3. Bundled Scripts & References

- `scripts/segment_and_vectorize.py` — CLI Python hemat-RAM untuk segmentasi per-frame (`birefnet-hrsod`), single-component cleanup, SVG smooth Bezier + expanded mask generator, dan HSV dominant color sampler.
- `references/figma-motion-api-and-morph-spec.md` — Referensi lengkap schema `applyManualKeyframeTrack`, timeline timing matrix per beat (`0.00s–2.60s`), dan checklist QA 3-Gate.

---

## 4. Format Laporan Akhir ke User

1. **Status Gate 1–3**: Ringkas jumlah frame, ID vektor & hex warna per frame, dan ID master frame motion + hasil `issues: []`.
2. **Timeline & Loop Spec**: Durasi total, durasi per scene, titik anchor, dan efek aktif.
3. **Cara Preview & Ekspor**: Pilih master frame -> aktifkan **Motion Mode** di toolbar Figma -> **Play** (`Space`); ekspor lewat **Export → Animated → MP4 / WebM / GIF**.
