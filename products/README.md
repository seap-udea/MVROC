# MVROC products

This folder holds the public products of the pipeline. The latest catalogue is [`mvroc_latest.csv`](mvroc_latest.csv). Each row is one retained rotation solution. An asteroid can contribute more than one row when more than one period folds the data well. A missing value is NaN.

## Contents of this directory

The files below are the public catalogue, the dated releases, the figures, the reports and the notebooks that read the catalogue.

| Path | Contents |
|---|---|
| [`mvroc_latest.csv`](mvroc_latest.csv) | Current catalogue. It is a symbolic link to the latest dated file in `releases/`. |
| [`releases/`](releases/) | Dated catalogue releases, named `mvroc_YYYYMMDD.csv`. |
| [`RELEASE.md`](RELEASE.md) | Yields, sample statistics and graphic summary of the latest release. |
| [`mvroc_quickstart.ipynb`](mvroc_quickstart.ipynb) | Notebook that reads `mvroc_latest.csv`. Open it from this folder. |
| [`gallery/`](gallery/) | Figures used by the repository README, `RELEASE.md` and the manuscript. |
| [`figures/`](figures/) | Folding figures and solution figures. |
| [`data/`](data/) | Folding tables, solution tables and the identification and classification tables used for training. |
| [`data/read_training_data.ipynb`](data/read_training_data.ipynb) | Notebook that loads folding panels and retained solutions from `data/`. Open it from `data/`. |
| [`reports/`](reports/) | Pipeline counts, the fast-rotator table and the manuscript PDF. |
| [`README.md`](README.md) | This guide: the contents of the folder, then the catalogue columns. |

### Catalogue and releases

[`mvroc_latest.csv`](mvroc_latest.csv) is the catalogue to use. The dated copies stay in [`releases/`](releases/), so an earlier reduction remains available. [`RELEASE.md`](RELEASE.md) reports the counts of the latest reduction: observation rows, matched designations, MOI, MIC, rotation solutions, literature flags and resonance counts. It also summarises the sample of that release.

### Gallery

[`gallery/`](gallery/) holds the scientific figures of the latest reduction, the pipeline block diagram and the team photograph. [`gallery/prepare_figures.ipynb`](gallery/prepare_figures.ipynb) writes the gallery figures, including the orbital-class histogram, the literature-period figure, the taxonomy plane and the period–diameter figure. Run it from `gallery/`, or run `make figures` in that folder.

| File | Content |
|---|---|
| `gallery/pipeline-flow.png` | Block diagram of the pipeline |
| `gallery/vro-observations-hexbin.png` | Sky density of the Rubin observations and the MVROC asteroids |
| `gallery/cummulative-distribution-observations.png` | Number of asteroids with at least *N* observations |
| `gallery/orbital_distribution.png` | Orbital classes of all matched objects, the MOI and the MIC |
| `gallery/mvroc_vs_literature_periods.png` | Catalogue periods against Greenstreet et al., Vavilov et al. and SBDB |
| `gallery/mic_taxonomies.png` | Taxonomy plane of the MIC asteroids with one letter class |
| `gallery/period_vs_diameter.png` | Rotation period against estimated diameter, with the cohesion curves of Vavilov et al. (2026) |
| `gallery/nb_sample.png` | Sample properties of the MIC asteroids |
| `gallery/nb_rotation.png` | Rotation periods and fitted amplitudes |
| `gallery/nb_rotper_vs_H.png` | Rotation period against mean absolute magnitude in each band |
| `gallery/nb_lightcurves.png` | Folded light curves of selected solutions |
| `gallery/nb_shapes.png` | Shape-model fits of the retained solutions |
| `gallery/nb_bands.png` | Mean absolute magnitudes by filter |
| `gallery/nb_colors.png` | Colour distributions of the MIC solutions |
| `gallery/nb_spectra.png` | Reflectance spectra of the colour classes |
| `gallery/nb_taxonomy_a.png` | Taxonomic class against semimajor axis |
| `gallery/nb_orbits.png` | Orbital distribution of the MIC and the librating asteroids |
| `gallery/nb_rapid_rotators.png` | Rapid rotators of the MIC |
| `gallery/Medellin-VROC-team.webp` | Catalogue team |

