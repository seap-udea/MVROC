#!/usr/bin/env python3
"""Compute an automatic quality score for every retained rotation solution.

Run from pipeline/: ``python scores.py all``.
"""

import argparse
import os
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

import mvroc_common as mv
from remics_OI import quality_band

SOLUTIONS_CSV = Path("outputs/solutions/solutions.csv")
FOLDINGS_CSV = Path("outputs/foldings/foldings.csv")
FOLDING_DATA_DIR = Path("outputs/foldings/foldings_data")
OUT_DIR = Path("outputs/scores")
RESULTS_CSV = OUT_DIR / "scores.csv"
SOLUTION_FIG_DIR = Path("outputs/solutions/solutions_figures")
BANDS = "ABCD"

FILTERS = ("u", "g", "r", "i", "z", "y")
PHASE_BINS = 20
PERIOD_TOLERANCE_H = 0.00005 + 1e-12

RESULTS_COLUMNS = [
    "provid", "solution_id", "p_rot_h", "amp", "scatter",
    "chi2_nu", "mean_H_err", "n_points", "empty_phase_bins", "phase_bins",
    "missing_phase_fraction", "max_phase_gap", "scatter_over_amp",
    "mean_error_over_amp", "penalty_scatter", "penalty_chi2",
    "penalty_error", "penalty_phase", "penalty_count", "MQ", "band_MQ",
]


def _linear_penalty(value, good, bad):
    return float(np.clip((value - good) / (bad - good), 0.0, 1.0))


def score_metrics(amp, scatter, chi2_nu, mean_error, n_points,
                  missing_phase_fraction, max_phase_gap):
    """Return the normalised indicators, MQ (1 best, 9 worst) and its band."""
    values = np.asarray(
        [amp, scatter, chi2_nu, mean_error, n_points,
         missing_phase_fraction, max_phase_gap],
        dtype=float,
    )
    if not np.all(np.isfinite(values)):
        raise ValueError("Score inputs must be finite")
    if amp <= 0 or scatter < 0 or chi2_nu < 0 or mean_error <= 0:
        raise ValueError("Invalid amplitude, scatter, chi-squared or mean error")
    if n_points < 1 or n_points != int(n_points):
        raise ValueError("n_points must be a positive integer")
    if not 0 <= missing_phase_fraction <= 1 or not 0 <= max_phase_gap <= 1:
        raise ValueError("Phase metrics must be between 0 and 1")

    scatter_ratio = scatter / amp
    error_ratio = mean_error / amp
    penalties = {
        "penalty_scatter": _linear_penalty(scatter_ratio, 0.05, 0.30),
        "penalty_chi2": _linear_penalty(np.log10(max(chi2_nu, 1.0)), 0.0, 1.0),
        "penalty_error": _linear_penalty(error_ratio, 0.02, 0.25),
        "penalty_phase": max(
            _linear_penalty(missing_phase_fraction, 0.0, 0.5),
            _linear_penalty(max_phase_gap, 0.1, 0.5),
        ),
        "penalty_count": _linear_penalty(100.0 - n_points, 0.0, 80.0),
    }
    weighted = 0.5 * np.mean(list(penalties.values())) + 0.5 * max(penalties.values())
    mq = float(1.0 + 8.0 * weighted)
    return {
        "scatter_over_amp": scatter_ratio,
        "mean_error_over_amp": error_ratio,
        **penalties,
        "MQ": mq,
        "band_MQ": quality_band(mq),
    }


def folding_metrics(path, expected_counts):
    """Measure errors and phase coverage in the original folding panel."""
    table = pd.read_csv(path, usecols=["phase", "H_err", "filt"])
    if table.empty:
        raise ValueError(f"{path}: empty folding table")
    phase = pd.to_numeric(table["phase"], errors="raise").to_numpy(dtype=float)
    error = pd.to_numeric(table["H_err"], errors="raise").to_numpy(dtype=float)
    if not np.all(np.isfinite(phase)) or np.any((phase < 0) | (phase >= 1)):
        raise ValueError(f"{path}: phase must be finite and in [0, 1)")
    if not np.all(np.isfinite(error)) or np.any(error <= 0):
        raise ValueError(f"{path}: H_err must be finite and positive")
    counts = table["filt"].value_counts()
    if table["filt"].isna().any() or not set(counts.index).issubset(FILTERS):
        raise ValueError(f"{path}: invalid filter")
    for band in FILTERS:
        if int(counts.get(band, 0)) != expected_counts[band]:
            raise ValueError(f"{path}: {band}-band count does not match solutions.csv")

    bins = np.floor(phase * PHASE_BINS).astype(int)
    empty_bins = PHASE_BINS - len(np.unique(bins))
    ordered = np.sort(phase)
    max_gap = np.diff(np.append(ordered, ordered[0] + 1.0)).max()
    return {
        "mean_H_err": float(np.mean(error)),
        "n_points": len(phase),
        "empty_phase_bins": empty_bins,
        "phase_bins": PHASE_BINS,
        "missing_phase_fraction": empty_bins / PHASE_BINS,
        "max_phase_gap": float(max_gap),
    }


