#!/usr/bin/env python3
"""Join every MVROC solution into the catalogue table mvroc.csv.

Stage: mvroc
Upstream: outputs/solutions/solutions.csv, outputs/taxonomies/taxonomies.csv,
outputs/shapefits/shapefits.csv,
outputs/mics/mics.csv, outputs/periodograms/periodograms.csv,
outputs/orbits/orbits.csv, outputs/classification/classification.csv,
outputs/crossmatches/crossmatches.csv, outputs/legacy/legacy.csv,
photometry (mois, states, crossmatches)
Downstream: products

Usage (always from the pipeline/ directory):

    python mvroc.py "1981 US22"
    python mvroc.py 1981_US22
    python mvroc.py all

One row per retained rotation solution. Object fields are repeated on every
solution of that asteroid: identifiers, observation summary, mean absolute
magnitude in each band, the orbit used, and the orbital class. The row then
carries the photometric solution, the taxonomic result and the shape fits.
Literature
properties of the same asteroid are stored as sbdb_* and g2026_*.
mvroc.csv is rewritten on every run.
"""

import datetime
import os
import sys
import time

import numpy as np
import pandas as pd

import classification as cl
import legacy as lg
import mvroc_common as mv
import shapefits as sf
import solutions as so
import taxonomies as tx

# ---------------------------------------------------------------------------
# Catalogue constants
# ---------------------------------------------------------------------------
OUT_DIR = "outputs/mvroc"
RESULTS_CSV = f"{OUT_DIR}/mvroc.csv"
COUNTS_TEX = f"{OUT_DIR}/pipeline-counts.tex"
LOG_FILE = f"{OUT_DIR}/mvroc.log"
GALLAPP_MULTI = "outputs/foldings/foldings_figures/.gallapp_multi"
SELECT_PANELS = {"1", "2", "3", "4", "5"}
SBDB_CLASS = "6"
GREENSTREET_CLASS = "7"
TAXONOMY_LETTERS = {"A", "B", "C", "D", "L", "Q", "S", "V", "X"}

# --> Values the current pipeline cannot compute: the linked-object count of
#     the example (current unique provid is one lower), earlier catalogue
#     yields, the sparse-observation threshold, and the dynamics results.
COUNT_CONSTANTS = {
    "NumSSObjects": "300,993\\xspace",
    "NumDense": "5,030\\xspace",
    "NumMVROC": "508\\xspace",
    "NumShapes": "508\\xspace",
    "NumResonant": "8\\xspace",
    "NumSparse": "20\\xspace",
    "NumMOITrojans": "147\\xspace",
    "NumMOIHildas": "40\\xspace",
    "NumMICHildas": "3\\xspace",
    "EccTrojans": "0.2",
    "IncTrojans": "32",
    "EccHildas": "0.33",
}
SOLUTIONS_CSV = mv.SOLUTIONS_CSV
TAXONOMIES_CSV = "outputs/taxonomies/taxonomies.csv"
SHAPEFITS_CSV = "outputs/shapefits/shapefits.csv"
MICS_CSV = mv.MICS_CSV
PERIODOGRAMS_CSV = "outputs/periodograms/periodograms.csv"
ORBITS_CSV = mv.ORBITS_CSV
CLASSIFICATION_CSV = "outputs/classification/classification.csv"
CROSSMATCHES_CSV = mv.CROSSMATCHES_CSV
LEGACY_CSV = "outputs/legacy/legacy.csv"
SBDB_TEXT_FIELDS = {"extent", "pole", "spec_T", "spec_B"}
SBDB_COLUMNS = [f"sbdb_{name}" for name in lg.SBDB_PHYS_FIELDS]
G2026_COLUMNS = [f"{lg.GREENSTREET_SOURCE}_{name}" for name in lg.GREENSTREET_FIELDS]
LEGACY_COLUMNS = SBDB_COLUMNS + G2026_COLUMNS

