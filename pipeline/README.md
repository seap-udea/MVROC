# MVROC pipeline

This directory holds the stage drivers, the raw inputs and the stage outputs.
Initialize a fresh clone and run the drivers in order. All commands below use
**cwd = `pipeline/`**.

For driver style, paths, and column schemas see [`PATTERN.md`](PATTERN.md).

---

## Clone and enter the pipeline

```bash
git clone git@github.com:seap-udea/MVROC.git
cd MVROC/pipeline
```

Use a Python 3 environment of your choice (venv, conda, …).

---

## Install dependencies

```bash
make install
```

This installs [`.bin/requirements.txt`](.bin/requirements.txt)
(`numpy`, `pandas`, `astropy`, `gdown`, …).

**Without `make`** (e.g. Windows): the Makefile targets only run Python
scripts, so run them directly from `pipeline/`:

| `make` target | Equivalent command |
|---|---|
| `make install` | `python -m pip install -r .bin/requirements.txt` |
| `make get_gdrive_data` | `python .bin/get_gdrive_data.py` |
| `make get_public_data` | `python .bin/get_public_data.py` |
| `make get_outputs` | `python .bin/get_pipeline_outputs.py` |
| `make backup` | `python .bin/backup_pipeline_outputs.py` |

---

## Download data

Large files are gitignored. On a fresh clone, pull the pipeline data set from
Drive:

```bash
make get_gdrive_data
make get_outputs
```

