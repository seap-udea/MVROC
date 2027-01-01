#!/usr/bin/env python3
"""Solution classification table for the folding-class model.

Stage: classifications
Upstream: outputs/solutions/solutions.csv,
outputs/solutions/solutions_figures/.gallapp_multi,
outputs/solutions/solutions_figures/.gallapp_classes
Downstream: training of the solution classification model

Usage (always from the pipeline/ directory):

    python classifications.py prepare
    python classifications.py classify

prepare writes outputs/solutions/solutions_classification.csv from the manual
solution classification. One row is one retained solution. folding_classes
is the class string of that solution. folding_classes_probability is 1 for a
manual label. An unclassified figure leaves folding_classes and
folding_classes_probability empty.

The classification table and the files in foldings_data/ are the training
set of the solution classifier. The folding table of each solution is the
file named in solutions.csv.

classify would write the same table and
outputs/solutions/solutions_figures/.gallapp_multi from the folding tables.
That step is not ready: the manual classification is still incomplete and
the classifier has not been trained.
"""

import os
import sys

import pandas as pd

import mvroc_common as mv
import remics_OI as remics

# ---------------------------------------------------------------------------
# Classification constants
# ---------------------------------------------------------------------------
OUT_DIR = "outputs/solutions"
RESULTS_CSV = f"{OUT_DIR}/solutions_classification.csv"
SOLUTIONS_CSV = f"{OUT_DIR}/solutions.csv"
GALLAPP_MULTI = f"{OUT_DIR}/solutions_figures/.gallapp_multi"
GALLAPP_CLASSES = f"{OUT_DIR}/solutions_figures/.gallapp_classes"
FOLDING_DATA_DIR = "outputs/foldings/foldings_data"
LOG_FILE = f"{OUT_DIR}/classifications.log"
RESULTS_COLUMNS = [
    "provid",
    "solution_id",
    "folding_data",
    "folding_classes",
    "folding_classes_probability",
]


def folding_data_name(provid, solution_row):
    """Folding-table file name of one solution.

    Parameters
    ----------
    provid : str
        Rubin designation.
    solution_row : pandas.Series
        solutions.csv row. folding_data is used when that column is present.

    Returns
    -------
    str
        File name under foldings_data.

    Examples
    --------
    >>> row = pd.Series({"solution_id": 1, "folding_data": "1981_US22_P1_folding.csv"})
    >>> folding_data_name("1981 US22", row)
    '1981_US22_P1_folding.csv'
    """
    if "folding_data" in solution_row.index:
        name = str(solution_row["folding_data"]).strip()
        if name and name.lower() != "nan":
            return name
    return f"{mv.slug(provid)}_P{int(solution_row['solution_id'])}_folding.csv"


def classification_table(solutions, classified):
    """One classification row per retained solution.

    Parameters
    ----------
    solutions : DataFrame
        solutions.csv rows.
    classified : dict
        Solution figure name -> class letters.

    Returns
    -------
    DataFrame
        Columns RESULTS_COLUMNS.

    Examples
    --------
    >>> solutions = pd.DataFrame({
    ...     "provid": ["1981 US22"],
    ...     "solution_id": [1],
    ...     "folding_data": ["1981_US22_P1_folding.csv"],
    ... })
    >>> table = classification_table(
    ...     solutions, {"1981_US22_S1_solution.webp": ["c", "x"]}
    ... )
    >>> table.loc[0, "folding_classes"]
    'c.x.'
    """
    rows = []
    for _, row in solutions.iterrows():
        provid = str(row["provid"]).strip()
        solution_id = int(row["solution_id"])
        figure = remics.figure_name(provid, solution_id)
        letters = classified.get(figure)
        if letters is None:
            folding_classes = ""
            folding_classes_probability = ""
        else:
            folding_classes = remics.class_string(letters) if letters else ""
            folding_classes_probability = 1.0
        rows.append(
            {
                "provid": provid,
                "solution_id": solution_id,
                "folding_data": folding_data_name(provid, row),
                "folding_classes": folding_classes,
                "folding_classes_probability": folding_classes_probability,
            }
        )
    return pd.DataFrame(rows, columns=RESULTS_COLUMNS)