FILTERS = ("u", "g", "r", "i", "z", "y")
BAND_LETTER = {"Lu": "u", "Lg": "g", "Lr": "r", "Li": "i", "Lz": "z", "Ly": "y"}
N_BAND_COLUMNS = [f"n_{filt}" for filt in FILTERS]
H_COLUMNS = [f"H_{filt}" for filt in FILTERS]
ORBIT_COLUMNS = ["epoch_tdb", "a", "e", "q", "Q", "incl", "node", "peri", "M"]
SOLUTION_COLUMNS = [
    col for col in so.RESULTS_COLUMNS if col not in ("provid", "solution_id")
]
TAXONOMY_COLUMNS = [col for col in tx.RESULTS_COLUMNS if col not in ("provid", "solution_id")]
SHAPE_COLUMNS = [
    col for col in sf.RESULTS_COLUMNS
    if col not in ("provid", "solution_id", "p_rot_h")
]

RESULTS_COLUMNS = [
    "provid",
    "solution_id",
    "provid_mpc",
    "mpc_designation",
    "permid",
    "provid_vro",
    "provids_vro",
    "match_kind",
    "match_by",
    "n_vro_for_mpc",
    "n_obs",
    "epoch_utc_ini",
    "epoch_utc_end",
    "obs_duration",
] + N_BAND_COLUMNS + H_COLUMNS + ORBIT_COLUMNS + [
    "orbit_class",
    "n_solutions",
    "selection",
    "p_rot_dem_h",
    "votes_dem",
    "n_series_dem",
    "bands_dem",
] + SOLUTION_COLUMNS + TAXONOMY_COLUMNS + SHAPE_COLUMNS + LEGACY_COLUMNS

UPSTREAM_FILES = [
    SOLUTIONS_CSV,
    TAXONOMIES_CSV,
    SHAPEFITS_CSV,
    MICS_CSV,
    PERIODOGRAMS_CSV,
    ORBITS_CSV,
    CLASSIFICATION_CSV,
    CROSSMATCHES_CSV,
    mv.MOIS_PARQUET,
    mv.STATES_PARQUET,
    mv.OBSERVATIONS_PARQUET,
    GALLAPP_MULTI,
    LEGACY_CSV,
]

# ---------------------------------------------------------------------------
# Object fields
# ---------------------------------------------------------------------------
def alias_names(crossmatches):
    """Rubin designations that share each MPC object.

    Parameters
    ----------
    crossmatches : pandas.DataFrame
        outputs/crossmatches/crossmatches.csv.

    Returns
    -------
    dict
        provid_mpc -> slash-separated provid_vro names, sorted.

    Examples
    --------
    >>> table = pd.DataFrame({"provid_vro": ["B", "A"], "provid_mpc": ["M", "M"]})
    >>> alias_names(table)["M"]
    'A/B'
    """
    names = {}
    grouped = crossmatches.dropna(subset=["provid_mpc"]).groupby("provid_mpc")
    for provid_mpc, part in grouped:
        vro = sorted(set(part["provid_vro"].astype(str)))
        names[str(provid_mpc)] = "/".join(vro)
    return names


def observation_summary(photometry):
    """Observation counts, time span and mean H of every MOI object.

    Parameters
    ----------
    photometry : pandas.DataFrame
        MOI photometry from mv.load_moi_photometry(), with provid, band,
        obstime and H.

    Returns
    -------
    pandas.DataFrame
        One row per provid with n_obs, the UTC window, obs_duration,
        n_u ... n_y and mean H_u ... H_y.

    Examples
    --------
    >>> photometry = pd.DataFrame({"provid": ["A", "A"], "band": ["Lr", "Lg"],
    ...     "obstime": pd.to_datetime(["2025-01-01", "2025-01-02"]),
    ...     "H": [10.0, 10.2]})
    >>> int(observation_summary(photometry).loc[0, "n_obs"])
    2
    """
    table = photometry.copy()
    table["filter"] = table["band"].map(BAND_LETTER)
    rows = []
    for provid, part in table.groupby("provid", sort=False):
        ini, end, duration = mv.observation_window(part)
        row = {
            "provid": provid,
            "n_obs": int(len(part)),
            "epoch_utc_ini": ini,
            "epoch_utc_end": end,
            "obs_duration": duration,
        }
        for filt in FILTERS:
            band_rows = part[part["filter"] == filt]
            row[f"n_{filt}"] = int(len(band_rows))
            row[f"H_{filt}"] = (
                float(band_rows["H"].mean()) if band_rows["H"].notna().any() else np.nan
            )
        rows.append(row)
    return pd.DataFrame(rows)


