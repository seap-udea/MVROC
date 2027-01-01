# Manual classification of the rotation figures

The visual classification starts after the folding figures have been written. It has two passes.

1. On each folding figure, mark every panel whose folded light curve shows a rotation. Those marks choose the solutions that enter the catalogue.
2. On each solution figure, assign the classes of the folded light curve. Those classes set the class band.

Both passes are done with Gallery App. The pipeline reads the files that Gallery App writes in the figure folders.

## Where each command runs

The pipeline drivers run from the `pipeline/` directory of the MVROC repository:

```bash
cd MVROC/pipeline
```

Gallery App is cloned beside the MVROC repository, in the directory that contains `MVROC/`. That parent directory is the one used to clone gallapp and to start its server. The clone is not run inside `pipeline/`.

```text
parent/
  MVROC/
    pipeline/
  gallapp/
```

## 1. Folding figures

From `MVROC/pipeline/`, run the folding stage:

```bash
python foldings.py all quiet
```

That writes one multiband figure per object in `outputs/foldings/foldings_figures/`. The file name is `<provid>_folding.webp`, with spaces replaced by underscores. The large top panel is panel 1, the first period in `outputs/foldings/foldings.csv` for that object. The smaller panels below it are panels 2, 3, 4 and 5, in the same order as the following rows of that object. An object can have fewer than five panels.

Do not start the classification before those figures exist. `mics_OI.py` reads the marks written on this folder.

## 2. Download and run Gallery App

Gallery App is the local gallery used to review the figures. Clone it from the directory that contains `MVROC/`, so that `gallapp/` and `MVROC/` are siblings:

```bash
cd /path/to/parent
git clone https://github.com/seap-udea/gallapp.git
```

The page has to be served over HTTP. Stay in that same parent directory and start the server that writes the classification files:

```bash
python3 gallapp/server.py
```

Open:

```text
http://localhost:8000/gallapp/
```

Type the path of the figure folder, relative to the directory where the server was started, and open it in multi-class mode. If `gallapp` and `MVROC` are siblings, the folding folder is:

```text
http://localhost:8000/gallapp/?dir=MVROC/pipeline/outputs/foldings/foldings_figures&multi=true
```

Multi-class mode is also the **Multi classification** link in the gallery header. In that mode one figure can carry several classes at once. `Shift` plus the class glyph adds a class. `Shift+Ctrl` plus the glyph removes it. `Shift+0` clears the classes of the figure on screen.

The marks are written to `.gallapp_multi` inside the folder that was opened. Each line is the figure name, a tab, and the class slots separated by commas. The class names and glyphs are in `.gallapp_classes` in the same folder. Classify the pipeline folder, not only the public copy: `mics_OI.py` and `remics_OI.py` read `pipeline/outputs/`.

## 3. First classification: which folding panel is a solution

The folding folder uses these classes:

| Slot | Name | Glyph | Meaning |
|---|---|---|---|
| 1 | select-1 | 1 | Panel 1 shows a rotation. |
| 2 | select-2 | 2 | Panel 2 shows a rotation. |
| 3 | select-3 | 3 | Panel 3 shows a rotation. |
| 4 | select-4 | 4 | Panel 4 shows a rotation. |
| 5 | select-5 | 5 | Panel 5 shows a rotation. |

The number is the panel. Mark `1` when the top panel folds well. Mark `2` when the first small panel folds well. Several panels of one figure may be marked. An object enters the MIC only when at least one of `1` to `5` is marked. A figure with no selected panel stays out of the MIC.

### Example with several selected panels

The folding figure of 1998 BC26 has five panels. The recorded classification is:

```text
1998_BC26_folding.webp	1,2,3
```

Panels 1, 2 and 3 were selected. Panels 4 and 5 were not selected. After `mics_OI.py`, those three panels become solutions S1, S2 and S3. The first retained panel is S1, even when a later review would have preferred another panel.

![Folding figure of 1998 BC26, with panels 1, 2 and 3 selected](../products/gallery/examples/1998_BC26_folding.webp)

A second figure, 1981 US22, has two panels and both were selected:

```text
1981_US22_folding.webp	1,2
```

![Folding figure of 1981 US22, with panels 1 and 2 selected](../products/gallery/examples/1981_US22_folding.webp)

When the folding classification is finished, return to `MVROC/pipeline/` and run:

```bash
python identifications.py prepare
python mics_OI.py all
python solutions.py all
```

