#!/usr/bin/env python3
"""Back-propagation of the manual solution classification.

Stage: remics
Upstream: outputs/solutions/solutions.csv,
outputs/solutions/solutions_figures/.gallapp_multi,
outputs/solutions/solutions_figures/.gallapp_classes,
outputs/mics/mics.csv, outputs/foldings/foldings_data,
outputs/foldings/foldings_figures/.gallapp_multi
Downstream: taxonomies

Usage (always from the pipeline/ directory):

    python remics_OI.py all
    python remics_OI.py all force

Each solution figure was classified by hand. The class ids are stored in
outputs/solutions/solutions_figures/.gallapp_multi and the id-to-letter
map is outputs/solutions/solutions_figures/.gallapp_classes.

A solution marked excluded (e) leaves the science set:
solutions.csv loses that row and its solution figure is deleted. The
folding table of every panel stays in foldings_data. A shapefit figure of
that solution is deleted when it exists. If every solution of an asteroid
is excluded, the asteroid leaves mics.csv. If only some solutions are
excluded, mics.csv keeps the asteroid and drops those solution ids.
Every panel selected in
outputs/foldings/foldings_figures/.gallapp_multi is then checked against
the solutions that remain. A selected panel whose solution is no longer
kept is unselected, and the other selected panels of that asteroid stay.
For example, 1982 OK marked 1,3 keeps 1 and loses only 3 when solution
3 is gone. An asteroid that keeps no solution is left with no selected
panel, so a later mics_OI.py run does not bring it back.
outputs/solutions/solutions_figures/.gallapp_multi is read and is not
rewritten.

remics.csv stores the solutions that remain after the exclusion, with
the class letters, the class band, the quality score Q and the use band.
The literature marks j and g enter Q but are not written with the classes.
A solution marked e is left out of remics.csv. Q follows tmp/classes.md.

The class band depends only on the class letters (CLASS_BANDS): A is
optimally-fold, B is c or s, C is c or s with n, in B and C optionally with
x and h, and D is every other solution. At the end of the run the solution
figures of each class band are copied to outputs/remics/remics_classes_*/.
"""

import os
import re
import shutil
import sys
import time

import numpy as np
import pandas as pd

import mvroc_common as mv

# ---------------------------------------------------------------------------
# Remics constants
# ---------------------------------------------------------------------------
OUT_DIR = "outputs/remics"
RESULTS_CSV = f"{OUT_DIR}/remics.csv"
LOG_FILE = f"{OUT_DIR}/remics.log"
MICS_CSV = "outputs/mics/mics.csv"
SOLUTIONS_CSV = "outputs/solutions/solutions.csv"
SOLUTION_FIG_DIR = "outputs/solutions/solutions_figures"
SHAPEFITS_FIG_DIR = "outputs/shapefits/shapefits_figures"
FOLDING_DATA_DIR = "outputs/foldings/foldings_data"
FOLDING_GALLAPP = "outputs/foldings/foldings_figures/.gallapp_multi"
GALLAPP_MULTI = f"{SOLUTION_FIG_DIR}/.gallapp_multi"
GALLAPP_CLASSES = f"{SOLUTION_FIG_DIR}/.gallapp_classes"
PANEL_MARKS = {"1", "2", "3", "4", "5"}
CLASS_ORDER = ("e", "u", "r", "c", "o", "n", "s", "d", "p", "x", "a", "h", "j", "g")
SCORING_SKIP = {"e", "j", "g", "c", "p", "r", "d"}
PHASE_BINS = 20
N_REF = 100.0
RESULTS_COLUMNS = ["provid", "solution_id", "folding_classes", "class_band", "Q", "band"]
CLASS_BANDS = {
    "A": r".*o\..*",
    "B": r"(c\.|s\.)(x\.)?(h\.)?",
    "C": r"(c\.n\.|n\.s\.)(x\.)?(h\.)?",
}
CLASS_BANDS["D"] = rf"(?!({'|'.join(CLASS_BANDS.values())})$).*"
# Applied in order to turn a pattern into a folder name.
NAME_WORDS = [
    ("\\", ""), ("(?!", "_not_"), ("(?:", "_"), (".*", "_any_"),
    ("|", "-or-"), ("?", "-opt"), ("*", "-star"), ("+", "-plus"), (")-", "-"),
]

# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------
def read_class_map(path):
    """Gallapp id -> class letter.

    Parameters
    ----------
    path : str
        Class list, e.g. outputs/solutions/solutions_figures/.gallapp_classes.

    Returns
    -------
    dict
        Class id as text -> letter.

    Examples
    --------
    >>> read_class_map("outputs/solutions/solutions_figures/.gallapp_classes")["1"]
    'e'
    """
    mapping = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            parts = line.strip().split("\t")
            if len(parts) < 3:
                continue
            mapping[parts[0].strip()] = parts[2].strip()
    return mapping


def figure_name(provid, solution_id):
    """Solution figure name of one retained solution.

    Parameters
    ----------
    provid : str
        Rubin designation.
    solution_id : int
        Solution number, the folding panel that was selected.

    Returns
    -------
    str
        File name, e.g. 1981_US22_S1_solution.webp.

    Examples
    --------
    >>> figure_name("1981 US22", 1)
    '1981_US22_S1_solution.webp'
    """
    return f"{mv.slug(provid)}_S{int(solution_id)}_solution.webp"


def read_gallapp_multi(path, class_map):
    """Manual classes of the solution figures.

    Parameters
    ----------
    path : str
        Sidecar file.
    class_map : dict
        Gallapp id -> letter.

    Returns
    -------
    dict
        Figure name -> list of class letters, in the order they were stored.

    Examples
    --------
    >>> classes = read_gallapp_multi(
    ...     "outputs/solutions/solutions_figures/.gallapp_multi",
    ...     read_class_map("outputs/solutions/solutions_figures/.gallapp_classes"),
    ... )
    >>> isinstance(classes, dict)
    True
    """
    classified = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            figure, _, raw = line.partition("\t")
            letters = []
            for token in raw.split(","):
                token = token.strip()
                if not token:
                    continue
                letter = class_map.get(token, token if token in CLASS_ORDER else "")
                if letter and letter not in letters:
                    letters.append(letter)
            classified[figure] = letters
    return classified


def class_string(letters):
    """Class letters in the order of the classification table.

    Parameters
    ----------
    letters : iterable of str
        Class letters of one solution.

    Returns
    -------
    str
        Each letter followed by a period, without spaces, e.g. "s.d.p.a.".
        An excluded solution is stored as "e.". The literature marks j and g
        are for internal use and are not written. optimally-fold implies
        clean-fold, so o is always written as "c.o.".

    Examples
    --------
    >>> class_string(["a", "p", "s", "d"])
    's.d.p.a.'
    >>> class_string(["c", "j", "g"])
    'c.'
    >>> class_string(["e", "j"])
    'e.'
    >>> class_string(["o"])
    'c.o.'
    """
    present = set(letters) - {"j", "g"}
    if "e" in present:
        return "e."
    present = fold_codes(present)
    return "".join(f"{letter}." for letter in CLASS_ORDER if letter in present)


def fold_codes(letters):
    """Apply the rules between clean-fold, optimally-fold and uncertain.

    Parameters
    ----------
    letters : iterable of str
        Class letters of one solution.

    Returns
    -------
    set of str
        o adds c. u removes both c and o.

    Examples
    --------
    >>> sorted(fold_codes(["o"]))
    ['c', 'o']
    >>> sorted(fold_codes(["u", "o"]))
    ['u']
    """
    present = set(letters)
    if "o" in present:
        present.add("c")
    if "u" in present:
        present -= {"c", "o"}
    return present


def scoring_letters(letters):
    """Letters that enter the quality score.

    Parameters
    ----------
    letters : iterable of str
        Class letters of one solution.

    Returns
    -------
    set of str
        Scientific classes and literature marks. excluded is removed.
        optimally-fold adds clean-fold. Both are removed when uncertain
        is also present.

    Examples
    --------
    >>> sorted(scoring_letters(["c", "u", "j"]))
    ['j', 'u']
    """
    present = fold_codes(letters)
    present.discard("e")
    return present