def legacy_table():
    """Literature properties of each asteroid, one column per source and field.

    Returns
    -------
    pandas.DataFrame
        Columns provid and LEGACY_COLUMNS. A missing property is NaN.

    Examples
    --------
    >>> "sbdb_H" in legacy_table().columns
    True
    """
    raw = pd.read_csv(LEGACY_CSV)
    raw["provid"] = raw["provid"].astype(str).str.strip()
    raw["source"] = raw["source"].astype(str).str.strip()
    raw["parameter"] = raw["parameter"].astype(str).str.strip()
    table = pd.DataFrame({"provid": raw["provid"].drop_duplicates()})
    sources = (
        ("sbdb", "sbdb_", lg.SBDB_PHYS_FIELDS),
        (lg.GREENSTREET_SOURCE, f"{lg.GREENSTREET_SOURCE}_", lg.GREENSTREET_FIELDS),
    )
    for source, prefix, fields in sources:
        part = raw[raw["source"] == source]
        for field in fields:
            column = prefix + field
            values = part.loc[part["parameter"] == field, ["provid", "value"]]
            values = values.drop_duplicates("provid", keep="first")
            mapped = table["provid"].map(values.set_index("provid")["value"])
            if source == "sbdb" and field in SBDB_TEXT_FIELDS:
                table[column] = mapped
            else:
                table[column] = pd.to_numeric(mapped, errors="coerce")
    return table


def object_table(photometry):
    """Identifiers, observations, orbit and orbital class of each solution object.

    Parameters
    ----------
    photometry : pandas.DataFrame
        MOI photometry with the canonical provid of each light curve.

    Returns
    -------
    pandas.DataFrame
        One row per provid present in solutions.csv.

    Examples
    --------
    >>> "orbit_class" in object_table(mv.load_moi_photometry()).columns
    True
    """
    solutions = pd.read_csv(SOLUTIONS_CSV, usecols=["provid"])
    provids = solutions["provid"].astype(str).drop_duplicates()

    crossmatches = pd.read_csv(
        CROSSMATCHES_CSV,
        dtype={"provid_vro": "string", "provid_mpc": "string", "permid": "Int64"},
    )
    orbits = pd.read_csv(
        ORBITS_CSV,
        dtype={"provid_vro": "string", "provid_mpc": "string", "permid": "Int64"},
    )
    classification = pd.read_csv(
        CLASSIFICATION_CSV, dtype={"provid_vro": "string"}
    )
    mics = pd.read_csv(MICS_CSV)
    periodograms = pd.read_csv(PERIODOGRAMS_CSV)
    aliases = alias_names(crossmatches)

    objects = pd.DataFrame({"provid": provids})
    objects = objects.merge(
        observation_summary(photometry), on="provid", how="left"
    )

    # --> Identifiers from the cross-match row of this Rubin designation.
    ids = crossmatches.rename(columns={"provid_vro": "provid"})
    objects = objects.merge(
        ids[["provid", "provid_mpc", "permid", "match_kind", "match_by", "n_vro_for_mpc"]],
        on="provid",
        how="left",
    )
    objects["provid_vro"] = objects["provid"]
    objects["mpc_designation"] = objects["provid_mpc"]
    objects["provids_vro"] = objects["provid_mpc"].map(
        lambda name: aliases.get(str(name), "") if pd.notna(name) else ""
    )
    objects.loc[objects["provids_vro"].eq(""), "provids_vro"] = objects["provid"]

    # --> Orbit and orbital class of the designation used by the solution.
    orbit = orbits.rename(columns={"provid_vro": "provid"})
    objects = objects.merge(
        orbit[["provid", "epoch_tdb", "a", "e", "q", "incl", "node", "peri", "M"]],
        on="provid",
        how="left",
    )
    elliptic = (objects["a"] > 0) & (objects["e"] >= 0) & (objects["e"] < 1)
    objects["Q"] = np.nan
    objects.loc[elliptic, "Q"] = objects.loc[elliptic, "a"] * (
        1 + objects.loc[elliptic, "e"]
    )
    objects = objects.merge(
        classification.rename(columns={"provid_vro": "provid"}),
        on="provid",
        how="left",
    )

    # --> MIC selection and the democratic period search.
    objects = objects.merge(
        mics[["provid", "n_solutions", "selection"]],
        on="provid",
        how="left",
    )
    objects = objects.merge(
        periodograms[["provid", "p_rot_dem_h", "votes_dem", "n_series_dem", "bands_dem"]],
        on="provid",
        how="left",
    )

    # --> Literature properties of SBDB and Greenstreet et al. (2026).
    objects = objects.merge(legacy_table(), on="provid", how="left")
    return objects