The gallery also keeps example shape-fit figures and example resonance figures of individual objects.

### Figures for classification

[`figures/folding_figures/`](figures/folding_figures/) holds one multiband folding figure per object whose candidate periods were folded. [`figures/solution_figures/`](figures/solution_figures/) holds one figure per retained solution.

### Training tables

[`data/foldings_data/`](data/foldings_data/) holds the folded photometry of every panel, one CSV per panel. [`data/foldings.csv`](data/foldings.csv) is the folding table, one row per panel. [`data/solutions.csv`](data/solutions.csv) is the solution table, one row per retained solution. [`data/read_training_data.ipynb`](data/read_training_data.ipynb) loads the photometry of folding panels and retained solutions, plots each curve and shows every column of the matching table row. The examples include a good fold, a failed folding, a clean solution, a noisy solution and a solution classified as `r` or `d`. Open that notebook from `data/`. [`data/foldings_identification.csv`](data/foldings_identification.csv) says whether each panel was marked as folded: `folded` is 1 or 0, and `folded_probability` is 1.0. A panel that was not selected, including every panel of a figure with no valid folding, has `folded` 0. [`data/solutions_classification.csv`](data/solutions_classification.csv) stores the class string of each retained solution and `folding_classes_probability`. A solution that has not been classified has an empty label and an empty `folding_classes_probability`.

### Reports

| File | Content |
|---|---|
| `reports/tab_pipeline.tex` | LaTeX counts of the reduction |
| `reports/pipeline.md` | Markdown version of the pipeline counts |
| `reports/tab_fastrotators.tex` | Fast-rotator table body |
| `reports/fastrotators.md` | Markdown version of the fast-rotator table |
| `reports/mvroc-v1.pdf` | Catalogue paper, version 1 |

## How to read the catalogue

Open [`mvroc_quickstart.ipynb`](mvroc_quickstart.ipynb) from this folder.

```python
import pandas as pd

mvroc = pd.read_csv("mvroc_latest.csv")
print(len(mvroc), "solutions")
print(mvroc["provid"].nunique(), "asteroids")
```

The catalogue figures `nb_*.png` are written by [`gallery/prepare_figures.ipynb`](gallery/prepare_figures.ipynb).

The catalogue columns are listed in the next section.

## Catalogue columns

The current catalogue has 187 columns. Values that belong to the asteroid are repeated on every solution of that asteroid. Values that belong to one fold are stored on that solution only.

### Identification

| Column | Unit | Meaning |
|---|---|---|
| `provid` | | Designation used by the pipeline for this light curve. |
| `solution_id` | | Solution number of this asteroid, starting at 1. |
| `provid_mpc` | | MPC designation matched to the Rubin object. |
| `mpc_designation` | | MPC designation used for the geometry. |
| `permid` | | Permanent number. NaN when the asteroid is not numbered. |
| `provid_vro` | | Rubin designation of this solution. |
| `provids_vro` | | Every Rubin designation of the same MPC object, separated by `/`. |
| `match_kind` | | `numbered` or `provisional`. |
| `match_by` | | Where the match came from: `permid`, `provid`, `other_desig` or `mpc_api`. |
| `n_vro_for_mpc` | | Number of Rubin designations linked to the same MPC object. |

### Observations

These counts and epochs belong to the MOI photometry of the asteroid. They are repeated on every solution of that asteroid.

| Column | Unit | Meaning |
|---|---|---|
| `n_obs` | | Number of measurements in all filters. |
| `epoch_utc_ini` | UTC | Time of the earliest measurement, `YYYY-MM-DD HH:MM:SS`. |
| `epoch_utc_end` | UTC | Time of the latest measurement. |
| `obs_duration` | d | Time from the first measurement to the last. |
| `n_u`, `n_g`, `n_r`, `n_i`, `n_z`, `n_y` | | Number of MOI measurements in that filter. |
| `H_u`, `H_g`, `H_r`, `H_i`, `H_z`, `H_y` | mag | Mean absolute magnitude in that filter. |

