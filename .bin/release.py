#!/usr/bin/env python3
"""Update CITATION.cff and README.md from products/, then publish the release.

Run from the repository root:

    python3 .bin/release.py

The release date comes from products/mvroc_latest.csv, which must point at
products/releases/mvroc_YYYYMMDD.csv. Counts come from that catalogue,
products/RELEASE.md and products/reports/pipeline.md.

The script commits the citation files and products/, pushes the branch,
creates the tag, pushes the tag and publishes the GitHub release that
Zenodo archives. It then waits three minutes for that archive and updates
the README DOI badge with the new version DOI.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PRODUCTS = os.path.join(ROOT, "products")
LATEST = os.path.join(PRODUCTS, "mvroc_latest.csv")
RELEASE_MD = os.path.join(PRODUCTS, "RELEASE.md")
PIPELINE_MD = os.path.join(PRODUCTS, "reports", "pipeline.md")
CITATION = os.path.join(ROOT, "CITATION.cff")
README = os.path.join(ROOT, "README.md")
REPO = "seap-udea/MVROC"
GH_ACCOUNT = "seap-udea"
CONCEPT_DOI = "10.5281/zenodo.23486385"
ZENODO_WAIT_SECONDS = 180
DOI_BADGE = re.compile(
    r"\[!\[Catalogue DOI\]\(https://zenodo\.org/badge/DOI/"
    r"10\.5281/zenodo\.\d+\.svg\)\]\(https://doi\.org/10\.5281/zenodo\.\d+\)"
)
MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)
ORBIT_LABELS = (
    ("OMB", "outer-belt"),
    ("IMB", "inner-belt"),
    ("MCA", "Mars-crossing"),
    ("AMO", "Amor"),
    ("TJN", "Jupiter Trojan"),
    ("TNO", "trans-Neptunian"),
)
SOLUTION_WORDS = {1: "one solution", 2: "two", 3: "three", 4: "four", 5: "five"}


def run(command, check=True):
    """Run one command in the repository root."""
    print("+", " ".join(command))
    result = subprocess.run(command, cwd=ROOT, check=False, text=True, capture_output=True)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if check and result.returncode != 0:
        raise SystemExit(result.returncode)
    return result


def parse_int(value):
    """Integer written with or without thousands separators."""
    return int(str(value).replace(",", ""))


def comma(value):
    """Integer with thousands separators."""
    return f"{parse_int(value):,}"


def macro_table(path):
    """Macro values from products/reports/pipeline.md."""
    values = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            parts = [part.strip() for part in line.strip().strip("|").split("|")]
            if len(parts) != 2 or parts[0] in {"Macro", "---"}:
                continue
            values[parts[0]] = parts[1]
    return values


def release_int(text, label):
    """Integer written beside one label in products/RELEASE.md."""
    found = re.search(rf"\| {re.escape(label)} \| ([0-9,]+) \|", text)
    if found is None:
        raise SystemExit(f"{label} not found in products/RELEASE.md")
    return int(found.group(1).replace(",", ""))


def release_stamp():
    """YYYYMMDD of the catalogue that products/mvroc_latest.csv points at."""
    if not os.path.exists(LATEST):
        raise SystemExit(f"Missing catalogue: {LATEST}")
    name = os.path.basename(os.path.realpath(LATEST))
    match = re.fullmatch(r"mvroc_(\d{8})\.csv", name)
    if match is None:
        raise SystemExit(f"mvroc_latest.csv does not point at a dated release: {name}")
    return match.group(1)


def orbit_sentence(orbit, n_asteroids):
    """README sentence of the non-MBA orbital classes."""
    others = []
    for code, label in ORBIT_LABELS:
        count = int(orbit.get(code, 0))
        if count:
            others.append(f"{count} {label}")
    if not others:
        return "no other orbital classes"
    if len(others) == 1:
        return others[0] + " objects"
    return ", ".join(others[:-1]) + " and " + others[-1] + " objects"


def multiplicity_sentence(catalogue):
    """README sentence of how many solutions each asteroid has."""
    multiplicity = catalogue.groupby("provid").size().value_counts().sort_index()
    bits = []
    for n_sol, count in multiplicity.items():
        n_sol = int(n_sol)
        count = int(count)
        word = SOLUTION_WORDS.get(n_sol, str(n_sol))
        if n_sol == 1:
            bits.append(f"{count} asteroids have one solution")
        else:
            bits.append(f"{count} have {word}")
    return ", ".join(bits[:-1]) + " and " + bits[-1]


def update_citation(version, iso, n_asteroids, n_solutions):
    """Write the release version and counts into CITATION.cff."""
    text = open(CITATION, encoding="utf-8").read()
    text = re.sub(r'^version: ".*"$', f'version: "{version}"', text, count=1, flags=re.M)
    text = re.sub(r"^date-released: .*$", f"date-released: {iso}", text, count=1, flags=re.M)
    text = re.sub(
        r"properties of [0-9,]+ asteroids",
        f"properties of {comma(n_asteroids)} asteroids",
        text,
        count=1,
    )
    text = re.sub(
        r"This release contains [0-9,]+ solutions\.",
        f"This release contains {comma(n_solutions)} solutions.",
        text,
        count=1,
    )
    with open(CITATION, "w", encoding="utf-8") as handle:
        handle.write(text)


def update_readme(catalogue, macros, date_words, n_solutions, n_asteroids):
    """Replace the README catalogue section with the current products."""
    one = catalogue.drop_duplicates("provid")
    n_obs = one["n_obs"]
    period = catalogue["p_rot_h"]
    orbit = one["orbit_class"].value_counts()
    mba = int(orbit.get("MBA", 0))
    mba_pct = 100.0 * mba / n_asteroids
    epoch_ini = str(catalogue["epoch_utc_ini"].min())[:10]
    epoch_end = str(catalogue["epoch_utc_end"].max())[:10]
    section = f"""## Catalogue

