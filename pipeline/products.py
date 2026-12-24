#!/usr/bin/env python3
"""Write the public MVROC products from the catalogue stage.

Stage: products
Upstream: mvroc (outputs/mvroc/mvroc.csv and pipeline-counts.tex),
classification, mois, mics, foldings figures and solutions figures
Downstream: none; last stage

Usage (always from the pipeline/ directory):

    python products.py all

Reads the catalogue and the classification figures already written by the
pipeline. Writes the public products under ../products/: the orbital-class
histogram, the folding and solution figures used for public classification,
the literature-period figure, a dated catalogue release, mvroc_latest.csv,
RELEASE.md and mvroc_quickstart.ipynb in ../products/. The stage log is
outputs/products/products.log.
"""

import datetime
import json
import os
import re
import shutil
import sys
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import classification as cl
import mvroc as mc
import mvroc_common as mv

# ---------------------------------------------------------------------------
# Products constants
# ---------------------------------------------------------------------------
OUT_DIR = "outputs/products"
LOG_FILE = f"{OUT_DIR}/products.log"
PRODUCTS_DIR = "../products"
GALLERY_DIR = f"{PRODUCTS_DIR}/gallery"
FIGURES_DIR = f"{PRODUCTS_DIR}/figures"
RELEASES_DIR = f"{PRODUCTS_DIR}/releases"
HISTOGRAM_PNG = f"{GALLERY_DIR}/orbital_distribution.png"
LITERATURE_PNG = f"{GALLERY_DIR}/mvroc_vs_literature_periods.png"
NOTEBOOK_FILE = f"{PRODUCTS_DIR}/mvroc_quickstart.ipynb"
RELEASE_MD = f"{PRODUCTS_DIR}/RELEASE.md"
LATEST_LINK = f"{PRODUCTS_DIR}/mvroc_latest.csv"
STALE_PRODUCTS = [
    f"{RELEASES_DIR}/mvroc_latest.csv",
    f"{RELEASES_DIR}/read_mvroc.ipynb",
]
MVROC_CSV = mc.RESULTS_CSV
COUNTS_TEX = mc.COUNTS_TEX
MOIS_PARQUET = mv.MOIS_PARQUET
MICS_CSV = mv.MICS_CSV
FOLDING_FIGURES = "outputs/foldings/foldings_figures"
SOLUTION_FIGURES = "outputs/solutions/solutions_figures"
PUBLIC_FOLDING_FIGURES = f"{FIGURES_DIR}/folding_figures"
PUBLIC_SOLUTION_FIGURES = f"{FIGURES_DIR}/solution_figures"
UPSTREAM_FILES = [
    MVROC_CSV,
    COUNTS_TEX,
    mc.CLASSIFICATION_CSV,
    mc.ORBITS_CSV,
    MOIS_PARQUET,
    MICS_CSV,
]
RELEASE_TABLE = [
    ("Observation rows", "NumObsRows"),
    ("Rubin designations matched to the MPC", "NumRubin"),
    ("Distinct MPC objects", "NumMPC"),
    ("MOI Rubin designations (at least 100 observations)", "NumMOIs"),
    ("MOI observations", "NumMOIObs"),
    ("MIC asteroids (visual selection)", "NumMICs"),
    ("Rotation solutions", "NumSols"),
    ("MIC with a Greenstreet flag", "NumGreenstreet"),
    ("MIC with an SBDB flag", "NumSBDB"),
    ("MIC with either literature flag", "NumLit"),
    ("MIC without a literature flag", "NumNoLit"),
]
UPSTREAM_DIRS = [FOLDING_FIGURES, SOLUTION_FIGURES]

# ---------------------------------------------------------------------------
# Orbital-class histogram
# ---------------------------------------------------------------------------
def shared_class_order(panel_counts):
    """Orbital classes present in at least one histogram panel.

    Parameters
    ----------
    panel_counts : list of pandas.Series
        Class counts of each panel, indexed by CLASS_ORDER.

    Returns
    -------
    list of str
        Classes in CLASS_ORDER that have a positive count in any panel.

    Examples
    --------
    >>> shared_class_order([pd.Series({"ATE": 1, "MBA": 3}), pd.Series({"ATE": 0, "MBA": 2})])
    ['ATE', 'MBA']
    """
    present = pd.Series(0, index=cl.CLASS_ORDER, dtype=int)
    for counts in panel_counts:
        present = present.add(counts.reindex(cl.CLASS_ORDER, fill_value=0), fill_value=0)
    return list(present[present > 0].index)