### Orbit

Osculating elements of the orbit used for the geometry. `Q` is the aphelion.

| Column | Unit | Meaning |
|---|---|---|
| `epoch_tdb` | TDB | Epoch of the elements. |
| `a` | au | Semimajor axis. |
| `e` | | Eccentricity. |
| `q` | au | Perihelion distance. |
| `Q` | au | Aphelion distance, `a (1 + e)`. |
| `incl` | deg | Inclination to the ecliptic. |
| `node` | deg | Longitude of the ascending node. |
| `peri` | deg | Argument of perihelion. |
| `M` | deg | Mean anomaly. |
| `norb` | rad/d | Mean motion, `sqrt(mu / a^3)`, with the MPC `mu = k^2` and `k = 0.01720209895`. |
| `Porb` | d | Orbital period, `2 pi / norb`. |
| `orbit_class` | | Orbital class from the cuts below. |

`orbit_class` is the first matching label:

| Class | Meaning | Definition |
|---|---|---|
| `IEO` | Interior Earth object | `Q < 0.983` au |
| `ATE` | Aten | `a < 1.0` au and `Q > 0.983` au |
| `APO` | Apollo | `a > 1.0` au and `q < 1.017` au |
| `AMO` | Amor | `1.017 < q < 1.3` au |
| `MCA` | Mars-crossing asteroid | `1.3 < q < 1.666` au and `a < 3.2` au |
| `IMB` | Inner main belt | `a < 2.0` au and `q > 1.666` au |
| `MBA` | Main-belt asteroid | `2.0 < a < 3.2` au and `q > 1.666` au |
| `OMB` | Outer main belt | `3.2 < a < 4.6` au |
| `TJN` | Jupiter Trojan | `4.6 < a < 5.5` au and `e < 0.3` |
| `CEN` | Centaur | `5.5 < a < 30.1` au |
| `TNO` | Trans-Neptunian object | `a > 30.1` au |
| `AST` | Other asteroid | elliptic orbit that matches none of the cuts above |
| `HYA` | Hyperbolic asteroid | `e > 1` |
| `PAA` | Parabolic asteroid | `e = 1` |
| `REVIEW` | Elements to review | non-finite elements, `e < 0`, `a <= 0` or `q < 0` |
| `NO_DATA` | No orbit | `a`, `e` or `q` is missing |

### Catalogue selection

| Column | Unit | Meaning |
|---|---|---|
| `n_solutions` | | Number of retained solutions of this asteroid. |
| `selection` | | How the asteroid entered the catalogue. The current release uses `visual_folding`. |
| `p_rot_dem_h` | h | Democratic rotation period from the periodogram vote. |
| `votes_dem` | | Votes for that democratic period. |
| `n_series_dem` | | Number of periodogram series that cast votes. |
| `bands_dem` | | Band and combination labels that voted. |

### Rotation solution

`p_rot_h` is the period of this solution. The fold uses the filters in `filters`. The u band is left out of the joint fold. `baseline_d` is the time from the first to the last observation that enters the fold, after the magnitude-outlier cut. `baseline_porb` is that span divided by the orbital period, with the orbital period taken as `a**(3/2)` years of 365.25 d.