The current catalogue is [`products/mvroc_latest.csv`](products/mvroc_latest.csv). The reduction date is {date_words}. The catalogue table has {comma(n_solutions)} rows, one per rotation solution, covering {comma(n_asteroids)} MIC asteroids.

| Quantity | N |
|---|---:|
| Observation rows | {comma(macros["NumObsRows"])} |
| VRO designations matched to the MPC | {comma(macros["NumRubin"])} |
| Distinct MPC objects | {comma(macros["NumMPC"])} |
| MOI VRO designations (*N*<sub>obs</sub> ≥ 100) | {comma(macros["NumMOIs"])} |
| MOI observations | {comma(macros["NumMOIObs"])} |
| MIC objects | {comma(n_asteroids)} |
| Rotation solutions | {comma(n_solutions)} |
| MIC with a Greenstreet flag | {comma(macros["NumGreenstreet"])} |
| MIC with an SBDB flag | {comma(macros["NumSBDB"])} |
| MIC with either literature flag | {comma(macros["NumLit"])} |
| MIC without a literature flag | {comma(macros["NumNoLit"])} |
| MOI objects in a resonance window | {comma(macros["NumMOIResonant"])} |
| MOI objects that librate | {comma(macros["NumMOILibrating"])} |
| MIC objects in a resonance window | {comma(macros["NumMICResonant"])} |
| MIC objects that librate | {comma(macros["NumMICLibrating"])} |

The measurements of the MIC run from {epoch_ini} to {epoch_end}. Each asteroid has between {int(n_obs.min())} and {comma(int(n_obs.max()))} measurements, with a median of {int(n_obs.median())}. Periods run from {period.min():.3f} h to {period.max():.2f} h, with a median of {period.median():.2f} h. {multiplicity_sentence(catalogue)}. Of the {comma(n_solutions)} solutions, {comma(macros["NumTaxCol"])} have the colours required for taxonomy, and {comma(macros["NumTaxClass"])} of those receive a letter class. Shape fits were computed for the {comma(macros["NumShapeFits"])} solutions in class bands A and B.