# ---------------------------------------------------------------------------
# Fold measurements and quality
# ---------------------------------------------------------------------------
def phase_path(provid, solution_id, solution_row=None):
    """Folding table used to measure the phase coverage and the point count.

    Parameters
    ----------
    provid : str
        Rubin designation.
    solution_id : int
        Solution number.
    solution_row : pandas.Series or None
        solutions.csv row. The folding_data column names the panel table
        when it is present.

    Returns
    -------
    str
        Path of the folding table. Empty when the file does not exist.
    """
    name = ""
    if solution_row is not None and "folding_data" in solution_row.index:
        name = str(solution_row.get("folding_data", "")).strip()
        if name.lower() == "nan":
            name = ""
    if not name:
        name = f"{mv.slug(provid)}_P{int(solution_id)}_folding.csv"
    panel_file = f"{FOLDING_DATA_DIR}/{name}"
    if os.path.isfile(panel_file):
        return panel_file
    return ""


def fold_measurements(provid, solution_id, solution_row):
    """Point count, missing-phase fraction and amplitude ratio of one solution.

    Parameters
    ----------
    provid : str
        Rubin designation.
    solution_id : int
        Solution number.
    solution_row : pandas.Series
        solutions.csv row, with amp_ratio and the band counts.

    Returns
    -------
    tuple
        n_points, f_miss, amp_ratio. f_miss is NaN when no phase table exists.
    """
    path = phase_path(provid, solution_id, solution_row)
    amp_ratio = pd.to_numeric(solution_row.get("amp_ratio"), errors="coerce")
    if path:
        table = pd.read_csv(path, usecols=["phase"])
        phase = np.mod(pd.to_numeric(table["phase"], errors="coerce").to_numpy(dtype=float), 1.0)
        phase = phase[np.isfinite(phase)]
        n_points = int(len(phase))
        if n_points == 0:
            f_miss = np.nan
        else:
            bins = np.zeros(PHASE_BINS, dtype=bool)
            index = np.minimum((phase * PHASE_BINS).astype(int), PHASE_BINS - 1)
            bins[index] = True
            f_miss = 1.0 - float(bins.mean())
        return n_points, f_miss, amp_ratio

    n_points = 0
    for column in solution_row.index:
        if str(column).startswith("n_obs_"):
            value = pd.to_numeric(solution_row[column], errors="coerce")
            if np.isfinite(value):
                n_points += int(value)
    return n_points, np.nan, amp_ratio


def quality_score(letters, f_miss, n_points, amp_ratio):
    """Quality score Q of one classified solution.

    Parameters
    ----------
    letters : iterable of str
        Class letters.
    f_miss : float
        Fraction of phase bins with no data.
    n_points : int
        Number of points in the fold.
    amp_ratio : float
        Amplitude divided by the residual scatter.

    Returns
    -------
    float
        Q in [1, 9], or NaN when the solution is excluded, unclassified,
        or missing a measurement required by its classes.

    Examples
    --------
    >>> quality_score(["c"], 0.0, 300, 8.0)
    1.25
    """
    codes = scoring_letters(letters)
    if "e" in set(letters) or not (codes - {"j", "g"}):
        return np.nan

    q = 1.0
    if "c" not in codes:
        q += 1.0
    weights = {"o": -1.0, "h": -1.0, "s": 1.0, "x": 1.0, "n": 2.0, "a": 2.0, "u": 5.0}
    for letter in codes:
        q += weights.get(letter, 0.0)

    if "p" in codes:
        if not np.isfinite(f_miss):
            return np.nan
        q += 4.0 * float(f_miss)

    w_d = 0.0
    if "d" in codes:
        if n_points <= 0:
            return np.nan
        w_d = 2.0 * N_REF / float(n_points)
    if "r" in codes and "d" in codes:
        q += max(2.0, w_d)
    elif "r" in codes:
        q += 2.0
    elif "d" in codes:
        q += w_d

    if np.isfinite(amp_ratio) and float(amp_ratio) > 0:
        q += 2.0 / float(amp_ratio)

    if "j" in codes or "g" in codes:
        q -= 2.0
    if "u" in codes and q < 7.0:
        q = 7.0
    return float(min(9.0, max(1.0, q)))


def quality_band(score):
    """Use band of one quality score.

    Parameters
    ----------
    score : float
        Quality score, or NaN.

    Returns
    -------
    str
        A, B, C, D, or empty when Q is missing.

    Examples
    --------
    >>> quality_band(1.25)
    'A'
    >>> quality_band(3.25)
    'B'
    """
    if not np.isfinite(score):
        return ""
    if score <= 2.0:
        return "A"
    if score <= 4.0:
        return "B"
    if score <= 6.0:
        return "C"
    return "D"


