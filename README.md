# Ensembl Gene Explorer

A small Flask web app that queries the public [Ensembl REST API](https://rest.ensembl.org)
(no API key) and visualizes results with **AJAX** + **Google Charts** — no page reloads.

Enter a gene symbol and get:
- **Exon-length distribution** — a histogram of the gene's unique exon lengths
- **Transcript table** — every transcript (ID, biotype, mature length), sorted longest-first

![screenshot](docs/screenshot.png)

## Stack

Flask · jQuery (AJAX) · Google Charts · Ensembl REST API · `requests`

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
# open http://localhost:5054
```

Try **TP53**, **BRCA2**, or **APOE**.

## How it works

```
browser (jQuery $.get)  →  Flask route  →  Ensembl REST  →  JSON  →  Google Charts / table
```

| Endpoint | Returns |
|---|---|
| `GET /exon_histogram?gene=TP53` | JSON list of exon lengths → histogram |
| `GET /transcripts?gene=BRCA2` | JSON `[[id, biotype, length], …]` sorted desc → table |

A single Ensembl `lookup/symbol/<species>/<symbol>?expand=1` call returns the gene with
its transcripts and exons; the server derives both responses from it.

## Notes on robustness

- **No credentials.** Uses a public API, so the repo is safe to share and runs anywhere.
- **Input validation** on both client and server (gene symbol regex, species allow-list);
  malformed or injection-style input is rejected and returns an empty result rather than
  reaching the API.
- **Graceful failures.** Network errors and unknown symbols return `[]`, and the UI shows a
  single clear message — never a stale chart plus an error at once.
- Species defaults to `homo_sapiens`; pass `&species=mus_musculus` to switch.

---

Built by **Wendy Bui**. Adapted from a database-course assignment (originally backed by a
private MariaDB instance) and generalized to a public, credential-free API.