The MIC is dominated by kilometre and sub-kilometre main-belt asteroids: {mba} of the {n_asteroids} objects ({mba_pct:.1f}%) are MBA. The sample also includes {orbit_sentence(orbit, n_asteroids)}.
"""
    text = open(README, encoding="utf-8").read()
    updated, n_sub = re.subn(
        r"## Catalogue\n.*?(?=\n## How to use the catalogue\n)",
        section,
        text,
        count=1,
        flags=re.S,
    )
    if n_sub != 1:
        raise SystemExit("README.md catalogue section was not found")
    with open(README, "w", encoding="utf-8") as handle:
        handle.write(updated)


def release_notes(stamp, date_words, n_solutions, n_asteroids):
    """GitHub release notes for this catalogue."""
    return (
        f"Catalogue release of {date_words}.\n\n"
        f"The catalogue table is products/releases/mvroc_{stamp}.csv. "
        "products/mvroc_latest.csv points to that file. "
        "Each row is one retained rotation solution. "
        f"This release contains {comma(n_solutions)} solutions of "
        f"{comma(n_asteroids)} asteroids. "
        "Column definitions are in products/README.md.\n"
    )


def require_tools():
    """Stop when git or gh is missing."""
    for tool in ("git", "gh"):
        if shutil.which(tool) is None:
            raise SystemExit(f"{tool} is required")


def gh_account_status(text, account):
    """Status block of one gh account, or an empty string."""
    marker = f"account {account} "
    start = text.find(marker)
    if start < 0:
        return ""
    rest = text[start:]
    nxt = rest.find("Logged in to github.com account ", len(marker))
    return rest if nxt < 0 else rest[:nxt]


def gh_token():
    """Token of the seap-udea account, without printing it."""
    result = subprocess.run(
        ["gh", "auth", "token", "--user", GH_ACCOUNT],
        cwd=ROOT,
        check=False,
        text=True,
        capture_output=True,
    )
    token = (result.stdout or "").strip()
    if result.returncode != 0 or not token:
        raise SystemExit(
            f"gh has no token for {GH_ACCOUNT}. Run:\n"
            "  gh auth login"
        )
    return token


def require_gh_auth():
    """Stop when the seap-udea account is not ready to create a release."""
    status = run(["gh", "auth", "status"], check=False)
    text = (status.stdout or "") + (status.stderr or "")
    block = gh_account_status(text, GH_ACCOUNT)
    if not block:
        raise SystemExit(
            f"gh is not authenticated as {GH_ACCOUNT}. Run:\n"
            "  gh auth login\n"
            f"and sign in as {GH_ACCOUNT}."
        )
    if "workflow" not in block:
        raise SystemExit(
            f"gh account {GH_ACCOUNT} cannot create a release. Run:\n"
            f"  gh auth switch -u {GH_ACCOUNT}\n"
            "  gh auth refresh -h github.com -s workflow"
        )
    return gh_token()


def current_branch():
    """Branch name, or stop on a detached HEAD."""
    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
    if branch == "HEAD":
        raise SystemExit("release.py needs a branch, not a detached HEAD")
    return branch


def tag_exists(tag):
    """True when the tag already exists locally or on origin."""
    local = run(["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"], check=False)
    if local.returncode == 0:
        return True
    remote = run(["git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"], check=False)
    return bool(remote.stdout.strip())


def publish(tag, title, notes, token):
    """Commit the release files, push, tag and create the GitHub release."""
    if tag_exists(tag):
        raise SystemExit(f"Tag {tag} already exists")
    run(["git", "add", "CITATION.cff", "README.md", "products"])
    staged = run(["git", "diff", "--cached", "--quiet"], check=False)
    if staged.returncode != 0:
        run([
            "git", "commit", "-m",
            f"docs: update citation and README for catalogue release {tag}",
        ])
    else:
        print("No citation or product changes to commit")
    branch = current_branch()
    run(["git", "push", "origin", f"HEAD:{branch}"])
    run(["git", "tag", tag])
    run(["git", "push", "origin", tag])
    env = os.environ.copy()
    env["GH_TOKEN"] = token
    print("+ gh release create", tag, "--repo", REPO)
    result = subprocess.run(
        [
            "gh", "release", "create", tag,
            "--repo", REPO,
            "--title", title,
            "--notes", notes,
        ],
        cwd=ROOT,
        check=False,
        text=True,
        capture_output=True,
        env=env,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def zenodo_version_doi(tag):
    """Version DOI of this tag in the Zenodo concept record, if it is published."""
    query = urllib.parse.urlencode({
        "q": f'conceptdoi:"{CONCEPT_DOI}"',
        "sort": "mostrecent",
        "size": "5",
    })
    request = urllib.request.Request(
        "https://zenodo.org/api/records?" + query,
        headers={"Accept": "application/json", "User-Agent": "MVROC-release"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = json.load(response)
    for hit in payload.get("hits", {}).get("hits", []):
        version = hit.get("metadata", {}).get("version")
        doi = hit.get("doi")
        if version == tag and doi:
            return doi
    return None


def update_doi_badge(doi):
    """Point the README catalogue badge at one Zenodo version DOI."""
    text = open(README, encoding="utf-8").read()
    badge = (
        f"[![Catalogue DOI](https://zenodo.org/badge/DOI/{doi}.svg)]"
        f"(https://doi.org/{doi})"
    )
    updated, n_sub = DOI_BADGE.subn(badge, text, count=1)
    if n_sub != 1:
        raise SystemExit("README.md catalogue DOI badge was not found")
    with open(README, "w", encoding="utf-8") as handle:
        handle.write(updated)


def publish_doi_badge(tag):
    """Wait for Zenodo, then commit the README badge of this release."""
    print(f"Waiting {ZENODO_WAIT_SECONDS // 60} minutes for Zenodo to archive {tag}")
    time.sleep(ZENODO_WAIT_SECONDS)
    try:
        doi = zenodo_version_doi(tag)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Could not read the Zenodo record: {error}", file=sys.stderr)
        doi = None
    if doi is None:
        print(
            "Zenodo has not published the new DOI yet. "
            "When it appears, update the Catalogue DOI badge in README.md, "
            "then commit and push README.md."
        )
        return
    update_doi_badge(doi)
    run(["git", "add", "README.md"])
    staged = run(["git", "diff", "--cached", "--quiet"], check=False)
    if staged.returncode != 0:
        run(["git", "commit", "-m", "docs: update catalogue DOI badge in README"])
        branch = current_branch()
        run(["git", "push", "origin", f"HEAD:{branch}"])
    print(f"Catalogue DOI badge now points at {doi}")


def main():
    """Refresh the citation files from products/ and publish the release."""
    os.chdir(ROOT)
    require_tools()
    token = require_gh_auth()
    stamp = release_stamp()
    year, month, day = stamp[:4], stamp[4:6], stamp[6:]
    iso = f"{year}-{month}-{day}"
    version = f"{year}.{month}.{day}"
    tag = f"v{year}_{month}_{day}"
    date_words = f"{int(day)} {MONTHS[int(month) - 1]} {year}"

    macros = macro_table(PIPELINE_MD)
    release_text = open(RELEASE_MD, encoding="utf-8").read()
    catalogue = pd.read_csv(LATEST)
    n_solutions = int(len(catalogue))
    n_asteroids = int(catalogue["provid"].nunique())
    if n_solutions != parse_int(macros["NumSols"]) or n_asteroids != parse_int(macros["NumMICs"]):
        raise SystemExit(
            "products/mvroc_latest.csv does not match products/reports/pipeline.md: "
            f"{n_solutions} solutions, {n_asteroids} asteroids"
        )
    if release_int(release_text, "Rotation solutions") != n_solutions:
        raise SystemExit("products/RELEASE.md solution count does not match the catalogue")
    if release_int(release_text, "MIC asteroids (visual selection)") != n_asteroids:
        raise SystemExit("products/RELEASE.md asteroid count does not match the catalogue")

    update_citation(version, iso, n_asteroids, n_solutions)
    update_readme(catalogue, macros, date_words, n_solutions, n_asteroids)
    print(f"Updated CITATION.cff and README.md for {tag}")
    print(f"{comma(n_solutions)} solutions of {comma(n_asteroids)} asteroids")

    notes = release_notes(stamp, date_words, n_solutions, n_asteroids)
    publish(tag, f"Medellin VRO Catalogue {tag}", notes, token)
    print(f"Published GitHub release {tag}")
    publish_doi_badge(tag)


if __name__ == "__main__":
    main()