def percent_label(value, total):
    """Percentage of a class count, with two significant digits.

    Parameters
    ----------
    value : int
        Objects in the class.
    total : int
        Objects in the panel.

    Returns
    -------
    str
        Percentage followed by %. A zero count or an empty panel is 0%.

    Examples
    --------
    >>> percent_label(278156, 297959)
    '93%'
    >>> percent_label(39, 297959)
    '0.013%'
    >>> percent_label(0, 739)
    '0%'
    """
    if total <= 0 or value <= 0:
        return "0%"
    return f"{100.0 * float(value) / float(total):.2g}%"


def draw_class_panel(ax, counts, title, show_xlabel):
    """Draw one orbital-class histogram panel.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Panel that receives the bars.
    counts : pandas.Series
        Class counts on the shared class axis. A zero count is drawn
        as an empty bar and labelled with 0 and 0%.
    title : str
        Panel title.
    show_xlabel : bool
        Write the class labels and the axis title. False on the upper
        panels of the shared x-axis.

    Returns
    -------
    None
        Draws the bars, labels and log axis on ax.

    Examples
    --------
    >>> fig, ax = plt.subplots()
    >>> draw_class_panel(ax, pd.Series({"MBA": 3, "ATE": 0}), "All", True)
    >>> plt.close(fig)
    """
    x_positions = np.arange(len(counts))
    values = counts.to_numpy()
    total = int(values.sum())
    # --> A log axis cannot show a bar of height zero. Keep the class on
    #     the shared axis and mark the empty count with a null bar.
    bars = ax.bar(
        x_positions,
        np.where(values > 0, values, np.nan),
        color="steelblue",
        edgecolor="black",
        width=0.7,
    )
    tick_labels = [cl.CLASS_DISPLAY.get(code, code) for code in counts.index]
    ax.set_xticks(x_positions)
    ax.set_xticklabels(tick_labels, rotation=45, ha="right")
    ax.set_yscale("log")
    ax.set_ylabel("Number")
    ax.set_title(title)
    ax.grid(axis="y", which="both", linestyle="--", alpha=0.3)
    ax.set_axisbelow(True)
    positive = values[values > 0]
    if len(positive):
        ax.set_ylim(0.8, positive.max() * 5)
    if show_xlabel:
        ax.set_xlabel("Orbital class")
    else:
        ax.tick_params(labelbottom=False)
    baseline = ax.get_ylim()[0]
    for bar, value in zip(bars, values):
        label = f"{int(value):,}\n{percent_label(value, total)}"
        if value > 0:
            ax.annotate(
                label,
                xy=(bar.get_x() + bar.get_width() / 2, value),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7,
            )
        else:
            ax.annotate(
                label,
                xy=(bar.get_x() + bar.get_width() / 2, baseline),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7,
                color="0.35",
            )


def save_png(fig, path, skip_watermark=()):
    """Write a PNG with the MVROC watermark on every main axes.

    Parameters
    ----------
    fig : matplotlib.figure.Figure
        Figure to save (closed after writing).
    path : str
        Output path (.png).
    skip_watermark : sequence of matplotlib.axes.Axes
        Main axes that keep the figure free of the watermark.

    Returns
    -------
    str
        Path written.

    Examples
    --------
    >>> fig, ax = plt.subplots()
    >>> ax.plot([0, 1], [0, 1])
    >>> save_png(fig, "../products/gallery/_tmp_demo.png")
    '../products/gallery/_tmp_demo.png'
    """
    fig.canvas.draw()
    inset_ids = {
        id(child) for ax in fig.axes for child in getattr(ax, "child_axes", ())
    }
    skip_ids = {id(ax) for ax in skip_watermark}
    for ax in fig.axes:
        is_colorbar = (
            ax.get_label() == "<colorbar>"
            or getattr(ax, "_colorbar", None) is not None
        )
        if id(ax) in inset_ids or id(ax) in skip_ids or is_colorbar:
            continue
        ax.text(
            1,
            1,
            "MVROC",
            rotation=270,
            ha="left",
            va="top",
            transform=ax.transAxes,
            color="pink",
            alpha=0.55,
            fontsize=12,
            zorder=100,
        )
    fig.savefig(path, dpi=mv.DPI)
    plt.close(fig)
    return path