def mvroc_classifications_prepare():
    """Write the solution classification table from the manual classes.

    Must be launched from the pipeline/ directory.

    Returns
    -------
    None
    """
    for path in (SOLUTIONS_CSV, GALLAPP_MULTI, GALLAPP_CLASSES):
        if not os.path.isfile(path):
            raise SystemExit(f"Missing upstream file: {path}")
    if not os.path.isdir(FOLDING_DATA_DIR):
        raise SystemExit(f"Missing upstream directory: {FOLDING_DATA_DIR}")

    os.makedirs(OUT_DIR, exist_ok=True)
    log = open(LOG_FILE, "a", encoding="utf-8")
    sys.stdout = mv.LogOutput(sys.__stdout__, log)

    solutions = pd.read_csv(SOLUTIONS_CSV)
    needed = {"provid", "solution_id"}
    if not needed.issubset(solutions.columns):
        raise SystemExit(f"{SOLUTIONS_CSV} must have columns provid, solution_id")
    class_map = remics.read_class_map(GALLAPP_CLASSES)
    classified = remics.read_gallapp_multi(GALLAPP_MULTI, class_map)
    table = classification_table(solutions, classified)
    table.to_csv(RESULTS_CSV, index=False)

    classified_rows = table["folding_classes_probability"].astype(str).str.strip() != ""
    print(f"Solutions: {len(table):,}")
    print(f"Classified figures: {len(classified):,}")
    print(f"Classified solutions: {int(classified_rows.sum()):,}")
    print(f"Wrote {RESULTS_CSV}")
    print(f"Folding tables: {FOLDING_DATA_DIR}")


def mvroc_classifications_classify():
    """Stop because the automatic solution classification is not ready.

    Must be launched from the pipeline/ directory.

    Returns
    -------
    None
        Raises SystemExit. The manual classification is incomplete and the
        classifier has not been trained, so no table and no gallapp file
        are written.
    """
    print(
        "Automatic solution classification is not ready. "
        "The manual classification is incomplete and the classifier "
        "has not been trained."
    )
    print(f"No file was written to {RESULTS_CSV} or {GALLAPP_MULTI}.")
    raise SystemExit(2)


def mvroc_classifications():
    """Run the solution classification subdriver from the command line.

    Must be launched from the pipeline/ directory.

    Stage: classifications
    Upstream: solutions
    Downstream: solution classifier training

    Command-line
    ------------
    Exactly one positional argument:

    * prepare - write solutions_classification.csv from the manual gallapp file
    * classify - reserved for the automatic classifier; not ready yet

    Examples
    --------
    python classifications.py prepare
    python classifications.py classify

    Inputs
    ------
    outputs/solutions/solutions.csv
        Retained solutions and the folding-data file of each one.
    outputs/solutions/solutions_figures/.gallapp_multi
        Manual classification of the solution figures.
    outputs/solutions/solutions_figures/.gallapp_classes
        Gallapp slot to class letter.
    outputs/foldings/foldings_data/
        Folding tables used later for training. prepare does not rewrite them.

    Outputs
    -------
    outputs/solutions/solutions_classification.csv
        One row per retained solution, with folding_classes and
        folding_classes_probability.
    outputs/solutions/classifications.log
        Same text as the terminal.

    Returns
    -------
    None
    """
    args = [arg.strip() for arg in sys.argv[1:]]
    if len(args) != 1 or args[0].lower() not in ("prepare", "classify"):
        print(
            "Usage: python classifications.py prepare | "
            "python classifications.py classify"
        )
        raise SystemExit(2)
    if args[0].lower() == "prepare":
        mvroc_classifications_prepare()
        return
    mvroc_classifications_classify()


if __name__ == "__main__":
    mvroc_classifications()
