"""Printable quick start guide (PDF) for a channel list.

Quarter-sheet cards (4.25 x 5.5 in): front = how-to, back = channels.
"""
import html
import os
import shutil
import subprocess
import tempfile


def channel_table(chans, groups):
    out = []
    for g in groups:
        rows = [c for c in chans if c["g"] == g["id"]]
        sub = (' <span class="gnote">%s</span>' % html.escape(g["print_note"])
               if g["print_note"] else "")
        out.append('<tr class="g"><td colspan="4">%s%s</td></tr>'
                   % (html.escape(g["print_label"]), sub))
        for c in rows:
            if c["talk"] == "listen":
                detail = "listen"
            elif c["shift"]:
                detail = "%s%s" % (c["shift"][0].replace("-", "&minus;"),
                                   c["tone"])
            else:
                detail = ""
            out.append(
                "<tr><td class='n'>%d</td><td class='nm'>%s</td>"
                "<td class='f'>%s</td><td class='d'>%s</td></tr>" % (
                    c["n"], html.escape(c["name"]), c["freq"], detail))
    # split into two columns at a group boundary near the middle
    blocks, cur = [], []
    for line in out:
        if line.startswith('<tr class="g"') and cur:
            blocks.append(cur)
            cur = []
        cur.append(line)
    blocks.append(cur)
    total = sum(len(b) for b in blocks)
    left, right, n = [], [], 0
    for b in blocks:
        (left if n + len(b) / 2 <= total / 2 else right).extend(b)
        n += len(b)
    return left, right


def front_page(chans, groups, cfg):
    kinds = {c["talk"] for c in chans}
    digits, what = cfg["keypad_example"]
    who = []
    if "ham" in kinds:
        who.append("Repeater and ham channels need an FCC amateur license "
                   "to transmit.")
    if "frs" in kinds:
        who.append("FRS talks to regular walkie-talkies.")
    if "listen" in kinds:
        who.append("<i>Listen</i> channels are receive-only.")
    rows = "\n".join("<tr><td>%s</td><td>%s</td></tr>"
                     % (g["range"], html.escape(g["map"])) for g in groups)
    foot = cfg["print_foot"]
    sub = ('<p class="sub">%s</p>' % html.escape(cfg["subtitle"])
           if cfg["subtitle"] else "")
    return """
<section class="page front">
  <h1>UV-5R Quick Start</h1>
  %(sub)s
  <ol class="steps">
    <li><b>On / volume:</b> top knob.</li>
    <li><b>Screen:</b> top line = channel name, bottom = frequency.
      Frequency on top? Press <span class="key">VFO/MR</span>.</li>
    <li><b>Channel:</b> <span class="key">&#9650;</span><span
      class="key">&#9660;</span> or 3 digits: %(digits)s = %(what)s.</li>
    <li><b>Talk:</b> hold <span class="key">PTT</span>, wait 1 sec, speak.
      Let go to listen.</li>
    <li><b>Line:</b> <span class="key">A/B</span> picks top or bottom
      (the arrow is the one you talk on).</li>
    <li><b>Scan:</b> hold <span class="key">&lowast;</span>.
      <b>Lock:</b> hold <span class="key">#</span>.</li>
    <li><span class="key">MONI</span> light, hold = weak signals.
      <span class="key">CALL</span> FM radio, <b>hold = alarm</b>.</li>
  </ol>
  <div class="box emerg"><b>Emergency:</b> %(emerg)s</div>
  <div class="box law">%(who)s</div>
  <table class="map">%(rows)s</table>
  %(foot)s
</section>
""" % {"sub": sub,
       "digits": "".join('<span class="key">%s</span>' % d for d in digits),
       "what": html.escape(what), "emerg": cfg["emergency"],
       "who": " ".join(who), "rows": rows,
       "foot": '<p class="foot">%s</p>' % foot if foot else ""}


def back_page(chans, groups):
    left, right = channel_table(chans, groups)
    return """
<section class="page back">
  <h2>Channels</h2>
  <div class="cols">
    <table>%s</table>
    <table>%s</table>
  </div>
  <p class="key-legend"><b>&minus;/+</b> repeater, tone pre-set &middot;
  blank = radio-to-radio &middot; <b>listen</b> = receive only</p>
</section>
""" % ("\n".join(left), "\n".join(right))