def literature_period_pairs(catalogue):
    """Catalogue solutions that have a published rotation period.

    Parameters
    ----------
    catalogue : pandas.DataFrame
        mvroc.csv, with p_rot_h, H_r and the literature period columns.

    Returns
    -------
    pandas.DataFrame
        One row per solution and literature source. Columns provid,
        p_rot_h, p_literature_h, H_r and literature_catalog.

    Examples
    --------
    >>> literature_period_pairs(pd.read_csv(MVROC_CSV)).literature_catalog.nunique() >= 1
    True
    """
    rows = []
    sources = (
        ("g2026", "g2026_period_lsm_hr", "g2026_period_fourier_hr"),
        ("sbdb", "sbdb_rot_per", None),
    )
    for catalog, primary, fallback in sources:
        period = pd.to_numeric(catalogue[primary], errors="coerce")
        if fallback is not None:
            period = period.fillna(pd.to_numeric(catalogue[fallback], errors="coerce"))
        part = catalogue.loc[period.notna() & (period > 0), ["provid", "p_rot_h", "H_r"]].copy()
        part["p_literature_h"] = period.loc[part.index]
        part["literature_catalog"] = catalog
        rows.append(part)
    if not rows:
        return pd.DataFrame(
            columns=["provid", "p_rot_h", "H_r", "p_literature_h", "literature_catalog"]
        )
    return pd.concat(rows, ignore_index=True)


def literature_periods_plot(catalogue):
    """Plot catalogue periods against Greenstreet et al. and SBDB.

    Parameters
    ----------
    catalogue : pandas.DataFrame
        mvroc.csv of the current release.

    Returns
    -------
    str
        Path of the written PNG.

    Examples
    --------
    >>> literature_periods_plot(pd.read_csv(MVROC_CSV))
    '../products/gallery/mvroc_vs_literature_periods.png'
    """
    pairs = literature_period_pairs(catalogue)
    if pairs.empty:
        raise SystemExit("No literature rotation periods in the catalogue.")

    x_all = pairs["p_literature_h"].to_numpy(dtype=float)
    y_all = pairs["p_rot_h"].to_numpy(dtype=float)
    h_all = pd.to_numeric(pairs["H_r"], errors="coerce").to_numpy(dtype=float)
    lo = max(float(min(x_all.min(), y_all.min()) * 0.7), 0.1)
    hi = float(max(x_all.max(), y_all.max()) * 1.4)
    line = np.array([lo, hi])
    panels = (
        ("g2026", "o", "Greenstreet et al."),
        ("sbdb", "s", "SBDB"),
    )
    h_finite = h_all[np.isfinite(h_all)]
    if len(h_finite) == 0:
        h_vmin, h_vmax = 14.0, 20.0
    else:
        h_vmin = float(np.nanpercentile(h_finite, 5))
        h_vmax = float(np.nanpercentile(h_finite, 95))
        if h_vmax <= h_vmin:
            h_vmax = h_vmin + 1.0

    fig = plt.figure(figsize=(12.4, 6.4))
    axes = [
        fig.add_subplot(1, 2, 1),
        fig.add_subplot(1, 2, 2),
    ]
    axes[1].sharex(axes[0])
    axes[1].sharey(axes[0])
    scatters = []
    for index, (ax, (catalog, marker, title)) in enumerate(zip(axes, panels)):
        part = pairs[pairs["literature_catalog"] == catalog]
        x = part["p_literature_h"].to_numpy(dtype=float)
        y = part["p_rot_h"].to_numpy(dtype=float)
        h = pd.to_numeric(part["H_r"], errors="coerce").to_numpy(dtype=float)
        n_obj = int(part["provid"].nunique()) if len(part) else 0
        n_sol = len(part)
        for _, group in part.groupby("provid", sort=False):
            if len(group) < 2:
                continue
            ordered = group.sort_values("p_rot_h")
            ax.plot(
                ordered["p_literature_h"].to_numpy(dtype=float),
                ordered["p_rot_h"].to_numpy(dtype=float),
                color="0.55",
                lw=0.8,
                alpha=0.45,
                zorder=2.5,
            )
        has_h = np.isfinite(h)
        if np.any(has_h):
            scatter = ax.scatter(
                x[has_h],
                y[has_h],
                s=42.0,
                c=h[has_h],
                cmap=plt.cm.viridis_r,
                vmin=h_vmin,
                vmax=h_vmax,
                marker=marker,
                zorder=3,
                edgecolors="0.15",
                linewidths=0.45,
                alpha=0.9,
            )
            scatters.append(scatter)
        if np.any(~has_h):
            ax.scatter(
                x[~has_h],
                y[~has_h],
                s=42.0,
                color="0.65",
                marker=marker,
                zorder=2.8,
                edgecolors="0.15",
                linewidths=0.45,
                alpha=0.85,
            )
        ax.plot(line, line, color="0.45", lw=1.2, label="1:1", zorder=2)
        ax.plot(line, 2.0 * line, color="C1", lw=1, ls="--", label="2:1", zorder=2)
        ax.plot(line, 0.5 * line, color="C2", lw=1, ls="--", label="1:2", zorder=2)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_xlabel(r"Literature $P_{\mathrm{rot}}$ [h]")
        ax.grid(True, which="both", alpha=0.3)
        ax.set_box_aspect(1)
        if index == 0:
            ax.legend(loc="upper left", frameon=True, fontsize=7.5)
        ax.set_title(f"{title} ({n_obj} asteroids, {n_sol} solutions)")

    axes[0].set_ylabel(r"MVROC folding solution $P_{\mathrm{rot}}$ [h]")
    plt.setp(axes[1].get_yticklabels(), visible=False)
    fig.subplots_adjust(left=0.08, right=0.90, top=0.90, bottom=0.12, wspace=0.06)
    if scatters and np.any(np.isfinite(h_all)):
        cax = fig.add_axes([0.92, 0.18, 0.015, 0.62])
        cbar = fig.colorbar(scatters[0], cax=cax)
        cbar.set_label(r"$H_r$ [mag]")
    return save_png(fig, LITERATURE_PNG, skip_watermark=(axes[0],))