def catalogue_rows(objects, provids=None):
    """Join solutions and taxonomies onto the object table.

    Parameters
    ----------
    objects : pandas.DataFrame
        One row per provid from object_table().
    provids : list of str or None
        Restrict the catalogue to these designations. None keeps every solution.

    Returns
    -------
    pandas.DataFrame
        One row per solution, columns RESULTS_COLUMNS, sorted by provid and
        solution_id.

    Examples
    --------
    >>> rows = catalogue_rows(object_table(mv.load_moi_photometry()), ["1981 US22"])
    >>> list(rows.columns) == RESULTS_COLUMNS
    True
    """
    solutions = pd.read_csv(SOLUTIONS_CSV)
    taxonomies = pd.read_csv(TAXONOMIES_CSV)
    shapefits = pd.read_csv(SHAPEFITS_CSV)
    solutions["provid"] = solutions["provid"].astype(str)
    taxonomies["provid"] = taxonomies["provid"].astype(str)
    shapefits["provid"] = shapefits["provid"].astype(str)
    if provids is not None:
        solutions = solutions[solutions["provid"].isin(provids)]

    catalogue = solutions.merge(objects, on="provid", how="left")
    catalogue = catalogue.merge(
        taxonomies,
        on=["provid", "solution_id"],
        how="left",
    )
    catalogue = catalogue.merge(
        shapefits.drop(columns=["p_rot_h"]),
        on=["provid", "solution_id"],
        how="left",
    )
    missing = [col for col in RESULTS_COLUMNS if col not in catalogue.columns]
    if missing:
        raise SystemExit(f"Catalogue is missing columns: {missing}")
    catalogue = catalogue[RESULTS_COLUMNS].sort_values(
        ["provid", "solution_id"]
    ).reset_index(drop=True)
    return catalogue


def print_catalogue(rows):
    """Print the catalogue rows of one asteroid.

    Parameters
    ----------
    rows : pandas.DataFrame
        Catalogue rows of one provid.

    Returns
    -------
    None
        Writes the identifiers, observation summary and each solution.

    Examples
    --------
    >>> from contextlib import redirect_stdout
    >>> from io import StringIO
    >>> rows = pd.DataFrame({"provid": ["TEST"], "solution_id": [1],
    ...     "provid_mpc": ["(1) Ceres"], "permid": [1], "n_obs": 10,
    ...     "epoch_utc_ini": "2025-01-01 00:00:00",
    ...     "epoch_utc_end": "2025-01-02 00:00:00", "a": [2.7],
    ...     "orbit_class": ["MBA"], "p_rot_h": [5.0],
    ...     "taxonomy_lsst": ["S"]})
    >>> output = StringIO()
    >>> with redirect_stdout(output):
    ...     print_catalogue(rows)
    >>> "orbit_class: MBA" in output.getvalue()
    True
    """
    first = rows.iloc[0]
    print()
    print("====================")
    print(f"MVROC catalogue of {first['provid']}")
    print("====================")
    print(f"  provid_mpc   : {first['provid_mpc']}")
    print(f"  permid       : {first['permid']}")
    print(f"  provids_vro  : {first['provids_vro']}")
    print(f"  n_obs        : {first['n_obs']}")
    print(f"  epoch_utc    : {first['epoch_utc_ini']} -> {first['epoch_utc_end']}")
    print(f"  a, e, incl   : {first['a']}, {first['e']}, {first['incl']}")
    print(f"  orbit_class  : {first['orbit_class']}")
    for _, row in rows.iterrows():
        print(
            f"  solution {row['solution_id']}: "
            f"p_rot_h={row['p_rot_h']}  taxonomy={row['taxonomy_lsst']}"
        )

