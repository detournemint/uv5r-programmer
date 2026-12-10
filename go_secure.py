"""Go Secure: one shared simplex plan for a group of UV-5R radios.

Northern California only. Repeater channels already in the selected list
stay put. Every other memory is replaced with a simplex channel drawn from
a seed, or cleared.

The same seed and the same repeater list always produce the same channels.
Draws use a 5 kHz grid on 144–148 MHz and 420–450 MHz, minus the FM repeater
segments on the NARCC band plan charts:

- 2 m, chart dated 2008-01-07
  https://www.narcc.org/Rptr_Lists/2Mchart-20080107.pdf
- 70 cm, chart dated 2007-05-07
  https://www.narcc.org/Rptr_Lists/70cmchart-20070507-1.pdf

32 simplex channels fit on one printed card and give the group a pile of
alternates when a channel is jammed. Open spectrum after those repeater
segments come out is about 1.6 MHz on 2 m and about 20 MHz on 70 cm, so the
32 split 2 and 30. Within a band, each channel is picked from its own slice
of the eligible list, then the channels are shuffled into memory. The slice
keeps them spread across the band. The shuffle keeps channel numbers from
lining up with frequency order.

No tone and no offset. Wide FM, high power. Listen before you transmit:
the grid includes CW, digital, weak-signal, satellite, and link frequencies.
"""
import csv
import hashlib
import os
import random

# Channels 1–127 are the ones a person dials. Location 0 is left alone.
FIRST_CHANNEL = 1
LAST_CHANNEL = 127
SIMPLEX_COUNT = 32
STEP_KHZ = 5

# Half-open ranges in kHz. Taken from the orange "FM Repeaters" blocks on
# the NARCC charts. 146.400 and 147.400 are inside the repeater blocks.
# 146.405 and 147.405 are the first frequencies past those edges.
REPEATER_2M_KHZ = (
    (144500, 144900),   # repeater inputs
    (145100, 145500),   # repeater outputs
    (146000, 146405),   # repeater inputs, through 146.400
    (146600, 147405),   # repeater inputs and outputs, through 147.400
    (147600, 148000),   # repeater inputs
)

# 440.000–450.000 is the FM repeater block, except three simplex channels
# the chart calls out inside it. 441.875/446.875 is a shared repeater pair,
# so it stays excluded.
SIMPLEX_HOLES_70CM_KHZ = (441000, 446000, 446500)
REPEATER_70CM_KHZ = (440000, 450000)

BANDS = ("2m", "70cm")
BAND_LABEL = {"2m": "2 m", "70cm": "70 cm"}
NAME_PREFIX = {"2m": "2M", "70cm": "70"}

LISTEN_NOTE = (
    "Listen before you transmit. This plan skips Northern California "
    "repeater inputs and outputs. It can still land on frequencies other "
    "people are using, including CW, digital, weak-signal, and satellites. "
    "You need an amateur license to transmit."
)

# Easy to read back from a card. The seed can be any text. This list is
# only for the New seed button.
WORDS = (
    "amber", "birch", "cedar", "delta", "ember", "flint", "granite", "harbor",
    "iron", "jasper", "kelp", "lantern", "maple", "north", "oak", "pebble",
    "quartz", "river", "spruce", "timber", "umber", "violet", "willow", "yarrow",
    "anchor", "basin", "cobble", "drift", "eagle", "falcon", "glacier", "heron",
    "inlet", "juniper", "kestrel", "lagoon", "mesa", "needle", "orchard", "pine",
    "ridge", "summit", "thistle", "upland", "valley", "wheat", "yard", "zephyr",
    "brook", "canyon", "dune", "field", "grove", "hazel", "island", "jade",
    "marsh", "nimbus", "olive", "prairie", "quill", "reed", "sage", "trail",
)

CHIRP_FIELDS = [
    "Location", "Name", "Frequency", "Duplex", "Offset", "Tone",
    "rToneFreq", "cToneFreq", "DtcsCode", "DtcsPolarity", "Mode", "TStep",
    "Skip", "Power", "Comment",
]

HERE = os.path.dirname(os.path.abspath(__file__))


