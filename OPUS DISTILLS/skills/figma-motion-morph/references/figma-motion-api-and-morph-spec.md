# Figma Motion API & Super-Smooth Morph Specification

Referensi teknis hasil verifikasi langsung di runtime Figma Desktop + `figma-bridge`.

---

## 1. Verified Figma Motion Plugin API Surface

### Timeline & Playback (Top-Level Frame)
```js
master.setTimelineDuration(master.id, totalSeconds); // WAJIB pass master.id sebagai argumen pertama!
master.playbackSettings = { autoplay: true, loop: true, muted: false };
```
*Catatan: Selalu gunakan `await figma.getNodeByIdAsync(id)`, jangan `figma.getNodeById(id)`.*

### Keyframe Track (`PROPERTY`)
```js
node.applyManualKeyframeTrack(
  { type: "PROPERTY", name: "SCALE_XY" },
  {
    baseValue: { type: "VECTOR", value: { x: 1, y: 1 } },
    keyframes: [
      { timelinePosition: 0, value: { type: "VECTOR", value: { x: 0.025, y: 0.025 } }, easing: { type: "HOLD" } },
      {
        timelinePosition: 0.38,
        value: { type: "VECTOR", value: { x: 1, y: 1 } },
        easing: { type: "CUSTOM_CUBIC_BEZIER", easingFunctionCubicBezier: { x1: 0.45, y1: 0, x2: 0.55, y2: 1 } }
      }
    ]
  }
);
```

- **Tipe `baseValue` & `value`:**
  - `OPACITY`, `ROTATION`, `CORNER_RADIUS`, `WIDTH`, `HEIGHT`, `PATH_TRIM_START`, `PATH_TRIM_END`: `{ type: "FLOAT", value: number }`
  - `SCALE_XY`, `TRANSLATION_XY`: `{ type: "VECTOR", value: { x: number, y: number } }`
- **Effect Track (`LAYER_BLUR`):**
  ```js
  node.effects = [{ type: "LAYER_BLUR", radius: 0, visible: true }];
  node.applyManualKeyframeTrack(
    { type: "INDEXED_ITEM", collection: "effects", index: 0, field: "RADIUS" },
    {
      baseValue: { type: "FLOAT", value: 0 },
      keyframes: [
        { timelinePosition: 0, value: { type: "FLOAT", value: 6 }, easing: { type: "HOLD" } },
        { timelinePosition: 0.34, value: { type: "FLOAT", value: 0 }, easing: { type: "CUSTOM_CUBIC_BEZIER", easingFunctionCubicBezier: { x1: 0.22, y1: 1, x2: 0.36, y2: 1 } } }
      ]
    }
  );
  ```
- **Easing Enum yang Valid:** `HOLD`, `LINEAR`, `EASE_IN`, `EASE_OUT`, `EASE_IN_AND_OUT`, `EASE_OUT_BACK`, `CUSTOM_CUBIC_BEZIER`.
- **Gotcha yang Ditemukan:**
  - `STEP` bukan easing valid (pakai `HOLD`).
  - `fills` color animation via `INDEXED_ITEM` tidak didukung untuk solid fill biasa -> pakai overlay `Bridge_Dot` untuk crossfade warna antar-scene.

---

## 2. Beat Choreography Matrix (`SCENE_DUR = 2.60s`)

Semua waktu di bawah relatif terhadap `t0 = i * 2.60` (`i = 0 .. N-1`):

| Waktu Relatif | Beat | Layer Aktif & Transform |
|---|---|---|
| `0.00 → 0.14s` | **Dot Bloom** | `Morph_Dot` (`0.55 → 1.35`, opacity `1 → 0`), `Car_Solid_Morph` muncul dari `ANCHOR` (`0.025 → 0.78, 0.88`, rot `-3°`, blur `6px`). |
| `0.14 → 0.38s` | **Liquid Settle** | `Car_Solid_Morph` settle ke posisi foto (`0, 0`), `SCALE_XY (1.0, 1.0)`, `ROTATION 0°`, `BLUR 0px`. Di `0.34s`, `Group_Photo_Car_Masked` nyala `100%` di bawahnya. |
| `0.34 → 0.60s` | **Color Dissolve** | `Car_Solid_Morph` opacity `1 → 0` (`SINE_IO`), menyingkap foto objek di dalam mask siluet tanpa celah background. |
| `0.44 → 1.06s` | **Organic Expand** | `Group_Photo_Full_Masked` nyala di bawah (`0.44–0.52s`), `Expand_Mask_Shape` mekar `0.72 → 5.2` (`SILK_OUT`) membuka seluruh foto + background. |
| `1.06 → 1.54s` | **Hero Hold** | Foto penuh tampil dengan subtle breathing zoom `1.0 → 1.028 → 1.0` (sinkron pada `Photo_Full` dan `Group_Photo_Car_Masked`). |
| `1.54 → 2.16s` | **Organic Collapse** | `Expand_Mask_Shape` menyusut kembali `5.2 → 0.72` (`FLUID_IO`), foto kembali terisolasi hanya di dalam siluet objek. |
| `2.00 → 2.26s` | **Silhouette Re-Fill** | `Car_Solid_Morph` opacity `0 → 1` (`SINE_IO`), lalu di `2.30s` `Group_Photo_Car_Masked` mati. |
| `2.24 → 2.60s` | **Return to Dot + Bridge** | `Car_Solid_Morph` menyusut ke `ANCHOR` (`1.0 → 0.025`, rot `+3°`, blur `6px`), `Morph_Dot` kembali, & `Bridge_Dot` warna scene berikutnya fade in `0 → 1` di `2.44–2.60s`. |

---

## 3. Checklist QA 3-Gate (Wajib Lulus Sebelum Handover)

1. **Gate 1 (Prep Frame):**
   - Semua frame sumber `1080×1440`, `clipsContent === true`.
   - `children.length === 1` per frame sumber (0 duplikat layer).
2. **Gate 2 (Vector & Color):**
   - Masing-masing vektor hanya `1` node `VECTOR` tertutup, `strokes.length === 0`, 1 solid fill.
   - Export PNG frame + vektor diverifikasi via native Vision read (`read` di OpenCode / `read_file` di Antigravity) — bagian tipis wajib (spion, sayap, antena, rambut/sudut) tidak terpotong; tidak ada objek luar ikut masuk.
3. **Gate 3 (Motion Audit):**
   - `master.timelines[0].duration === N * SCENE_DUR`.
   - `master.playbackSettings.loop === true`.
   - Setiap scene memiliki tepat `5` layer (`Group_Photo_Full_Masked`, `Group_Photo_Car_Masked`, `Car_Solid_Morph`, `Morph_Dot`, `Bridge_Dot`).
   - Seluruh keyframe track memiliki entry di `timelinePosition === 0` (zero frame-1 flicker).
   - `issues.length === 0`.