def build_scores(solutions, foldings, data_dir):
    """Score each solution after checking its original panel and period."""
    solution_columns = {"provid", "solution_id", "folding_data", "p_rot_h", "amp",
                        "scatter", "chi2_nu", *(f"n_obs_{band}" for band in FILTERS)}
    folding_columns = {"provid", "p_rot_fold_h"}
    for table, required, name in (
        (solutions, solution_columns, "solutions.csv"),
        (foldings, folding_columns, "foldings.csv"),
    ):
        missing = required - set(table.columns)
        if missing:
            raise ValueError(f"{name}: missing columns {sorted(missing)}")
    solutions = solutions.copy()
    foldings = foldings.copy()
    for table, name in ((solutions, "solutions.csv"), (foldings, "foldings.csv")):
        if table["provid"].isna().any() or (table["provid"].astype(str).str.strip() == "").any():
            raise ValueError(f"{name}: empty provid")
        table["provid"] = table["provid"].astype(str).str.strip()

    ids = pd.to_numeric(solutions["solution_id"], errors="raise")
    if ids.isna().any() or (~np.isfinite(ids)).any() or (ids < 1).any() or (ids % 1 != 0).any():
        raise ValueError("solutions.csv: solution_id must contain positive integers")
    solutions["solution_id"] = ids.astype(int)
    if solutions.duplicated(["provid", "solution_id"]).any():
        raise ValueError("solutions.csv: duplicate solution identifiers")
    if solutions.empty:
        raise ValueError("solutions.csv has no solutions")

    foldings["solution_id"] = foldings.groupby("provid", sort=False).cumcount() + 1
    merged = solutions.merge(
        foldings[["provid", "solution_id", "p_rot_fold_h"]],
        on=["provid", "solution_id"], how="left", validate="one_to_one",
        sort=False,
    )
    rows = []
    for row in merged.itertuples(index=False):
        identifier = f"{row.provid} S{row.solution_id}"
        period = float(row.p_rot_h)
        folding_period = float(row.p_rot_fold_h)
        if (not np.isfinite(period) or period <= 0 or not np.isfinite(folding_period)
                or abs(period - folding_period) > PERIOD_TOLERANCE_H):
            raise ValueError(f"{identifier}: folding panel period does not match the solution")
        counts = {}
        for band in FILTERS:
            count = float(getattr(row, f"n_obs_{band}"))
            if not np.isfinite(count) or count < 0 or not count.is_integer():
                raise ValueError(f"{identifier}: invalid {band}-band count")
            counts[band] = int(count)
        name = str(row.folding_data).strip()
        if not name or name.lower() == "nan":
            raise ValueError(f"{identifier}: missing folding_data")
        path = data_dir / name
        measured = folding_metrics(path, counts)
        scored = score_metrics(
            float(row.amp), float(row.scatter), float(row.chi2_nu),
            measured["mean_H_err"], measured["n_points"],
            measured["missing_phase_fraction"], measured["max_phase_gap"],
        )
        rows.append({
            "provid": row.provid, "solution_id": row.solution_id,
            "p_rot_h": period,
            "amp": float(row.amp), "scatter": float(row.scatter),
            "chi2_nu": float(row.chi2_nu), **measured, **scored,
        })
    return pd.DataFrame(rows, columns=RESULTS_COLUMNS)


def link_band_figures(scores, figures_dir, out_dir):
    """Rebuild scores_figures_<band> with links to each solution figure."""
    figures = [
        figures_dir / f"{mv.slug(row.provid)}_S{row.solution_id}_solution.webp"
        for row in scores.itertuples(index=False)
    ]
    missing = [path.name for path in figures if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            f"{len(missing)} solution figures missing in {figures_dir}, e.g. {missing[0]}"
        )
    for band in BANDS:
        band_dir = out_dir / f"scores_figures_{band}"
        band_dir.mkdir(parents=True, exist_ok=True)
        for entry in band_dir.iterdir():
            if entry.is_symlink():
                entry.unlink()
    for figure, band in zip(figures, scores["band_MQ"]):
        band_dir = out_dir / f"scores_figures_{band}"
        (band_dir / figure.name).symlink_to(os.path.relpath(figure, band_dir))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["all"], help="Recompute all scores")
    parser.parse_args()
    scores = build_scores(
        pd.read_csv(SOLUTIONS_CSV), pd.read_csv(FOLDINGS_CSV), FOLDING_DATA_DIR
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=OUT_DIR, delete=False
        ) as handle:
            temporary = Path(handle.name)
            scores.to_csv(handle, index=False)
        os.replace(temporary, RESULTS_CSV)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    link_band_figures(scores, SOLUTION_FIG_DIR, OUT_DIR)
    print(f"Wrote {len(scores)} solution scores to {RESULTS_CSV}")
    print(f"Linked figures in {OUT_DIR}/scores_figures_<band>")
    print(f"MQ range: {scores['MQ'].min():.3f}--{scores['MQ'].max():.3f} (1 best, 9 worst)")
    bands = scores["band_MQ"].value_counts()
    print("Bands: " + ", ".join(f"{band}={bands.get(band, 0)}" for band in BANDS))


if __name__ == "__main__":
    main()
