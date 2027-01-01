#!/usr/bin/env python3
"""Folding identification table for the panel classifier.

Stage: identifications
Upstream: outputs/foldings/foldings.csv,
outputs/foldings/foldings_figures/.gallapp_multi
Downstream: training of the folding identification model

Usage (always from the pipeline/ directory):

    python identifications.py prepare
    python identifications.py classify

prepare writes outputs/foldings/foldings_identification.csv from the manual
folding classification. One row is one folding panel. folded is 1 when that
panel was marked select-1 ... select-5, and 0 otherwise. A figure with no
selected panel, including a figure that was not marked because it has no
valid folding, writes folded 0. folded_probability is 1.0 on every row.

The identification table, foldings.csv and the files in foldings_data/ are
the training set of the panel classifier.

classify would write the same table and
outputs/foldings/foldings_figures/.gallapp_multi from the folding tables.
That step is not ready: the manual classification is still incomplete and
the classifier has not been trained.
"""

import os
import sys

import pandas as pd

import mics_OI as mic
import mvroc_common as mv

# ---------------------------------------------------------------------------
# Identification constants
# ---------------------------------------------------------------------------
OUT_DIR = "outputs/foldings"
RESULTS_CSV = f"{OUT_DIR}/foldings_identification.csv"
FOLDINGS_CSV = f"{OUT_DIR}/foldings.csv"
FOLDING_DATA_DIR = f"{OUT_DIR}/foldings_data"
GALLAPP_MULTI = f"{OUT_DIR}/foldings_figures/.gallapp_multi"
LOG_FILE = f"{OUT_DIR}/identifications.log"
RESULTS_COLUMNS = [
    "provid",
    "panel",
    "folding_data",
    "p_rot_fold_h",
    "folded",
    "folded_probability",
]


def folding_data_name(provid, panel):
    """File name of one folding panel table.

    Parameters
    ----------
    provid : str
        Rubin designation.
    panel : int
        Folding panel number. Panel 1 is the first foldings.csv row.

    Returns
    -------
    str
        File name, e.g. 1981_US22_P1_folding.csv.

    Examples
    --------
    >>> folding_data_name("1981 US22", 1)
    '1981_US22_P1_folding.csv'
    """
    return f"{mv.slug(provid)}_P{int(panel)}_folding.csv"


def classified_panels(path):
    """Selected panels of every classified folding figure.

    Parameters
    ----------
    path : str
        Gallapp multi-class file of the folding figures.

    Returns
    -------
    dict
        Provid -> list of selected panel numbers. A figure that was reviewed
        and has no selected panel maps to an empty list.

    Examples
    --------
    >>> panels = classified_panels(
    ...     "outputs/foldings/foldings_figures/.gallapp_multi"
    ... )
    >>> isinstance(panels, dict)
    True
    """
    table = mic.read_gallapp_multi(path)
    selected = {}
    for row in table.itertuples(index=False):
        selected[str(row.provid)] = mic.selected_panels(row.classes)
    return selected


def identification_table(foldings, selected):
    """One identification row per folding panel.

    Parameters
    ----------
    foldings : DataFrame
        foldings.csv rows, in figure-panel order.
    selected : dict
        Provid -> selected panels of a classified figure.

    Returns
    -------
    DataFrame
        Columns RESULTS_COLUMNS.

    Examples
    --------
    >>> foldings = pd.DataFrame({
    ...     "provid": ["1981 US22", "1981 US22"],
    ...     "p_rot_fold_h": [2.9377, 2.7662],
    ... })
    >>> table = identification_table(foldings, {"1981 US22": [1, 2]})
    >>> list(table["folded"])
    [1, 1]
    """
    foldings = foldings.copy()
    foldings["provid"] = foldings["provid"].astype(str).str.strip()
    foldings["panel"] = foldings.groupby("provid", sort=False).cumcount() + 1
    rows = []
    for row in foldings.itertuples(index=False):
        provid = str(row.provid)
        panel = int(row.panel)
        folded = 1 if panel in selected.get(provid, []) else 0
        rows.append(
            {
                "provid": provid,
                "panel": panel,
                "folding_data": folding_data_name(provid, panel),
                "p_rot_fold_h": float(row.p_rot_fold_h),
                "folded": folded,
                "folded_probability": 1.0,
            }
        )
    table = pd.DataFrame(rows, columns=RESULTS_COLUMNS)
    table["folded"] = table["folded"].astype(int)
    return table