# ---------------------------------------------------------------------------
# Catalogue counts
# ---------------------------------------------------------------------------
def tex_int(value):
    """Format an integer count for a LaTeX macro.

    Parameters
    ----------
    value : int
        Count written into pipeline-counts.tex.

    Returns
    -------
    str
        Count with thousands separators and \\xspace.

    Examples
    --------
    >>> tex_int(300992)
    '300,992\\\\xspace'
    """
    return f"{int(value):,}\\xspace"


def gallapp_table(path):
    """Read the folding-figure classification sidecar.

    Parameters
    ----------
    path : str
        outputs/foldings/foldings_figures/.gallapp_multi.

    Returns
    -------
    pandas.DataFrame
        Columns provid, classes. Class 6 is SBDB and class 7 is Greenstreet.

    Examples
    --------
    >>> "provid" in gallapp_table(GALLAPP_MULTI).columns
    True
    """
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            figure, classes = line.split("\t")
            provid = figure.replace("_folding.webp", "").replace("_", " ")
            rows.append({"provid": provid, "classes": classes})
    return pd.DataFrame(rows, columns=["provid", "classes"])


def class_tokens(classes):
    """Split one gallapp class string into a set of class ids.

    Parameters
    ----------
    classes : str
        Comma-separated gallapp class ids.

    Returns
    -------
    set of str
        Class ids present on the figure.

    Examples
    --------
    >>> sorted(class_tokens("1,2,6"))
    ['1', '2', '6']
    """
    return {token.strip() for token in str(classes).split(",") if token.strip()}


def classified_objects():
    """Classification table with the identifiers needed to count MPC objects.

    Returns
    -------
    pandas.DataFrame
        classification.csv joined to provid_mpc and permid.

    Examples
    --------
    >>> "orbit_class" in classified_objects().columns
    True
    """
    classified = pd.read_csv(CLASSIFICATION_CSV, dtype={"provid_vro": "string"})
    orbits = pd.read_csv(
        ORBITS_CSV,
        dtype={"provid_vro": "string", "provid_mpc": "string", "permid": "Int64"},
    )
    return classified.merge(
        orbits[["provid_vro", "provid_mpc", "permid"]],
        on="provid_vro",
        how="left",
    )


def sample_class_counts(classified, provids=None):
    """Unique-object orbital-class counts for one sample.

    Parameters
    ----------
    classified : pandas.DataFrame
        Output of classified_objects().
    provids : set of str or None
        Rubin designations kept in the sample. None keeps every designation.

    Returns
    -------
    pandas.Series
        Counts in CLASS_ORDER. NO_DATA is omitted.

    Examples
    --------
    >>> int(sample_class_counts(classified_objects()).loc["MBA"]) > 0
    True
    """
    table = classified
    if provids is not None:
        table = classified[classified["provid_vro"].astype(str).isin(provids)]
    objects = cl.unique_orbital_objects(table)
    plotted = objects[objects["orbit_class"] != "NO_DATA"]
    return (
        plotted["orbit_class"]
        .value_counts()
        .reindex(cl.CLASS_ORDER, fill_value=0)
    )