`identifications.py prepare` writes `outputs/foldings/foldings_identification.csv`. Each row is one folding panel. `folded` is 1 when that panel was selected, and 0 otherwise. A figure with no valid folding writes `folded` 0. `folded_probability` is 1.0 on every row. That table, `foldings.csv` and `foldings_data/` are the training set of the panel classifier. `python identifications.py classify` will later write the same table and the gallapp file from the folding tables. That step is not ready yet.

`mics_OI.py` writes `outputs/mics/mics.csv`. `solutions.py` then writes one figure per retained solution in `outputs/solutions/solutions_figures/`, named `<provid>_S<solution_id>_solution.webp`.

## 4. Second classification: the solution figures

Open the solution folder in multi-class mode:

```text
http://localhost:8000/gallapp/?dir=MVROC/pipeline/outputs/solutions/solutions_figures&multi=true
```

The solution folder must contain this class list in `.gallapp_classes`. The slot is what Gallery App stores. The glyph is the letter written later in `folding_classes`.

| Slot | Name | Glyph |
|---|---|---|
| 1 | excluded | e |
| 2 | uncertain | u |
| 3 | clustered | r |
| 4 | clean-fold | c |
| 5 | noisy | n |
| 6 | scattered | s |
| 7 | undersampled | d |
| 8 | phase-incomplete | p |
| 9 | contaminated | x |
| 10 | anomalous | a |
| 11 | non-harmonic | h |
| 14 | optimally-fold | o |

A solution may carry more than one class. `remics_OI.py` writes the letters in this order, each followed by a period: `e`, `u`, `r`, `c`, `o`, `n`, `s`, `d`, `p`, `x`, `a`, `h`. A scattered and noisy curve is therefore stored as `n.s.`, not as `s.n.`.

Two rules are applied when the letters are stored. Optimally-fold always adds clean-fold, so `o` is stored as `c.o.`. Uncertain removes both clean-fold and optimally-fold.

### Classes

| Code | Class | Meaning |
|---|---|---|
| `e` | excluded | The solution is removed from the catalogue. Its figure is deleted. The folding table of the panel stays in `foldings_data/`. |
| `u` | uncertain | The data do not decide whether a rotation is present. |
| `r` | clustered | The observations fall in groups, often one group per band, sometimes because the rotation period is long. |
| `c` | clean-fold | The brightness modulation is clear, and the errors and the point scatter are compatible with the harmonic fit. |
| `o` | optimally-fold | The points follow the harmonic fit closely. It is stored together with `c`, as `c.o.`. |
| `n` | noisy | The photometric errors, or the scatter of the points, are comparable to the amplitude. |
| `s` | scattered | The measurement errors are small, but the points are spread about the curve. The signal is still visible. |
| `d` | undersampled | Very few data are available. |
| `p` | phase-incomplete | Some parts of the rotation phase have no data. |
| `x` | contaminated | Some points lie well outside the main curve, about two or three amplitudes away. |
| `a` | anomalous | The filters show different variations, or the curve has bumps that the harmonic fit does not follow. |
| `h` | non-harmonic | The curve has sharp peaks or flat maxima. |

### Examples

