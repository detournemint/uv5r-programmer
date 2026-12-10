"""Letter-size channel card for a Go Secure plan.

One page: the seed, the repeater block from the selected list, and the
simplex channels in the order they sit in the radio.
"""
import html
import os

import go_secure
from guides.printable import to_pdf


def _freq(text):
    try:
        khz = int(round(float(text) * 1000))
    except (TypeError, ValueError):
        return html.escape(text or "")
    return go_secure.format_mhz(khz)


def _offset(row):
    duplex = (row.get("Duplex") or "").strip()
    try:
        offset = abs(float(row.get("Offset") or 0))
    except ValueError:
        offset = 0
    text = ("%.3f" % offset).rstrip("0").rstrip(".")
    if "." not in text:
        text += ".0"
    if duplex == "-":
        return "&minus;%s" % text
    if duplex == "+":
        return "+%s" % text
    return ""


def _tone(row):
    if (row.get("Tone") or "").strip() != "Tone":
        return ""
    try:
        return "%.1f" % float(row.get("rToneFreq") or 0)
    except ValueError:
        return ""


def _repeater_rows(plan):
    rows = []
    ordered = sorted(plan.repeaters, key=lambda r: int(r["Location"]))
    if not ordered:
        return ('<tr><td colspan="5">No repeater channels in this list. '
                "The radio's other memories are cleared.</td></tr>")
    for row in ordered:
        rows.append(
            "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (html.escape(row["Location"].strip()),
               html.escape((row.get("Name") or "").strip()),
               _freq(row.get("Frequency")),
               _offset(row),
               html.escape(_tone(row))))
    return "\n".join(rows)


def _simplex_table(channels):
    body = []
    for ch in channels:
        body.append(
            "<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                ch["n"], html.escape(go_secure.BAND_LABEL[ch["band"]]),
                go_secure.format_mhz(ch["khz"]), html.escape(ch["name"])))
    return "\n".join(body)


def build(plan):
    mid = (len(plan.simplex) + 1) // 2
    left, right = plan.simplex[:mid], plan.simplex[mid:]
    right_table = ""
    if right:
        right_table = (
            "<table><thead><tr><th>Ch</th><th>Band</th>"
            "<th>Frequency</th><th>Name</th></tr></thead><tbody>%s</tbody>"
            "</table>" % _simplex_table(right))
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Go Secure %(seed)s</title>
<style>
@page { size: letter; margin: 0.55in; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; color: #111; background: #fff;
  font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif; }
h1 { font-size: 22pt; line-height: 1.1; margin: 0; }
.where { font-size: 12pt; margin: 2pt 0 8pt; }
.seed { font-family: "DejaVu Sans Mono", "Liberation Mono", monospace;
  font-size: 20pt; font-weight: bold; letter-spacing: 0.3px;
  margin: 0 0 4pt; }
.meta { font-size: 11pt; margin: 0 0 8pt; }
.note { border: 2px solid #111; padding: 8px 10px; font-size: 11pt;
  line-height: 1.35; margin: 0 0 12pt; }
h2 { font-size: 13pt; margin: 10pt 0 4pt; }
table { width: 100%%; border-collapse: collapse; font-size: 11pt; }
th { text-align: left; background: #111; color: #fff; font-weight: bold;
  padding: 3px 6px; -webkit-print-color-adjust: exact;
  print-color-adjust: exact; }
td { padding: 2px 6px; border-bottom: 1px solid #ccc; vertical-align: top; }
td:nth-child(3), th:nth-child(3) { font-variant-numeric: tabular-nums; }
.pair { display: flex; gap: 16px; align-items: flex-start; }
.pair table { width: 50%%; }
.foot { font-size: 9pt; margin: 10pt 0 0; }
</style>
</head>
<body>
<h1>Go Secure</h1>
<p class="where">Northern California &middot; UV-5R channel card</p>
<p class="seed">%(seed)s</p>
<p class="meta">%(summary)s. The same seed and the same repeater list program the same channels. Dial the channel number.</p>
<p class="note">%(note)s</p>
<h2>Repeaters</h2>
<table>
<thead><tr><th>Ch</th><th>Name</th><th>Frequency</th><th>Offset</th><th>Tone</th></tr></thead>
<tbody>
%(repeaters)s
</tbody>
</table>
<h2>Simplex</h2>
<div class="pair">
<table>
<thead><tr><th>Ch</th><th>Band</th><th>Frequency</th><th>Name</th></tr></thead>
<tbody>
%(left)s
</tbody>
</table>
%(right)s
</div>
<p class="foot">Repeater inputs and outputs follow the NARCC Northern California band plan (2 m chart 2008-01-07, 70 cm chart 2007-05-07). Simplex is wide FM, high power, no tone.</p>
</body>
</html>
""" % {
        "seed": html.escape(plan.seed),
        "summary": html.escape(go_secure.summary(plan)),
        "note": html.escape(go_secure.LISTEN_NOTE),
        "repeaters": _repeater_rows(plan),
        "left": _simplex_table(left),
        "right": right_table,
    }


def write(plan, out_dir):
    """Write the letter card. Returns the files a person should open."""
    os.makedirs(out_dir, exist_ok=True)
    doc = build(plan)
    html_path = os.path.join(out_dir, "go-secure-letter.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(doc)
    pdf_path = os.path.join(out_dir, "go-secure-letter.pdf")
    if to_pdf(doc, pdf_path):
        return [pdf_path, html_path]
    return [html_path]
