#!/usr/bin/env python3
"""
Memory-safe per-frame object segmentation, dominant paint sampling,
1-fill-layer SVG silhouette + expanded reveal mask generator for figma-motion-morph.

Usage:
  python3 segment_and_vectorize.py --input frame1.png --out-dir "${TMPDIR:-/tmp/antigravity}/morph_vec" --key frame1 --frame-id 1067:2
"""

import argparse
import gc
import json
import os
import cv2
import numpy as np
from PIL import Image
from rembg import new_session, remove
from skimage import measure


def rdp_simplify(pts: np.ndarray, eps: float = 0.55) -> np.ndarray:
    arr = pts.astype(np.float32).reshape(-1, 1, 2)
    approx = cv2.approxPolyDP(arr, eps, True)
    return approx.reshape(-1, 2)


def pts_to_smooth_svg_path(pts: np.ndarray, tension: float = 0.22) -> str:
    n = len(pts)
    if n < 3:
        return ""
    d = [f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"]
    for i in range(n):
        p0 = pts[(i - 1) % n]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n]
        v1 = p1 - p0
        v2 = p2 - p1
        v3 = p3 - p2
        n1, n2, n3 = np.linalg.norm(v1), np.linalg.norm(v2), np.linalg.norm(v3)
        if n2 < 1e-3:
            continue

        def is_corner(va, na, vb, nb):
            if na < 1e-3 or nb < 1e-3:
                return True
            return np.clip(np.dot(va, vb) / (na * nb), -1.0, 1.0) < 0.78

        c1 = is_corner(v1, n1, v2, n2)
        c2 = is_corner(v2, n2, v3, n3)
        if c1 and c2:
            d.append(f"L {p2[0]:.2f} {p2[1]:.2f}")
        else:
            t1 = (p2 - p0) * tension if not c1 else (p2 - p1) * 0.1
            t2 = (p3 - p1) * tension if not c2 else (p2 - p1) * 0.1
            cp1 = p1 + t1
            cp2 = p2 - t2
            d.append(f"C {cp1[0]:.2f} {cp1[1]:.2f} {cp2[0]:.2f} {cp2[1]:.2f} {p2[0]:.2f} {p2[1]:.2f}")
    d.append("Z")
    return " ".join(d)


def mask_to_svg(alpha_float: np.ndarray, blur_k: int = 3, sigma: float = 0.6, eps: float = 0.55, min_area: float = 150.0):
    sm = cv2.GaussianBlur(alpha_float.astype(np.float32), (blur_k, blur_k), sigma)
    raw_contours = measure.find_contours(sm, 0.5)
    kept = []
    for rc in raw_contours:
        xy = np.column_stack([rc[:, 1], rc[:, 0]])
        area = cv2.contourArea(xy.astype(np.float32))
        if area >= min_area:
            kept.append((area, xy))
    kept.sort(key=lambda x: x[0], reverse=True)
    if not kept:
        raise RuntimeError("No contour found above min_area")

    all_pts = [rdp_simplify(xy, eps=eps) for _, xy in kept]
    concat = np.vstack(all_pts)
    min_x, min_y = concat.min(axis=0)
    max_x, max_y = concat.max(axis=0)
    w, h = float(max_x - min_x), float(max_y - min_y)

    cmds = [pts_to_smooth_svg_path(s - np.array([min_x, min_y]), tension=0.22) for s in all_pts]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.2f}" height="{h:.2f}" '
        f'viewBox="0 0 {w:.2f} {h:.2f}"><path fill-rule="evenodd" clip-rule="evenodd" '
        f'fill="#FFFFFF" d="{" ".join(cmds)}"/></svg>'
    )
    return svg, round(float(min_x), 2), round(float(min_y), 2), round(w, 2), round(h, 2), [round(float(a), 1) for a, _ in kept]