def pipeline_counts(photometry):
    """Collect the LaTeX count macros of the current reduction.

    Parameters
    ----------
    photometry : pandas.DataFrame
        MOI photometry after the dual-provid merge.

    Returns
    -------
    dict
        Macro name -> LaTeX value, in the order of pipeline-counts.tex.

    Examples
    --------
    >>> pipeline_counts(mv.load_moi_photometry())["NumMICs"]
    '739\\\\xspace'
    """
    obs = pd.read_parquet(
        mv.OBSERVATIONS_PARQUET, columns=["provid"]
    )
    provid = obs["provid"].astype("string").str.strip()
    missing_provid = provid.isna() | provid.isin(["", "nan", "None"])
    designated = provid[~missing_provid]

    crossmatches = pd.read_csv(CROSSMATCHES_CSV, dtype={"provid_vro": "string"})
    orbits = pd.read_csv(ORBITS_CSV)
    states = pd.read_parquet(mv.STATES_PARQUET, columns=["provid_vro", "H"])
    mois = pd.read_parquet(mv.MOIS_PARQUET, columns=["provid", "ra", "dec"])
    mics = pd.read_csv(MICS_CSV)
    solutions = pd.read_csv(SOLUTIONS_CSV)
    taxonomies = pd.read_csv(TAXONOMIES_CSV)
    gallapp = gallapp_table(GALLAPP_MULTI)
    classified = classified_objects()

    dense = designated.value_counts()
    dense_provids = set(dense[dense >= 100].index.astype(str))
    state_provids = set(states["provid_vro"].astype(str))
    moi_provids = set(mois["provid"].astype(str))
    mic_provids = set(mics["provid"].astype(str))

    tokens = gallapp["classes"].map(class_tokens)
    selected = tokens.map(lambda item: bool(item & SELECT_PANELS))
    mic_flags = gallapp[gallapp["provid"].isin(mic_provids)].copy()
    mic_tokens = mic_flags["classes"].map(class_tokens)
    greenstreet = set(mic_flags.loc[mic_tokens.map(lambda item: GREENSTREET_CLASS in item), "provid"])
    sbdb = set(mic_flags.loc[mic_tokens.map(lambda item: SBDB_CLASS in item), "provid"])
    literature = greenstreet | sbdb

    solution_counts = solutions.groupby("provid").size()
    mic_classes = sample_class_counts(classified, mic_provids)
    n_mic = len(mic_provids)
    n_mba = int(mic_classes.get("MBA", 0))

    mic_sky = mois[mois["provid"].astype(str).isin(mic_provids)].copy()
    mic_sky["ra"] = pd.to_numeric(mic_sky["ra"], errors="coerce")
    mic_sky["dec"] = pd.to_numeric(mic_sky["dec"], errors="coerce")
    mean_ra = mic_sky.groupby(mic_sky["provid"].astype(str))["ra"].mean()
    mean_dec = mic_sky.groupby(mic_sky["provid"].astype(str))["dec"].mean()
    ra_sky = int(round(float(mean_ra.median())))
    dec_sky = int(round(float(mean_dec.median())))
    dec_text = f"{dec_sky:+d}"

    today = datetime.date.today()
    matched_rows = int((~missing_provid & provid.isin(set(crossmatches["provid_vro"].astype(str)))).sum())

    counts = {
        "NumSSObjects": COUNT_CONSTANTS["NumSSObjects"],
        "NumDense": COUNT_CONSTANTS["NumDense"],
        "NumMVROC": COUNT_CONSTANTS["NumMVROC"],
        "NumShapes": COUNT_CONSTANTS["NumShapes"],
        "NumResonant": COUNT_CONSTANTS["NumResonant"],
        "NumSparse": COUNT_CONSTANTS["NumSparse"],
        "FracCrossMatch": f"{100.0 * matched_rows / len(obs):.2f}",
        "RASky": str(ra_sky),
        "DecSky": dec_text,
        "ReductionDate": f"{today.day}~{today.strftime('%B')}~{today.year}\\xspace",
        "NumObsRows": tex_int(len(obs)),
        "NumNoProvID": tex_int(int(missing_provid.sum())),
        "NumRubin": tex_int(len(crossmatches)),
        "NumMPC": tex_int(crossmatches["provid_mpc"].nunique()),
        "NumMatchPerm": tex_int(int((crossmatches["match_by"] == "permid").sum())),
        "NumMatchProv": tex_int(int((crossmatches["match_by"] == "provid").sum())),
        "NumMatchAlt": tex_int(int((crossmatches["match_by"] == "other_desig").sum())),
        "NumMatchAPI": tex_int(int((crossmatches["match_by"] == "mpc_api").sum())),
        "NumDual": tex_int(int((crossmatches.groupby("provid_mpc").size() > 1).sum())),
        "NumOrbits": tex_int(int(orbits["a"].notna().sum())),
        "NumNoOrbit": tex_int(int(orbits["a"].isna().sum())),
        "NumStates": tex_int(len(states)),
        "NumStatesH": tex_int(int(states["H"].notna().sum())),
        "NumDenseCut": tex_int(len(dense_provids & state_provids)),
        "NumMOIs": tex_int(len(moi_provids)),
        "NumMOIMPC": tex_int(photometry["provid"].nunique()),
        "NumMOIObs": tex_int(len(mois)),
        "NumFigures": tex_int(len(gallapp)),
        "NumLitOnly": tex_int(int((~selected).sum())),
        "NumMICs": tex_int(n_mic),
        "NumSols": tex_int(len(solutions)),
        "NumSolOne": tex_int(int((solution_counts == 1).sum())),
        "NumSolTwo": tex_int(int((solution_counts == 2).sum())),
        "NumSolThree": tex_int(int((solution_counts == 3).sum())),
        "NumSolFour": tex_int(int((solution_counts == 4).sum())),
        "NumSolFive": tex_int(int((solution_counts == 5).sum())),
        "NumTaxCol": tex_int(int((taxonomies["taxonomy_lsst"] != "no data").sum())),
        "NumTaxClass": tex_int(int(taxonomies["taxonomy_lsst"].isin(TAXONOMY_LETTERS).sum())),
        "NumGreenstreet": tex_int(len(greenstreet)),
        "NumGreenstreetSols": tex_int(int(solutions["provid"].isin(greenstreet).sum())),
        "NumSBDB": tex_int(len(sbdb)),
        "NumSBDBSols": tex_int(int(solutions["provid"].isin(sbdb).sum())),
        "NumLit": tex_int(len(literature)),
        "NumNoLit": tex_int(n_mic - len(literature)),
        "NumOrbClass": tex_int(n_mic),
        "NumMBA": tex_int(n_mba),
        "FracMBA": f"{100.0 * n_mba / n_mic:.1f}",
        "NumOMB": tex_int(int(mic_classes.get("OMB", 0))),
        "NumIMB": tex_int(int(mic_classes.get("IMB", 0))),
        "NumAmor": tex_int(int(mic_classes.get("AMO", 0))),
        "NumMCA": tex_int(int(mic_classes.get("MCA", 0))),
        "NumTNO": tex_int(int(mic_classes.get("TNO", 0))),
        "NumTJN": tex_int(int(mic_classes.get("TJN", 0))),
        "NumMOITrojans": COUNT_CONSTANTS["NumMOITrojans"],
        "NumMOIHildas": COUNT_CONSTANTS["NumMOIHildas"],
        "NumMICHildas": COUNT_CONSTANTS["NumMICHildas"],
        "EccTrojans": COUNT_CONSTANTS["EccTrojans"],
        "IncTrojans": COUNT_CONSTANTS["IncTrojans"],
        "EccHildas": COUNT_CONSTANTS["EccHildas"],
    }
    return counts