| Column | Unit | Meaning |
|---|---|---|
| `folding_data` | | Folding table of this solution in `data/foldings_data/`, for example `1981_US22_P1_folding.csv`. |
| `p_rot_h` | h | Rotation period of this solution. |
| `baseline_d` | d | Time span of the observations that produce the fold. |
| `baseline_porb` | | Baseline in units of the orbital period. |
| `chi2_nu` | | Reduced chi-squared of the two-peak harmonic fit. |
| `n_peaks` | | Number of peaks in the folded model. |
| `power` | | Periodogram power at the photometric frequency. |
| `amp` | mag | Peak-to-peak amplitude of the harmonic model. |
| `amp_ratio` | | `amp` divided by the residual scatter. |
| `amp_data` | mag | Peak-to-peak amplitude of the data between the 2.5 and 97.5 percentiles. |
| `scatter` | mag | Residual scatter of the points about the folded curve. |
| `span_alias` | | 1 if the period is a campaign-span alias, otherwise 0. |
| `alias_label` | | Alias label when `span_alias` is 1. |
| `filters` | | Filters used in the fold, for example `g,r,i`. |
| `n_filters` | | Number of filters in the fold. |
| `ref_filter` | | Reference filter for the colors, usually `r`. |
| `n_obs_u`, `n_obs_g`, `n_obs_r`, `n_obs_i`, `n_obs_z`, `n_obs_y` | | Measurements of that filter that enter the fold. `n_obs_u` is 0 because u is not part of the joint fold. |

### Colors

Colors come from the joint multiband fit. One rotation model is shared by the filters, so a color does not require the two filters on the same night. Each color is the bluer offset minus the redder offset. The `_err` column is the 1-sigma uncertainty from the fit covariance. A color is NaN when either band is missing. `g-i` is stored directly and equals `(g-r) + (r-i)`.

| Column | Unit | Meaning |
|---|---|---|
| `u-g`, `u-r`, `u-i`, `u-z`, `u-y` | mag | Color that includes u. The u offset is measured against the fitted model. |
| `g-r`, `g-i`, `g-z`, `g-y` | mag | Color of g against a redder filter. |
| `r-i`, `r-z`, `r-y` | mag | Color of r against a redder filter. |
| `i-z`, `i-y` | mag | Color of i against a redder filter. |
| `z-y` | mag | Color `z - y`. |
| `u-g_err` … `z-y_err` | mag | Uncertainty of the matching color. |

### Quality

The folding classes and the class band come from `remics.csv`. They belong to the solution. A solution that was not classified has no folding classes and falls in class band `D`.

| Column | Unit | Meaning |
|---|---|---|
| `folding_classes` | | Classes of the folded light curve, assigned by eye. Each code is followed by a period, for example `s.p.x.h.`. |
| `class_band` | | Band `A`, `B`, `C` or `D`, set by the folding classes. |

| Class band | Folding classes |
|---|---|
| `A` | Optimally-fold (`o`). |
| `B` | `c` or `s`, optionally with `x` or `h`, and no other class. |
| `C` | `c` or `s` with `n`, optionally with `x` or `h`, and no other class. |
| `D` | All the other solutions. |

The codes in `folding_classes` are listed below. A solution may carry more than one.

| Code | Class | Meaning |
|---|---|---|
| `u` | uncertain | The data do not decide whether a rotation is present. |
| `r` | clustered | The observations fall in groups, often one group per band. |
| `c` | clean-fold | The brightness modulation is clear and compatible with the harmonic fit. |
| `o` | optimally-fold | The fold is nearly perfect. It always appears with `c`, as `c.o.`. |
| `n` | noisy | The photometric errors or the scatter are comparable to the amplitude. |
| `s` | scattered | The errors are small, but the points are spread about the curve. |
| `d` | undersampled | Very few data are available. |
| `p` | phase-incomplete | Some parts of the rotation phase have no data. |
| `x` | contaminated | Some points lie two or three amplitudes away from the main curve. |
| `a` | anomalous | The curve shows different variations in different colours, or bumps. |
| `h` | non-harmonic | The curve has sharp peaks or flat maxima. |

### Photometric taxonomy

The taxonomy uses `g-r`, `r-i` and `i-z`. Reflectances are normalised to g with the LSST AB solar magnitudes. The gri slope comes from a weighted straight-line fit anchored at `R_g = 1`. `(i-z)'` is the asteroid `i-z` minus the solar `i-z` of 0.02 mag. The class is one of A, B, C, D, L, Q, S, V or X. A solution without the three colors has `taxonomy_lsst = no data`. `indeterminate` means the uncertainties cover more than one class. `unclassified` means the solution falls outside the class boxes.