def orbital_distribution_plot(classified, moi_provids, mic_provids):
    """Plot orbital classes for all objects, the MOI and the MIC.

    Parameters
    ----------
    classified : pandas.DataFrame
        Output of mvroc.classified_objects().
    moi_provids, mic_provids : set of str
        Rubin designations in the MOI and in the MIC.

    Returns
    -------
    str
        Path of the written PNG.

    Examples
    --------
    >>> orbital_distribution_plot(mc.classified_objects(), {"1981 US22"}, {"1981 US22"})
    '../products/gallery/orbital_distribution.png'
    """
    panels = [
        (mc.sample_class_counts(classified), "All objects"),
        (mc.sample_class_counts(classified, moi_provids), "MVROC Objects of Interest (MOI)"),
        (mc.sample_class_counts(classified, mic_provids), "MVROC Objects in Catalog (MIC)"),
    ]
    classes = shared_class_order([counts for counts, _title in panels])
    fig, axes = plt.subplots(3, 1, figsize=(11, 12), sharex=True)
    for index, (ax, (counts, title)) in enumerate(zip(axes, panels)):
        draw_class_panel(
            ax,
            counts.reindex(classes, fill_value=0),
            title,
            show_xlabel=(index == len(panels) - 1),
        )
    fig.tight_layout()
    return save_png(fig, HISTOGRAM_PNG)

# ---------------------------------------------------------------------------
# Public copies and catalogue release
# ---------------------------------------------------------------------------
def copy_figure_dir(source, destination):
    """Replace a public figure folder with the current pipeline folder.

    Parameters
    ----------
    source : str
        Pipeline figure directory, including the gallapp class files.
    destination : str
        Public directory under ../products/figures/.

    Returns
    -------
    int
        Number of figure files copied, hidden gallapp files excluded.

    Examples
    --------
    >>> copy_figure_dir(FOLDING_FIGURES, PUBLIC_FOLDING_FIGURES) > 0
    True
    """
    if os.path.isdir(destination):
        shutil.rmtree(destination)
    shutil.copytree(source, destination)
    return sum(
        1
        for name in os.listdir(destination)
        if not name.startswith(".")
    )