# ---------------------------------------------------------------------------
# Selection by class
# ---------------------------------------------------------------------------
def class_band(classes):
    """Band of one folding_classes value.

    Examples
    --------
    >>> [class_band(value) for value in ("c.o.", "s.x.", "c.n.", "c.p.")]
    ['A', 'B', 'C', 'D']
    """
    return next(
        band for band, pattern in CLASS_BANDS.items() if re.fullmatch(pattern, classes)
    )


def folder_suffix(pattern):
    r"""Spell out a pattern using only characters that are safe in a shell.

    >>> folder_suffix(r"(c\.|s\.)(x\.)?(h\.)?")
    'c.-or-s._x.-opt_h.-opt'
    """
    for symbol, word in NAME_WORDS:
        pattern = pattern.replace(symbol, word)
    pattern = re.sub(r"[^A-Za-z0-9.-]+", "_", pattern)
    return pattern.strip("_")


def copy_selection(table, pattern, figures_dir, out_root):
    """Copy the solution figures whose folding_classes match a pattern.

    Parameters
    ----------
    table : pandas.DataFrame
        remics.csv rows.
    pattern : str
        Regular expression that must match the whole folding_classes value.
    figures_dir : str or path-like
        Folder of the solution figures.
    out_root : str or path-like
        Folder where remics_classes_<suffix>/ is rebuilt.

    Returns
    -------
    selected : pandas.DataFrame
        Matching rows.
    out_dir : str
        Folder of the copied figures.
    """
    selected = table[table["folding_classes"].fillna("").str.fullmatch(pattern)]
    figures = [
        os.path.join(figures_dir, figure_name(row.provid, row.solution_id))
        for row in selected.itertuples(index=False)
    ]
    missing = [figure for figure in figures if not os.path.isfile(figure)]
    if missing:
        raise SystemExit(f"{len(missing)} solution figures missing, e.g. {missing[0]}")

    out_dir = os.path.join(out_root, f"remics_classes_{folder_suffix(pattern)}")
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    for figure in figures:
        shutil.copy2(figure, out_dir)
    return selected, out_dir


# ---------------------------------------------------------------------------
# Exclusion
# ---------------------------------------------------------------------------
def solution_figure_path(provid, solution_id):
    """Path of one solution figure."""
    return f"{SOLUTION_FIG_DIR}/{figure_name(provid, solution_id)}"


def shapefits_figure_path(provid, solution_id):
    """Path of one shapefit figure."""
    return f"{SHAPEFITS_FIG_DIR}/{mv.slug(provid)}_S{int(solution_id)}_shapefits.webp"


def remove_file(path):
    """Delete a file when it exists. Return True when a file was removed."""
    if os.path.isfile(path):
        os.remove(path)
        return True
    return False


def rewrite_mics(mics, solutions):
    """MIC list of the solutions that remain.

    Parameters
    ----------
    mics : pandas.DataFrame
        Current mics.csv.
    solutions : pandas.DataFrame
        solutions.csv after the excluded rows were removed.

    Returns
    -------
    pandas.DataFrame
        One row per asteroid that still has at least one solution.
        solutions and periods_h follow the remaining solution ids.
    """
    rows = []
    kept = solutions.copy()
    kept["provid"] = kept["provid"].astype(str)
    kept["solution_id"] = kept["solution_id"].astype(int)
    for row in mics.itertuples(index=False):
        provid = str(row.provid)
        part = kept[kept["provid"] == provid].sort_values("solution_id")
        if part.empty:
            continue
        ids = [str(int(value)) for value in part["solution_id"]]
        periods = [f"{float(value):.6f}" for value in part["p_rot_h"]]
        rows.append(
            {
                "provid": provid,
                "n_obs": row.n_obs,
                "n_solutions": len(ids),
                "solutions": "/".join(ids),
                "periods_h": "/".join(periods),
                "p_rot_dem_h": row.p_rot_dem_h,
                "selection": row.selection,
            }
        )
    return pd.DataFrame(rows, columns=list(mics.columns))


def folding_figure_name(provid):
    """Folding figure name of one asteroid."""
    return f"{mv.slug(provid)}_folding.webp"


