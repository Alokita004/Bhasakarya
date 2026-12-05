# GitHub publication report

**2026-12-05 · GITHUB PUBLICATION BLOCKED**

The table records the initial preparation state. The owner subsequently approved a private push. GitHub CLI sign-in under `Alokita004` is still required before verifying the repository or pushing.

| Item | Status |
| --- | --- |
| Destination | [Alokita004/BhashaKarya](https://github.com/Alokita004/BhashaKarya), pending authenticated verification |
| Branch and latest commit | Local `main` has zero reachable commits and no staged files. There is no commit hash. |
| Visibility and push | No configured remote. The proposal is to push privately first and request separate approval for public visibility. There is no push or remote hash to verify. |
| GitHub CLI | Installed 2.106.1. `gh auth status` reports no authenticated host. The connected GitHub account returned 404 on a metadata read. An authenticated check under `Alokita004` is still required to determine whether the target exists. |
| README and local app | [README preview](../README.md) · [Isolated frontend](http://127.0.0.1:5174) · [Isolated backend health](http://127.0.0.1:8001/health) · [Isolated Swagger](http://127.0.0.1:8001/docs) |
| Hosted frontend, API and Swagger | Pending. Cloud rollout is gated. |
| Demo video | Pending. [Demo walkthrough](HACKATHON_DEMO_GUIDE.md) |

## Proposed publication contents

Include application code, package manifests and lockfiles, Firebase configuration, scripts, tests, approved synthetic fixtures, verification evidence, public project docs, the prompt archive and three inspected synthetic demo screenshots. The Administrator screenshot is pending.

Exclude local `.env`, credential files, `.tools/`, emulator snapshots, dependency caches, virtual environments, builds, test traces, logs, recordings, archives and `references/`. The reference directory contains the original submission deck, feedback and design references with unverified redistribution rights. Local copies remain intact. The retrieval corpus is synthetic and the provenance register links to external sources. [Dataset provenance](DATASET_GUIDE.md)

## Security and verification

| Check | Evidence |
| --- | --- |
| Secret scan | Redacted Gitleaks directory scan of the proposed files, including `Prompt.md` and reports, returned no leaks. A supplemental scan found no matches for actual local credential values or configured key, token, private key, password and billing formats. Screenshot inspection showed synthetic accounts and records. |
| Git history | `git rev-list --all --reflog --count` returned zero. Redacted Gitleaks Git scan reported zero commits. Unreferenced tree objects remain local. |
| Python and Firebase | `python -m pytest -q` with both emulator test flags and local demo configuration passed 77, skipped 10 opt-in tests and reported one dependency deprecation warning. |
| Frontend | `npm --prefix frontend test` passed 11 tests. `npm --prefix frontend run build` completed type checking and the production build. The sandbox blocked initial esbuild spawn. Both checks passed on rerun with child process permissions. |
| Synthetic dataset | `python scripts/validate_dataset.py` passed with 958 Firestore records, 20 searchable PDFs and 23 scenario preconditions. |
| README | 193 lines. Relative links resolve. Mermaid parsed and generated SVG locally. GitHub rendering awaits a push. |
| Local services | Standard app, Swagger and API readiness each returned HTTP 200 during a smoke run. The isolated app, Swagger and readiness also returned 200. The existing Firestore fallback omits the standard Emulator UI. |
| Size | The candidate is under 4 MB. Its largest file is the 539,027-byte technician screenshot. |
| Prior browser and Gemini evidence | Seven standard Edge scenarios and separate live Gemini passes are documented in the P009 evidence. Those runs were not repeated during publication preparation. [Run records](../evaluation-results/p009/test-runs.json) |

## Publication gate

Sign in as `Alokita004` using `gh auth login --hostname github.com --web`, then verify repository access. The private push is approved. Use the existing repository if present and reconcile its history before pushing. If absent, start with private visibility. Any switch to public visibility requires separate approval.

**Proposed description** — A multilingual, voice-powered enterprise knowledge and decision agent using Google Gemini Live, intelligent context correction and authorized business workflows.

**Proposed topics** — `gemini-live`, `google-cloud`, `firebase`, `agentic-ai`, `rag`, `voice-ai`, `fastapi`, `react`, `typescript`, `enterprise-ai` and `hackathon`. Leave the website field empty while the hosted frontend is pending.
