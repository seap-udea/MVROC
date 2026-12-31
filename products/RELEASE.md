# MVROC release

The latest catalogue release is [`releases/mvroc_20261231.csv`](releases/mvroc_20261231.csv), also reached as [`mvroc_latest.csv`](mvroc_latest.csv). This file summarises the reduction of 31 December 2026.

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
| MIC asteroids (visual selection) | 855 |
| Rotation solutions | 1,230 |
| MIC with a Greenstreet flag | 0 |
| MIC with an SBDB flag | 0 |
| MIC with either literature flag | 0 |
| MIC without a literature flag | 855 |

The catalogue table has 1,230 rows, one per rotation solution, covering the 855 MIC asteroids. Of the 1,230 solutions, 220 have the colours required for taxonomy, and 196 of those receive a letter class.

## Sample

The current release contains 1,230 solutions of 855 asteroids and 186 columns. The measurements run from 2025-04-22 to 2026-04-10. Each asteroid has between 100 and 769 measurements (median 338). The sample contains 286,336 measurements in all. 504 asteroids are numbered. An orbit and a rotation period are filled for every asteroid. `H_r` is filled for 855 asteroids. `g-r` is filled for 1,229 solutions. A taxonomic class other than `no data` is filled for 213 solutions.

The mean in each band is the average number of measurements among asteroids with at least one measurement in that band. The last row is the mean of `n_obs`.

| Band | Asteroids with observations | Mean observations per asteroid |
|---|---:|---:|
| u | 360 | 36.8 |
| g | 854 | 92.3 |
| r | 855 | 124.3 |
| i | 854 | 90.8 |
| z | 168 | 54.0 |
| y | 89 | 15.0 |
| all | 855 | 334.9 |

| Quantity | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Measurements | 100 | 338 | 769 |
| Observation span [d] | 0.158 | 9.04 | 234.3 |
| Semimajor axis [au] | 1.26 | 2.71 | 76.53 |
| Eccentricity | 0.006 | 0.130 | 0.516 |
| Inclination [deg] | 0.82 | 8.13 | 33.01 |
| $H_r$ [mag] | 6.34 | 17.52 | 24.08 |
| Rotation period [h] | 0.139 | 4.93 | 44.11 |

550 asteroids have one solution, 240 have two, 60 have three and 5 have four.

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
