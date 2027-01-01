# MVROC release

The latest catalogue release is [`releases/mvroc_20270101.csv`](releases/mvroc_20270101.csv), also reached as [`mvroc_latest.csv`](mvroc_latest.csv). This file summarises the reduction of 1 January 2027.

![Sky density of the Rubin observations and the MVROC asteroids](gallery/vro-observations-hexbin.png)

Sky density of the Rubin observations submitted to the MPC. White points are the MVROC asteroids, at the mean position of their measurements.

## Yields

MOI is the sample of asteroids with at least 100 observations. MIC is the MVROC Objects in Catalog, the visually selected set. The literature rows count MIC asteroids whose folding figure carries a Greenstreet or SBDB flag.

| Quantity | N |
|---|---:|
| Observation rows | 8,078,546 |
| Rubin designations matched to the MPC | 300,992 |
| Distinct MPC objects | 298,003 |
| MOI Rubin designations (at least 100 observations) | 9,476 |
| MOI observations | 2,377,612 |
| MIC asteroids (visual selection) | 900 |
| Rotation solutions | 1,293 |
| MIC with a Greenstreet flag | 0 |
| MIC with an SBDB flag | 0 |
| MIC with either literature flag | 0 |
| MIC without a literature flag | 900 |

The catalogue table has 1,293 rows, one per rotation solution, covering the 900 MIC asteroids. Of the 1,293 solutions, 311 have the colours required for taxonomy, and 271 of those receive a letter class.

## Sample

The current release contains 1,293 solutions of 900 asteroids and 187 columns. The measurements run from 2025-04-22 to 2026-04-10. Each asteroid has between 100 and 769 measurements (median 338). The sample contains 300,895 measurements in all. 537 asteroids are numbered. An orbit and a rotation period are filled for every asteroid. `H_r` is filled for 900 asteroids. `g-r` is filled for 1,292 solutions. A taxonomic class other than `no data` is filled for 223 solutions.

The mean in each band is the average number of measurements among asteroids with at least one measurement in that band. The last row is the mean of `n_obs`.

| Band | Asteroids with observations | Mean observations per asteroid |
|---|---:|---:|
| u | 377 | 37.5 |
| g | 899 | 92.3 |
| r | 900 | 124.4 |
| i | 899 | 90.3 |
| z | 175 | 53.2 |
| y | 93 | 15.0 |
| all | 900 | 334.3 |

| Quantity | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Measurements | 100 | 338 | 769 |
| Observation span [d] | 0.087 | 9.04 | 234.3 |
| Semimajor axis [au] | 1.26 | 2.70 | 76.53 |
| Eccentricity | 0.006 | 0.130 | 0.516 |
| Inclination [deg] | 0.82 | 7.99 | 33.01 |
| $H_r$ [mag] | 6.34 | 17.51 | 24.92 |
| Rotation period [h] | 0.139 | 4.91 | 44.11 |

582 asteroids have one solution, 250 have two, 61 have three and 7 have four.

## Graphic summary

![Sky density of the Rubin observations. White points are the MVROC asteroids, at the mean position of their measurements.](gallery/vro-observations-hexbin.png)

Sky density of the Rubin observations. White points are the MVROC asteroids, at the mean position of their measurements.

![Number of asteroids with at least N observations.](gallery/cummulative-distribution-observations.png)

Number of asteroids with at least N observations.

![Flow of the MVROC pipeline. Orange boxes are data sets and blue boxes are processing stages.](gallery/pipeline-flow.png)

Flow of the MVROC pipeline. Orange boxes are data sets and blue boxes are processing stages.

![Orbital classes of all matched objects, the MOI and the MIC.](gallery/orbital_distribution.png)

Orbital classes of all matched objects, the MOI and the MIC.

![Catalogue periods against VRO literature, SBDB and the Asteroid Lightcurve Database.](gallery/mvroc_vs_literature_periods.png)

Catalogue periods against VRO literature, SBDB and the Asteroid Lightcurve Database.

![Taxonomy plane of the MIC asteroids with one letter class.](gallery/mic_taxonomies.png)

Taxonomy plane of the MIC asteroids with one letter class.

![Rotation period against estimated diameter, with the cohesion curves of Vavilov et al. (2026).](gallery/period_vs_diameter.png)

Rotation period against estimated diameter, with the cohesion curves of Vavilov et al. (2026).

![Sample properties of the MIC asteroids.](gallery/nb_sample.png)

Sample properties of the MIC asteroids.

![Rotation periods and fitted amplitudes.](gallery/nb_rotation.png)

Rotation periods and fitted amplitudes.

![Rotation period against mean absolute magnitude in each band.](gallery/nb_rotper_vs_H.png)

Rotation period against mean absolute magnitude in each band.

![Folded light curves of selected solutions.](gallery/nb_lightcurves.png)

Folded light curves of selected solutions.

![Shape-model fits of the retained solutions.](gallery/nb_shapes.png)

Shape-model fits of the retained solutions.

![Mean absolute magnitudes by filter.](gallery/nb_bands.png)

Mean absolute magnitudes by filter.

![Colour distributions of the MIC solutions.](gallery/nb_colors.png)

Colour distributions of the MIC solutions.

![Reflectance spectra of the colour classes.](gallery/nb_spectra.png)

Reflectance spectra of the colour classes.

![Taxonomic class against semimajor axis.](gallery/nb_taxonomy_a.png)

Taxonomic class against semimajor axis.

![Orbital distribution of the MIC and the librating asteroids.](gallery/nb_orbits.png)

Orbital distribution of the MIC and the librating asteroids.

![Catalogue team.](gallery/Medellin-VROC-team.webp)

Catalogue team.

![2000_SA311_S1_shapefits.png](gallery/2000_SA311_S1_shapefits.png)

2000_SA311_S1_shapefits.png

![2000_SA311_S2_shapefits.png](gallery/2000_SA311_S2_shapefits.png)

2000_SA311_S2_shapefits.png

![2001_XL191_S1_shapefits.png](gallery/2001_XL191_S1_shapefits.png)

2001_XL191_S1_shapefits.png

![2014_HG583_S1_shapefits.png](gallery/2014_HG583_S1_shapefits.png)

2014_HG583_S1_shapefits.png

![2025_HK55_dynamics.png](gallery/2025_HK55_dynamics.png)

2025_HK55_dynamics.png

![2025_HY58_dynamics.png](gallery/2025_HY58_dynamics.png)

2025_HY58_dynamics.png

![2025_MC81_dynamics.png](gallery/2025_MC81_dynamics.png)

2025_MC81_dynamics.png

![2025_MM66_dynamics.png](gallery/2025_MM66_dynamics.png)

2025_MM66_dynamics.png

![2025_MW47_dynamics.png](gallery/2025_MW47_dynamics.png)

2025_MW47_dynamics.png

![nb_rapid_rotators.png](gallery/nb_rapid_rotators.png)

nb_rapid_rotators.png

Column meanings are in [`README.md`](README.md).