def sample_dominant_color(rgba: np.ndarray):
    rgb = rgba[:, :, :3]
    alpha = rgba[:, :, 3]
    fg = rgb[alpha > 200]
    hsv = cv2.cvtColor(fg.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)

    white_body = fg[(hsv[:, 1] < 38) & (hsv[:, 2] > 195)]
    vivid_bright = fg[(hsv[:, 1] > 80) & (hsv[:, 2] > 125)]

    if len(white_body) > len(fg) * 0.24:
        col = np.percentile(white_body, 65, axis=0).astype(int)
        mode = "white_body"
    elif len(vivid_bright) > 500:
        v_hsv = cv2.cvtColor(vivid_bright.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)
        hist, _ = np.histogram(v_hsv[:, 0], bins=36, range=(0, 180))
        dom_bin = int(np.argmax(hist))
        lo = (dom_bin * 5 - 5) % 180
        hi = (dom_bin * 5 + 10) % 180
        mask_h = ((v_hsv[:, 0] >= lo) & (v_hsv[:, 0] <= hi)) if lo < hi else ((v_hsv[:, 0] >= lo) | (v_hsv[:, 0] <= hi))
        cluster = vivid_bright[mask_h]
        c_hsv = v_hsv[mask_h]
        v_thresh = np.percentile(c_hsv[:, 2], 55)
        col = np.median(cluster[c_hsv[:, 2] >= v_thresh], axis=0).astype(int)
        mode = "vivid_lit"
    else:
        col = np.median(fg, axis=0).astype(int)
        mode = "fallback"

    r, g, b = int(col[0]), int(col[1]), int(col[2])
    return {
        "hex": f"#{r:02X}{g:02X}{b:02X}",
        "rgb": [r, g, b],
        "rgbNorm": {"r": round(r / 255, 4), "g": round(g / 255, 4), "b": round(b / 255, 4)},
        "mode": mode,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--frame-id", required=True)
    p.add_argument("--model", default="birefnet-hrsod")
    p.add_argument("--keep-components", type=int, default=1, help="Keep top-K largest foreground components (default 1)")
    args = p.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    cut_path = os.path.join(args.out_dir, f"{args.key}_cutout.png")

    if os.path.exists(cut_path):
        out_rgba = np.array(Image.open(cut_path).convert("RGBA"))
    else:
        sess = new_session(args.model)
        out_img = remove(Image.open(args.input).convert("RGBA"), session=sess)
        out_img.save(cut_path)
        out_rgba = np.array(out_img)
        del sess
        gc.collect()

    alpha = out_rgba[:, :, 3].astype(np.float32) / 255.0
    binary = (alpha > 0.5).astype(np.uint8)
    num_l, lbl, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    if num_l <= 1:
        raise RuntimeError("No foreground object detected")

    areas_cc = [(i, int(stats[i, cv2.CC_STAT_AREA])) for i in range(1, num_l)]
    areas_cc.sort(key=lambda x: x[1], reverse=True)
    keep_ids = [idx for idx, a in areas_cc[:max(1, args.keep_components)] if a >= areas_cc[0][1] * 0.15]
    car_mask = np.isin(lbl, keep_ids).astype(np.uint8)

    # Preserve anti-aliased edge strictly on largest foreground object
    k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    clean_alpha = alpha * cv2.dilate(car_mask.astype(np.float32), k5, iterations=1)

    car_svg, cx, cy, cw, ch, areas = mask_to_svg(clean_alpha, blur_k=3, sigma=0.6, eps=0.55, min_area=150.0)
    car_svg_path = os.path.join(args.out_dir, f"{args.key}.svg")
    with open(car_svg_path, "w") as f:
        f.write(car_svg)

    # Organic expand mask for full-frame reveal
    k_big = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (191, 191))
    exp_mask = cv2.dilate(car_mask, k_big, iterations=1)
    exp_svg, ex, ey, ew, eh, _ = mask_to_svg(exp_mask, blur_k=5, sigma=1.0, eps=8.0, min_area=150.0)

    ys, xs = np.where(car_mask > 0)
    color_info = sample_dominant_color(out_rgba)

    # Save visual overlay preview for Gate 2 check
    orig = cv2.imread(args.input)
    contours_cv, _ = cv2.findContours((clean_alpha > 0.5).astype(np.uint8) * 255, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    ov = orig.copy()
    ov[clean_alpha > 0.5] = (ov[clean_alpha > 0.5] * 0.55 + np.array([0, 255, 180]) * 0.45).astype(np.uint8)
    cv2.drawContours(ov, contours_cv, -1, (0, 0, 255), 2)
    x0, y0 = max(0, int(cx) - 40), max(0, int(cy) - 40)
    x1, y1 = min(orig.shape[1], int(cx + cw) + 40), min(orig.shape[0], int(cy + ch) + 40)
    cv2.imwrite(os.path.join(args.out_dir, f"{args.key}_preview.png"), ov[y0:y1, x0:x1])

    meta = {
        "key": args.key,
        "sourceFrameId": args.frame_id,
        "color": color_info["rgbNorm"],
        "hex": color_info["hex"],
        "colorMode": color_info["mode"],
        "cx": round(float(xs.mean()), 2),
        "cy": round(float(ys.mean()), 2),
        "car": {"svg": car_svg, "x": cx, "y": cy, "w": cw, "h": ch, "areas": areas},
        "expanded": {"svg": exp_svg, "x": ex, "y": ey, "w": ew, "h": eh},
    }
    meta_path = os.path.join(args.out_dir, f"{args.key}_morph_meta.json")
    with open(meta_path, "w") as f:
        json.dump(meta, f)

    print(json.dumps({
        "key": args.key,
        "frameId": args.frame_id,
        "hex": color_info["hex"],
        "bbox": [cx, cy, cw, ch],
        "contours": len(areas),
        "droppedIslands": int(num_l - 2),
        "metaPath": meta_path,
    }))


if __name__ == "__main__":
    main()
