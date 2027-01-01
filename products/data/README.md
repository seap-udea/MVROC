# MVROC Training Data for Folding Identification and Solution Classification

This directory contains a standalone training dataset from the **Medellín Vera Rubin Observatory Catalogue (MVROC)** project ([GitHub repository](https://github.com/seap-udea/MVROC)). It collects the phase-folded multiband photometry, harmonic-fit diagnostics, color indices, and manual visual labels needed to train and evaluate machine-learning (AI) algorithms for automated asteroid rotation light-curve analysis.

In the MVROC workflow, rotational periods of Solar System small bodies observed by the Vera C. Rubin Observatory (VRO) are searched through a multiband democratic periodogram vote and folded with a joint two-peak harmonic model. Turning those candidate period folds into a clean scientific catalogue relies on a two-step classification process:

1. **Folding identification** — deciding whether each candidate period panel produces an appropriate rotational light-curve fold.
2. **Solution classification** — characterizing the photometric quality, phase coverage, and morphology of each retained rotation solution (and excluding residual false positives).

All files required to inspect, train, and validate models for both tasks are self-contained in this directory. For broader context on the public asteroid catalogue and the upstream reduction workflow, see the [MVROC repository](https://github.com/seap-udea/MVROC).

---

## Contents of this directory

| Path | Role | Granularity |
|---|---|---|
| [`foldings_data/`](foldings_data/) | Folded, color-corrected multiband photometry (`<provid>_P<panel>_folding.csv`). | One CSV file per candidate folding panel |
| [`foldings.csv`](foldings.csv) | Complementary candidate-fold diagnostics, fitted periods, harmonic metrics, and pairwise colors. | One row per candidate folding panel |
| [`foldings_identification.csv`](foldings_identification.csv) | Manual ground-truth labels for **Task 1** (whether a candidate panel is an appropriate fold). | One row per candidate folding panel |
| [`solutions.csv`](solutions.csv) | Complementary metadata, fit metrics, baselines, per-band point counts, and pairwise colors of retained solutions. | One row per retained rotation solution |
| [`solutions_classification.csv`](solutions_classification.csv) | Manual ground-truth multi-label classes for **Task 2** (quality and morphological classification of a retained solution). | One row per retained rotation solution |
| [`read_training_data.ipynb`](read_training_data.ipynb) | Interactive notebook showing how to load, join, inspect, and plot folding panels and retained solutions with their labels. | Example workflow (open from this directory) |
| [`gallery/`](gallery/) | Example figures of a good fold, a bad fold, and each folding class, used by the Examples sections below. | One WebP figure per illustrated example |

In the current snapshot, this dataset comprises **25,277 candidate folding panels** across **8,201 asteroids** (with **1,606 panels** marked as valid folds in `foldings_identification.csv`) and **1,230 retained rotation solutions** across **855 asteroids** in `solutions.csv` and `solutions_classification.csv`.

---

## How the files link together

```text
                        ┌─────────────────────────────────────────┐
                        │             foldings_data/              │
                        │    <provid_slug>_P<panel>_folding.csv   │
                        │       (phase, H, H_err, filt)           │
                        └───────────────────┬─────────────────────┘
                                            │
                   ┌────────────────────────┴────────────────────────┐
                   ▼                                                 ▼
     TASK 1: Folding Identification                    TASK 2: Solution Classification
  ┌──────────────────────────────────┐              ┌──────────────────────────────────┐
  │ foldings.csv                     │              │ solutions.csv                    │
  │   + foldings_identification.csv  │   retained   │   + solutions_classification.csv │
  │                                  │ ───────────► │                                  │
  │ Key: (provid, panel)             │  & filtered  │ Key: (provid, solution_id)       │
  │ Link: folding_data               │  (not 'e.')  │ Link: folding_data               │
  │ Target: folded ∈ {0, 1}          │              │ Target: folding_classes          │
  └──────────────────────────────────┘              └──────────────────────────────────┘
```

- **Slug convention:** Spaces in an asteroid designation (`provid`, e.g. `1981 US22`) are replaced by underscores (`1981_US22`) when forming file names in `foldings_data/`.
- **Panel numbering in `foldings.csv`:** `foldings.csv` does not carry an explicit `panel` column; rows for a given `provid` are stored in candidate-panel order (`panel = 1, 2, ...`), where panel 1 is the primary candidate period followed by secondary candidate periods (panels 2, 3, 4, 5, and occasionally up to panel 7). `foldings_identification.csv` lists rows in the exact same order and adds the explicit 1-indexed `panel` and `folding_data` columns.
- **Link to `solutions.csv`:** Panels visually confirmed in the first pass (`folded = 1` among panels `1..5`) enter the candidate solution set, where `solution_id` records the selected panel number and `folding_data` points directly to the corresponding `<provid>_P<panel>_folding.csv` file in `foldings_data/`.
- **Why `folded = 1` exceeds the row count of `solutions.csv`:** During the second visual review, some candidate solutions initially selected in the first pass turn out upon closer inspection to be spurious folds or severe clumps and are marked `e.` (*excluded*). Excluded solutions are removed from `solutions.csv` and `solutions_classification.csv`, whereas their original panel photometry remains in `foldings_data/` and their initial first-pass mark stays recorded in `foldings_identification.csv`.

---

## Detailed data schemas

### 1. Folded light-curve photometry: `foldings_data/<provid>_P<panel>_folding.csv`

Each file contains the point-by-point multiband observations of one asteroid folded at the candidate rotation period of that panel, after magnitude-outlier rejection and multiband zero-point alignment.

| Column | Unit | Meaning |
|---|---|---|
| `phase` | | Rotation phase in `[0, 1)`, folded at the candidate full rotation period (one two-peak cycle). |
| `H` | mag | Color-corrected absolute magnitude, shifted onto the solution's reference filter (typically `r`) using the fitted multiband offsets. |
| `H_err` | mag | Photometric uncertainty of `H`. |
| `filt` | | LSST filter band of the measurement (`u`, `g`, `r`, `i`, `z`, or `y`). Note that `g, r, i, z, y` participate in the joint harmonic fold, while `u` is offset against the fitted model when present. |

### 2. Candidate panel features: `foldings.csv`

One row per candidate two-peak folding panel (39 columns).

| Column | Unit | Meaning |
|---|---|---|
| `provid` | | Asteroid designation. |
| `selected` | | `1` if automatically ranked as the top candidate fold for this asteroid by the harmonic folding algorithm, `0` for secondary candidate panels. (Not to be confused with the human label `folded` in `foldings_identification.csv`.) |
| `p_rot_fold_h` | h | Candidate rotation period used to fold this panel. |
| `chi2_nu` | | Reduced chi-squared of the joint multiband two-peak harmonic fit. |
| `n_peaks` | | Number of maxima in the fitted two-peak harmonic curve. |
| `power` | | Multiband Lomb–Scargle / harmonic fit power at the candidate period. |
| `amp_ratio` | | Model peak-to-peak amplitude divided by the residual scatter (`A / s`). |
| `amp_data` | mag | Empirical peak-to-peak amplitude between the 2.5th and 97.5th percentiles of the color-corrected data. |
| `span_alias` | | `1` if `p_rot_fold_h` matches a campaign-span or diurnal alias, `0` otherwise. |
| `<f1>-<f2>` | mag | Pairwise mean color index from the joint multiband fit for all 15 filter pairs (`u-g`, `u-r`, `u-i`, `u-z`, `u-y`, `g-r`, `g-i`, `g-z`, `g-y`, `r-i`, `r-z`, `r-y`, `i-z`, `i-y`, `z-y`). `NaN` when either band is absent. |
| `<f1>-<f2>_err` | mag | 1-sigma uncertainty of the corresponding color index (15 columns). |

### 3. Manual panel labels (Task 1): `foldings_identification.csv`

Generated from the first-pass visual review. One row per panel in `foldings.csv` (6 columns).

| Column | Unit | Meaning |
|---|---|---|
| `provid` | | Asteroid designation. |
| `panel` | | 1-indexed panel number matching the row order of `provid` in `foldings.csv`. |
| `folding_data` | | File name in `foldings_data/`, e.g. `1981_US22_P1_folding.csv`. |
| `p_rot_fold_h` | h | Candidate rotation period of the panel. |
| `folded` | | Binary ground-truth label: `1` if a human reviewer marked the panel as showing a coherent rotational light curve, `0` otherwise (including every panel of objects with no valid fold). |
| `folded_probability` | | Confidence of the label. Fixed to `1.0` for manual annotations; intended to store the predicted probability in `[0, 1]` when produced by an automated classifier. |

#### Examples

| Label | Figure | Why this panel |
|---|---|---|
| `folded = 1` | ![1998 BC26 P1](gallery/fold_good_1998_BC26_P1.webp) | 1998 BC26 panel 1. The points follow a two-peak curve at 5.3141 h, so the panel is a good fold. |
| `folded = 0` | ![1998 BC26 P5](gallery/fold_bad_1998_BC26_P5.webp) | 1998 BC26 panel 5. The same observations, folded at 2.8128 h, do not form a coherent rotational curve, so the panel is a bad fold. |

### 4. Retained solution features: `solutions.csv`

One row per retained rotation solution after first-pass selection and second-pass exclusion filtering (54 columns).

| Column | Unit | Meaning |
|---|---|---|
| `provid` | | Asteroid designation. |
| `solution_id` | | Identifier of the retained solution (matching the panel number selected in the first pass). |
| `folding_data` | | File name of the folded photometry table in `foldings_data/`. |
| `p_rot_h` | h | Rotation period of the solution. |
| `baseline_d` | d | Time span between the first and last observation entering the fold. |
| `baseline_porb` | | Observation baseline expressed as a fraction of the asteroid's orbital period. |
| `chi2_nu` | | Reduced chi-squared of the two-peak harmonic fit. |
| `n_peaks` | | Number of peaks in the folded harmonic model. |
| `power` | | Periodogram / harmonic fit power at the solution frequency. |
| `amp` | mag | Peak-to-peak amplitude of the fitted harmonic model. |
| `amp_ratio` | | Model amplitude `amp` divided by `scatter`. |
| `amp_data` | mag | Empirical amplitude between the 2.5th and 97.5th data percentiles. |
| `scatter` | mag | Residual scatter of the observations around the folded harmonic curve. |
| `span_alias` | | `1` if the rotation period is flagged as an observational span alias, `0` otherwise. |
| `alias_label` | | Descriptive alias label when `span_alias` is `1` (`NaN` otherwise). |
| `filters` | | Comma-separated list of filters used in the joint fold (e.g. `g,r,i`). |
| `n_filters` | | Number of filters used in the joint fold. |
| `ref_filter` | | Reference filter used to anchor colors and color-corrected `H` (usually `r`). |
| `n_obs_u` … `n_obs_y` | | Number of measurements in each LSST band entering the fold (`n_obs_u` is `0` because `u` is excluded from the joint fold). |
| `<f1>-<f2>`, `<f1>-<f2>_err` | mag | Pairwise multiband colors and 1-sigma uncertainties (30 columns, same order as `foldings.csv`). |

### 5. Manual solution classifications (Task 2): `solutions_classification.csv`

Generated from the second-pass visual review. One row per retained solution in `solutions.csv` (5 columns).

| Column | Unit | Meaning |
|---|---|---|
| `provid` | | Asteroid designation. |
| `solution_id` | | Retained solution identifier (join key with `solutions.csv`). |
| `folding_data` | | File name in `foldings_data/`. |
| `folding_classes` | | Multi-label class string assigned visually, with each single-letter code followed by a period (e.g. `c.`, `c.o.`, `c.n.x.`, `r.s.d.`). Empty / `NaN` if the solution has not yet been classified. |
| `folding_classes_probability` | | Confidence of the assigned class string. `1.0` for manual annotations (empty / `NaN` if unclassified); intended to hold model confidence for automated predictions. |

---

## Solution class taxonomy

### Multi-label class codes (`folding_classes`)

A solution can carry **multiple** codes simultaneously to describe both signal quality and observational or morphological traits. Codes are always serialized without spaces in the canonical order `e`, `u`, `r`, `c`, `o`, `n`, `s`, `d`, `p`, `x`, `a`, `h`, each terminated by `.` (for example, a curve that is both scattered and noisy is always written `n.s.`, never `s.n.`).

| Code | Class name | Photometric and physical meaning |
|---|---|---|
| `e` | excluded | Spurious fold or separated clumps that do not follow a rotational curve. Removed from `solutions.csv` during the second-pass review (therefore absent from retained rows, though relevant when validating raw Stage-1 candidates). |
| `u` | uncertain | Large uncertainties or weak modulation; the data do not conclusively confirm a rotation. |
| `r` | clustered | Observations fall into discrete phase clumps (often one group per filter or night, typical of long periods or commensurabilities). |
| `c` | clean-fold | Clear brightness modulation whose point dispersion is consistent with the photometric error bars and the harmonic model. |
| `o` | optimally-fold | Near-ideal fold following the model tightly across the full rotation phase. Always accompanied by `c` (stored as `c.o.`). |
| `n` | noisy | Photometric error bars or point-to-point scatter are comparable in size to the light-curve amplitude. |
| `s` | scattered | Individual error bars are small relative to the amplitude, yet points spread noticeably around the mean curve (e.g., due to aspect/phase-angle evolution or intrinsic deviations). |
| `d` | undersampled | Very few total photometric measurements are available in the fold. |
| `p` | phase-incomplete | One or more intervals of rotation phase lack observations (phase gaps). |
| `x` | contaminated | Presence of outlier points lying roughly two to three amplitudes away from the main curve. |
| `a` | anomalous | Filter-dependent light-curve variations or localized bumps not captured by the shared two-peak harmonic fit. |
| `h` | non-harmonic | Strongly non-sinusoidal morphology, such as sharp V-shaped extrema or flat-topped maxima. |

**Logical consistency rules:**
1. `o` implies `c`: predicting `o` always yields `c.o.` (plus any compatible modifiers).
2. `u` excludes `c` and `o`: if `u` is present, neither `c` nor `o` can appear.

### Examples

| Class | Figure | Why this class |
|---|---|---|
| `c.` | ![1999 XC218 S3](gallery/class_c_1999_XC218_S3.webp) | 1999 XC218 S3. The two peaks are visible and the points follow the harmonic curve. The remaining scatter stays within the amplitude. |
| `s.` | ![1998 BC26 S1](gallery/class_s_1998_BC26_S1.webp) | 1998 BC26 S1. The errors are small and the double wave is visible, but the points, especially in `i`, spread about the curve. |
| `r.s.d.` | ![1998 XP17 S1](gallery/class_r_1998_XP17_S1.webp) | 1998 XP17 S1. The points sit in separated groups along a 17.6 h fold, with gaps between the groups. The curve is also scattered and has relatively few points, so the stored string is `r.s.d.`. |
| `c.n.` | ![1989 SL3 S1](gallery/class_cn_1989_SL3_S1.webp) | 1989 SL3 S1. The modulation is clear, but the error bars and the point-to-point scatter are comparable to the 0.13 mag amplitude. |
| `n.s.` | ![1999 JR95 S1](gallery/class_ns_1999_JR95_S1.webp) | 1999 JR95 S1. The curve is both noisy and scattered. The stored order puts `n` before `s`, so the class is `n.s.`. |
| `c.x.` | ![1981 US22 S1](gallery/class_cx_1981_US22_S1.webp) | 1981 US22 S1. The main curve is clean. A few points, including one near phase 0.9, lie well below the fold. |
| `s.x.` | ![1997 NN1 S1](gallery/class_sx_1997_NN1_S1.webp) | 1997 NN1 S1. The points are spread about the curve, and several points lie well outside it, below the lower envelope. |
| `c.p.` | ![1999 XC218 S2](gallery/class_cp_1999_XC218_S2.webp) | 1999 XC218 S2. The fold is otherwise clean, but the phase interval from about 0.35 to 0.65 has no observations. |
| `u.n.` | ![2012 PQ24 S1](gallery/class_un_2012_PQ24_S1.webp) | 2012 PQ24 S1. The error bars are large and the points do not decide whether the harmonic curve is a real rotation. |
| `c.o.` | ![2023 WK24 S2](gallery/class_co_2023_WK24_S2.webp) | 2023 WK24 S2. The points follow the two-peak model closely over the whole phase. Optimally-fold is stored as `c.o.`. |
| `c.d.` | ![2005 UG305 S2](gallery/class_cd_2005_UG305_S2.webp) | 2005 UG305 S2. The modulation is visible, but the solution has only 24 `g`, 53 `r` and 36 `i` points. |
| `c.h.` | ![2006 BO107 S2](gallery/class_ch_2006_BO107_S2.webp) | 2006 BO107 S2. The fold is clear, and the maxima and minima are sharper than the smooth harmonic curve. |
| `c.a.` | ![2026 DJ34 S3](gallery/class_ca_2026_DJ34_S3.webp) | 2026 DJ34 S3. The filters do not share one variation: `r` and `z` rise and fall at phases where `g` and `i` do not. |
| `e.` | ![1967 CB S2](gallery/class_e_1967_CB_S2.webp) | 1967 CB S2. The points form separated clumps and do not follow the plotted curve, so the solution was excluded. This figure is no longer in the public solution folder. |

---

## Objectives of an AI Classification Procedure

As Vera C. Rubin Observatory operations expand the sample of small bodies with at least 100 observations from thousands to hundreds of thousands or millions, manual two-pass visual inspection becomes the primary bottleneck in producing the MVROC catalogue. An AI classification procedure trained on this standalone dataset aims to automate, calibrate, and scale this review through two sequential (or jointly trained) objectives:

### Objective 1 — Automated Folding Identification (Binary Panel Selection)

Given a candidate folding panel—represented by its folded point cloud in `foldings_data/<provid>_P<panel>_folding.csv` (`phase`, `H`, `H_err`, `filt`) and its complementary summary features in `foldings.csv`—the first model must predict:
- **`folded` (`0` or `1`)**: whether the candidate period produces an appropriate, physically plausible rotational fold.
- **`folded_probability` (`[0, 1]`)**: a well-calibrated probability estimate of fold validity.

**Key scientific and operational requirements:**
- **Multi-candidate awareness:** An asteroid has up to 5–7 candidate panels from democratic periodogram voting. Zero, one, or several panels of the same asteroid may legitimately be valid folds (e.g., true period and strong harmonic/alias candidates preserved as alternative solutions).
- **High recall at manageable false-positive rate:** Rejecting the vast majority of noise folds (~93.6% of panels have `folded = 0`) while avoiding the loss of genuine rotators—including fast rotators, low-amplitude bodies, and non-harmonic (`h.`) contact-binary candidates whose `chi2_nu` against a smooth 2-harmonic curve may be elevated.
- **Triage capability:** Providing calibrated probabilities so high-confidence panels can be accepted or rejected automatically while borderline panels can optionally be routed to human verification.

### Objective 2 — Automated Solution Classification (Multi-Label Quality & Morphology Tagging)

Given a retained rotation solution—represented by its folded photometry in `foldings_data/` and its solution-level diagnostics in `solutions.csv` (`amp`, `scatter`, `amp_ratio`, `chi2_nu`, `baseline_d`, `n_obs_*`, colors)—the second model must predict:
- **`folding_classes`**: the canonical multi-label set of quality and morphological attributes (`u`, `r`, `c`, `o`, `n`, `s`, `d`, `p`, `x`, `a`, `h`, and potentially `e` to catch false positives admitted by Stage 1).
- **`folding_classes_probability` (`[0, 1]`)**: confidence in the predicted class assignment (and per-label probabilities internally).

**Key scientific and operational requirements:**
- **Disentangling physical morphology from observational artifacts:** Distinguishing true non-harmonic light curves (`h.`, indicative of elongated or contact-binary shapes) and intrinsic scatter (`s.`) from outlier contamination (`x.`), filter-offset anomalies (`a.`), phase gaps (`p.`), and night/band clustering (`r.`).
- **Structural consistency:** Respecting label constraints (`o` implies `c`; `u` excludes `c` and `o`) and handling strong label imbalance across rare (`o`, `a`, `u`) and frequent (`c`, `s`, `n`, `p`, `x`) tags.

### Recommended modeling practices on this dataset

1. **Group splits by asteroid (`provid`):** Never split randomly by row or panel. Multiple rows in `foldings.csv` and `solutions.csv` belong to the same physical asteroid and share identical raw photometry, noise levels, and cadence. Always group train/validation/test splits (and cross-validation folds) by `provid` to prevent data leakage.
2. **Combine point-level geometry with tabular diagnostics:** Summary statistics in `foldings.csv` / `solutions.csv` capture global fit quality (`chi2_nu`, `amp_ratio`, `power`), whereas point clouds in `foldings_data/` directly expose phase gaps (`p.`), band-specific clustering (`r.`), isolated outliers (`x.`), inter-filter discrepancies (`a.`), and sharp extrema (`h.`). Architectures combining sequence/set encoders (e.g., 1D CNNs, Transformers, PointNet/DeepSets over `(phase, H, H_err, filt)`), engineered phase-coverage metrics, gradient-boosted trees on tabular features, or vision models trained on light-curve plots rendered from `foldings_data/` (as demonstrated in [`read_training_data.ipynb`](read_training_data.ipynb)) are well suited to this dataset.
3. **Evaluate at multiple levels:** Report metrics aligned with scientific decisions—PR-AUC / ROC-AUC and F1 on `folded` (Task 1); macro/micro F1 and per-label precision/recall across individual codes in `folding_classes` (Task 2).

-----
[MVROC Team](https://github.com/seap-udea/MVROC) (2026-present)
