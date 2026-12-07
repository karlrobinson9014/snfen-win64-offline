# SNFEN latent fingerprint enhancement: Windows offline bundle

No internet connection and no installation needed. Unzip it and run it.

## Download
Get `snfen-win64.zip` from [Releases](https://github.com/karlrobinson9014/snfen-win64-offline/releases).
This repository holds only the wrapper sources. The release zip is the runnable bundle with Python, the libraries and the model weights.

## Requirements
- Windows 10 or 11, 64-bit
- An x64 CPU with AVX support (most Intel/AMD CPUs from 2013 onward)
- About 2 GB of free disk space

Python, the Visual C++ runtime, all libraries and the model weights are included in the bundle.

## 1. Self-test
Double-click `test.bat`. If it ends with `SELF-TEST OK`, everything works, and the results are in the `out_test\` folder.

## 2. Usage
Open a Command Prompt (cmd), change to the bundle folder and run:

```
run.bat C:\fingerprints --out C:\results --viz
run.bat print.png --out results --dpi 1000
run.bat print.png --mask print_mask.png --out results
```

Options:
- `--dpi N`: input resolution (default 500)
- `--mask auto|FILE|DIR`: `auto` uses SUFS automatic segmentation. With a directory, it looks for `<name>.fg.png` or `<name>.png`.
- `--enhancer SNFEN|GBFEN`
- `--minutiae SBMEX|LEADER|none`
- `--viz`: also save overlay images
- `--threads N`: number of CPU threads (default 4)

## Output files (per image)
- `_enhanced.png`: white ridges
- `_enhanced_inverted.png`: black ridges, for examiners and AFIS
- `_mask.png`
- `_minutiae.json`
- `_features500.npz`
- `summary.json`: per-stage timings

## Notes
- Method: R. Cappelli, "Unleashing the Power of Simplicity: A Minimalist Strategy for State-of-the-Art Fingerprint Enhancement", arXiv:2603.19004. Code and weights come from pyfing (MIT, see `LICENSE-pyfing`).
- The first run takes a few extra seconds while the models load.
- `samples\synthetic_fingerprint.png` is a synthetic pattern, not a real fingerprint, and is meant only for the self-test. For third-party licenses, see `THIRD_PARTY_NOTICES.md`.
- To compare with the paper's NIST SD27 results, supply ground-truth masks with `--mask`.
- Tested offline under Wine 11.0 on Linux. Not yet tested on a physical Windows machine.
