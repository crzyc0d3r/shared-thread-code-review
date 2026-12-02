# Shared-thread code review

Reproduce an orders pagination defect, inspect its correction, and follow a fixer-to-reviewer handoff in one shared conversation. Order **1015** appears on broken pages 1 and 2 because the offset advances 14 rows for each 15-row page. The corrected implementation advances by the full page size. Keeping both modes makes the regression directly inspectable.

The application runs real pagination and exhaustive regression checks over synthetic records. Its browser conversation is a **deterministic offline replay**: role messages are scripted, and no Claude, Codex, Switch server, network model, git branch, or external messaging service is launched. The separate optional template defines a real Switch room with Claude and Codex providers; it does not turn the replay into live agents.

## Run locally

Requires Python 3.12 or newer. No packages, API keys, model downloads or database are needed.

```powershell
python app.py serve --port 8892
```

Open [http://127.0.0.1:8892](http://127.0.0.1:8892). The server binds only to loopback. Compare broken and corrected pages, then open **Shared review thread**. Stop with Ctrl+C.

```powershell
python app.py replay
python -m unittest discover -s tests -v
```

The replay reports `live_agents_ran: false`, broken duplicate IDs `[1015, 1029, 1043]`, and a passing corrected review. The first duplicate reproduces the reported adjacent-page boundary; the remaining duplicates expose the same stride error on later pages. The fixed traversal returns all 45 IDs exactly once and an empty page after the last full page. Tests additionally cover partial pages, empty collections, different sizes, bad inputs, every HTTP route and ordered shared history.

## Optional real Switch room

The [Switch project](https://github.com/sandbox-quantum/switch) brings installed coding agents into a shared room. `templates/review-team.template.yaml` follows its [version 2 template contract at commit 98bac5db](https://github.com/sandbox-quantum/switch/blob/98bac5db930321111637cfde43df8296e2e328fe/docs/TEMPLATES.md). It defines one private room and two managed agents: a Claude fixer and Codex reviewer, both using this local project directory. Automatic tool approval is disabled.

1. Install a compatible Switch Console/server from upstream, connect your chosen messaging bridge, and enroll a local machine with **both Claude Code and Codex installed and authenticated**. Existing provider sessions stay local; this project stores no credentials.
2. Import `templates/review-team.template.yaml` on the Console Templates page. Set the absolute `project_directory`, online machine, existing bridge and a fresh prefix. Both agents require access to the same local files. Link your user identity on the bridge so the creator can join the private room.
3. Creating the template creates the room and posts its kickoff. The fixer runs the reproduction and tests, explains the already-present candidate correction, then requests an independent review in the same room. It deliberately preserves broken mode for teaching. Review the actual outputs yourself.

This project does not install or provision Switch. The template is supplied for an optional live integration; no live providers, room creation, Console import, external chat delivery or model-backed review were tested. Current upstream releases may change their template contract. The exact original orders application and video source are unavailable; this is an independently written functional recreation, not a copy of that application or proof that agents autonomously edited a branch.

```mermaid
flowchart LR
    O[Synthetic orders] --> B[Broken offset]
    O --> F[Corrected offset]
    B --> C[Boundary and traversal checks]
    F --> C
    C --> T[One shared replay thread]
    T --> X[Scripted fixer evidence]
    X --> Y[Scripted independent review]
    S[Optional Switch template] -.-> L[Real Claude and Codex room]
```

## CODE MAP

| File | Responsibility and connection |
| --- | --- |
| `app.py` | Synthetic order fixture, broken/fixed pagination, full traversal review, deterministic shared history, server-rendered browser pages and JSON HTTP endpoints. |
| `tests/test_app.py` | Regression boundary, complete traversal over sizes and partial pages, invalid inputs, shared history and local HTTP route checks. Calls the same application functions used by CLI and browser routes. |
| `templates/review-team.template.yaml` | Optional upstream version 2 definitions for Claude fixer, Codex reviewer and one private shared room; both agents inspect this project's files and run its checks. |
| `requirements.txt` | Declares the standard-library-only runtime requirement. |
| `.gitignore` | Keeps Python caches, local environments, runtime state, data and generated reports out of version control. |
| `README.md` | Run instructions, optional integration, data flow and verification boundaries. |

## HTTP interface

| Route | Result |
| --- | --- |
| `/` | Exercise overview and execution boundaries. |
| `/orders?mode=buggy&page=1` | Server-rendered broken page; `mode=fixed` selects corrected behavior. |
| `/api/orders?mode=fixed&page=2&size=15` | Structured order page. Positive pages and page sizes 2–50 are accepted. |
| `/replay` | Shared scripted review history and executed check results. |
| `/api/replay` | Full deterministic replay JSON, prior-message IDs and before/after evidence. |
| `/health` | JSON liveness response. |

The application serves no JavaScript and makes no outbound requests. Browser views do not edit source or change persistent state. The synthetic bug is deliberately available only through the explicit `buggy` mode.