def release_catalogue(release_date):
    """Copy mvroc.csv to a dated release and point mvroc_latest.csv at it.

    Parameters
    ----------
    release_date : str
        Release day as YYYYMMDD.

    Returns
    -------
    str
        Path of the dated catalogue file.

    Examples
    --------
    >>> release_catalogue("20261223")
    '../products/releases/mvroc_20261223.csv'
    """
    release_name = f"mvroc_{release_date}.csv"
    release_path = f"{RELEASES_DIR}/{release_name}"
    shutil.copy2(MVROC_CSV, release_path)
    if os.path.lexists(LATEST_LINK):
        os.remove(LATEST_LINK)
    os.symlink(f"releases/{release_name}", LATEST_LINK)
    return release_path


def read_pipeline_counts(path):
    """Read the reduction counts written for the paper.

    Parameters
    ----------
    path : str
        pipeline-counts.tex written by mvroc.py all.

    Returns
    -------
    dict
        Macro name -> value, with LaTeX spacing removed.

    Examples
    --------
    >>> read_pipeline_counts(COUNTS_TEX)["NumMICs"]
    '739'
    """
    counts = {}
    pattern = re.compile(r"\\newcommand\{\\([A-Za-z]+)\}\{(.+)\}$")
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            match = pattern.match(line.strip())
            if match is None:
                continue
            value = match.group(2).replace(r"\xspace", "").replace("~", " ")
            counts[match.group(1)] = value.strip()
    return counts


def comma_int(value):
    """Integer with thousands separators.

    Parameters
    ----------
    value : int or float
        Count to format.

    Returns
    -------
    str
        Decimal text with a comma every three digits.

    Examples
    --------
    >>> comma_int(1148)
    '1,148'
    """
    return f"{int(value):,}"


def compact_number(value):
    """Catalogue range value with the decimals used in the release summary.

    Parameters
    ----------
    value : float
        Minimum, median or maximum of a catalogue quantity.

    Returns
    -------
    str
        Three decimals below 1, two decimals from 1 to 100, and one
        decimal from 100 upward.

    Examples
    --------
    >>> compact_number(0.08678)
    '0.087'
    >>> compact_number(8.985)
    '8.99'
    >>> compact_number(234.32)
    '234.3'
    """
    value = float(value)
    if abs(value) >= 100:
        return f"{value:.1f}"
    if abs(value) >= 1:
        return f"{value:.2f}"
    return f"{value:.3f}"


def period_number(value):
    """Rotation period with the decimals used in the release summary.

    Parameters
    ----------
    value : float
        Period in hours.

    Returns
    -------
    str
        Three decimals below 1 h, otherwise two decimals with a trailing
        zero kept when the hundredths digit is zero.

    Examples
    --------
    >>> period_number(0.0825)
    '0.083'
    >>> period_number(48.0)
    '48.0'
    """
    value = float(value)
    if abs(value) < 1:
        return f"{value:.3f}"
    text = f"{value:.2f}"
    if text.endswith("0") and not text.endswith(".00"):
        return text[:-1]
    if text.endswith(".00"):
        return text[:-1]
    return text


