"""
Ensembl Gene Explorer — Flask + AJAX + Google Charts over a public database.

Queries the Ensembl REST API (https://rest.ensembl.org) — no API key required —
and serves two AJAX endpoints consumed by templates/index.html:

  /exon_histogram  -> JSON list of exon lengths for a gene  (drawn as a histogram)
  /transcripts     -> JSON list of [transcript_id, biotype, length] (sorted table)

Adapted from a database-course assignment that used a private MariaDB; generalized
to a public, credential-free API so it runs anywhere.
"""

from flask import Flask, render_template, request, jsonify
import re
import requests

app = Flask(__name__)

ENSEMBL = "https://rest.ensembl.org"
TIMEOUT = 15  # seconds for the external API call

# Validation: gene symbols are letters/digits/dash/dot; species is lowercase + underscore
GENE_RE = re.compile(r"^[A-Za-z0-9.\-]{1,30}$")
SPECIES_RE = re.compile(r"^[a-z_]{3,40}$")


def fetch_gene(symbol, species):
    """
    Look up a gene by symbol and expand to its transcripts and exons in one call.
    Returns the parsed JSON dict, or None if not found / on error.
    """
    url = f"{ENSEMBL}/lookup/symbol/{species}/{symbol}"
    try:
        r = requests.get(
            url,
            params={"expand": 1},
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as e:
        print(f"Ensembl request failed: {e}")
        return None
    # Ensembl returns 400 when a symbol can't be resolved — treat as "no data"
    if r.status_code != 200:
        return None
    return r.json()


def _validate(symbol, species):
    """Return (symbol, species) cleaned, or (None, None) if invalid."""
    symbol = (symbol or "").strip()
    species = (species or "homo_sapiens").strip().lower()
    if not GENE_RE.match(symbol) or not SPECIES_RE.match(species):
        return None, None
    return symbol, species


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/exon_histogram", methods=["GET"])
def exon_histogram():
    """GET params: gene, species(optional). Returns JSON list of exon lengths."""
    symbol, species = _validate(request.args.get("gene"), request.args.get("species"))
    if not symbol:
        return jsonify([])

    gene = fetch_gene(symbol, species)
    if not gene:
        return jsonify([])

    # Collect exon lengths, de-duplicating shared exons across transcripts by exon id
    seen, lengths = set(), []
    for tx in gene.get("Transcript", []):
        for exon in tx.get("Exon", []):
            if exon["id"] in seen:
                continue
            seen.add(exon["id"])
            lengths.append(exon["end"] - exon["start"] + 1)
    return jsonify(lengths)


@app.route("/transcripts", methods=["GET"])
def transcripts():
    """GET params: gene, species(optional). Returns [[id, biotype, length], ...] desc."""
    symbol, species = _validate(request.args.get("gene"), request.args.get("species"))
    if not symbol:
        return jsonify([])

    gene = fetch_gene(symbol, species)
    if not gene:
        return jsonify([])

    rows = []
    for tx in gene.get("Transcript", []):
        # mature length = sum of this transcript's exon lengths
        mature = sum(e["end"] - e["start"] + 1 for e in tx.get("Exon", []))
        rows.append([tx["id"], tx.get("biotype", "—"), mature])
    rows.sort(key=lambda r: r[2], reverse=True)  # longest first
    return jsonify(rows)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5054, debug=True)
