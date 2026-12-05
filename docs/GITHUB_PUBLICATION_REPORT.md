# GitHub publication report

**2026-12-05 · GitHub publication**

| Item | Status |
| --- | --- |
| Public destination | [Alokita004/Bhasakarya](https://github.com/Alokita004/Bhasakarya), explicitly selected by the owner |
| Branch and initial commit | `main` · `d6b73b65ee87e896db4741b3952f1a2f49129cfa` |
| Visibility and push | The private first push was verified. The owner subsequently selected the public repository above. Its visibility and empty branch list were verified before publication. |
| GitHub authentication | GitHub returned `Alokita004` for the stored Windows Git Credential Manager login. |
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
| Git history | Before staging, Git reported zero reachable commits. Redacted Gitleaks scans passed on the staged files and on the initial publication commit. |
| Python and Firebase | `python -m pytest -q` with both emulator test flags and local demo configuration passed 77, skipped 10 opt-in tests and reported one dependency deprecation warning. |
| Frontend | `npm --prefix frontend test` passed 11 tests. `npm --prefix frontend run build` completed type checking and the production build. The sandbox blocked initial esbuild spawn. Both checks passed on rerun with child process permissions. |
| Synthetic dataset | `python scripts/validate_dataset.py` passed with 958 Firestore records, 20 searchable PDFs and 23 scenario preconditions. |
| README | 193 lines. Relative links resolve. Mermaid parsed and generated SVG locally. |
| Local services | Standard app, Swagger and API readiness each returned HTTP 200 during a smoke run. The isolated app, Swagger and readiness also returned 200. The existing Firestore fallback omits the standard Emulator UI. |
| Size | The candidate is under 4 MB. Its largest file is the 539,027-byte technician screenshot. |
| Prior browser and Gemini evidence | Seven standard Edge scenarios and separate live Gemini passes are documented in the P009 evidence. Those runs were not repeated during publication preparation. [Run records](../evaluation-results/p009/test-runs.json) |

## Publication gate

The owner approved the initial private push and then explicitly authorized the push to the separately created public repository. The private repository was kept in place.

**Proposed description** — A multilingual, voice-powered enterprise knowledge and decision agent using Google Gemini Live, intelligent context correction and authorized business workflows.

**Proposed topics** — `gemini-live`, `google-cloud`, `firebase`, `agentic-ai`, `rag`, `voice-ai`, `fastapi`, `react`, `typescript`, `enterprise-ai` and `hackathon`. Leave the website field empty while the hosted frontend is pending.