def sample_lines(release_path):
    """Sample statistics of one catalogue release.

    Parameters
    ----------
    release_path : str
        Dated catalogue CSV.

    Returns
    -------
    list of str
        Markdown lines of the Sample section.

    Examples
    --------
    >>> sample_lines("../products/releases/mvroc_20261223.csv")[0]
    '## Sample'
    """
    table = pd.read_csv(release_path)
    objects = table.drop_duplicates("provid")
    n_solutions = len(table)
    n_asteroids = table["provid"].nunique()
    n_columns = len(table.columns)
    epoch_ini = str(table["epoch_utc_ini"].min())[:10]
    epoch_end = str(table["epoch_utc_end"].max())[:10]
    n_obs = objects["n_obs"]
    numbered = int(objects["permid"].notna().sum())
    n_orbit = int(objects["a"].notna().sum())
    n_period = int(table["p_rot_h"].notna().sum())
    n_hr = int(objects["H_r"].notna().sum())
    n_gr = int(table["g-r"].notna().sum())
    n_tax = int((table["taxonomy_lsst"] != "no data").sum())
    solution_counts = table.groupby("provid").size().value_counts()

    lines = [
        "## Sample",
        "",
        f"The current release contains {comma_int(n_solutions)} solutions of "
        f"{comma_int(n_asteroids)} asteroids and {n_columns} columns. "
        f"The measurements run from {epoch_ini} to {epoch_end}. "
        f"Each asteroid has between {int(n_obs.min())} and {int(n_obs.max())} "
        f"measurements (median {int(round(float(n_obs.median())))}). "
        f"The sample contains {comma_int(n_obs.sum())} measurements in all. "
        f"{comma_int(numbered)} asteroids are numbered. "
        + (
            "An orbit and a rotation period are filled for every asteroid. "
            if n_orbit == n_asteroids and n_period == n_solutions
            else (
                f"An orbit is filled for {comma_int(n_orbit)} asteroids. "
                f"A rotation period is filled for {comma_int(n_period)} solutions. "
            )
        )
        + f"`H_r` is filled for {comma_int(n_hr)} asteroids. "
        f"`g-r` is filled for {comma_int(n_gr)} solutions. "
        f"A taxonomic class other than `no data` is filled for "
        f"{comma_int(n_tax)} solutions.",
        "",
        "The mean in each band is the average number of measurements among "
        "asteroids with at least one measurement in that band. The last row "
        "is the mean of `n_obs`.",
        "",
        "| Band | Asteroids with observations | Mean observations per asteroid |",
        "|---|---:|---:|",
    ]
    for band in "ugrizy":
        column = f"n_{band}"
        observed = objects[objects[column] > 0]
        lines.append(
            f"| {band} | {comma_int(len(observed))} | {observed[column].mean():.1f} |"
        )
    lines.append(
        f"| all | {comma_int(len(objects))} | {n_obs.mean():.1f} |"
    )

    ranges = [
        ("Measurements", n_obs, "int"),
        ("Observation span [d]", objects["obs_duration"], "compact"),
        ("Semimajor axis [au]", objects["a"], "compact"),
        ("Eccentricity", objects["e"], "e"),
        ("Inclination [deg]", objects["incl"], "incl"),
        ("$H_r$ [mag]", objects["H_r"], "mag"),
        ("Rotation period [h]", table["p_rot_h"], "period"),
    ]
    lines.extend(
        [
            "",
            "| Quantity | Minimum | Median | Maximum |",
            "|---|---:|---:|---:|",
        ]
    )
    for label, series, kind in ranges:
        values = [series.min(), series.median(), series.max()]
        if kind == "int":
            cells = [str(int(round(float(value)))) for value in values]
        elif kind == "e":
            cells = [f"{float(value):.3f}" for value in values]
        elif kind in ("incl", "mag"):
            cells = [f"{float(value):.2f}" for value in values]
        elif kind == "period":
            cells = [period_number(value) for value in values]
        else:
            cells = [compact_number(value) for value in values]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")

    words = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}
    clauses = []
    for n_sol in sorted(int(value) for value in solution_counts.index):
        count = comma_int(int(solution_counts.loc[n_sol]))
        word = words.get(n_sol, str(n_sol))
        if n_sol == 1:
            clauses.append(f"{count} asteroids have one solution")
        else:
            clauses.append(f"{count} have {word}")
    if len(clauses) == 1:
        sentence = clauses[0]
    else:
        sentence = ", ".join(clauses[:-1]) + " and " + clauses[-1]
    lines.extend(["", sentence + ".", ""])
    return lines