`make get_gdrive_data` fills `inputs/` (obs, MPCORB and the Greenstreet
table) from
[mvroc-pipeline-data](https://drive.google.com/drive/folders/1gddbkDYiGWRI4pVhKPfR5AGp5dNpTrBW?usp=drive_link).
The folder must be shared (*Anyone with the link / Viewer*). Existing local
files are **skipped**.

### Get the pipeline outputs

A local copy of this repository does not include `outputs/`. Those files
stay outside git. To restore them from the published archive:

```bash
cd pipeline
make install
make get_outputs
```

`make get_outputs` downloads `mvroc_pipeline_outputs.tar.gz` from the same
Drive folder and unpacks it into `pipeline/outputs/`. After that, the stage
tables, logs and figures of the last backup are in the local copy. The
command skips the download when `mvroc_pipeline_outputs.tar.gz` is already
present, and still unpacks that archive.

Without `make`:

```bash
python .bin/get_pipeline_outputs.py
```

`make get_outputs` does not run on the master copy of the repository. That
copy contains `pipeline/.lock_master`, which is not published on GitHub.
On the master copy the outputs are produced by the drivers and saved with
`make backup`.

Check:

```bash
ls -lh inputs/
ls -lh outputs/
```

### Optional: refresh public inputs

Only when you want to **update** raw inputs from their public sources (not
needed for a normal first setup):

```bash
make get_public_data    # re-fetch inputs/obs_sbn… + inputs/mpcorb…; kernels from Drive
```

Delete the local files first if you need a forced refresh (`get_public_data`
also skips paths that are already present).

### SPICE kernels

`states.py` needs three SPICE kernels under `inputs/kernels/` (gitignored).
The optional refresh above places them there from Google Drive
(`mvroc-pipeline-data/inputs/kernels/`). They convert observation times and
give the Earth position used to compute geometry and absolute magnitude H.

| File | Role |
|---|---|
| `inputs/kernels/naif0012.tls` | Leap seconds (UTC -> ET) |
| `inputs/kernels/gm_de440.tpc` | GM of the Sun (DE440) |
| `inputs/kernels/de440s.bsp` | Planetary ephemeris (Earth position) |

---

## Stage order

The pipeline is sequential. Each driver reads earlier outputs only.

```text
inputs
  → crossmatches → orbits → classification → states → mois
  → legacy
  → periodograms → foldings → mics → solutions → taxonomies
  → shapefits → mvroc → products
```

| Order | Stage | Driver today | Number objects | CPU time | Notes |
|------:|-------|--------------|---------------:|----------|-------|
| 1 | `crossmatches` | `crossmatches.py` | 300,992 | 10.9 min (2 ms/object) | needs obs + MPCORB (+ MPC API) |
| 2 | `orbits` | `orbits.py` | 300,992 | 0.3 min (0.06 ms/object) | needs `crossmatches.csv` + MPCORB |
| 3 | `classification` | `classification.py` | 300,992 | 0.2 min (0.04 ms/object) | needs `orbits.csv`; writes `orbit_class` and `classification_figures/orbital_distribution.webp` |
| 4 | `states` | `states.py` | 300,992 | 1.5 min (0.3 ms/object) | runs after classification; needs `orbits.csv`, obs and `inputs/kernels/` |
| 5 | `mois` | `mois.py` | 9,476 | 1.0 min (6 ms/object) | Nobs >= 100, in `states.parquet`, and not a comet; needs obs, states and `crossmatches.csv` |
| 6 | `legacy` | `legacy.py` | 9,476 | 5.1 min | after `mois`; SBDB physical properties and Greenstreet et al. (2026) periods of the MOI; needs `mois.parquet`, `crossmatches.csv` and `inputs/greenstreet_et_al-2026.csv` |
| 7 | `periodograms` | `periodograms.py` | 8,000 | ~72 h (33,000 ms/object) | needs photometry (mois+states+crossmatches) |
| 8 | `foldings` | `foldings.py` | 7,737 | 59.3 min (460 ms/object) | needs `periodograms.csv` |
| 9 | `mics` | `mics_OI.py` | 816 | < 0.1 min (< 10 ms/object) | human select-1..5 in `foldings_figures/.gallapp_multi` → `mics.csv`. j or g alone stay out; j or g plus a selected panel still enter |
| 10 | `solutions` | `solutions.py` | 739 | 4.5 min (365 ms/object) | needs `mics.csv` |
| 11 | `taxonomies` | `taxonomies.py` | 739 | 1.6 min (130 ms/object) | needs `solutions.csv` (colors g-r, r-i, i-z) |
| 12 | `shapefits` | `shapefits.py` | 739 | | after `taxonomies`; contact-binary and ellipsoid fits of each retained solution; needs `solutions.csv` and photometry |
| 13 | `mvroc` | `mvroc.py` | 739 | 0.8 min (65 ms/object) | joins each solution into `outputs/mvroc/mvroc.csv` and, with `all`, writes `pipeline-counts.tex` |
| 14 | `products` | `products.py` | 739 | 0.1 min | last stage; writes `../products/gallery/orbital_distribution.png`, copies the folding and solution figures, releases `../products/releases/mvroc_YYYYMMDD.csv` and writes `../products/RELEASE.md` |

Number of objects and CPU time are for the data available in November 2026.
The times come from the stage logs in `outputs/`. Classification was timed
on 23 December 2026 with the same 300,992-object `orbits.csv`. The `mvroc`
catalogue was timed the same day. Periodograms come from
`code/figures/figures_mvroc_moi/processing.log`: the 18 November 2026 run used
2 workers, and 33,000 ms/object is the CPU time of one asteroid. The pipeline
driver runs one asteroid at a time, so the stage estimate is that CPU time
times 8,000 objects. The logs print the stage time to 0.1 min; `mics` finished
below that resolution. The per-object value is the stage time divided by the
number of objects in the table.

`mics_OI.py` reads the gallapp classification and writes `outputs/mics/mics.csv`. An object marked only `j` or only `g` is not a MIC. An object that also has a selected panel enters even when `j` or `g` is present.

`solutions.py` writes one folding figure per solution in `outputs/solutions/solutions_figures/`. The gallapp class list for those curves is `outputs/solutions/solutions_figures/.gallapp_classes`: `clean-fold` (c), `scattered` (s), `contaminated` (x), `phase-incomplete` (p), `low-amplitude` (a), `misaligned` (m), `undersampled` (u) and `excluded` (e). `make cleanstep STEP=solutions` keeps that class list.

### Orbital classes

`classification.py` reads `a`, `e` and `q` from `outputs/orbits/orbits.csv` and writes one `orbit_class` per `provid_vro` in `outputs/classification/classification.csv`. The orbital elements stay in `orbits.csv`. Distances are in au. `Q = a (1 + e)` is the aphelion. Each object receives the first matching class in the driver: missing elements, then invalid elements, then `HYA` and `PAA`, then the elliptic cuts from `IEO` to `TNO`, and `AST` otherwise.

| Class | Meaning | Definition |
|-------|---------|------------|
| `NO_DATA` | No orbit | `a`, `e` or `q` is missing |
| `REVIEW` | Elements to review | `a`, `e` or `q` is not finite, `e < 0`, `a <= 0` or `q < 0` |
| `HYA` | Hyperbolic asteroid | `e > 1` |
| `PAA` | Parabolic asteroid | `e = 1` |
| `IEO` | Interior Earth object (Atira) | `Q < 0.983` |
| `ATE` | Aten | `a < 1.0` and `Q > 0.983` |
| `APO` | Apollo | `a > 1.0` and `q < 1.017` |
| `AMO` | Amor | `1.017 < q < 1.3` |
| `MCA` | Mars-crossing asteroid | `1.3 < q < 1.666` and `a < 3.2` |
| `IMB` | Inner main belt | `a < 2.0` and `q > 1.666` |
| `MBA` | Main-belt asteroid | `2.0 < a < 3.2` and `q > 1.666` |
| `OMB` | Outer main belt | `3.2 < a < 4.6` |
| `TJN` | Jupiter Trojan | `4.6 < a < 5.5` and `e < 0.3` |
| `CEN` | Centaur | `5.5 < a < 30.1` |
| `TNO` | Trans-Neptunian object | `a > 30.1` |
| `AST` | Other asteroid | elliptic orbit that matches none of the cuts above |

`IEO`, `ATE`, `APO` and `AMO` are the near-Earth classes. The catalogue histogram counts unique MPC objects and leaves `NO_DATA` out of the figure. The final report prints the `NO_DATA` count.

---

## Run the available drivers

One positional argument: a provid or `all`.

Build the early stages for the whole catalogue (in this order):

```bash
python crossmatches.py all
python orbits.py all
python classification.py all
python states.py all
python mois.py all
```

With a single provid, `crossmatches.py`, `orbits.py`, `classification.py`,
`states.py` and `mois.py` print a per-object summary (MPC designation and
Rubin aliases, orbital elements, orbital class, geometry ranges and mean H,
or the MOI decision).
`crossmatches.csv`, `orbits.csv` and `classification.csv` are appended like the other CSVs;
`states.parquet` is rewritten on every run and only objects whose orbit
changed are recomputed (`flag_updated`, `orbit_hash`).
`mois.py all` rewrites `mois.parquet`; a single provid only prints the
MOI decision.

Smoke-test one asteroid end-to-end (after data + upstream CSVs are in place):

```bash
python periodograms.py "1981 US22"
python foldings.py "1981 US22"
python solutions.py "1981 US22"
python taxonomies.py "1972 TC2"
```

Underscores in the name are fine (`1981_US22`). Process every object listed
in the stage upstream CSV:

```bash
python periodograms.py all
python foldings.py all
```

For a long catalogue run, `all quiet` prints only the asteroid name and the
elapsed line. The log still keeps the full text:

```bash
python periodograms.py all quiet
python periodograms.py all nproc=4
python periodograms.py all quiet nproc=4
python foldings.py all quiet
python mics_OI.py all
python solutions.py all
python taxonomies.py all
python shapefits.py all quiet nproc=4
python mvroc.py all
python products.py all
```

`nproc=4` runs four asteroids at a time. Each worker loads its own copy of
the MOI photometry. The parent process writes `periodograms.csv` or
`shapefits.csv`.

Each run **appends** to `outputs/<stage>/<stage>.csv` and writes a log plus
optional WebP figures. Re-running the same provid **skips** if that provid is
already in the CSV (delete the CSV to start clean).

Typical products after the smoke-test:

```text
outputs/periodograms/periodograms.csv
outputs/periodograms/periodograms_figures/1981_US22_periodogram.webp
outputs/foldings/foldings.csv
outputs/foldings/foldings_figures/1981_US22_folding.webp
outputs/solutions/solutions.csv
outputs/solutions/solutions_figures/1981_US22_S1_solution.webp
outputs/taxonomies/taxonomies.csv
outputs/taxonomies/taxonomies_figures/1972_TC2_taxonomy.webp
outputs/shapefits/shapefits.csv
outputs/shapefits/shapefits_figures/1981_US22_S1_shapefits.webp
```

`solutions.py` reads retained periods from `outputs/mics/mics.csv` (not from
foldings directly).

`taxonomies.py` reads the colors of `outputs/solutions/solutions.csv`.

`shapefits.py` runs after `taxonomies.py`. It fits each retained solution to a
contact-binary model and to an equator-on ellipsoid, and writes
`outputs/shapefits/shapefits.csv` plus one figure per solution.
Points farther than twice the light-curve amplitude from the two-peak curve
are left out of the fit and of the reduced chi-square.
`python shapefits.py all nproc=4` fits four asteroids at a time.
`python shapefits.py "1997 NN1" force` repeats that asteroid even if it is
already in `shapefits.csv`, and replaces its rows and figures.
Until `solutions.py` has run over the whole catalogue, complete that file with
simulated rows: `python ../code/pipeline-dev/simulate_solutions.py`.

`mvroc.py` writes `outputs/mvroc/mvroc.csv`, one row per
solution. The row repeats the object identifiers, the observation summary
(`n_obs`, first and last epoch, band counts and mean `H`), the orbit, the
orbital class, the MIC and periodogram context, every column of
`solutions.csv`, every column of `taxonomies.csv`, every shape-fit column of
`shapefits.csv`, and the literature columns `sbdb_*` and `g2026_*` from
`outputs/legacy/legacy.csv`. `mvroc.csv` is rewritten
on every run. With `all`, the same run writes `outputs/mvroc/pipeline-counts.tex`.
The shared pipeline helpers live in `mvroc_common.py`.

`products.py` is the last stage. Run `python products.py all` after `mvroc.py all`.
It writes `../products/gallery/orbital_distribution.png`, the orbital-class
histograms of all objects, the MOI and the MIC, and
`../products/gallery/mvroc_vs_literature_periods.png`, the catalogue
periods against Greenstreet et al. and SBDB. It copies the folding figures
to `../products/figures/folding_figures/` and the solution figures to
`../products/figures/solution_figures/`, including the gallapp class files used
for public classification. It copies `outputs/mvroc/mvroc.csv` to
`../products/releases/mvroc_YYYYMMDD.csv`, where the date is the day of the
products run, and points `../products/mvroc_latest.csv` at that
release. It writes `../products/RELEASE.md` with the yields of that
release. `../products/mvroc_quickstart.ipynb` shows how to read
`mvroc_latest.csv`. Column meanings are in `../products/README.md`.

More detail: [`PATTERN.md`](PATTERN.md).

-----
[MVROC Team](https://github.com/seap-udea/MVROC) (2026-present)
