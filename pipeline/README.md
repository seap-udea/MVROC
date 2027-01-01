# MVROC pipeline

This directory holds the stage drivers, the raw inputs and the stage outputs. All commands below use **cwd = `pipeline/`**. Driver layout and column schemas are in [`PATTERN.md`](PATTERN.md).

## Clone and install

```bash
git clone https://github.com/seap-udea/MVROC.git
cd MVROC/pipeline
make install
```

Use a Python 3 environment. Without `make`, run the equivalent commands:

| `make` target | Equivalent command |
|---|---|
| `make install` | `python -m pip install -r .bin/requirements.txt` |
| `make get_gdrive_data` | `python .bin/get_gdrive_data.py` |
| `make get_public_data` | `python .bin/get_public_data.py` |
| `make get_outputs` | `python .bin/get_pipeline_outputs.py` |
| `make backup` | `python .bin/backup_pipeline_outputs.py` |

## Download the input data

Large files stay outside git. On a fresh clone, download the project input set from the shared [pipeline data folder](https://drive.google.com/drive/folders/1gddbkDYiGWRI4pVhKPfR5AGp5dNpTrBW):

```bash
make get_gdrive_data
```

That command writes `inputs/obs_sbn_X05_full.parquet`, `inputs/mpcorb_extended.dat.gz` and `inputs/greenstreet_et_al-2026.csv`. Existing local files are skipped.

| File | Role |
|---|---|
| `inputs/obs_sbn_X05_full.parquet` | Rubin observations reported to the Minor Planet Center |
| `inputs/mpcorb_extended.dat.gz` | MPCORB extended orbital elements |
| `inputs/greenstreet_et_al-2026.csv` | Periods of Greenstreet et al. (2026) |
| `inputs/vavilov_et_al_2026.csv` | Periods of Vavilov et al. (2026), used by the gallery notebook |
| `inputs/ssoBFT-latest_Asteroid.parquet` | SsODNet asteroid table |
| `inputs/taxclass-albedos.csv` | Median albedo of each taxonomic complex |
| `inputs/kernels/naif0012.tls` | Leap seconds |
| `inputs/kernels/gm_de440.tpc` | GM of the Sun |
| `inputs/kernels/de440s.bsp` | Planetary ephemeris |

## Download the public data

To refresh the public sources, and to obtain the SPICE kernels and the SsODNet table:

```bash
make get_public_data
python .bin/taxclass_albedos.py
```

`make get_public_data` downloads the observation table from the Asteroid Institute, MPCORB from the Minor Planet Center, the SsODNet asteroid table, and the three kernels. `taxclass_albedos.py` builds `inputs/taxclass-albedos.csv` from that SsODNet table. Copy `inputs/vavilov_et_al_2026.csv` from the pipeline data folder if it is not already present. Delete a local file first when a forced refresh is needed, because the download scripts skip files that already exist.

## Download the latest pipeline outputs

A clone does not include `outputs/`. To examine the tables, logs and figures of the last reduction:

```bash
make get_outputs
ls -lh inputs/
ls -lh outputs/
ls -lh ../products/
```

`make get_outputs` downloads `mvroc_pipeline_outputs.tar.gz` and unpacks it into `outputs/`. The public catalogue and figures are already in `../products/`. The command skips the download when the archive is already present and still unpacks it.

This command does not run on the master copy, which contains `.lock_master`. On that copy the outputs are produced by the drivers and saved with `make backup`.

## Run the pipeline

The stages are sequential. Run them in this order:

```bash
python crossmatches.py all
python orbits.py all
python classification.py all
python states.py all
python mois.py all
python legacy.py all
python periodograms.py all quiet nproc=4
python foldings.py all quiet
python foldings.py all data quiet
python identifications.py prepare
python mics_OI.py all
python solutions.py all
python classifications.py prepare
python remics_OI.py all
python taxonomies.py all
python shapefits.py all quiet nproc=4
python sizes.py all
python dynamics.py mics
python dynamics.py mois
python mvroc.py all
python products.py all
```

`periodograms.py` is the long stage. `nproc=4` runs four asteroids at a time. `quiet` prints only the asteroid name and the elapsed time. The stage log keeps the full text.

`mics_OI.py` and `remics_OI.py` read the visual classification of the folding and solution figures. `identifications.py prepare` writes the panel labels in `outputs/foldings/foldings_identification.csv`. `classifications.py prepare` writes the solution labels in `outputs/solutions/solutions_classification.csv`. Those files come with the downloaded outputs. A rerun that rebuilds the figures needs that classification again before the catalogue stages. `identifications.py classify` and `classifications.py classify` are not ready yet.

Each run appends to `outputs/<stage>/<stage>.csv` and skips an object that is already present. Add `force` to recompute it:

```bash
python orbits.py all force
python periodograms.py "1981 US22" force
```

A single designation can be run instead of `all`, for example `python periodograms.py "1981 US22"`. The last stage writes the public files under `../products/`, including `../products/mvroc_latest.csv`.

## Pipeline flow

The reduction proceeds in stages. Each stage takes the outputs of earlier stages as input and writes its own tables and figures. Orange boxes are data sets. Blue boxes are processing stages. The figure is the block diagram of the catalogue paper.

![Flow of the MVROC pipeline](../products/gallery/pipeline-flow.png)

The observation table is cross-matched with MPCORB and, for the objects missing from that file, with the MPC Designation Identifier API. Each matched designation receives its osculating elements and an orbital class. Every observation of a matched object is then given a light-time-corrected geometry and an absolute magnitude *H* with *G* = 0.15. Objects with at least 100 observations, a computed state and an asteroidal designation form the MOI.

On that sample the pipeline searches for rotation periods, folds the candidate periods, and writes one multiband figure per object. A visual or machine-driven review marks the panels that fold the data. Those objects are the MIC, and each marked panel becomes a retained solution. Each solution figure is then classified. A solution can be excluded; an object whose solutions are all excluded leaves the MIC.

The remaining solutions receive a classification of the folded light curve and a class band. They also receive colour indices and a taxonomic class. Each solution in class band A or B is fitted with a contact-binary model and an equator-on ellipsoid. The size of each MIC object is then estimated from its absolute magnitude and a taxonomic albedo. The dynamical stage searches the MOI and the MIC for mean-motion resonances. The catalogue stage joins every solution, its folding classes, its class band, its shape fit, its size estimate, the resonance state, and the literature properties of the object into one table. Published periods from the SBDB and from recent VRO studies enter that join.

## Stage table

The pipeline is sequential. Each driver reads earlier outputs only.

```text
inputs
  → crossmatches → orbits → classification → states → mois
  → legacy
  → periodograms → foldings → identifications → solutions → classifications
  → taxonomies → shapefits → sizes → dynamics → mvroc → products
```

Object counts, times and disk sizes are those of the reduction of 30 December 2026.

| Order | Stage | Driver today | Number objects | CPU time | Files | Notes |
|------:|-------|--------------|---------------:|----------|-------|-------|
| 1 | `crossmatches` | `crossmatches.py` | 300,992 | 10.9 min (2 ms/object) | 3 files, 15.4 MB, 5,262 kB/file | needs obs + MPCORB (+ MPC API); writes `crossmatches.csv` |
| 2 | `orbits` | `orbits.py` | 300,992 | 0.2 min (0.04 ms/object) | 2 files, 47.2 MB, 24,189 kB/file | needs `crossmatches.csv` + MPCORB; writes `orbits.csv` |
| 3 | `classification` | `classification.py` | 300,992 | 0.1 min (0.02 ms/object) | 3 files, 4.2 MB, 1,432 kB/file | needs `orbits.csv`; writes `orbit_class` and `classification_figures/orbital_distribution.webp` |
| 4 | `states` | `states.py` | 300,992 | 1.5 min (0.3 ms/object) | 2 files, 358.6 MB, 183,602 kB/file | needs `orbits.csv`, obs and `inputs/kernels/`; writes `states.parquet` with geometry and *H* |
| 5 | `mois` | `mois.py` | 9,476 | 1.0 min (6 ms/object) | 2 files, 221.7 MB, 113,495 kB/file | Nobs >= 100, in `states.parquet`, and not a comet; needs obs, states and `crossmatches.csv`; writes `mois.parquet` |
| 6 | `legacy` | `legacy.py` | 9,476 | 5.1 min (32 ms/object) | 2 files, 596 kB, 298 kB/file | SBDB physical properties and published VRO periods of the MOI; needs `mois.parquet`, `crossmatches.csv` and the literature tables; writes `legacy.csv` |
| 7 | `periodograms` | `periodograms.py` | 9,454 | ~87 h (33,000 ms/object) | 9,456 files, 504.1 MB, 54.6 kB/file | needs photometry (mois + states + crossmatches); writes `periodograms.csv` and one periodogram figure per object |
| 8 | `foldings` | `foldings.py` | 8,201 | 71.4 min (522 ms/object) | 33,486 files, 1,119.9 MB, 34.2 kB/file | needs `periodograms.csv`; 59.3 min for the figures and `foldings.csv`, plus 12.1 min for the panel tables in `foldings_data/` |
| 9 | `identifications` | `mics_OI.py` / `identifications.py` | 25,277 panels, 855 MIC | < 0.1 min | `foldings_identification.csv`, `mics.csv` | `mics_OI.py` reads the selected panels in `foldings_figures/.gallapp_multi` and writes `mics.csv`; a mark `j` or `g` alone stays out. `identifications.py prepare` writes `foldings_identification.csv`, one row per folding panel, with `folded` 1 or 0 and `folded_probability` 1.0. `identifications.py classify` will later write the same table from the folding data; that step is not ready |
| 10 | `solutions` | `solutions.py` | 855 | ~10 min | 2,537 files, 104.5 MB, 42.2 kB/file | needs `mics.csv`; writes `solutions.csv` with the folding-data file of each solution, and one figure per retained solution |
| 11 | `classifications` | `remics_OI.py` / `classifications.py` | 1,230 | < 0.1 min | `solutions_classification.csv`, `remics.csv` | `remics_OI.py` reads the classification of the solution figures, removes solutions marked `e`, rewrites `mics.csv`, and writes `remics.csv` with the class string and the class band. `classifications.py prepare` writes `solutions_classification.csv`, one row per retained solution, with `folding_classes` and `folding_classes_probability`. `classifications.py classify` will later write the same table from the folding data; that step is not ready |
| 12 | `taxonomies` | `taxonomies.py` | 855 | 1.5 min (105 ms/object) | 171 files, 12.1 MB, 72.7 kB/file | needs `solutions.csv` (colours g-r, r-i, i-z); writes `taxonomies.csv` and one taxonomy figure per classified object |
| 13 | `shapefits` | `shapefits.py` | 434 | 9.4 min (1.3 s/fitted solution) | 437 files, 43.8 MB, 102.5 kB/file | contact-binary and ellipsoid fits of the class-band A and B solutions; other solutions keep the shape columns blank; needs `remics.csv`, `solutions.csv` and photometry |
| 14 | `sizes` | `sizes.py` | 855 | 1.7 min (119 ms/object) | 2 files, 1.0 MB, 493 kB/file | *H_V*, albedo and diameter of each MIC asteroid; needs `shapefits.csv`, `taxonomies.csv`, photometry and `inputs/taxclass-albedos.csv` |
| 15 | `dynamics` | `dynamics.py` | 9,476 MOI, 854 MIC | 6.7 min + 1.2 min | 624 files, 31.9 MB, 52.3 kB/file | `python dynamics.py mois` writes `dynamics_mois.csv`; `python dynamics.py mics` writes `dynamics_mics.csv`; needs the sample table, `orbits.csv` and JPL Horizons |
| 16 | `mvroc` | `mvroc.py` | 855 | 0.5 min (24 ms/solution) | 2 files, 1.6 MB, 804 kB/file | joins each retained solution into `outputs/mvroc/mvroc.csv` |
| 17 | `products` | `products.py` | 855 | 0.4 min | 10,789 files, 975.1 MB, 92.6 kB/file | last stage; writes the reports, figure copies, folding tables and catalogue release. The gallery figures are drawn by `../products/gallery/prepare_figures.ipynb` |

Times come from the stage logs in `outputs/`. The logs print the stage time to 0.1 min; `identifications` and `classifications` finished below that resolution. The per-object value is the stage time divided by the number of objects in the table. Periodograms is the full-sample estimate: one asteroid takes about 33,000 ms of CPU time, so 9,454 objects take about 87 h of CPU time. With `nproc=4` the wall time is about one quarter of that, if the four workers stay busy. Foldings is 59.3 min for the figures and `foldings.csv`, plus 12.1 min for the panel-data run. Shapefits was timed on the class-band A and B solutions. Dynamics depends on the network, because the planetary states come from JPL Horizons. The files column gives the number of files, the total size on disk and the mean size per file, with 1 kB = 1024 bytes. Each stage counts the files under `outputs/<stage>/`. Products counts `../products/`.

## What each stage does

Each step below follows the catalogue paper. It states the products of the step and what has to be done on update when a new release of the observation table arrives. The end product of the sequence is the catalogue published as `../products/mvroc_latest.csv`.

### Data acquisition

Download the VRO MPC observation table distributed by the Asteroid Institute and the extended MPC orbit file. Each row of the observation table is a reported observation with identifiers, astrometry, photometry and submission metadata. The essential fields are the provisional designation (`provid`), the permanent identifier (`permid`), the observation time, the sky position, the apparent magnitude and its uncertainty, and the photometric band.

*Products:* the local observation and orbit tables that feed every later step.

*On update:* replace the local copies with the new releases. All downstream products may need refreshing according to the rules of the following steps.

### Cross-match with the MPC

Every VRO provisional designation is matched to an MPC object. The search uses, in order, the permanent number, the primary provisional designation, and the alternate designations listed in MPCORB. The remaining objects are queried through the MPC Designation Identifier service. The MPC designation retained in the pipeline is called `provid_mpc`. A single MPC object may gather several VRO designations, so the equivalence table records the `provid_mpc` of each one, the way the match was found, and the number of VRO designations that share the object.

*Products:* `outputs/crossmatches/crossmatches.csv`, one row per VRO designation.

*On update:* repeat the full cross-match. Both VRO identifiers and MPC designations can change, so the table is rebuilt.

### Orbital elements

For every matched object the pipeline extracts the MPC epoch and the elements *a*, *e*, *q*, *i*, *Ω*, *ω* and *M*. The mean motion *n* = √(*μ*/*a*³) and the orbital period *P* = 2π/*n* are computed with the Gaussian constant of the MPC, *k* = 0.01720209895 au³ᐟ² d⁻¹ and *μ* = *k*². An object without an orbit keeps a row with empty elements.

*Products:* `outputs/orbits/orbits.csv`.

*On update:* repeat the extraction. MPC designations and orbits can change when the observation table or the MPC holdings are refreshed.

### Orbital classification

Each object receives one orbital class from *a*, *e* and *q*: Atira, Aten, Apollo, Amor, Mars crosser, inner, main or outer belt, Jupiter Trojan, Centaur, trans-Neptunian object, hyperbolic, parabolic, or other. Objects with missing or invalid elements are set apart. No cut on the number of observations is applied at this step.

*Products:* `outputs/classification/classification.csv`.

*On update:* reclassify from the refreshed orbit table.

### Geometry and absolute magnitude

For each observation the orbital elements are turned into a state vector with the SPICE toolkit, propagated to the observation time on a two-body orbit, and corrected for light time. The position of the Earth comes from the DE440 ephemeris. This gives the heliocentric distance *r*, the geocentric distance *Δ* and the phase angle *α*. The absolute magnitude *H* is then computed with a single slope parameter *G* = 0.15.

*Products:* `outputs/states/states.parquet`, one row per observation with a provisional designation.

*On update:* objects that are new or whose orbit changed are recomputed. A new observation release requires a full rebuild, because new observations of an object with an unchanged orbit are not added incrementally.

### Selection of objects of interest

Objects with at least 100 observations and a computed geometry form the MVROC objects of interest (MOI). Comets are left out.

*Products:* `outputs/mois/mois.parquet`, with the original observation columns of the selected objects.

*On update:* rebuild the list. Objects that cross or leave the threshold enter or leave the set.

### Literature properties

For every MOI object the pipeline collects the published physical properties. The JPL Small-Body Database is queried for *H* and its uncertainty, *G*, the diameter and its uncertainty, the extent, *GM*, the density, the rotation period, the pole, the albedo, the *B−V*, *U−B* and infrared colours, and the Tholen and Bus spectral classes. A property with no value is left out. The same objects are matched to the published VRO period tables, which supply the Lomb–Scargle period, the Fourier period and the axial elongation. An object is recognised by its VRO designation, its MPC designation, or its permanent number.

*Products:* `outputs/legacy/legacy.csv`, one row per object, source and property.

*On update:* rebuild the table when the MOI changes, or when the SBDB holdings or the literature estimates change.

### Periodograms

The photometry of each MOI object joins its observations, its absolute magnitudes, and every VRO designation of the same MPC object. The period search is run on the three best-sampled bands among *g*, *r*, *i* and *z* and on their combinations, and a vote selects the preferred period.

*Products:* `outputs/periodograms/periodograms.csv`, one row per object, and one periodogram figure per object.

*On update:* objects that are new to the MOI are added. Those whose photometry changed have to be recomputed.

### Folding of the candidate periods

Each candidate period is folded and fitted with a joint two-harmonic model, using *g*, *r*, *i*, *z* and *y*. Periods that coincide with aliases of the observing campaign are flagged. The colour indices follow from the zero points of the fit.

*Products:* `outputs/foldings/foldings.csv`, one row per two-peak solution, one multiband folding figure per object, and the folded photometry of each panel.

*On update:* refold the objects whose candidate periods or photometry changed.

### Selection of light curves that reveal rotation

Not every statistically preferred period is a usable light curve. The folding figure of each object is inspected by eye, or with a trained algorithm in later versions, and each panel that shows a repeating rotational pattern is marked. Several panels of one object may be kept. Objects with at least one selected panel form the MVROC Objects in Catalog (MIC).

`mics_OI.py` writes the MIC from those marks. `identifications.py prepare` writes the training label of every folding panel.

*Products:* `outputs/mics/mics.csv`, one row per MIC object with its retained periods, and `outputs/foldings/foldings_identification.csv`, one row per folding panel with `folded` and `folded_probability`.

*On update:* review only the objects whose figures are new or have changed, then run `mics_OI.py` and `identifications.py prepare` again.

### Rotation solutions

Each retained period is folded again, and its fit quantities, band counts and colour indices are recorded.

*Products:* `outputs/solutions/solutions.csv`, one row per retained period, and one figure per retained solution. The `folding_data` column names the folding table of that solution in `outputs/foldings/foldings_data/`.

*On update:* recompute the objects whose retained periods or photometry changed.

### Light-curve classification and class band

Each retained solution figure is inspected a second time and either excluded or assigned a multi-label classification string and one of four class bands, A, B, C or D. Excluded solutions are removed from the solution table, and any object whose solutions are all excluded leaves the MIC. When only some solutions of an object are excluded, the object stays in the MIC and those solutions are removed from its list.

`remics_OI.py` applies that exclusion and writes the class band. `classifications.py prepare` writes the training label of every retained solution.

*Products:* `outputs/remics/remics.csv`, one row per solution that remains after the exclusion, with the class string and the class band, and `outputs/solutions/solutions_classification.csv`, one row per retained solution with `folding_classes` and `folding_classes_probability`. The solution table and `mics.csv` are rewritten without the excluded solutions.

*On update:* classify the new or recomputed solution figures, then run `remics_OI.py` and `classifications.py prepare` again. The taxonomy, the shape fits, the sizes, the catalogue and the public products are then rebuilt from the solutions that remain.

### Colours to taxonomy

Each solution with *g−r*, *r−i* and *i−z* colours is classified from those colours. A Monte Carlo draw assigns the most probable class when its probability is at least 0.60; otherwise the solution is reported as indeterminate, or as unclassified when most of the probability lies outside every class.

*Products:* `outputs/taxonomies/taxonomies.csv`, one row per solution, and one taxonomy figure per classified object.

*On update:* recompute the taxonomy of the solutions whose colours changed.

### Shape fits

Only a solution in class band A or B is fitted, with two models: two touching spheres, and an equator-on ellipsoid with a circular section. A solution in class band C or D is not fitted: its shape columns stay blank, and no figure is written. The fit uses the MOI magnitudes shifted onto the reference filter of the solution. Points farther than two light-curve amplitudes from the two-peak model are left out. The contact-binary fit returns the radius ratio, the aspect angle, the amplitude and the fitted period. The ellipsoid fit returns *b*/*a*, the amplitude and the fitted period. Both fits are scored with the reduced chi-square and with the mean absolute residual divided by the model amplitude.

*Products:* `outputs/shapefits/shapefits.csv`, one row per retained solution, and one figure per fitted solution with the folded curve, both models, the residuals and the fitted shapes.

*On update:* fit the new solutions in class bands A and B. A fitted solution whose period, photometry or class band changed is fitted again. A solution that leaves bands A and B loses its figure, and its shape columns are cleared.

### Sizes

After the shape fits, each MIC object receives a diameter from its absolute magnitude and a taxonomic albedo. *H_V* is computed from the band absolute magnitudes. The albedo comes from the colour class, or from the `classy` class when the object has no colour class, using the class-albedo table. When no albedo can be estimated, the diameter is computed between the extreme albedos of that table.

*Products:* `outputs/sizes/sizes.csv`, one row per MIC object, with *H_V*, the albedo, the diameter and their ranges.

*On update:* recompute the size of the objects whose photometry or taxonomy changed.

### Dynamics

The resonance search is run on the MOI and on the MIC. An object whose semimajor axis falls inside a resonance window is integrated from its MPC elements with the IAS15 integrator of REBOUND, together with the Sun and the planets of that window, whose initial states come from JPL Horizons at the same epoch. The critical angle is followed in time and classified as librating or circulating.

*Products:* `outputs/dynamics/dynamics_mois.csv` and `outputs/dynamics/dynamics_mics.csv`, one row per object, with the resonance window, the libration state, the widest gap of the critical angle, the integration time and the epoch; one table of libration states per window; and one figure of the critical angle per integrated object. The MIC values are joined into `mvroc.csv`.

*On update:* the step integrates only the objects that are not yet in its tables. When the orbits change, it has to be run with `force`, which rebuilds the table of the sample.

### Catalogue and data products

The catalogue writes one row per rotation solution, joining the object identifiers, the observation summary, the mean *H* in each band, the orbit and its class, the photometric solution, the taxonomy, the shape fits, the size estimate, and the literature properties of the object. The folding classes and the class band are joined from the classification step. The resonance window and the libration state of the MIC are joined from the dynamics step.

The public products include the reports and the copies of the folding figures, the solution figures and the retained folding tables. The gallery figures, including the taxonomy overview and the period–diameter figure, are drawn by `../products/gallery/prepare_figures.ipynb`.

*Products:* `outputs/mvroc/mvroc.csv` and the files under `../products/`, including `../products/mvroc_latest.csv`.

*On update:* rebuild the table and the public products from the current stage outputs.

-----
[MVROC Team](https://github.com/seap-udea/MVROC) (2026-present)