| Column | Unit | Meaning |
|---|---|---|
| `R_g`, `R_g_err` | | Reflectance in g, fixed at 1 with error 0. |
| `R_r`, `R_r_err` | | Reflectance in r relative to g, and its error. |
| `R_i`, `R_i_err` | | Reflectance in i relative to g, and its error. |
| `R_ri_cov` | | Covariance of `R_r` and `R_i`. |
| `slope_lsst` | % / 100 nm | gri reflectance slope. |
| `slope_lsst_err` | % / 100 nm | Uncertainty of `slope_lsst`. |
| `intercept` | | Intercept of the reflectance fit. |
| `intercept_err` | | Uncertainty of the intercept. |
| `cov_ab` | | Covariance of the intercept and the slope. |
| `chi2` | | Chi-squared of the reflectance fit. |
| `ndof` | | Degrees of freedom of that fit. |
| `p_value` | | Probability of a chi-squared at least as large as `chi2`. |
| `i_z_ast` | mag | Asteroid `i-z`. |
| `i_z` | mag | `(i-z)'`, the asteroid color minus the solar color. |
| `i_z_err` | mag | Uncertainty of `i_z`. |
| `g_i_err` | mag | Uncertainty of `g-i`, from the `g-r` and `r-i` errors. |
| `taxonomy_lsst` | | Class letter, `indeterminate`, `unclassified` or `no data`. |
| `p_class_lsst` | | Probability of the assigned outcome. |
| `candidates_lsst` | | Classes with probability at least 0.05. |
| `P_A`, `P_B`, `P_C`, `P_D`, `P_L`, `P_Q`, `P_S`, `P_V`, `P_X` | | Probability of each taxonomic class. |

### Shape fits

Only a solution in class band `A` or `B` is fitted, twice, on the color-corrected fold. A solution in class band `C` or `D` keeps these columns blank. The contact-binary model is two touching spheres. The ellipsoid model is an equator-on triaxial body. Both fits may shift the rotation period by up to 2 percent from `p_rot_h`. Points farther than twice the light-curve amplitude from the two-peak curve are left out of the fit. `chi_r` is the reduced chi-squared of the points that remain. `absr_deltam` is the mean absolute residual of those points divided by the peak-to-peak amplitude of that model.

| Column | Unit | Meaning |
|---|---|---|
| `chi_r_sph` | | Reduced chi-squared of the touching-spheres fit. |
| `absr_deltam_sph` | | Mean absolute residual divided by `amp_sph`. |
| `q_sph` | | Radius ratio of the smaller sphere to the larger sphere, at most 1. |
| `q_sph_err` | | Uncertainty of `q_sph`. |
| `phi_sph_deg` | deg | Aspect angle of the contact binary. |
| `phi_sph_err_deg` | deg | Uncertainty of `phi_sph_deg`. NaN when the angle is at the fit limit. |
| `amp_sph` | mag | Peak-to-peak amplitude of the contact-binary model. |
| `m_mid_sph` | mag | Midpoint magnitude of the contact-binary model. |
| `m_sep` | mag | Magnitude when the two spheres are fully separated. |
| `p_rot_sph_h` | h | Rotation period fitted by the contact-binary model. |
| `chi_r_ell` | | Reduced chi-squared of the ellipsoid fit. |
| `absr_deltam_ell` | | Mean absolute residual divided by `amp_ell`. |
| `a_over_b` | | Ellipsoid axis ratio `a/b`, with the long axis `a = 1`. |
| `a_over_b_err` | | Uncertainty of `a_over_b`. |
| `amp_ell` | mag | Peak-to-peak amplitude of the ellipsoid model. |
| `m_mid_ell` | mag | Midpoint magnitude of the ellipsoid model. |
| `m_ab` | mag | Magnitude of the ellipsoid when the `a-b` face points to the observer. |
| `p_rot_ell_h` | h | Rotation period fitted by the ellipsoid model. |

### Size

