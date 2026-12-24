# MVROC release

The latest catalogue release is [`releases/mvroc_20261223.csv`](releases/mvroc_20261223.csv), also reached as [`mvroc_latest.csv`](mvroc_latest.csv). This file summarises the reduction of 23 December 2026.

## Yields

MOI is the sample of asteroids with at least 100 observations. MIC is the MVROC Objects in Catalog, the visually selected set. The literature rows count MIC asteroids whose folding figure carries a Greenstreet or SBDB flag.

| Quantity | N |
|---|---:|
| Observation rows | 8,078,546 |
| Rubin designations matched to the MPC | 300,992 |
| Distinct MPC objects | 298,003 |
| MOI Rubin designations (at least 100 observations) | 9,476 |
| MOI observations | 2,377,612 |
| MIC asteroids (visual selection) | 739 |
| Rotation solutions | 1,148 |
| MIC with a Greenstreet flag | 20 |
| MIC with an SBDB flag | 23 |
| MIC with either literature flag | 43 |
| MIC without a literature flag | 696 |

The catalogue table has 1,148 rows, one per rotation solution, covering the 739 MIC asteroids. Of the 1,148 solutions, 285 have the colours required for taxonomy, and 242 of those receive a letter class.

## Sample

The current release contains 1,148 solutions of 739 asteroids and 124 columns. The measurements run from 2025-04-22 to 2026-03-07. Each asteroid has between 100 and 769 measurements (median 294). The sample contains 217,602 measurements in all. 426 asteroids are numbered. An orbit and a rotation period are filled for every asteroid. `H_r` is filled for 739 asteroids. `g-r` is filled for 1,146 solutions. A taxonomic class other than `no data` is filled for 285 solutions.

The mean in each band is the average number of measurements among asteroids with at least one measurement in that band. The last row is the mean of `n_obs`.

| Band | Asteroids with observations | Mean observations per asteroid |
|---|---:|---:|
| u | 298 | 35.5 |
| g | 738 | 82.3 |
| r | 739 | 107.8 |
| i | 736 | 77.3 |
| z | 192 | 41.1 |
| y | 101 | 17.9 |
| all | 739 | 294.5 |

| Quantity | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Measurements | 100 | 294 | 769 |
| Observation span [d] | 0.087 | 8.99 | 234.3 |
| Semimajor axis [au] | 1.26 | 2.71 | 76.53 |
| Eccentricity | 0.006 | 0.130 | 0.561 |
| Inclination [deg] | 0.45 | 8.19 | 33.01 |
| $H_r$ [mag] | 6.34 | 17.49 | 24.92 |
| Rotation period [h] | 0.083 | 4.95 | 48.0 |

426 asteroids have one solution, 231 have two, 70 have three, 10 have four and 2 have five.

Column meanings are in [`README.md`](README.md).
