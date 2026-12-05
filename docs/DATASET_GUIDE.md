# Dataset guide

The fixtures describe Bhasha Manufacturing Pvt. Ltd., a fictional enterprise with three plants and two warehouses per plant. Records and source documents are synthetic. Use [the schema](DATABASE_SCHEMA.md) and [inventory decision rules](ARCHITECTURE.md) when updating the fixture package.

| Path | Content for Phase 2 |
| --- | --- |
| `datasets/firestore/` | JSON, one collection per file. Envelope `{collection,schema_version,documents:[{id,data}]}`. |
| `datasets/historical/` | Synthetic event and ticket history, documented chronological source fields, reproducible links to IDs. |
| `datasets/knowledge/manuals/` | Equipment specifications, alarm interpretation and OEM-style fictional manuals. |
| `datasets/knowledge/sops/` | Fault handling, escalation and material request procedures. |
| `datasets/knowledge/policies/` | Approval, sourcing and authorized plant coverage policies. |
| `datasets/knowledge/tickets/` | Versioned ticket excerpts used as citeable evidence. |
| `datasets/manifests/` | Release checksums, source registry, document versions, scenario inputs, and validation results. |
| `datasets/schemas/` | JSON Schemas and validation documentation. |

## Provenance and reproducibility

Run `& ./.venv/Scripts/python.exe scripts/run_dataset_pipeline.py` to generate and validate the package. `--output DIR` targets a separate directory, such as `.tools/repro`. Regenerating identical files is safe. A different existing file requires explicit `--overwrite`. `validate_dataset.py --report` refreshes the report and `dataset_summary.py` prints validated counts. See [local setup](LOCAL_SETUP.md) for dependencies.

The [release manifest](../datasets/manifests/release.json) records schema version, seed 2703, reference time 2026-11-30T10:00:00Z and per-file SHA-256 checksums. The [knowledge manifest](../datasets/manifests/knowledge.json) links 20 authored SOP/policy/manual Markdown–PDF pairs and 100 searchable ticket Markdown files. Firestore uses the canonical Markdown path and revision. Each available PDF has its own checksum. The user-facing display code may use uppercase while joins use Firestore document IDs. Dates, approval deadlines and inventory freshness are interpreted at the scenario fixture clock during replay.

The [public sources register](../datasets/manifests/public_sources.json) records Dorner and SKF manuals, the NIST Nestor excavator dataset documentation, and UCI AI4I. All four are links. They are excluded from the synthetic release and local retrieval manifest. Preserve attribution and verify document-specific reuse terms when adding any external material.

## Scenario coverage and checks

Include a canonical Plant A C-07 conveyor and a distinct C-08 correction path, maintenance history, a versioned overheating SOP, and a traceable sensor relationship. Exercise local sufficient, remote single/multiple warehouse, partial coverage, approved substitute, procurement and critical escalation. Include equal-stock ties, a stale row, missing row, withdrawn substitution, non-overlapping roles/plants and conflicting knowledge. Keep deliberate negative fixtures distinguishable from the valid seed set.

The [scenario manifest](../datasets/manifests/scenarios.json) contains 23 checked preconditions and explicitly marks future execution outcomes as `NOT VERIFIED`. The [validation report](../datasets/manifests/validation.json) records the counts and checks. Roles use the Phase 1 values `technician`, `supervisor`, and `administrator`. Employee UIDs are shared with the Auth emulator. The inactive account is included to test denial. The held quantities on SP-007 and SP-013 match active reservation fixtures. Historical audits describe the fictional data history. Operational metrics require separate, recorded observations.
