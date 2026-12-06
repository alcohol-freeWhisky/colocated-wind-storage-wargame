# Independent research archive — December 4–5, 2026

This directory preserves the ChatGPT independent research, separate from the local agent's formulation and code. Experiments were carried out against remote nico snapshot 10808ae63c1d288e1ba431582cf97d8e7e17c27d; local v1 was not available at that time.

## Start here

- [Research findings, experiment rationale and mathematical checks](RESEARCH_FINDINGS.md)
- [Independent verification: methods, data, results and reproduction commands](independent_verification/README.md)
- [Violation drivers: replication and extension to new sites, markets and obligations](violation_drivers/README.md)
- [Figures](violation_drivers/figures/)
- [Original file Git blob hashes](ARCHIVE_GIT_BLOBS.txt)

## Archive status

Complete: all 52 files from the original independent verification ZIP and all 37 files from the original violation drivers ZIP are included, preserving their original relative layouts and byte contents. This includes source code, historical inputs, CSV and compressed result tables, solver certificates, logs and ten PNG figures. The extension's three copied dependencies are retained exactly as originally packaged. The original READMEs are preserved verbatim; statements therein about not modifying GitHub describe the experiment sessions, before this archival commit.

The manifest lists the original Git blob SHA-1 for each of the 89 files relative to this directory. To verify a local checkout from this directory in bash:

```bash
while read -r expected path; do
  actual=$(git hash-object --no-filters "$path") || exit 1
  if [ "$actual" != "$expected" ]; then
    printf 'Mismatch: %s\n' "$path" >&2
    exit 1
  fi
done < ARCHIVE_GIT_BLOBS.txt
echo 'All 89 original files match.'
```

## Scientific status

The historical wind and price series are real processed inputs; ownership, storage size, rights, reserve commitments and enforcement are model assumptions. Optimization measures opportunities for noncompliance, not actual misconduct by named plants. Preserve unsuccessful/unfinished proportional-allocation cases and their bounds. No new numerical experiments were performed during this archival transfer. See the original READMEs for limitations, data provenance and reproducibility. The research findings document consolidates the mathematical reviews, experimental plans, reported results, real-world evidence and interpretation from the conversation.

The original repository formulation and existing files outside this directory are unchanged.
