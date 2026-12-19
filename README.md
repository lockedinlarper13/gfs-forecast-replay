> **About this repository.** It mirrors the package archived on Zenodo, <https://doi.org/10.5281/zenodo.25071492>, which is the reference copy.
> Every file of the archive is here except 2 binary data and archive files (571.9 MB; formats .tar, .zip).
> They are listed with sizes and SHA-256 values in [NOT_IN_THIS_REPOSITORY.md](NOT_IN_THIS_REPOSITORY.md).
> `reproduce.sh` needs those files, so to check or replay the results, download the archive from Zenodo.
> Below this note the README of the archive follows unchanged. Where it says "[DOI]", read the DOI above.

---

# GFS availability rules in forecast replay — data and code (candidate v3)

This package holds the data and software behind the manuscript "How fixed delays and archive timestamps change GFS cloud inputs in historical forecast replay" (revision 4). DOI: [DOI].

## Contents

| Path | What it is |
|---|---|
| `ESS-rev4/outputs/analysis/case_table.csv` | **Full case table**, one row per target–lead case (1,920 rows): issue time and issue offset, panel half, candidate cycles, the Policy A, B and C selections, the 180/210/240-minute fixed-delay selections with direction (same/newer/older) and case-mean cloud difference, and the GRIB and index LastModified times of the required files of every candidate cycle. |
| `ESS-rev4/outputs/analysis/objects_table.csv` | The 1,728 required GRIB files: LastModified, offset after initialization, index LastModified and lag, ETags, and the receipt check for decoded ranges. |
| `ESS-rev4/outputs/analysis/` | All other analysis outputs: `results.json` (every number in the manuscript at full precision), delay curve (5 min) and sweep (1 min), grid-shift sensitivity, distinct comparisons, node-level differences, threshold curve, timestamps by cycle, independent and decode checks. |
| `ESS-rev4/outputs/figures/` | Figures 1–3 and S1 as vector PDF and 600-dpi PNG. |
| `ESS-rev4/outputs/` | Rendered manuscript and Supporting Information (PDF, DOCX), SI source, and the number trace. |
| `ESS-rev4/analysis/`, `ESS-rev4/figures/`, `ESS-rev4/build_kit.py` | Analysis, figure and rendering scripts for this article. `ESS-rev4/ESS_manuscript.md` is the manuscript source used by the number trace. |
| `runs/AUR-028-review-package.zip` | Archive evidence: saved S3 listings for 192 GFS cycles, 2,016 index files, the original replay code and design notes, Policy A/B/C selections, the 386 original-half GRIB2 byte ranges with HTTP receipts and their decoded node values. |
| `AUR-042b/` | The 288 added-half GRIB2 byte ranges and receipts (`aur042b-weather-ranges.tar`), their manifest with decoded node values (`manifest.jsonl`), the revision-3 case table (`full_panel.csv`) and the scripts that fetched and decoded them. |
| `AUR-042/`, `node_values.csv`, `provenance/` | Earlier comparison tables and code, the decoded node values in long form, and the upstream manifests these members were taken from. |
| `requirements.lock`, `ESS-rev4/requirements-render.lock` | Pinned dependency lists for the decoding runtime and the analysis/rendering runtime. |

## Reproduce offline

From a clean extraction on macOS with `/usr/bin/sandbox-exec`:

```sh
./reproduce.sh --verify-only                       # exact membership and SHA-256 (Python 3.11+ on PATH, or VERIFY_PYTHON)
export RENDER_PYTHON=/abs/path/to/python3.14        # environment matching ESS-rev4/requirements-render.lock
export DECODE_PYTHON=/abs/path/to/python            # optional: environment with eccodes matching requirements.lock
./reproduce.sh ../replay-output                     # new directory outside the package
```

The replay denies network access and writes only inside the output directory. It rebuilds every selection from the saved archive listings, recomputes all analyses, redraws all figures, re-renders the manuscript and Supporting Information, reruns the number trace, and compares every regenerated file byte for byte with `ESS-rev4/outputs/`. With `DECODE_PYTHON` set it also re-decodes all 674 GRIB2 ranges and compares the 18 node values of each with the values used. Exact byte identity was tested on macOS arm64 with the pinned environments; no environment is bundled.

The package does not fetch data and does not verify the current state of the public archive. Archive LastModified times describe the archived objects, not historical delivery. NOAA GFS source data are public domain; see `LICENSE` for the terms of the derived data (CC BY 4.0) and software (MIT).