def mvroc_identifications_prepare():
    """Write the folding identification table from the manual classes.

    Must be launched from the pipeline/ directory.

    Returns
    -------
    None
    """
    for path in (FOLDINGS_CSV, GALLAPP_MULTI):
        if not os.path.isfile(path):
            raise SystemExit(f"Missing upstream file: {path}")
    if not os.path.isdir(FOLDING_DATA_DIR):
        raise SystemExit(f"Missing upstream directory: {FOLDING_DATA_DIR}")

    os.makedirs(OUT_DIR, exist_ok=True)
    log = open(LOG_FILE, "a", encoding="utf-8")
    sys.stdout = mv.LogOutput(sys.__stdout__, log)

    foldings = pd.read_csv(FOLDINGS_CSV)
    if "provid" not in foldings.columns or "p_rot_fold_h" not in foldings.columns:
        raise SystemExit(f"{FOLDINGS_CSV} must have columns provid, p_rot_fold_h")
    selected = classified_panels(GALLAPP_MULTI)
    table = identification_table(foldings, selected)
    table.to_csv(RESULTS_CSV, index=False)

    print(f"Folding panels: {len(table):,}")
    print(f"Classified figures: {len(selected):,}")
    print(f"Panels marked folded: {int((table['folded'] == 1).sum()):,}")
    print(f"Panels marked not folded: {int((table['folded'] == 0).sum()):,}")
    print(f"Wrote {RESULTS_CSV}")
    print(f"Folding tables: {FOLDING_DATA_DIR}")


def mvroc_identifications_classify():
    """Stop because the automatic folding identification is not ready.

    Must be launched from the pipeline/ directory.

    Returns
    -------
    None
        Raises SystemExit. The manual classification is incomplete and the
        classifier has not been trained, so no table and no gallapp file
        are written.
    """
    print(
        "Automatic folding identification is not ready. "
        "The manual classification is incomplete and the classifier "
        "has not been trained."
    )
    print(f"No file was written to {RESULTS_CSV} or {GALLAPP_MULTI}.")
    raise SystemExit(2)


def mvroc_identifications():
    """Run the folding identification subdriver from the command line.

    Must be launched from the pipeline/ directory.

    Stage: identifications
    Upstream: foldings
    Downstream: folding classifier training

    Command-line
    ------------
    Exactly one positional argument:

    * prepare - write foldings_identification.csv from the manual gallapp file
    * classify - reserved for the automatic classifier; not ready yet

    Examples
    --------
    python identifications.py prepare
    python identifications.py classify

    Inputs
    ------
    outputs/foldings/foldings.csv
        One row per folding panel, in figure order.
    outputs/foldings/foldings_figures/.gallapp_multi
        Manual classification of the folding figures.
    outputs/foldings/foldings_data/
        Folding tables used later for training. prepare does not rewrite them.

    Outputs
    -------
    outputs/foldings/foldings_identification.csv
        One row per folding panel, with folded and folded_probability.
    outputs/foldings/identifications.log
        Same text as the terminal.

    Returns
    -------
    None
    """
    args = [arg.strip() for arg in sys.argv[1:]]
    if len(args) != 1 or args[0].lower() not in ("prepare", "classify"):
        print("Usage: python identifications.py prepare | python identifications.py classify")
        raise SystemExit(2)
    if args[0].lower() == "prepare":
        mvroc_identifications_prepare()
        return
    mvroc_identifications_classify()


if __name__ == "__main__":
    mvroc_identifications()
