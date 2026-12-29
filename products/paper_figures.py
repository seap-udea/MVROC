"""Figures of paper/mvroc-v1rs.tex built from the latest catalogue release.

Run from products/, either with `python paper_figures.py` or from
mvroc_quickstart.ipynb with `%run paper_figures.py`. The figures are written
to ../paper/figs/nb_*.png. The light-curve gallery also reads
../pipeline/outputs/solutions/solutions_data/ and is skipped without it.
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

FIGDIR = "../paper/figs"
DATADIR = "../pipeline/outputs/solutions/solutions_data"

CLASS_COLORS = {"S": "#D55E00", "C": "#0072B2", "X": "#009E73", "L": "#CC79A7",
                "D": "#8C564B", "B": "#E6AB02", "V": "#882255"}
BAND_COLORS = {"u": "#7b3294", "g": "#1b9e77", "r": "#d7301f",
               "i": "#e6a100", "z": "#8c510a", "y": "#404040"}
BAR = {"color": "#4682b4", "edgecolor": "k", "linewidth": 0.4}

# Effective wavelengths [nm] and AB absolute magnitudes of the Sun (Willmer 2018)
WAVE = {"u": 367.1, "g": 480.7, "r": 622.1, "i": 755.9, "z": 869.1, "y": 971.2}
SUN = {"u": 6.27, "g": 5.06, "r": 4.64, "i": 4.52, "z": 4.51, "y": 4.50}


def save(fig, name):
    fig.savefig(os.path.join(FIGDIR, name), bbox_inches="tight")
    plt.show()
    plt.close(fig)


def median_line(ax, values, fmt):
    med = np.nanmedian(values)
    ax.axvline(med, color="k", ls="--", lw=1, label="median " + fmt.format(med))
    ax.legend()


def single_class(mvroc):
    """Colour class of the asteroids with the same letter in every solution."""
    tax = mvroc[mvroc.taxonomy_lsst != "no data"]
    label = tax.groupby("provid").taxonomy_lsst.agg(
        lambda s: s.iloc[0] if s.nunique() == 1 else "mixed")
    return label[label.isin(CLASS_COLORS)]


def sample_figure(objects):
    fig, axes = plt.subplots(2, 2, figsize=(9, 6.2))

    ax = axes[0, 0]
    ax.hist(objects.n_obs, bins=np.arange(100, 801, 25), **BAR)
    median_line(ax, objects.n_obs, "{:.0f}")
    ax.set_xlabel("Observations per asteroid")

    ax = axes[0, 1]
    base = objects.obs_duration
    ax.hist(base, bins=np.logspace(np.log10(base.min()), np.log10(base.max()), 35), **BAR)
    median_line(ax, base, "{:.1f} d")
    ax.set_xscale("log")
    ax.set_xlabel("Observing baseline [d]")

    ax = axes[1, 0]
    ax.hist(objects.H_r.dropna(), bins=np.arange(6, 24.5, 0.5), **BAR)
    median_line(ax, objects.H_r, "{:.1f}")
    ax.set_xlabel(r"$H_r$ [mag]")

    ax = axes[1, 1]
    D = objects.D_km.dropna()
    ax.hist(D, bins=np.logspace(np.log10(D.min()), np.log10(D.max()), 40), **BAR)
    median_line(ax, D, "{:.2f} km")
    ax.set_xscale("log")
    ax.set_xlabel("Estimated diameter [km]")

    for ax in axes[:, 0]:
        ax.set_ylabel("Asteroids")
    fig.tight_layout()
    save(fig, "nb_sample.png")


def rotation_figure(mvroc):
    good = mvroc.band.isin(["A", "B"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))

    ax = axes[0]
    bins = np.logspace(np.log10(0.2), np.log10(48), 40)
    ax.hist([mvroc.p_rot_h[good], mvroc.p_rot_h[~good]], bins=bins, stacked=True,
            color=["#2b6ca3", "#c6d5e3"], edgecolor="k", linewidth=0.4,
            label=[f"use bands A-B ({good.sum()})", f"other solutions ({(~good).sum()})"])
    ax.axvline(2.2, color="k", ls="--", lw=1)
    ax.set_xscale("log")
    ax.set_xlabel("Rotation period [h]")
    ax.set_ylabel("Solutions")
    ax.legend()

    ax = axes[1]
    for band, color in [("D", "#d9d9d9"), ("C", "#fdb863"), ("B", "#80b1d3"), ("A", "#08519c")]:
        s = mvroc[mvroc.band == band]
        ax.scatter(s.p_rot_h, s.amp, s=9, color=color, label=f"{band} ({len(s)})")
    ax.axvline(2.2, color="k", ls="--", lw=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Rotation period [h]")
    ax.set_ylabel("Fitted amplitude [mag]")
    ax.legend(title="Use band")
    fig.tight_layout()
    save(fig, "nb_rotation.png")


def rotper_h_figure(mvroc):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.4), sharex=True, sharey=True)
    for ax, b in zip(axes.flat, "ugrizy"):
        s = mvroc[mvroc[f"H_{b}"].notna()]
        ax.scatter(s[f"H_{b}"], s.p_rot_h, s=5, color=BAND_COLORS[b], alpha=0.7)
        ax.axhline(2.2, color="k", ls="--", lw=1)
        ax.set_yscale("log")
        ax.set_title(f"{b}: {len(s)} solutions")
    for ax in axes[:, 0]:
        ax.set_ylabel("Rotation period [h]")
    for ax in axes[1, :]:
        ax.set_xlabel("Mean absolute magnitude [mag]")
    axes[0, 0].set_xlim(8, 25)
    fig.tight_layout()
    save(fig, "nb_rotper_vs_H.png")


def two_harmonic_curve(phase, H, err):
    """Weighted fit of two harmonics of the rotation frequency."""
    def design(x):
        return np.column_stack([np.ones_like(x)] + [
            f(2 * np.pi * k * x) for k in (1, 2) for f in (np.sin, np.cos)])

    w = 1.0 / np.clip(err, 0.01, None)
    coef = np.linalg.lstsq(design(phase) * w[:, None], H * w, rcond=None)[0]
    grid = np.linspace(0, 1, 400)
    return grid, design(grid) @ coef


def lightcurve_gallery(mvroc):
    """Six folded solutions. The stored magnitudes are already colour-shifted."""
    if not os.path.isdir(DATADIR):
        print(f"{DATADIR} not found: light-curve gallery skipped")
        return
    examples = [
        ("2025 MV71", 1, "ultra-fast rotator"),
        ("2025 ME15", 1, "quality A, large amplitude"),
        ("2021 GT91", 1, "quality A"),
        ("2015 OT178", 2, "elongated"),
        ("2020 QG72", 1, "Jupiter Trojan"),
        ("2014 WN510", 1, "trans-Neptunian object"),
    ]
    fig, axes = plt.subplots(3, 2, figsize=(10, 9.6))
    for ax, (provid, sol, note) in zip(axes.flat, examples):
        row = mvroc[(mvroc.provid == provid) & (mvroc.solution_id == sol)].iloc[0]
        name = f"{provid.replace(' ', '_')}_S{sol}_folding.csv"
        data = pd.read_csv(os.path.join(DATADIR, name))
        for band, part in data.groupby("filt"):
            ax.errorbar(part.phase, part.H, part.H_err, fmt=".", ms=4, lw=0.6,
                        color=BAND_COLORS[band], alpha=0.75, label=band)
        grid, model = two_harmonic_curve(
            data.phase.to_numpy(), data.H.to_numpy(), data.H_err.to_numpy())
        ax.plot(grid, model, "k", lw=1.5)
        lo, hi = np.percentile(data.H, [1, 99])
        ax.set_ylim(hi + 0.35 * (hi - lo), lo - 0.35 * (hi - lo))
        period = row.p_rot_h
        text = f"{period * 60:.1f} min" if period < 1 else f"{period:.2f} h"
        ax.set_title(f"{provid} (S{sol}): P = {text}, {note}", fontsize=9.5)
        ax.legend(ncol=5, loc="lower center", fontsize=7.5)
    for ax in axes[:, 0]:
        ax.set_ylabel(r"$H$ (reference filter) [mag]")
    for ax in axes[2, :]:
        ax.set_xlabel("Rotation phase")
    fig.tight_layout()
    save(fig, "nb_lightcurves.png")


def shapes_figure(mvroc):
    good = mvroc.band.isin(["A", "B"])
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))

    ax = axes[0]
    bins = np.arange(1.0, 4.01, 0.1)
    ax.hist(mvroc.a_over_b, bins=bins, color="#c6d5e3", edgecolor="k", lw=0.4, label="all")
    ax.hist(mvroc.a_over_b[good], bins=bins, color="#2b6ca3", edgecolor="k", lw=0.4,
            label="use bands A-B")
    ax.set_xlabel("Ellipsoid axis ratio a/b")
    ax.set_ylabel("Solutions")
    ax.legend()

    ax = axes[1]
    bins = np.linspace(0, 1, 21)
    ax.hist(mvroc.q_sph, bins=bins, color="#c6d5e3", edgecolor="k", lw=0.4, label="all")
    ax.hist(mvroc.q_sph[good], bins=bins, color="#2b6ca3", edgecolor="k", lw=0.4,
            label="use bands A-B")
    ax.set_xlabel("Contact-binary radius ratio q")
    ax.legend(loc="upper left")

    ax = axes[2]
    ax.scatter(mvroc.chi_r_ell, mvroc.chi_r_sph, s=6, color="#2b6ca3", alpha=0.6)
    lim = [0.3, 200]
    ax.plot(lim, lim, "k--", lw=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel(r"$\chi^2_\nu$ ellipsoid")
    ax.set_ylabel(r"$\chi^2_\nu$ contact binary")
    fig.tight_layout()
    save(fig, "nb_shapes.png")


def bands_figure(objects):
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.6), sharex=True)
    bins = np.arange(6, 25.5, 0.5)
    for ax, b in zip(axes.flat, "ugrizy"):
        values = objects[f"H_{b}"].dropna()
        ax.hist(values, bins=bins, color=BAND_COLORS[b], edgecolor="k", lw=0.3)
        ax.set_title(f"{b}: {len(values)} asteroids")
    for ax in axes[:, 0]:
        ax.set_ylabel("Asteroids")
    for ax in axes[1, :]:
        ax.set_xlabel("Mean absolute magnitude [mag]")
    fig.tight_layout()
    save(fig, "nb_bands.png")


def colors_figure(mvroc):
    colors = ["g-r", "r-i", "i-z"]
    limits = {"g-r": (0.1, 1.0), "r-i": (-0.15, 0.5), "i-z": (-0.45, 0.4)}
    sel = mvroc.dropna(subset=["g-r", "r-i"]).copy()
    sel["cls"] = sel.taxonomy_lsst.where(sel.taxonomy_lsst.isin(CLASS_COLORS), "other")
    palette = {"other": "#bdbdbd", **CLASS_COLORS}

    fig, axes = plt.subplots(3, 3, figsize=(8.4, 8.4))
    for row, cy in enumerate(colors):
        for col, cx in enumerate(colors):
            ax = axes[row, col]
            if col > row:
                ax.axis("off")
                continue
            if col == row:
                values = sel[cx].dropna()
                ax.hist(values, bins=np.linspace(*limits[cx], 40), **BAR)
                ax.set_title(f"N = {len(values)}", fontsize=9)
                ax.set_xlim(limits[cx])
            else:
                for cls, color in palette.items():
                    part = sel[sel.cls == cls]
                    ax.scatter(part[cx], part[cy], s=5, color=color, alpha=0.75, label=cls)
                ax.set_xlim(limits[cx])
                ax.set_ylim(limits[cy])
                if col == 0:
                    ax.set_ylabel(f"{cy} [mag]")
            if row == 2:
                ax.set_xlabel(f"{cx} [mag]")
    handles, labels = axes[2, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.95, 0.92),
               markerscale=2.5, title="Colour class")
    fig.tight_layout()
    save(fig, "nb_colors.png")


def spectra_figure(mvroc, objects):
    """Mean H of 1985 QP5 and the median reflectance of each colour class."""
    # H_b - H_g from the phase-consistent colours of the joint fit
    offset = pd.DataFrame({"u": mvroc["u-g"], "g": 0.0, "r": -mvroc["g-r"],
                           "i": -mvroc["g-i"], "z": -mvroc["g-z"], "y": -mvroc["g-y"]},
                          index=mvroc.index)
    solar = pd.Series({b: SUN[b] - SUN["g"] for b in "ugrizy"})
    reflectance = 10 ** (-0.4 * (offset - solar))

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    ax = axes[0]
    obj = objects[objects.provid == "1985 QP5"].iloc[0]
    bands = [b for b in "ugrizy" if pd.notna(obj[f"H_{b}"])]
    ax.plot([WAVE[b] for b in bands], [obj[f"H_{b}"] for b in bands], "-", color="k")
    for b in bands:
        ax.plot(WAVE[b], obj[f"H_{b}"], "o", color=BAND_COLORS[b], ms=8)
        ax.annotate(b, (WAVE[b], obj[f"H_{b}"]), textcoords="offset points", xytext=(4, 6))
    ax.invert_yaxis()
    ax.set_xlabel("Wavelength [nm]")
    ax.set_ylabel("Mean absolute magnitude [mag]")
    ax.set_title("1985 QP5")

    ax = axes[1]
    classes = single_class(mvroc)
    per_object = reflectance.groupby(mvroc.provid).median()
    for cls in ["S", "L", "D", "X", "C", "V"]:
        ids = classes[classes == cls].index
        if len(ids) == 0:
            continue
        part = per_object.loc[ids]
        med = part.median().where(part.count() >= min(3, len(ids)))
        keep = [b for b in "ugrizy" if pd.notna(med[b])]
        ax.plot([WAVE[b] for b in keep], med[keep], "o-", color=CLASS_COLORS[cls],
                label=f"{cls} ({len(ids)})")
    ax.axhline(1.0, color="0.6", lw=0.8)
    ax.set_xlabel("Wavelength [nm]")
    ax.set_ylabel("Median reflectance (g = 1)")
    ax.legend(ncol=2, title="Colour class")
    fig.tight_layout()
    save(fig, "nb_spectra.png")


def taxonomy_distance_figure(mvroc, objects):
    classes = single_class(mvroc)
    a = objects.set_index("provid").a.loc[classes.index]
    edges = [1.8, 2.5, 2.82, 3.3, 5.4]
    names = ["inner\n(a < 2.5 au)", "middle\n(2.5-2.82)", "outer\n(2.82-3.3)",
             "Hildas, Trojans\n(a > 3.3)"]
    table = pd.crosstab(pd.cut(a, edges, labels=names), classes).reindex(index=names, fill_value=0)
    totals = table.sum(axis=1).to_numpy()

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    bottom = np.zeros(len(names))
    for cls in ["S", "L", "V", "B", "C", "X", "D"]:
        if cls not in table:
            continue
        frac = table[cls].to_numpy() / np.where(totals > 0, totals, 1)
        ax.bar(names, frac, bottom=bottom, color=CLASS_COLORS[cls], edgecolor="k",
               lw=0.4, label=cls)
        bottom += frac
    for x, n in enumerate(totals):
        ax.text(x, 1.02, f"N = {n}", ha="center", fontsize=9)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("Fraction of asteroids")
    ax.legend(title="Class", bbox_to_anchor=(1.01, 1), loc="upper left")
    fig.tight_layout()
    save(fig, "nb_taxonomy_a.png")
    print(table)


def orbits_figure(objects):
    orbit_colors = {"AMO": "#e41a1c", "MCA": "#ff7f00", "IMB": "#a65628", "MBA": "#4682b4",
                    "OMB": "#4daf4a", "TJN": "#984ea3"}
    resonances = {"3:1": 2.501, "5:2": 2.825, "7:3": 2.957, "2:1": 3.278,
                  "3:2": 3.970, "1:1": 5.203}
    inside = objects[objects.a < 5.6]
    librating = objects[objects.state == "librating"]

    fig, axes = plt.subplots(2, 1, figsize=(9.5, 7), sharex=True)
    for ax, column, label in zip(axes, ["e", "incl"], ["Eccentricity", "Inclination [deg]"]):
        for cls, color in orbit_colors.items():
            part = inside[inside.orbit_class == cls]
            ax.scatter(part.a, part[column], s=9, color=color, alpha=0.7,
                       label=f"{cls} ({len(part)})")
        ax.scatter(librating.a, librating[column], marker="*", s=130, color="gold",
                   edgecolor="k", lw=0.7, zorder=5, label=f"librating ({len(librating)})")
        for value in resonances.values():
            ax.axvline(value, color="0.55", ls=":", lw=1)
        ax.set_ylabel(label)
    for name, value in resonances.items():
        axes[0].text(value, 1.01, name, ha="center", fontsize=8.5,
                     transform=axes[0].get_xaxis_transform())
    for _, row in librating.iterrows():
        axes[0].annotate(row.provid, (row.a, row.e), textcoords="offset points",
                         xytext=(6, 3), fontsize=7)
    axes[1].set_xlabel("Semimajor axis [au]")
    axes[0].legend(ncol=2, fontsize=8, loc="upper right", bbox_to_anchor=(0.9, 1.0))
    fig.tight_layout()
    save(fig, "nb_orbits.png")


def main():
    mvroc = pd.read_csv("mvroc_latest.csv", low_memory=False)
    objects = mvroc.drop_duplicates("provid")
    plt.rcParams.update({"font.size": 10, "legend.fontsize": 8.5, "savefig.dpi": 200})

    sample_figure(objects)
    rotation_figure(mvroc)
    rotper_h_figure(mvroc)
    lightcurve_gallery(mvroc)
    shapes_figure(mvroc)
    bands_figure(objects)
    colors_figure(mvroc)
    spectra_figure(mvroc, objects)
    taxonomy_distance_figure(mvroc, objects)
    orbits_figure(objects)


if __name__ == "__main__":
    main()