def write_pipeline_counts(counts):
    """Write pipeline-counts.tex from the collected macros.

    Parameters
    ----------
    counts : dict
        Macro name -> LaTeX value.

    Returns
    -------
    str
        Path written.

    Examples
    --------
    >>> write_pipeline_counts({"NumMICs": "739\\\\xspace"})
    'outputs/mvroc/pipeline-counts.tex'
    """
    lines = ["% Pipeline counts"]
    for name, value in counts.items():
        lines.append(f"\\newcommand{{\\{name}}}{{{value}}}")
    with open(COUNTS_TEX, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return COUNTS_TEX

# ---------------------------------------------------------------------------
# Catalogue driver
# ---------------------------------------------------------------------------
def mvroc_mvroc():
    """Write the MVROC catalogue from the command line.

    Must be launched from the pipeline/ directory.
    Stage: mvroc
    Upstream: solutions, taxonomies, shapefits, mics, periodograms, orbits,
    classification, crossmatches, legacy and MOI photometry
    Downstream: products

    Command-line
    ------------
    Exactly one positional argument:

    * provid - one asteroid name, e.g. "1981 US22" or 1981_US22
    * all - every solution in solutions.csv

    Examples
    --------
    python mvroc.py "1981 US22"
    python mvroc.py 1981_US22
    python mvroc.py all

    Inputs
    ------
    outputs/solutions/solutions.csv
        One row per retained photometric solution.
    outputs/taxonomies/taxonomies.csv
        Taxonomic result of each solution.
    outputs/shapefits/shapefits.csv
        Contact-binary and ellipsoid fit of each solution.
    outputs/mics/mics.csv, outputs/periodograms/periodograms.csv
        MIC selection and democratic period search.
    outputs/orbits/orbits.csv, outputs/classification/classification.csv
        Orbit used and orbital class.
    outputs/crossmatches/crossmatches.csv
        MPC designation, permanent number and Rubin aliases.
    outputs/mois/mois.parquet, outputs/states/states.parquet
        Observation times, band counts and absolute magnitude H.
    outputs/legacy/legacy.csv
        SBDB and Greenstreet properties of the MOI, one row per property.

    Outputs
    -------
    outputs/mvroc/mvroc.csv
        One row per solution. Rewritten on every run.
    outputs/mvroc/pipeline-counts.tex
        LaTeX count macros of the reduction, written with all.
    outputs/mvroc/mvroc.log
        Same text printed on screen.

    Returns
    -------
    None
        Writes mvroc.csv and prints either one asteroid or the catalogue size.
    """
    # --> Check command-line arguments.
    if len(sys.argv) != 2:
        print('Usage: python mvroc.py "<provid>" | python mvroc.py all')
        raise SystemExit(2)

    # --> Get the target provid.
    target = sys.argv[1].strip()
    if target.lower() != "all":
        target = target.replace("_", " ")

    # --> Check that every upstream product exists.
    missing = [path for path in UPSTREAM_FILES if not os.path.isfile(path)]
    if missing:
        raise SystemExit("Missing upstream file: " + ", ".join(missing))

    # --> Create this stage's output directory and initialize logging.
    os.makedirs(OUT_DIR, exist_ok=True)
    log = open(LOG_FILE, "a", encoding="utf-8")
    sys.stdout = mv.LogOutput(sys.__stdout__, log)

    print(f"Output: {RESULTS_CSV}")
    print(f"Log: {LOG_FILE}")
    t0 = time.perf_counter()

    # --> Reject an unknown provid before loading the MOI photometry.
    solutions = pd.read_csv(SOLUTIONS_CSV, usecols=["provid"])
    known = set(solutions["provid"].astype(str))
    if target.lower() != "all" and target not in known:
        raise SystemExit(f"Provid not found in {SOLUTIONS_CSV}: {target}")

    # --> Load the MOI photometry used for the observation summary.
    photometry = mv.load_moi_photometry()
    objects = object_table(photometry)

    # --> Build the requested rows and rewrite mvroc.csv.
    if target.lower() == "all":
        catalogue = catalogue_rows(objects)
    else:
        fresh = catalogue_rows(objects, [target])
        if os.path.isfile(RESULTS_CSV):
            previous = pd.read_csv(RESULTS_CSV)
            previous = previous[previous["provid"].astype(str) != target]
            catalogue = pd.concat([previous, fresh], ignore_index=True)
            catalogue = catalogue[RESULTS_COLUMNS].sort_values(
                ["provid", "solution_id"]
            ).reset_index(drop=True)
        else:
            catalogue = fresh

    catalogue["permid"] = catalogue["permid"].astype("Int64")
    catalogue.to_csv(RESULTS_CSV, index=False)
    print(f"Wrote {len(catalogue):,} rows to {RESULTS_CSV}")

    if target.lower() != "all":
        print_catalogue(catalogue[catalogue["provid"].astype(str) == target])
        print(f"Done in {(time.perf_counter() - t0) / 60.0:.1f} m -> {OUT_DIR}")
        return

    print()
    print("====================")
    print("MVROC catalogue summary")
    print("====================")
    print(f"Solutions: {len(catalogue):,}")
    print(f"Asteroids: {catalogue['provid'].nunique():,}")
    print(f"Columns: {len(catalogue.columns):,}")
    print(f"With taxonomy: {int(catalogue['taxonomy_lsst'].ne('no data').sum()):,}")
    print(f"orbit_class:")
    print(catalogue.drop_duplicates("provid")["orbit_class"].value_counts().to_string())

    # --> Catalogue-wide counts of the reduction.
    counts = pipeline_counts(photometry)
    write_pipeline_counts(counts)
    print(f"Counts: {COUNTS_TEX}")
    print(f"Done in {(time.perf_counter() - t0) / 60.0:.1f} m -> {OUT_DIR}")

if __name__ == "__main__":
    mvroc_mvroc()
