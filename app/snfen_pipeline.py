#!/usr/bin/env python3
"""SNFEN fingerprint enhancement pipeline (Cappelli, arXiv:2603.19004), built on pyfing.

Stages (paper Fig. 2):
  1. Segmentation mask   SUFS (auto) or a mask image you supply
  2. Orientation field   SNFOE
  3. Ridge period map    SNFFE
  4. Enhancement         SNFEN (or GBFEN for comparison)
  5. Minutiae (optional) SBMEX on the enhanced image, or LEADER end-to-end on the raw image

Every stage runs at 500 dpi: the input is resized to 500 dpi first and the outputs are
resized back. This sidesteps a shape bug in pyfing's Snfen.run() dpi != 500 branch
(enhancement.py:178 resizes ridge_periods to the original size, not the scaled one).

Usage:
  KERAS_BACKEND=tensorflow .venv/bin/python -I snfen_pipeline.py INPUT [INPUT ...] --out DIR
         [--dpi 500] [--mask auto|PATH] [--enhancer SNFEN|GBFEN]
         [--minutiae SBMEX|LEADER|none] [--viz] [--threads 4]
INPUT may be image files or directories (png/jpg/bmp/tif are picked up).
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".wsq"}


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("inputs", nargs="+", help="image files or directories")
    p.add_argument("--out", required=True, help="output directory")
    p.add_argument("--dpi", type=int, default=500, help="resolution of the input images (default 500)")
    p.add_argument("--mask", default="auto",
                   help="'auto' (SUFS), or a mask image path (only valid with a single input), "
                        "or a directory holding <stem>.png / <stem>.fg.png masks")
    p.add_argument("--enhancer", choices=["SNFEN", "GBFEN"], default="SNFEN")
    p.add_argument("--minutiae", choices=["SBMEX", "LEADER", "none"], default="SBMEX")
    p.add_argument("--viz", action="store_true", help="also save orientation/frequency/minutiae overlays")
    p.add_argument("--threads", type=int, default=4, help="CPU threads for TensorFlow (default 4)")
    return p.parse_args()


def setup_runtime(threads: int):
    # Must happen before TensorFlow / Keras are imported.
    os.environ.setdefault("KERAS_BACKEND", "tensorflow")
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    for var in ("OMP_NUM_THREADS", "TF_NUM_INTRAOP_THREADS"):
        os.environ[var] = str(threads)
    os.environ["TF_NUM_INTEROP_THREADS"] = str(max(1, threads // 2))
    import cv2 as cv
    cv.setNumThreads(threads)


def collect_inputs(paths):
    files = []
    for p in map(Path, paths):
        if p.is_dir():
            files += sorted(f for f in p.iterdir()
                            if f.suffix.lower() in IMAGE_EXTS and not f.name.endswith((".fg.png", ".or.png", ".fr.png")))
        elif p.is_file():
            files.append(p)
        else:
            sys.exit(f"input not found: {p}")
    if not files:
        sys.exit("no input images found")
    return files


def resolve_mask_path(mask_arg, img_path, n_inputs):
    if mask_arg == "auto":
        return None
    m = Path(mask_arg)
    if m.is_dir():
        for cand in (m / f"{img_path.stem}.fg.png", m / f"{img_path.stem}.png"):
            if cand.is_file():
                return cand
        sys.exit(f"no mask for {img_path.name} in {m}")
    if n_inputs != 1:
        sys.exit("--mask PATH to a single file needs exactly one input image; pass a directory instead")
    if not m.is_file():
        sys.exit(f"mask not found: {m}")
    return m


class Pipeline:
    def __init__(self, enhancer: str, minutiae: str):
        import pyfing as pf
        self.pf = pf
        self.sufs = pf.Sufs()
        self.snfoe = pf.Snfoe()
        self.snffe = pf.Snffe()
        self.enhancer_name = enhancer
        self.enhancer = pf.Snfen() if enhancer == "SNFEN" else pf.Gbfen()
        self.minutiae_name = minutiae
        self.minutiae = {"SBMEX": pf.Sbmex, "LEADER": pf.Leader}.get(minutiae, lambda: None)()

    def run(self, img500, mask500=None):
        """All arrays are 500 dpi. Returns a dict of results and per-stage timings in ms."""
        import numpy as np
        t = {}
        t0 = time.perf_counter()
        if mask500 is None:
            mask500 = self.sufs.run(img500)
        t["segmentation"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        orientations, _ = self.snfoe.run(img500, mask500, 500)
        t["orientation"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        periods = self.snffe.run(img500, mask500, orientations, 500)
        t["frequency"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        enhanced = self.enhancer.run(img500, mask500, orientations, periods, 500)
        t["enhancement"] = time.perf_counter() - t0

        minutiae = []
        t0 = time.perf_counter()
        if self.minutiae_name == "SBMEX":
            minutiae = self.minutiae.run(enhanced, mask500, 500)
        elif self.minutiae_name == "LEADER":
            minutiae = self.minutiae.run(img500, 500)
        t["minutiae"] = time.perf_counter() - t0

        return dict(mask=mask500, orientations=orientations.astype(np.float32),
                    periods=periods.astype(np.float32), enhanced=enhanced, minutiae=minutiae,
                    timings_ms={k: round(v * 1000, 1) for k, v in t.items()})


def to_500(img, dpi, interp):
    import cv2 as cv
    if dpi == 500:
        return img
    f = 500 / dpi
    return cv.resize(img, None, fx=f, fy=f, interpolation=interp)


def main():
    args = parse_args()
    setup_runtime(args.threads)
    import cv2 as cv
    import numpy as np
    from pyfing.utils.drawing import draw_orientations, draw_frequencies, draw_minutiae

    files = collect_inputs(args.inputs)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    pipe = Pipeline(args.enhancer, args.minutiae)
    print(f"models loaded in {time.perf_counter() - t0:.1f}s "
          f"(enhancer={args.enhancer}, minutiae={args.minutiae}, dpi={args.dpi})", flush=True)

    summary = []
    for i, path in enumerate(files):
        img = cv.imread(str(path), cv.IMREAD_GRAYSCALE)
        if img is None:
            print(f"[skip] cannot read {path}", flush=True)
            continue
        h0, w0 = img.shape
        img500 = to_500(img, args.dpi, cv.INTER_CUBIC)

        mask_path = resolve_mask_path(args.mask, path, len(files))
        mask500 = None
        if mask_path is not None:
            m = cv.imread(str(mask_path), cv.IMREAD_GRAYSCALE)
            if m is None:
                sys.exit(f"cannot read mask {mask_path}")
            if m.shape != (h0, w0):
                sys.exit(f"mask {mask_path} is {m.shape}, image is {(h0, w0)}")
            mask500 = np.where(to_500(m, args.dpi, cv.INTER_NEAREST) > 127, 255, 0).astype(np.uint8)

        res = pipe.run(img500, mask500)

        # Back to the input resolution. The enhanced image is white ridges on black; masked like the paper's figures.
        mask = cv.resize(res["mask"], (w0, h0), interpolation=cv.INTER_NEAREST) if args.dpi != 500 else res["mask"]
        enh = cv.resize(res["enhanced"], (w0, h0), interpolation=cv.INTER_CUBIC) if args.dpi != 500 else res["enhanced"]
        enh_masked = enh & mask
        s = args.dpi / 500
        minutiae = [dict(x=int(round(m.x * s)), y=int(round(m.y * s)), direction_rad=float(m.direction),
                         type=m.type, quality=float(m.quality)) for m in res["minutiae"]]

        stem = path.stem
        cv.imwrite(str(out / f"{stem}_mask.png"), mask)
        cv.imwrite(str(out / f"{stem}_enhanced.png"), enh_masked)
        cv.imwrite(str(out / f"{stem}_enhanced_inverted.png"), 255 - enh_masked)  # black ridges, for examiners / AFIS
        np.savez_compressed(out / f"{stem}_features500.npz", orientations=res["orientations"],
                            ridge_periods=res["periods"], mask=res["mask"])
        if args.minutiae != "none":
            (out / f"{stem}_minutiae.json").write_text(json.dumps(
                dict(image=str(path), dpi=args.dpi, method=args.minutiae, count=len(minutiae), minutiae=minutiae), indent=1))
        if args.viz:
            cv.imwrite(str(out / f"{stem}_orientations.png"),
                       draw_orientations(img500, res["orientations"], res["mask"], 1, 16, (0, 255, 0)))
            cv.imwrite(str(out / f"{stem}_frequencies.png"), draw_frequencies(img500, res["periods"], res["mask"]))
            if res["minutiae"]:
                base = cv.cvtColor(255 - (res["enhanced"] & res["mask"]), cv.COLOR_GRAY2BGR) \
                    if args.minutiae == "SBMEX" else img500
                cv.imwrite(str(out / f"{stem}_minutiae.png"), draw_minutiae(base, res["minutiae"]))

        tm = res["timings_ms"]
        total = round(sum(tm.values()), 1)
        summary.append(dict(image=str(path), size=[w0, h0], minutiae=len(minutiae), timings_ms=tm, total_ms=total,
                            mask="SUFS" if mask_path is None else str(mask_path)))
        print(f"[{i + 1}/{len(files)}] {path.name} {w0}x{h0}  minutiae={len(minutiae)}  "
              + "  ".join(f"{k}={v:.0f}ms" for k, v in tm.items()) + f"  total={total:.0f}ms", flush=True)

    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(f"done: {len(summary)} image(s) -> {out}")


if __name__ == "__main__":
    main()