These values belong to the asteroid and are repeated on every solution. The estimate follows Vavilov et al. (2026). `H_V` is the weighted mean of the band absolute magnitudes converted to V. `p_V` comes from the taxonomic class and `inputs/taxclass-albedos.csv`. An asteroid without a taxonomic class is classified with `classy`. When no albedo can be estimated, `albedo_source` is `range` and the diameter is computed between the extreme albedos of the class table. `D_km = 1329 * 10**(-H_V/5) / sqrt(p_V)`.

| Column | Unit | Meaning |
|---|---|---|
| `H_V`, `H_V_err` | mag | Absolute magnitude in V, and its error. |
| `n_H` | | Number of measurements used for `H_V`. |
| `bands_HV` | | Bands used for `H_V`, for example `gri`. |
| `taxonomy_size` | | Class used for the albedo. |
| `p_taxonomy` | | Probability of `taxonomy_size`. |
| `taxonomy_source` | | `colors`, `classy` or `none`. |
| `albedo_source` | | `colors`, `classy` or `range`. |
| `classes_albedo` | | Classes combined for the albedo. |
| `p_V` | | Geometric albedo. |
| `p_V_min`, `p_V_max` | | Lower and upper albedo. |
| `D_km` | km | Diameter from `H_V` and `p_V`. |
| `D_km_min`, `D_km_max` | km | Diameter range from the albedo bounds and the error of `H_V`. |
| `rot_class` | | Rotation class of the asteroid: `NR`, `RR`, `FR`, `SFR` or `UFR`. It uses `D_km` and the shortest `p_rot_h`, at a density of 1.5 g/cm3. `UFR` requires more than 10 kPa, `SFR` more than 1 kPa and at most 10 kPa, `FR` a period shorter than 1 h, and `RR` a period shorter than 2.2 h with more than 1 hPa. The other asteroids are `NR`. |

### Dynamics

These values belong to the asteroid and are repeated on every solution. They come from `dynamics_mics.csv`. An asteroid outside every resonance window has `resonance = no_resonance` and `state = no_state`.

| Column | Unit | Meaning |
|---|---|---|
| `resonance` | | Resonance window, for example `jupiter_3_1` or `earth_coorbitals`. `no_resonance` when the asteroid is outside every window. |
| `state` | | `librating`, `circulating` or `no_state`. |
| `max_gap_deg` | deg | Widest arc never visited by the critical argument. NaN for `no_state`. |
| `t_max_yr` | yr | Integration time of the resonance window. NaN for `no_state`. |

### Literature

These values belong to the asteroid and are repeated on every solution. A missing property is NaN.

| Column | Unit | Meaning |
|---|---|---|
| `sbdb_H` | mag | Absolute magnitude from the JPL SBDB. |
| `sbdb_G` | | Slope parameter G from the SBDB. |
| `sbdb_diameter` | km | Diameter from the SBDB. |
| `sbdb_extent` | km | Axis extents from the SBDB. |
| `sbdb_GM` | km³ s⁻² | Gravitational parameter from the SBDB. |
| `sbdb_density` | g cm⁻³ | Bulk density from the SBDB. |
| `sbdb_rot_per` | h | Rotation period from the SBDB. |
| `sbdb_pole` | deg | Spin pole from the SBDB. |
| `sbdb_albedo` | | Geometric albedo from the SBDB. |
| `sbdb_BV`, `sbdb_UB`, `sbdb_IR` | mag | Color indices from the SBDB. |
| `sbdb_spec_T` | | Tholen taxonomic class from the SBDB. |
| `sbdb_spec_B` | | SMASSII taxonomic class from the SBDB. |
| `g2026_period_lsm_hr` | h | Lomb–Scargle period of Greenstreet et al. (2026). |
| `g2026_period_fourier_hr` | h | Fourier period of Greenstreet et al. (2026). |
| `g2026_axial_elongation` | | Axial elongation of Greenstreet et al. (2026). |

-----
[MVROC Team](https://github.com/seap-udea/MVROC) (2026-present)