def write_release_md(release_path, counts):
    """Write the public summary of the latest catalogue release.

    The yield table follows the catalogue paper. The Sample section
    holds the catalogue statistics of this release. README.md stays a
    static column guide and does not repeat these counts.

    Parameters
    ----------
    release_path : str
        Dated catalogue file under ../products/releases/.
    counts : dict
        Macro name -> value, from read_pipeline_counts().

    Returns
    -------
    str
        Path of RELEASE.md.

    Examples
    --------
    >>> write_release_md("../products/releases/mvroc_20261223.csv", read_pipeline_counts(COUNTS_TEX))
    '../products/RELEASE.md'
    """
    release_name = os.path.basename(release_path)
    reduction_date = counts["ReductionDate"]
    lines = [
        "# MVROC release",
        "",
        f"The latest catalogue release is [`releases/{release_name}`](releases/{release_name}), "
        f"also reached as [`mvroc_latest.csv`](mvroc_latest.csv). "
        f"This file summarises the reduction of {reduction_date}.",
        "",
        "## Yields",
        "",
        "MOI is the sample of asteroids with at least 100 observations. "
        "MIC is the MVROC Objects in Catalog, the visually selected set. "
        "The literature rows count MIC asteroids whose folding figure carries "
        "a Greenstreet or SBDB flag.",
        "",
        "| Quantity | N |",
        "|---|---:|",
    ]
    for label, macro in RELEASE_TABLE:
        lines.append(f"| {label} | {counts[macro]} |")
    lines.extend(
        [
            "",
            f"The catalogue table has {counts['NumSols']} rows, one per rotation solution, "
            f"covering the {counts['NumMICs']} MIC asteroids. "
            f"Of the {counts['NumSols']} solutions, {counts['NumTaxCol']} have the colours "
            f"required for taxonomy, and {counts['NumTaxClass']} of those receive a letter class.",
            "",
        ]
    )
    lines.extend(sample_lines(release_path))
    lines.extend(
        [
            "Column meanings are in [`README.md`](README.md).",
            "",
        ]
    )
    with open(RELEASE_MD, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    return RELEASE_MD


def write_read_notebook():
    """Write the quickstart notebook that reads the latest catalogue.

    The notebook lives in ../products/, next to mvroc_latest.csv, so the
    reader opens that file by name. It keeps the catalogue read and the
    sample summary that the earlier quickstart used, without a literature
    period comparison: the current table has no published-period columns.

    Returns
    -------
    str
        Path of the notebook.

    Examples
    --------
    >>> write_read_notebook()
    '../products/mvroc_quickstart.ipynb'
    """
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# MVROC quickstart\n",
                    "\n",
                    "Open this notebook from `products/`. "
                    "`mvroc_latest.csv` is the current catalogue release. "
                    "Each row is one retained rotation solution. "
                    "Column meanings are in `README.md`.\n",
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [
                    "import pandas as pd\n",
                    "\n",
                    "mvroc = pd.read_csv(\"mvroc_latest.csv\")\n",
                    "print(len(mvroc), \"solutions\")\n",
                    "print(mvroc[\"provid\"].nunique(), \"asteroids\")\n",
                    "mvroc.head()\n",
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [
                    "mvroc[[\"provid\", \"solution_id\", \"p_rot_h\", \"orbit_class\", \"taxonomy_lsst\"]].head()\n",
                ],
            },
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "## Sample\n",
                    "\n",
                    "One asteroid can contribute more than one solution. "
                    "The orbital class is counted once per asteroid.\n",
                ],
            },
            {
                "cell_type": "code",
                "metadata": {},
                "execution_count": None,
                "outputs": [],
                "source": [
                    "objects = mvroc.drop_duplicates(\"provid\")\n",
                    "print(\"period [h]:\", mvroc[\"p_rot_h\"].min(), \"to\", mvroc[\"p_rot_h\"].max())\n",
                    "objects[\"orbit_class\"].value_counts()\n",
                ],
            },
        ],
    }
    with open(NOTEBOOK_FILE, "w", encoding="utf-8") as handle:
        json.dump(notebook, handle, indent=1)
        handle.write("\n")
    return NOTEBOOK_FILE

