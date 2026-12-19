# Raw data

The raw SpecMine tables are not included in this repository because of their
size. Download the July 2026 SpecMine release from:

https://doi.org/10.5281/zenodo.22102779

Extract the supplied Parquet exports into this directory. The analysis scripts
read the following files:

```
spec_files.parquet
spec_file_commits.parquet
spec_content_features.parquet
spec_links.parquet
openspec_code_refs.parquet
openspec_artifact_files.parquet
kiro_files.parquet
pull_requests.parquet
pr_files.parquet
```

The scripts use the released table names as-is. Run them from the package root
so that `analysis/common.py` resolves `data/` and `out/` relative to the
package.