def format_mhz(khz):
    """MHz with three decimals, from an integer kHz value."""
    return "%d.%03d" % (khz // 1000, khz % 1000)


def _pretty_freq(text):
    try:
        khz = int(round(float(text) * 1000))
    except (TypeError, ValueError):
        return text or ""
    return format_mhz(khz)


def _offset_text(row):
    duplex = (row.get("Duplex") or "").strip()
    try:
        offset = abs(float(row.get("Offset") or 0))
    except (TypeError, ValueError):
        return duplex
    text = ("%.3f" % offset).rstrip("0").rstrip(".")
    if "." not in text:
        text += ".0"
    if duplex == "-":
        return "-" + text
    if duplex == "+":
        return "+" + text
    return ""


def format_mhz6(khz):
    """CHIRP's six-decimal MHz column."""
    return "%d.%03d000" % (khz // 1000, khz % 1000)


def in_repeater_segment(khz):
    """True when khz is a Northern California repeater input or output."""
    if 144000 <= khz < 148000:
        for start, stop in REPEATER_2M_KHZ:
            if start <= khz < stop:
                return True
        return False
    if REPEATER_70CM_KHZ[0] <= khz < REPEATER_70CM_KHZ[1]:
        return khz not in SIMPLEX_HOLES_70CM_KHZ
    return False


def eligible(khz):
    """True when a simplex channel may use this 5 kHz point."""
    if khz % STEP_KHZ:
        return False
    if 144000 <= khz < 148000 or 420000 <= khz < 450000:
        return not in_repeater_segment(khz)
    return False


def eligible_pools():
    """Sorted eligible frequencies in kHz, one list per band."""
    two = [k for k in range(144000, 148000, STEP_KHZ) if eligible(k)]
    seventy = [k for k in range(420000, 450000, STEP_KHZ) if eligible(k)]
    return {"2m": two, "70cm": seventy}


def rng_for(seed):
    """RNG whose sequence depends only on the seed text.

    An int seed keeps Python's generator off the versioned string-seed
    mixer. Sampling below uses randrange only, because random.sample
    changed its algorithm in Python 3.11.
    """
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def allocate(n, sizes):
    """Split n across bands in proportion to how many frequencies each has."""
    total = sum(sizes[b] for b in BANDS)
    if total <= 0 or n <= 0:
        return {b: 0 for b in BANDS}
    n = min(n, total)
    raw = {b: n * sizes[b] / float(total) for b in BANDS}
    counts = {b: min(sizes[b], int(raw[b])) for b in BANDS}
    left = n - sum(counts.values())
    order = sorted(BANDS, key=lambda b: (raw[b] - int(raw[b]), sizes[b]),
                   reverse=True)
    while left > 0:
        moved = False
        for band in order:
            if left <= 0:
                break
            if counts[band] < sizes[band]:
                counts[band] += 1
                left -= 1
                moved = True
        if not moved:
            break
    return counts


def stratified(pool, k, rng):
    """One frequency from each even slice of a sorted pool."""
    if k <= 0:
        return []
    if k > len(pool):
        raise ValueError("Need %d frequencies, pool has %d" % (k, len(pool)))
    base, extra = divmod(len(pool), k)
    chosen = []
    start = 0
    for i in range(k):
        size = base + (1 if i < extra else 0)
        chosen.append(pool[start + rng.randrange(size)])
        start += size
    return chosen


def shuffle(items, rng):
    items = list(items)
    for i in range(len(items) - 1, 0, -1):
        j = rng.randrange(i + 1)
        items[i], items[j] = items[j], items[i]
    return items


def new_seed():
    rng = random.SystemRandom()
    return "-".join(rng.choice(WORDS) for _ in range(3))


def _is_repeater(row):
    return (row.get("Duplex") or "").strip() in ("+", "-")


def load_repeaters(list_path):
    """Repeater rows from a CHIRP CSV, last row winning on a shared location."""
    with open(list_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or CHIRP_FIELDS)
        rows = list(reader)
    by_loc = {}
    order = []
    for row in rows:
        loc = (row.get("Location") or "").strip()
        if not loc or not _is_repeater(row):
            continue
        try:
            n = int(loc)
        except ValueError:
            raise ValueError("Repeater location is not a number: %s" % loc)
        if n not in by_loc:
            order.append(n)
        by_loc[n] = row
    return fieldnames, [by_loc[n] for n in order]


def draw(seed, n, pools):
    counts = allocate(n, {b: len(pools[b]) for b in BANDS})
    rng = rng_for(seed)
    picked = []
    for band in BANDS:
        for khz in stratified(pools[band], counts[band], rng):
            picked.append((band, khz))
    return shuffle(picked, rng), counts


def _simplex_row(location, name, khz):
    return {
        "Location": str(location),
        "Name": name,
        "Frequency": format_mhz6(khz),
        "Duplex": "",
        "Offset": "0.000000",
        "Tone": "",
        "rToneFreq": "88.5",
        "cToneFreq": "88.5",
        "DtcsCode": "023",
        "DtcsPolarity": "NN",
        "Mode": "FM",
        "TStep": "5.00",
        "Skip": "",
        "Power": "4.0W",
        "Comment": "Go Secure simplex. Listen before transmitting.",
    }


class Plan(object):
    def __init__(self, seed, list_path, fieldnames, repeaters, simplex, counts):
        self.seed = seed
        self.list_path = list_path
        self.fieldnames = fieldnames
        self.repeaters = repeaters
        self.simplex = simplex
        self.counts = counts

    @property
    def cleared(self):
        used = set()
        for row in self.repeaters:
            n = int(row["Location"])
            if FIRST_CHANNEL <= n <= LAST_CHANNEL:
                used.add(n)
        used.update(ch["n"] for ch in self.simplex)
        return (LAST_CHANNEL - FIRST_CHANNEL + 1) - len(used)


def build_plan(seed, list_path, count=SIMPLEX_COUNT):
    seed = (seed or "").strip()
    if not seed:
        raise ValueError("Enter a seed.")
    if not os.path.exists(list_path):
        raise ValueError("Channel list not found: %s" % list_path)
    fieldnames, repeaters = load_repeaters(list_path)
    used = set()
    for row in repeaters:
        n = int(row["Location"])
        if FIRST_CHANNEL <= n <= LAST_CHANNEL:
            used.add(n)
    free = [n for n in range(FIRST_CHANNEL, LAST_CHANNEL + 1) if n not in used]
    n = min(count, len(free))
    pools = eligible_pools()
    picked, counts = draw(seed, n, pools)
    simplex = []
    for location, (band, khz) in zip(free, picked):
        simplex.append({
            "n": location,
            "band": band,
            "khz": khz,
            "name": "",
            "row": _simplex_row(location, "", khz),
        })
    # Number each band in channel order. Channel order is not frequency order.
    seq = {b: 0 for b in BANDS}
    for ch in simplex:
        seq[ch["band"]] += 1
        name = "%s %02d" % (NAME_PREFIX[ch["band"]], seq[ch["band"]])
        if len(name) > 7:
            raise ValueError("Channel name %r is longer than 7 characters" % name)
        ch["name"] = name
        ch["row"]["Name"] = name
    return Plan(seed, os.path.abspath(list_path), fieldnames, repeaters,
                simplex, counts)


def summary(plan):
    return ("%d repeater channels kept, %d simplex written "
            "(%d on 2 m, %d on 70 cm), %d memories cleared" % (
                len(plan.repeaters), len(plan.simplex),
                plan.counts["2m"], plan.counts["70cm"], plan.cleared))


def describe(plan):
    lines = [
        "Seed: %s" % plan.seed,
        os.path.basename(plan.list_path),
        summary(plan),
        "",
        "Repeaters",
    ]
    if not plan.repeaters:
        lines.append("  (none in this list)")
    for row in sorted(plan.repeaters, key=lambda r: int(r["Location"])):
        tone = ""
        if (row.get("Tone") or "").strip() == "Tone" and row.get("rToneFreq"):
            try:
                tone = "%.1f" % float(row["rToneFreq"])
            except ValueError:
                tone = row["rToneFreq"]
        lines.append("  %3s  %-7s  %8s  %6s  %s" % (
            row["Location"].strip(), (row.get("Name") or "")[:7],
            _pretty_freq(row.get("Frequency")),
            _offset_text(row),
            tone))
    lines.append("")
    lines.append("Simplex")
    for ch in plan.simplex:
        lines.append("  %3d  %-5s  %s  %s" % (
            ch["n"], BAND_LABEL[ch["band"]], format_mhz(ch["khz"]), ch["name"]))
    return "\n".join(lines)


def write_csv(plan, path):
    fields = list(plan.fieldnames or CHIRP_FIELDS)
    for key in CHIRP_FIELDS:
        if key not in fields:
            fields.append(key)
    rows = []
    for row in plan.repeaters:
        rows.append({k: row.get(k, "") or "" for k in fields})
    for ch in plan.simplex:
        rows.append({k: ch["row"].get(k, "") or "" for k in fields})
    rows.sort(key=lambda r: int(r["Location"]))
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n",
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def slug(seed):
    keep = []
    for ch in seed.strip():
        if ch.isalnum() or ch in "._-":
            keep.append(ch)
        elif keep and keep[-1] != "-":
            keep.append("-")
    text = "".join(keep).strip("-")
    return (text or "plan")[:80]


def export_dir(plan):
    out = os.path.join(HERE, "out", "go-secure", slug(plan.seed))
    os.makedirs(out, exist_ok=True)
    return out


def export_csv(plan):
    return write_csv(plan, os.path.join(export_dir(plan), "channels.csv"))


def export(plan):
    """Write the CHIRP CSV and the letter-size channel card."""
    csv_path = export_csv(plan)
    from guides.secure_card import write
    files = write(plan, os.path.dirname(csv_path))
    return csv_path, files