def rewrite_folding_selection(path, kept):
    """Unselect folding panels whose solution is no longer kept.

    Parameters
    ----------
    path : str
        outputs/foldings/foldings_figures/.gallapp_multi.
    kept : pandas.DataFrame
        solutions.csv after the exclusion. Columns provid and solution_id.
        solution_id is the folding panel.

    Returns
    -------
    cleared, updated : int
        Asteroids left with no selected panel, and folding lines rewritten.
    """
    kept_panels = {}
    for row in kept.itertuples(index=False):
        kept_panels.setdefault(str(row.provid), set()).add(str(int(row.solution_id)))
    kept_provids = set(kept_panels)

    with open(path, encoding="utf-8") as handle:
        lines = handle.readlines()
    seen_figures = set()
    rewritten = []
    updated = 0
    cleared = 0
    for line in lines:
        raw = line.rstrip("\n")
        if not raw.strip():
            rewritten.append(line if line.endswith("\n") else line + "\n")
            continue
        figure, _, classes = raw.partition("\t")
        figure = figure.strip()
        if figure in seen_figures:
            updated += 1
            continue
        seen_figures.add(figure)
        stem = figure[:-len("_folding.webp")] if figure.endswith("_folding.webp") else figure
        provid = stem.replace("_", " ")
        tokens = [token.strip() for token in classes.split(",") if token.strip()]
        had_panel = any(token in PANEL_MARKS for token in tokens)
        retained = kept_panels.get(provid, set())
        # A selected panel stays only when that solution is still kept.
        # Other selected panels of the same asteroid are left in place.
        if had_panel:
            tokens = [
                token for token in tokens
                if token not in PANEL_MARKS or token in retained
            ]
            if not any(token in PANEL_MARKS for token in tokens):
                if provid not in kept_provids:
                    cleared += 1
        # A figure with no remaining class is dropped. mics_OI.py treats a
        # missing line and a line with no panel mark the same way.
        if not tokens:
            if classes.strip():
                updated += 1
            continue
        new_classes = ",".join(tokens)
        if new_classes != classes.strip():
            updated += 1
        rewritten.append(f"{figure}\t{new_classes}\n")

    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        handle.writelines(rewritten)
    os.replace(tmp, path)
    return cleared, updated


def write_csv(table, path):
    """Write a CSV through a temporary file."""
    tmp = path + ".tmp"
    table.to_csv(tmp, index=False)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Remics driver
