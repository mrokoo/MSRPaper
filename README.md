# Replication package

Anonymized supplementary material for the MSR 2027 Mining Challenge paper
*Born Frozen: A Large-Scale Study of the Lifecycle, Origins, and Binding of
Spec-Driven Development Artifacts*.

This package contains the analysis scripts, result tables, and figures used in
the paper. It is prepared for double-anonymous review; please do not attempt to
identify the authors.

## Contents

| Path | Description |
|---|---|
| `analysis/` | Python scripts for building the derived tables, running the analyses, and regenerating the figures. |
| `out/results/` | JSON result files with the metrics, tables, and notes behind the reported numbers. |
| `out/reproduction_ledger.csv` | Row-level ledger of 185 target numbers, including computed values and comparison status. |
| `out/reproduction_ledger.xlsx` | Spreadsheet version of the ledger, with module summaries and notes. |
| `out/figures/` | Generated figures, including the two panels used in the paper's Figure 1. |
| `out/*.parquet` | Derived file-, repository-, change-, and pull-request-level tables (see below). |
| `data/README.md` | Instructions for obtaining the released SpecMine tables. |

The row-level `out/master_files.parquet` (137 MB) is omitted to keep the
repository within GitHub's file-size limits. It is regenerated from the released
SpecMine tables by `analysis/01_build_master.py`; every script that needs it
reads it from `out/master_files.parquet`.

## Data

The study uses the July 2026 Snapshot of SpecMine, archived at
DOI [10.5281/zenodo.22102779](https://doi.org/10.5281/zenodo.22102779).
The raw tables are not distributed in this repository because of their size.
Download the Parquet exports from the Zenodo record and place them in `data/`.
The scripts expect these files:

```
data/spec_files.parquet
data/spec_file_commits.parquet
data/spec_content_features.parquet
data/spec_links.parquet
data/openspec_code_refs.parquet
data/openspec_artifact_files.parquet
data/kiro_files.parquet
data/pull_requests.parquet
data/pr_files.parquet
```

See `data/README.md` for details.

## Environment

The reported environment uses Python 3.12 and the pinned versions in
`requirements.txt`. From the package root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Reproducing the outputs

1. Download the SpecMine tables into `data/`.
2. Rebuild the large file-level master table:

```powershell
python analysis/01_build_master.py
```

3. Run the analysis modules. The full pipeline is:

```powershell
python analysis/09_constructs.py
python analysis/11_labels.py
python analysis/12_lifecycle.py
python analysis/13_batch.py
python analysis/14_binding.py
python analysis/15_accretion.py
python analysis/16_depth.py
python analysis/17_pr.py
python analysis/18_structure.py
python analysis/19_ledger.py
python analysis/20_robustness.py
python analysis/22_figures.py
python analysis/30_paper_figure.py
```

`30_paper_figure.py` regenerates the two panels in Figure 1 and writes
`out/figures/fig_lifecycle.pdf` and `.png`. The other scripts write their
results into `out/results/` and their figures into `out/figures/`.

Because some of the scripts process large Parquet tables, the first build and
the bootstrap modules can take several minutes.

## What is being reproduced

The package supports the paper's main quantities:

- Table 1 population and analysis-sample counts.
- RQ1 Kaplan–Meier survival estimates and binned edit hazards.
- RQ2 creation-batch counts, freeze rates, and repository-fixed-effects
  variance decomposition.
- RQ3 reference-resolution rates, ghost-completion rates, and archived-spec
  update timing.
- The paper's Figure 1 (Kaplan–Meier curve and binned hazards).

The JSON files in `out/results/` are the machine-readable result tables used to
fill the paper's numbers; `out/reproduction_ledger.csv` records the comparison
between the released report's target values and the values recomputed from the
release.

## Notes

- The analysis snapshot date in the scripts is 2026-07-01 (the release was
  collected around 2026-07-11); eligibility windows use age >= 120 and
  >= 365 days.
- The scripts treat the repository as the clustering unit where applicable.
- The raw data are owned by their respective GitHub repository owners and are
  redistributed in the SpecMine release under its stated terms.

For questions about the release, use the anonymous review channel rather than
the authors' public identities.