# ---------------------------------------------------------------------------
# Products driver
# ---------------------------------------------------------------------------
def mvroc_products():
    """Write the public pipeline products from the command line.

    Must be launched from the pipeline/ directory.

    Stage: products
    Upstream: mvroc
    Downstream: none; last stage

    Command-line
    ------------
    Exactly one positional argument:

    * all - write every public product of the current catalogue

    Examples
    --------
    python products.py all

    Inputs
    ------
    outputs/mvroc/mvroc.csv
        Catalogue table, one row per retained solution.
    outputs/mvroc/pipeline-counts.tex
        Reduction counts used by the paper and by RELEASE.md.
    outputs/classification/classification.csv, outputs/orbits/orbits.csv
        Orbital class of every matched object.
    outputs/mois/mois.parquet, outputs/mics/mics.csv
        MOI and MIC designations used by the histogram.
    outputs/foldings/foldings_figures/
        Folding figures and their gallapp classification files.
    outputs/solutions/solutions_figures/
        Solution figures and their gallapp classification files.

    Outputs
    -------
    ../products/gallery/orbital_distribution.png
        Orbital-class histograms of all objects, the MOI and the MIC.
    ../products/gallery/mvroc_vs_literature_periods.png
        Catalogue periods against Greenstreet et al. and SBDB.
    ../products/figures/folding_figures/
        Public copy of the folding figures.
    ../products/figures/solution_figures/
        Public copy of the solution figures.
    ../products/releases/mvroc_YYYYMMDD.csv
        Catalogue release dated with the day of this run.
    ../products/mvroc_latest.csv
        Symbolic link to the latest dated release.
    ../products/RELEASE.md
        Yields of the latest release, in the form of the paper table.
    ../products/mvroc_quickstart.ipynb
        Notebook that reads mvroc_latest.csv.
    outputs/products/products.log
        Same text as the terminal.

    Returns
    -------
    None
    """
    # --> Check command-line arguments.
    if len(sys.argv) != 2 or sys.argv[1].strip().lower() != "all":
        print("Usage: python products.py all")
        raise SystemExit(2)

    # --> Check that every upstream product exists.
    missing = [path for path in UPSTREAM_FILES if not os.path.isfile(path)]
    missing += [path for path in UPSTREAM_DIRS if not os.path.isdir(path)]
    if missing:
        raise SystemExit("Missing upstream product: " + ", ".join(missing))

    # --> Create the stage log and the public product directories.
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(GALLERY_DIR, exist_ok=True)
    os.makedirs(FIGURES_DIR, exist_ok=True)
    os.makedirs(RELEASES_DIR, exist_ok=True)
    log = open(LOG_FILE, "a", encoding="utf-8")
    sys.stdout = mv.LogOutput(sys.__stdout__, log)

    print(f"Output: {PRODUCTS_DIR}")
    print(f"Log: {LOG_FILE}")
    t0 = time.perf_counter()

    # --> Orbital-class histogram of all objects, the MOI and the MIC.
    classified = mc.classified_objects()
    moi_provids = set(
        pd.read_parquet(MOIS_PARQUET, columns=["provid"])["provid"].astype(str)
    )
    mic_provids = set(pd.read_csv(MICS_CSV, usecols=["provid"])["provid"].astype(str))
    figure = orbital_distribution_plot(classified, moi_provids, mic_provids)
    print(f"Histogram: {figure}")

    # --> Catalogue periods against the published rotation periods.
    catalogue = pd.read_csv(MVROC_CSV)
    literature_figure = literature_periods_plot(catalogue)
    print(f"Literature periods: {literature_figure}")

    # --> Public copies of the figures used for classification.
    n_folding = copy_figure_dir(FOLDING_FIGURES, PUBLIC_FOLDING_FIGURES)
    n_solution = copy_figure_dir(SOLUTION_FIGURES, PUBLIC_SOLUTION_FIGURES)
    print(f"Folding figures: {n_folding} -> {PUBLIC_FOLDING_FIGURES}")
    print(f"Solution figures: {n_solution} -> {PUBLIC_SOLUTION_FIGURES}")

    # --> Dated catalogue release and the link to the latest file.
    for stale in STALE_PRODUCTS:
        if os.path.lexists(stale):
            os.remove(stale)
    release_date = datetime.date.today().strftime("%Y%m%d")
    release_path = release_catalogue(release_date)
    print(f"Release: {release_path}")
    print(f"Latest: {LATEST_LINK} -> {os.readlink(LATEST_LINK)}")

    release_md = write_release_md(release_path, read_pipeline_counts(COUNTS_TEX))
    print(f"Release summary: {release_md}")

    notebook = write_read_notebook()
    print(f"Notebook: {notebook}")
    print(f"Done in {(time.perf_counter() - t0) / 60.0:.1f} m -> {PRODUCTS_DIR}")


if __name__ == "__main__":
    mvroc_products()