CSS = """
@page { size: %(size)s; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "DejaVu Sans", "Liberation Sans", Arial,
       sans-serif; color: #111; }
.sheet { display: grid; grid-template-columns: repeat(%(cols)d, 4.25in);
         grid-auto-rows: 5.5in; width: %(w)s; height: %(h)s;
         page-break-after: always; overflow: hidden; }
.sheet:last-child { page-break-after: auto; }
.page { width: 4.25in; height: 5.5in; padding: 0.22in 0.24in 0.2in;
        position: relative; overflow: hidden; }
.cut .page { outline: 0.5px dashed #bbb; outline-offset: -0.25px; }
h1 { font-size: 13.5pt; margin: 0; letter-spacing: -0.2px; }
h2 { font-size: 11pt; margin: 0 0 3pt; }
.sub { margin: 0 0 4pt; color: #555; font-size: 7pt; }
.steps { margin: 0; padding-left: 11pt; font-size: 7pt; line-height: 1.28; }
.steps li { margin-bottom: 2.2pt; }
.key { display: inline-block; border: 0.75px solid #333; border-radius: 2px;
       padding: 0 2pt; font-size: 6pt; font-weight: bold; line-height: 1.3;
       background: #f1f1f1; margin: 0 0.4pt; white-space: nowrap; }
.box { border: 1px solid #111; border-radius: 3px; padding: 2.5pt 4pt;
       font-size: 6.6pt; line-height: 1.28; margin-top: 4pt; }
.emerg { border-color: #b00; background: #fff4f4; }
.law { background: #f6f6f6; }
.foot { font-size: 6.2pt; color: #444; margin: 4pt 0 0; line-height: 1.25; }
.map { width: 100%%; margin-top: 4pt; font-size: 6.4pt; border-collapse: collapse;
       border-top: 1.5px solid #111; }
.map td { padding: 0.9pt 3pt 0.9pt 0; border-bottom: 0.5px solid #ddd;
          white-space: normal; }
.map td:first-child { font-weight: bold; width: 3.6em; white-space: nowrap; }
.cols { display: flex; gap: 0.1in; }
.cols table { border-collapse: collapse; font-size: 6.3pt; width: 50%%; }
.cols td { padding: 0.55pt 1.5pt; border-bottom: 0.5px solid #e2e2e2;
           white-space: nowrap; }
tr.g td { background: #111; color: #fff; font-weight: bold; font-size: 6.1pt;
          padding: 1.2pt 2.5pt; border: none; }
.gnote { font-weight: normal; color: #ccc; font-size: 5.4pt; }
td.n { text-align: right; font-weight: bold; width: 1.6em; }
td.nm { font-family: "DejaVu Sans Mono", monospace; font-size: 6pt; }
td.f { text-align: right; font-variant-numeric: tabular-nums; }
td.d { color: #555; font-size: 5.6pt; }
/* the front has room to spare: larger type for readability */
.front h1 { font-size: 16pt; }
.front .sub { font-size: 8pt; margin-bottom: 6pt; }
.front .steps { font-size: 8.4pt; line-height: 1.32; padding-left: 13pt; }
.front .steps li { margin-bottom: 3.4pt; }
.front .key { font-size: 7pt; }
.front .box { font-size: 7.8pt; padding: 3.5pt 5pt; margin-top: 6pt; }
.front .map { font-size: 7.6pt; margin-top: 6pt; }
.front .map td { padding: 1.4pt 3pt 1.4pt 0; }
.front .foot { font-size: 7.2pt; margin-top: 5pt; }
.key-legend { font-size: 5.6pt; color: #444; margin: 0;
              position: absolute; bottom: 0.17in; left: 0.24in; right: 0.24in; }
"""

FORMATS = {
    # name: (page size, columns, rows)
    "quickstart-quarter": ("4.25in 5.5in", 1, 1),
    "quickstart-letter-4up": ("8.5in 11in", 2, 2),
}


def build(chans, groups, cfg, fmt):
    size, cols, rows = FORMATS[fmt]
    n = cols * rows
    w, h = size.split()
    css = CSS % {"size": size, "cols": cols, "w": w, "h": h}
    front, back = front_page(chans, groups, cfg), back_page(chans, groups)
    cut = " cut" if n > 1 else ""
    body = ('<div class="sheet%s">%s</div><div class="sheet%s">%s</div>'
            % (cut, front * n, cut, back * n))
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            "<title>UV-5R Quick Start</title><style>%s</style></head>"
            "<body>%s</body></html>" % (css, body))


def find_browser():
    for name in ("chromium", "chromium-browser", "google-chrome",
                 "google-chrome-stable", "microsoft-edge"):
        path = shutil.which(name)
        if path:
            return path
    for path in (
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"):
        if os.path.exists(path):
            return path
    return None


def to_pdf(doc, pdf):
    browser = find_browser()
    if not browser:
        return False
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(doc)
        src = f.name
    try:
        subprocess.run([browser, "--headless", "--disable-gpu",
                        "--no-pdf-header-footer", "--print-to-pdf=" + pdf,
                        "file://" + src], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finally:
        os.unlink(src)
    return True


def write(chans, groups, cfg, out_dir):
    """Writes the quarter-sheet guides (HTML, plus PDF when a Chrome or
    Chromium browser is installed). Returns the files written."""
    written = []
    for fmt in ("quickstart-letter-4up", "quickstart-quarter"):
        doc = build(chans, groups, cfg, fmt)
        html_path = os.path.join(out_dir, fmt + ".html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(doc)
        pdf = os.path.join(out_dir, fmt + ".pdf")
        written.append(pdf if to_pdf(doc, pdf) else html_path)
    return written
