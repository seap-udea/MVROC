# Medellin VRO Catalogue

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3](https://img.shields.io/badge/python-3-blue.svg)](https://www.python.org/downloads/)
[![Catalogue DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25838682.svg)](https://doi.org/10.5281/zenodo.25838682)
[![Paper](https://img.shields.io/badge/paper-in%20preparation-orange.svg)](products/reports/mvroc-v1.pdf)
[![GitHub](https://img.shields.io/badge/GitHub-seap--udea%2FMVROC-181717.svg?logo=github)](https://github.com/seap-udea/MVROC)

<center>
<img src="products/gallery/period_vs_diameter.png" alt="Rotation period against estimated diameter" width="75%">
</center>

The **Medellín Vera Rubin Observatory Catalogue (MVROC)** is a catalogue of photometric and dynamical properties of Solar System small bodies, measured in the Vera C. Rubin Observatory (VRO) public observations reported to the Minor Planet Center. The catalogue contains more than 140 properties of the objects (asteroids, Centaurs, TNOs, and other Solar System small bodies) that can be determined from the photometric and dynamical data.

The complete, up-to-date public catalogue is available in [`products/mvroc_latest.csv`](products/mvroc_latest.csv). A detailed description of each column can be found in [`products/README.md`](products/README.md). For a basic script that explains how to use the catalogue and generate useful derived products, see [`products/mvroc_quickstart.ipynb`](products/mvroc_quickstart.ipynb).

To produce the catalogue, the **MVROC pipeline** was designed and developed. It is run periodically on the new data published by the [Asteroid Institute](https://b612.ai/rubin-mpc-downloads/). All of the pipeline code and its documentation are publicly available in this repository for reproducibility.

*The diagram openning this notebook shows the rotation period against estimated diameter for the MIC, equal-cohesion curves. Rapid, fast, super-fast and ultra-fast rotators sit below the classical spin barrier near 2.2 h.*

## Manuscript and citation

If you use the catalogue, please include the following citation in your work:

> **Pan, N., Agudelo, J. A., Zuluaga, J. I., Burgoa, V., Gutierrez, A., & Bernardinelli, P. H. (2026).** *Towards a Photometric and Dynamical Classification Pipeline for Objects in the Rubin Era.* In preparation. [Manuscript PDF](products/reports/mvroc-v1.pdf)

If you use the MVROC catalogue, the pipeline or the figures in this repository, cite the manuscript and the catalogue version you used. The software citation is in [`CITATION.cff`](CITATION.cff).

<details>
<summary>Manuscript BibTeX</summary>

```bibtex
@unpublished{Pan2026_MVROC,
  author = {Pan, Nicolas and Agudelo, Juanita A. and Zuluaga, Jorge I. and Burgoa, Valeria and Gutierrez, Angie and Bernardinelli, Pedro H.},
  title = {Towards a Photometric and Dynamical Classification Pipeline for Objects in the Rubin Era},
  year = {2026},
  note = {In preparation}
}
```

</details>

## Scientific team

The initial idea to build a catalogu, the seed of the drivers was built by Team 5 during the [Open Tools, Open Sky: Doing LSST Science with Public Rubin Data & LINCC Frameworks](https://plazasmalagon.com/lsst-science-public-rubin-data-products-hackathon-UdeA-2026/), a LATAM Hack Days workshop held in person at the Universidad de Antioquia, Medellín, Colombia, on 13–15 October 2026. The members of the team are:

- [Jorge Iván Zuluaga Callejas](https://orcid.org/0000-0002-6140-3116), Universidad de Antioquia, Colombia
- [Juanita Andrea Agudelo](https://orcid.org/0009-0005-2157-8826), Universidad de Antioquia, Colombia
- [Valeria Judith Burgoa Camacho](https://orcid.org/0009-0002-1175-7263), Universidad Mayor de San Andrés, Bolivia
- [Nicolás Pan](https://orcid.org/0009-0005-1190-9441), Universidad de la República, Uruguay
- [Angie Melissa Gutiérrez Estupiñán](https://orcid.org/0009-0003-0595-9325), Universidad Industrial de Santander, Colombia
- [Pedro Bernardinelli](https://orcid.org/0000-0003-0743-9422), mentor, Universidade de São Paulo, Brazil

<center>
<img src="products/gallery/Medellin-VROC-team.webp" alt="Medellin VRO Catalogue team" width="50%">
</center>

*From left to right: Jorge, Juanita, Vale, Nico, and Angie, with Pedro behind them. Behind the group are the city of Medellín, the Universidad de Antioquia station of the Medellín Metro, and the dome of the Planetario de Medellín observatory.*

## Where to find things

Information about the catalogue and the pipeline is distributed in this repository across two main directories: `pipeline`, which contains the pipeline drivers and their documentation, and `products`, which contains all public products of the pipeline, that is, the catalogue itself and other data that may be useful to people who use it. Some files and directories of interest are:

| Path | Role |
|---|---|
| [`products/mvroc_latest.csv`](products/mvroc_latest.csv) | Latest catalogue release |
| [`products/releases/`](products/releases/) | Dated catalogue releases |
| [`products/RELEASE.md`](products/RELEASE.md) | Yields and graphic summary of the latest release |
| [`products/README.md`](products/README.md) | Catalogue columns |
| [`products/mvroc_quickstart.ipynb`](products/mvroc_quickstart.ipynb) | Notebook that reads the latest catalogue |
| [`products/gallery/`](products/gallery/) | Figures used by this README and the manuscript |
| [`products/reports/`](products/reports/) | Pipeline counts, fast-rotator tables and the manuscript PDF |
| [`products/reports/mvroc-v1.pdf`](products/reports/mvroc-v1.pdf) | Catalogue paper, version 1 |
| [`products/figures/`](products/figures/) | Folding figures, solution figures and folding tables of the retained light curves |

For the pipeline:

| Path | Role |
|---|---|
| [`pipeline/`](pipeline/) | Stage drivers, `inputs/`, and `outputs/` |
| [`pipeline/README.md`](pipeline/README.md) | Setup, downloads and how to run the pipeline |
| [`pipeline/PATTERN.md`](pipeline/PATTERN.md) | Driver layout, stage order and column schemas |
| [`products/`](products/) | Public catalogue, figures, reports and the column guide |


Pipeline scripts run with cwd = `pipeline/` and write `outputs/`. Those stage tables stay outside git. The last stage, `products.py`, writes the public files under `products/`. New clone: start with [`pipeline/README.md`](pipeline/README.md). The large input files and the archived stage outputs are in [this Google Drive folder](https://drive.google.com/drive/folders/1gddbkDYiGWRI4pVhKPfR5AGp5dNpTrBW).

## Catalogue

The current catalogue is [`products/mvroc_latest.csv`](products/mvroc_latest.csv). The reduction date is 31 December 2026. The catalogue table has 1,230 rows, one per rotation solution, covering 855 MIC asteroids.

| Quantity | N |
|---|---:|
| Observation rows | 8,078,546 |
| VRO designations matched to the MPC | 300,992 |
| Distinct MPC objects | 298,003 |
| MOI VRO designations (*N*<sub>obs</sub> ≥ 100) | 9,476 |
| MOI observations | 2,377,612 |
| MIC objects | 855 |
| Rotation solutions | 1,230 |
| MIC with a Greenstreet flag | 56 |
| MIC with an SBDB flag | 23 |
| MIC with either literature flag | 79 |
| MIC without a literature flag | 776 |
| MOI objects in a resonance window | 584 |
| MOI objects that librate | 238 |
| MIC objects in a resonance window | 38 |
| MIC objects that librate | 7 |

The measurements of the MIC run from 2025-04-22 to 2026-04-10. Each asteroid has between 100 and 769 measurements, with a median of 338. Periods run from 0.139 h to 44.11 h, with a median of 4.93 h. 550 asteroids have one solution, 240 have two, 60 have three and 5 have four. Of the 1,230 solutions, 220 have the colours required for taxonomy, and 196 of those receive a letter class. Shape fits were computed for the 434 solutions in class bands A and B.

The MIC is dominated by kilometre and sub-kilometre main-belt asteroids: 806 of the 855 objects (94.3%) are MBA. The sample also includes 26 outer-belt, 11 inner-belt, 6 Mars-crossing, 2 Amor, 2 Jupiter Trojan and 2 trans-Neptunian objects.

## How to use the catalogue

Open [`products/mvroc_quickstart.ipynb`](products/mvroc_quickstart.ipynb) from `products/`. The notebook reads `mvroc_latest.csv` by name.

```python
import pandas as pd

mvroc = pd.read_csv("products/mvroc_latest.csv")
print(len(mvroc), "solutions")
print(mvroc["provid"].nunique(), "asteroids")
mvroc[["provid", "solution_id", "p_rot_h", "orbit_class", "taxonomy_lsst"]].head()
```

`p_rot_h` is the rotation period of that solution, in hours.

## Pipeline

The reduction proceeds in stages. Each stage takes the outputs of earlier stages as input and writes its own tables and figures. Orange boxes are data sets. Blue boxes are processing stages.

<img src="products/gallery/pipeline-flow.png" alt="Flow of the MVROC pipeline" width="100%">

The stages run in this order. The observation table is cross-matched with MPCORB and, for the objects missing from that file, with the MPC Designation Identifier API. Each matched designation receives its osculating elements and an orbital class. Every observation of a matched object is then given a light-time-corrected geometry and an absolute magnitude *H* with *G* = 0.15. Objects with at least 100 observations, a computed state and an asteroidal designation form the MOI.

On that sample the pipeline searches for rotation periods, folds the candidate periods, and writes one multiband figure per object. A visual or machine-driven review marks the panels that fold the data. Those objects are the MIC, and each marked panel becomes a retained solution. Each solution is then classified. A solution can be excluded; an object whose solutions are all excluded leaves the MIC.

The remaining solutions receive colour indices and a taxonomic class. Each solution in class band A or B is fitted with a contact-binary model and an equator-on ellipsoid. The size of each MIC object is estimated from its absolute magnitude and a taxonomic albedo. The dynamical stage searches the MOI and the MIC for mean-motion resonances. The catalogue stage joins every solution, its folding classes, its class band, its shape fit, its size estimate, the resonance state, and the literature properties of the object into one table. Published periods from the SBDB and from recent VRO studies enter that join.

The driver order is:

```text
inputs
  → crossmatches → orbits → classification → states → mois
  → legacy
  → periodograms → foldings → mics → solutions → remics
  → taxonomies → shapefits → sizes → dynamics → mvroc → products
```

## Gallery

En esta galería encontrarán algunas de las figuras científicas e ilustraciones generadas en los últimos releases del catálogo. Las figuras cambian a medida que se realizan nuevos releases. Click a thumbnail to open the full-size figure.

| Figure | Description |
|---|---|
| [<img src="products/gallery/vro-observations-hexbin.png" alt="Sky distribution of Rubin observations and MVROC objects" width="280">](products/gallery/vro-observations-hexbin.png) | Sky distribution of VRO observations of Solar System objects submitted to the Minor Planet Center. Open circles mark MVROC objects at the mean of their measured positions. Dashed curves trace the ecliptic and the galactic equator. |
| [<img src="products/gallery/cummulative-distribution-observations.png" alt="Cumulative number of linked objects with at least N observations" width="280">](products/gallery/cummulative-distribution-observations.png) | Cumulative number of linked objects in the VRO MPC table that have at least *N* observations. |
| [<img src="products/gallery/orbital_distribution.png" alt="Orbital classes of all matched objects, the MOI and the MIC" width="280">](products/gallery/orbital_distribution.png) | Orbital classes of all matched objects, the MOI and the MIC. |
| [<img src="products/gallery/nb_lightcurves.png" alt="Examples of folded MVROC solutions" width="280">](products/gallery/nb_lightcurves.png) | Examples of folded MVROC solutions, from a 12.8-minute rotation of 2025 MV71 to a 28.8-hour rotation of the trans-Neptunian object 2014 WN510. |
| [<img src="products/gallery/period_vs_diameter.png" alt="Rotation period against estimated diameter" width="280">](products/gallery/period_vs_diameter.png) | Rotation period against estimated diameter for the MIC, with the cohesion curves of Vavilov et al. (2026). Rapid, fast, super-fast and ultra-fast rotators sit below the classical spin barrier near 2.2 h. |
| [<img src="products/gallery/mvroc_vs_literature_periods.png" alt="MVROC periods against published periods" width="280">](products/gallery/mvroc_vs_literature_periods.png) | MVROC folding solutions against published rotation periods. Diamonds are Greenstreet et al. (2026), triangles are Vavilov et al. (2026), and circles are SBDB periods. |
| [<img src="products/gallery/mic_taxonomies.png" alt="Taxonomy plane of the MIC asteroids" width="280">](products/gallery/mic_taxonomies.png) | Taxonomy plane of the MIC asteroids with the same letter class in every solution. |
| [<img src="products/gallery/nb_taxonomy_a.png" alt="Taxonomic class against semimajor axis" width="280">](products/gallery/nb_taxonomy_a.png) | Fraction of each colour class in four intervals of semimajor axis. S types dominate inside 2.82 au; C and X types are more common farther out. |

Further figures of the same reduction are in [`products/gallery/`](products/gallery/) and [`products/RELEASE.md`](products/RELEASE.md).

## Information for developers

Clone the repository and install the pipeline dependencies:

```bash
git clone https://github.com/seap-udea/MVROC.git
cd MVROC/pipeline
make install
```

Without `make`, run `python -m pip install -r .bin/requirements.txt` from `pipeline/`.

The detailed instructions for downloading the input data, downloading the public data, restoring the latest pipeline outputs and running every stage are in [`pipeline/README.md`](pipeline/README.md).

## Acknowledgements

The authors express their gratitude to the organizers of the 'Open Tools, Open Sky: Doing LSST Science with Public Rubin Data & LINCC Frameworks' workshop, especially Juan Carlos Muñoz-Cuartas, Andrés A. Plazas Malagón, and all participating mentors and staff. We thank the Universidad de Antioquia (Medellín, Colombia) and the Institute of Physics’ FACom research group for their hospitality. We acknowledge support from the LSST Discovery Alliance (LSST-DA), the LINCC Frameworks initiative funded by Schmidt Sciences, the Vera C. Rubin Observatory Project Office, and the Minor Planet Center (MPC).

## AI Disclosure

Portions of the code review, refactoring, inline documentation, debugging, and repository restructuring in this project were assisted by AI language models (used as coding assistants inside Cursor and related tools).

The human authors assert that all scientific ideas, the overall project conception, the design of the numerical and scientific experiments, the interpretation of the results, and the conclusions drawn from this catalogue are original contributions of the human authors. AI tools were used exclusively as coding and writing assistants — analogous to a spell-checker or a compiler — and bear no intellectual authorship over the scientific content of this work. AI models also assisted with translation from Spanish (the native language of several authors) into English, and with English spelling and grammar review.

MIT License — Zuluaga, Agudelo, Pan, Burgoa, Gutierrez & Bernardinelli (2026).

-----
[MVROC Team](https://github.com/seap-udea/MVROC) (2026-present)