| Class | Figure | Why this class |
|---|---|---|
| `c.` | ![1999 XC218 S3](../products/gallery/examples/class_c_1999_XC218_S3.webp) | 1999 XC218 S3. The two peaks are visible and the points follow the harmonic curve. The remaining scatter stays within the amplitude. |
| `s.` | ![1998 BC26 S1](../products/gallery/examples/class_s_1998_BC26_S1.webp) | 1998 BC26 S1. The errors are small and the double wave is visible, but the points, especially in `i`, spread about the curve. |
| `r.s.d.` | ![1998 XP17 S1](../products/gallery/examples/class_r_1998_XP17_S1.webp) | 1998 XP17 S1. The points sit in separated groups along a 17.6 h fold, with gaps between the groups. The curve is also scattered and has relatively few points, so the stored string is `r.s.d.`. |
| `c.n.` | ![1989 SL3 S1](../products/gallery/examples/class_cn_1989_SL3_S1.webp) | 1989 SL3 S1. The modulation is clear, but the error bars and the point-to-point scatter are comparable to the 0.13 mag amplitude. |
| `n.s.` | ![1999 JR95 S1](../products/gallery/examples/class_ns_1999_JR95_S1.webp) | 1999 JR95 S1. The curve is both noisy and scattered. The stored order puts `n` before `s`, so the class is `n.s.`. |
| `c.x.` | ![1981 US22 S1](../products/gallery/examples/class_cx_1981_US22_S1.webp) | 1981 US22 S1. The main curve is clean. A few points, including one near phase 0.9, lie well below the fold. |
| `s.x.` | ![1997 NN1 S1](../products/gallery/examples/class_sx_1997_NN1_S1.webp) | 1997 NN1 S1. The points are spread about the curve, and several points lie well outside it, below the lower envelope. |
| `c.p.` | ![1999 XC218 S2](../products/gallery/examples/class_cp_1999_XC218_S2.webp) | 1999 XC218 S2. The fold is otherwise clean, but the phase interval from about 0.35 to 0.65 has no observations. |
| `u.n.` | ![2012 PQ24 S1](../products/gallery/examples/class_un_2012_PQ24_S1.webp) | 2012 PQ24 S1. The error bars are large and the points do not decide whether the harmonic curve is a real rotation. |
| `c.o.` | ![2023 WK24 S2](../products/gallery/examples/class_co_2023_WK24_S2.webp) | 2023 WK24 S2. The points follow the two-peak model closely over the whole phase. Optimally-fold is stored as `c.o.`. |
| `c.d.` | ![2005 UG305 S2](../products/gallery/examples/class_cd_2005_UG305_S2.webp) | 2005 UG305 S2. The modulation is visible, but the solution has only 24 `g`, 53 `r` and 36 `i` points. |
| `c.h.` | ![2006 BO107 S2](../products/gallery/examples/class_ch_2006_BO107_S2.webp) | 2006 BO107 S2. The fold is clear, and the maxima and minima are sharper than the smooth harmonic curve. |
| `c.a.` | ![2026 DJ34 S3](../products/gallery/examples/class_ca_2026_DJ34_S3.webp) | 2026 DJ34 S3. The filters do not share one variation: `r` and `z` rise and fall at phases where `g` and `i` do not. |
| `e.` | ![1967 CB S2](../products/gallery/examples/class_e_1967_CB_S2.webp) | 1967 CB S2. The points form separated clumps and do not follow the plotted curve, so the solution was excluded. This figure is no longer in the public solution folder. |

When the solution classification is finished, return to `MVROC/pipeline/` and run:

```bash
python classifications.py prepare
python remics_OI.py all
```

`classifications.py prepare` writes `outputs/solutions/solutions_classification.csv`. Each row is one retained solution, with the class string and `folding_classes_probability` 1 for this manual label. An unclassified figure leaves both values empty. That table and `foldings_data/` are the training set of the solution classifier. `python classifications.py classify` will later write the same table and the gallapp file from the folding tables. That step is not ready yet.

A solution marked `e` leaves `solutions.csv`, and its figure is deleted. If every solution of an object is excluded, the object leaves `mics.csv`. The solutions that remain are written to `outputs/remics/remics.csv`.

## 5. Class bands

`remics.csv` stores the class band of each retained solution. The class band depends only on the class letters. At the end of the remics run, the solution figures of each class band are copied to a folder under `outputs/remics/`.

| Class band | Solutions | Folder |
|---|---|---|
| `A` | Optimally-fold, stored with an `o`. | `remics_classes_any_o._any` |
| `B` | `c` or `s`, optionally with `x` or `h`, and no other class. | `remics_classes_c.-or-s._x.-opt_h.-opt` |
| `C` | `c.n.` or `n.s.`, optionally with `x` or `h`, and no other class. | `remics_classes_c.n.-or-n.s._x.-opt_h.-opt` |
| `D` | Every other retained solution, including an unclassified solution. | `remics_classes_not_any_o._any_-or-_c.-or-s._x.-opt_h.-opt-or-_c.n.-or-n.s._x.-opt_h.-opt_any` |

So `c.`, `s.`, `c.x.` and `s.x.` go to class band B. `c.n.` and `n.s.` go to class band C. `c.o.` goes to class band A. A curve with `p`, `u`, `r`, `d` or `a` goes to class band D, even when it also carries `c` or `s`. Shape fits are computed only for class bands A and B. The public catalogue stores this class band in `class_band`. An excluded solution has no row in `remics.csv`.

After remics, continue the pipeline from `MVROC/pipeline/` with `taxonomies.py`.