# ---------------------------------------------------------------------------
def mvroc_remics_OI():
    """Apply the manual solution classes and rewrite the MIC solution set.

    Must be launched from the pipeline/ directory.

    Stage: remics
    Upstream: solutions.csv, mics.csv, solution gallapp classification
    Downstream: taxonomies

    Command-line
    ------------
    python remics_OI.py all
    python remics_OI.py all force

    Returns
    -------
    None
    """
    args = [arg.strip() for arg in sys.argv[1:]]
    rest = [arg for arg in args if arg.lower() != "force"]
    if len(rest) != 1 or rest[0].lower() != "all" or len(args) - len(rest) > 1:
        print("Usage: python remics_OI.py all | python remics_OI.py all force")
        raise SystemExit(2)

    for path in (
        SOLUTIONS_CSV, MICS_CSV, GALLAPP_MULTI, GALLAPP_CLASSES, FOLDING_GALLAPP
    ):
        if not os.path.isfile(path):
            raise SystemExit(f"Missing upstream file: {path}")

    os.makedirs(OUT_DIR, exist_ok=True)
    log = open(LOG_FILE, "a", encoding="utf-8")
    sys.stdout = mv.LogOutput(sys.__stdout__, log)

    print(f"Output: {OUT_DIR}")
    print(f"Log: {LOG_FILE}")
    if any(arg.lower() == "force" for arg in args):
        print("force: the remics tables are rewritten")
    t0 = time.perf_counter()

    class_map = read_class_map(GALLAPP_CLASSES)
    classified = read_gallapp_multi(GALLAPP_MULTI, class_map)
    solutions = pd.read_csv(SOLUTIONS_CSV)
    solutions["provid"] = solutions["provid"].astype(str).str.strip()
    solutions["solution_id"] = solutions["solution_id"].astype(int)
    mics = pd.read_csv(MICS_CSV)
    mics["provid"] = mics["provid"].astype(str).str.strip()
    print(f"Solutions: {len(solutions):,}")
    print(f"Classified figures: {len(classified):,}")
    print(f"MIC asteroids: {len(mics):,}")

    rows = []
    excluded = []
    n_unclassified = 0
    n_unscored = 0
    for row in solutions.itertuples(index=False):
        provid = str(row.provid)
        solution_id = int(row.solution_id)
        figure = figure_name(provid, solution_id)
        letters = classified.get(figure)
        if letters is None:
            n_unclassified += 1
            print(f"  unclassified: {provid} S{solution_id}")
            letters = []
        excluded_flag = "e" in letters
        classes = class_string(letters) if letters else ""
        score = np.nan
        if not excluded_flag and letters:
            series = pd.Series(row._asdict())
            n_points, f_miss, amp_ratio = fold_measurements(provid, solution_id, series)
            score = quality_score(letters, f_miss, n_points, amp_ratio)
            if not np.isfinite(score) and (scoring_letters(letters) - {"j", "g"}):
                n_unscored += 1
                print(f"  Q not assigned: {provid} S{solution_id}")
        if excluded_flag:
            excluded.append((provid, solution_id, figure))
            continue
        rows.append(
            {
                "provid": provid,
                "solution_id": solution_id,
                "folding_classes": classes,
                "class_band": class_band(classes),
                "Q": score,
                "band": quality_band(score),
            }
        )

    remics = pd.DataFrame(rows, columns=RESULTS_COLUMNS)
    write_csv(remics, RESULTS_CSV)
    print(f"Wrote {len(remics):,} rows to {RESULTS_CSV}")

    excluded_keys = {(provid, solution_id) for provid, solution_id, _figure in excluded}
    kept = solutions[
        ~solutions.apply(
            lambda item: (str(item["provid"]), int(item["solution_id"])) in excluded_keys,
            axis=1,
        )
    ].copy()
    write_csv(kept, SOLUTIONS_CSV)
    print(f"Excluded solutions: {len(excluded):,}")
    print(f"solutions.csv now has {len(kept):,} rows")

    new_mics = rewrite_mics(mics, kept)
    write_csv(new_mics, MICS_CSV)
    n_removed_bodies = len(mics) - len(new_mics)
    print(f"MIC asteroids removed: {n_removed_bodies:,}")
    print(f"mics.csv now has {len(new_mics):,} asteroids")

    n_figures = 0
    n_shapes = 0
    for provid, solution_id, _figure in excluded:
        n_figures += int(remove_file(solution_figure_path(provid, solution_id)))
        n_shapes += int(remove_file(shapefits_figure_path(provid, solution_id)))
    print(f"Solution figures deleted: {n_figures:,}")
    print(f"Shapefit figures deleted: {n_shapes:,}")

    n_cleared, n_updated = rewrite_folding_selection(FOLDING_GALLAPP, kept)
    print(f"Folding lines updated in {FOLDING_GALLAPP}: {n_updated:,}")
    print(f"Asteroids left with no selected panel: {n_cleared:,}")
    print(f"Solution classification left unchanged: {GALLAPP_MULTI}")

    scored = remics["Q"].notna()
    print()
    print("====================")
    print("Remics summary")
    print("====================")
    print(f"  Solutions read: {len(solutions):,}")
    print(f"  Excluded: {len(excluded):,}")
    print(f"  Solutions kept: {len(kept):,}")
    print(f"  MIC asteroids kept: {len(new_mics):,}")
    print(f"  Unclassified: {n_unclassified:,}")
    print(f"  Classified without Q: {n_unscored:,}")
    print(f"  Scored solutions: {int(scored.sum()):,}")
    for band in ("A", "B", "C", "D"):
        print(f"  Band {band}: {int((remics['band'] == band).sum()):,}")
    for band, pattern in CLASS_BANDS.items():
        selected, out_dir = copy_selection(remics, pattern, SOLUTION_FIG_DIR, OUT_DIR)
        print(f"  Class band {band}: {len(selected):,} -> {out_dir}")
    print(f"Done in {(time.perf_counter() - t0) / 60.0:.1f} m -> {OUT_DIR}")


if __name__ == "__main__":
    mvroc_remics_OI()
