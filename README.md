# CircuitSage AI

## Annotate PCB photos and print an inspection report

Choose PCB inspection in the Studio menu, or open `v4/public/inspection.html` locally. Add pins with a pointer or percentage coordinates, document visible observations and optionally compare an existing measurement against user-supplied limits. Remove entries or print the annotated report to PDF. The separate page has no API calls or persistent storage. Print before closing. These are manual observations, not automated diagnoses. The existing Studio bundle gets a navigation fallback until the React source is rebuilt.

From `v4/` run `node test-inspection.cjs`. Range and validation checks passed. Browser image handling, Studio navigation and print layout remain unverified.


**[Try the live application](https://circuitsage-ai.onrender.com/) · [Run locally](#run-locally) · [Architecture](#how-the-interview-works) · [Developer guide](v4/README.md)**

CircuitSage AI is a multilingual repair assistant for device owners and technicians. It turns a symptom described in English, Urdu or Roman Urdu into a focused interview, a preliminary assessment and a repair record the owner can take to a workshop.

![CircuitSage Studio in Roman Urdu with Consumer mode, device selection and a safety reminder](docs/images/studio.png)

## Try a case in one minute

Open the [live app](https://circuitsage-ai.onrender.com/), choose **New case** and stay in **Consumer** mode. The local guide works without an account or API key. The first visit may take a moment while the service starts.

> My Samsung washing machine shows 5C and water is still in the drum.

Answer the follow-up from what you already observed. In this example, the code and standing water support a drainage concern. A technician still needs to determine whether the pump, a blockage or another issue explains it. The owner now has a specific question to ask before paying for a part.

<details>
<summary>See the washer interview and its manufacturer reference</summary>

![Local guide showing the 5C case, recurring warning and limits of the Samsung family reference](docs/images/washer.png)

</details>

## From a symptom to a decision

| Stage | What the user can do |
| --- | --- |
| Describe | Let the app infer the device or choose from six device categories. Add the exact model if known. |
| Investigate | Choose **Quick** for a short interview or **Deep** for more context. Consumer mode uses everyday language. Professional mode can use existing logs, measurements and board markings. |
| Check evidence | Review supported manufacturer references, search a model-specific PDF or compare component specifications. With consent, a vision model can describe visible details in a photo. |
| Compare costs | Enter parts, labour and fees in Pakistani rupees. Compare the total with used and new quotes. Ask about condition and warranty before deciding. |
| Hand over | Export the Digital Repair Passport as PDF or HTML. Signed-in users can revisit saved cases and add a follow-up. |
| Practise | Explore simulated faults in Virtual Lab. The training weights are illustrative and do not estimate real-world failure rates. |

## How the interview works

CircuitSage uses a bounded agentic workflow. The application manages case state, safety decisions and tool access. Groq generates a follow-up or a provisional explanation when the user enables hosted AI. Each new observation can change the next question.

```mermaid
flowchart TD
    UI[React client] --> API[Python and FastAPI]
    API --> Risk{Local safety check}
    Risk -->|Hazard| Stop[Stop and refer for qualified help]
    Risk -->|Continue| Context[Case history and available references]
    Context --> Local[Local guide]
    Context -->|AI enabled and within quota| AI[Groq text or vision]
    AI --> Screen[Screen generated reply]
    Screen --> Result[Follow-up or preliminary assessment]
    Local --> Result
    Result -->|Next observation| UI
    Result --> Passport[Repair passport]
    API <-->|Signed-in cases| DB[(PostgreSQL or local SQLite)]
```

- **Case memory.** The interview tracks the original complaint, prior questions and answers. Uncertain observations should stay open for review.
- **Document retrieval.** The manual endpoint checks that the supplied model appears in the PDF, then returns page excerpts. It can use semantic retrieval when local model assets are installed and fall back to keyword search. A text match still requires a revision check.
- **Vision and components.** A visible marking can help identify a candidate part. Verify its package, ratings and circuit requirements against the datasheet before considering a substitute.
- **Predictable calculations.** The application calculates quote totals from user inputs. Prices are illustrative or user supplied, not a live market feed.

## Run locally

Use Python 3.12. The repository includes a built React client, so Node.js is only needed when changing the frontend.

```bash
git clone https://github.com/Qaisar-baloch/CircuitSage-AI.git
cd CircuitSage-AI
python -m venv .venv
```

Activate with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run the following from the repository root.

```bash
python -m pip install -e ".[test]" fastapi uvicorn httpx
python -m uvicorn v4.server:app --host 127.0.0.1 --port 8510
```

Open [localhost:8510](http://127.0.0.1:8510/). The [catalog endpoint](http://127.0.0.1:8510/api/catalog) checks that the API responds. Local account data lives under `data/private/`. Keep that directory private.

## Repository guide

| Path | Responsibility |
| --- | --- |
| [v4/main.jsx](v4/main.jsx) and [v4/server.py](v4/server.py) | Current React studio and FastAPI routes. The directory retains its original name. |
| [Interview](v4/interview.py) and [memory](v4/memory.py) | Follow-up selection, evidence extraction and case context |
| [Safety](src/circuitsage/engine/safety.py) and [cloud](src/circuitsage/cloud.py) | Local safety rules and model integration |
| [Retrieval](src/circuitsage/rag/) and [library](v4/library.py) | PDF ingestion, search and component references |
| [Accounts](v4/accounts.py) | Sessions, account storage and hosted AI usage controls |
| [Developer guide](v4/README.md) and [hosting notes](docs/PRIVATE_PREVIEW.md) | Tests, frontend builds, server configuration and deployment |
| [app.py](app.py) | Earlier Streamlit prototype retained for reference |

## Safety, privacy and limitations

This Pakistan pilot offers preliminary guidance. It cannot certify electrical safety or identify a failed component from an image alone. If a device emits smoke, sparks or gives an electric shock, stop troubleshooting and seek qualified help. Do not open energized equipment.

Hosted AI shares case context and approved images with Groq. Remove personal identifiers and serial numbers before uploading. The repair passport excludes photos. Shared request limits can temporarily restrict AI access. The local guide covers fewer cases. Diagnostic accuracy and cost savings have not been independently validated.

## Team

**Team lead** — Qaisar Khan

**Team members** — Muhammad Adnan, Dostt Muhammad and Muhammad Awais
