#!/usr/bin/env python3
"""Draw an Arduino wiring diagram as SVG from a wiring JSON file.

Usage:
    python wiring_diagram.py wiring.json -o wiring.svg

Standard library only. The JSON format is documented in references/wiring-diagram.md.
The board is drawn on the left with its used pins on its right edge; every other
part (sensors, modules, resistors, power supplies) is stacked on the right with its
pins on its left edge. Each wire gets its own vertical lane between them, so wires
never run on top of each other, and a numbered legend lists every connection.
"""

import argparse
import json
import sys
from xml.sax.saxutils import escape

PIN_GAP = 26          # vertical distance between pins
HEADER = 34           # box title height
BOX_PAD = 14          # padding under the last pin
BOARD_W = 170
PART_W = 170
LANE_GAP = 16         # horizontal distance between wire lanes
MARGIN = 30
PART_GAP = 26         # vertical gap between parts
LEGEND_LINE = 20

POWER_COLOR = "#d62728"
GROUND_COLOR = "#222222"
SIGNAL_COLORS = ["#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd", "#17becf",
                 "#8c564b", "#e377c2", "#bcbd22", "#7f7f7f"]

POWER_WORDS = ("VCC", "VDD", "VIN", "5V", "3V3", "3.3V", "12V", "V+", "+5V", "+12V", "VBUS", "VBAT")
GROUND_WORDS = ("GND", "VSS", "V-", "0V")


class WiringError(Exception):
    pass


def classify(pin_a, pin_b):
    """Infer wire type from pin names: ground if either end is a ground pin, then power."""
    names = (pin_a.upper(), pin_b.upper())
    if any(n in GROUND_WORDS or n.startswith("GND") or n.endswith("GND") for n in names):
        return "ground"
    if any(n in POWER_WORDS or n.startswith("+") for n in names):
        return "power"
    return "signal"


def parse_endpoint(text, known_ids):
    if "." not in text:
        raise WiringError(f'endpoint "{text}" must look like "partId.PIN" (e.g. "board.GPIO4")')
    part_id, pin = text.split(".", 1)
    if part_id not in known_ids:
        raise WiringError(f'endpoint "{text}" refers to unknown part "{part_id}"; '
                          f'known: {", ".join(sorted(known_ids))}')
    if not pin:
        raise WiringError(f'endpoint "{text}" has no pin name')
    return part_id, pin


def load(data):
    if "board" not in data or "connections" not in data:
        raise WiringError('the JSON needs at least "board" and "connections"')
    board = {"id": "board", "name": data["board"].get("name", "Board"),
             "pins": list(data["board"].get("pins", []))}
    parts = []
    for p in data.get("parts", []):
        if "id" not in p:
            raise WiringError(f"part without an id: {p}")
        if p["id"] == "board":
            raise WiringError('"board" is reserved for the board itself')
        parts.append({"id": p["id"], "name": p.get("name", p["id"]),
                      "pins": list(p.get("pins", [])), "note": p.get("note", "")})
    ids = [p["id"] for p in parts]
    if len(ids) != len(set(ids)):
        raise WiringError("part ids must be unique")
    by_id = {"board": board, **{p["id"]: p for p in parts}}

    wires = []
    for i, c in enumerate(data["connections"], 1):
        if "from" not in c or "to" not in c:
            raise WiringError(f'connection #{i} needs "from" and "to"')
        a = parse_endpoint(c["from"], by_id)
        b = parse_endpoint(c["to"], by_id)
        for part_id, pin in (a, b):
            if pin not in by_id[part_id]["pins"]:
                by_id[part_id]["pins"].append(pin)   # undeclared pins are added in order of use
        kind = c.get("type") or classify(a[1], b[1])
        wires.append({"a": a, "b": b, "type": kind, "note": c.get("note", ""), "color": c.get("color")})

    # Only draw board pins that are used, keeping the declared order.
    used = {w["a"][1] for w in wires if w["a"][0] == "board"} | {w["b"][1] for w in wires if w["b"][0] == "board"}
    board["pins"] = [p for p in board["pins"] if p in used]
    return data.get("title", ""), board, parts, wires, data.get("notes", [])


def assign_lanes(wires, anchors):
    """Order wire lanes so that wires nest instead of crossing.

    Board-to-part wires going up take the left lanes, highest destination first;
    wires going down follow, lowest destination first; part-to-part wires go
    nearest the parts. Returns the lane number (1-based) for each wire, in input order.
    """
    up, down, side = [], [], []
    for i, w in enumerate(wires):
        ends = [w["a"], w["b"]]
        if ("board" == ends[0][0]) == ("board" == ends[1][0]):
            side.append((anchors[ends[0]][1], i))
            continue
        board_end = ends[0] if ends[0][0] == "board" else ends[1]
        part_end = ends[1] if board_end is ends[0] else ends[0]
        yb, yp = anchors[board_end][1], anchors[part_end][1]
        (up if yp <= yb else down).append((yp, yb, i))
    order = [i for _, _, i in sorted(up)] + \
            [i for _, _, i in sorted(down, key=lambda t: (-t[0], -t[1]))] + \
            [i for _, i in sorted(side)]
    lanes = [0] * len(wires)
    for lane, i in enumerate(order, 1):
        lanes[i] = lane
    return lanes


def text_width(text, size, bold=False):
    """Rough rendered width of text; good enough to size boxes so labels fit."""
    return len(text) * size * (0.62 if bold else 0.56)


def box_width(item, minimum):
    title = text_width(item["name"], 14, bold=True) + 24
    pins = max([text_width(p, 12) for p in item["pins"]] + [0]) + 30
    return int(max(minimum, title, pins))


def box_height(n_pins):
    return HEADER + max(n_pins, 1) * PIN_GAP + BOX_PAD


def render(title, board, parts, wires, notes):
    lanes_w = (len(wires) + 1) * LANE_GAP + 40
    top = MARGIN + (40 if title else 0)
    board_x = MARGIN
    board_w = box_width(board, BOARD_W)
    part_w = max([box_width(p, PART_W) for p in parts] + [PART_W])
    parts_x = board_x + board_w + lanes_w

    anchors = {}   # (part_id, pin) -> (x, y)
    shapes = []

    # Parts column, top to bottom.
    y = top
    for p in parts:
        h = box_height(len(p["pins"]))
        p["box"] = (parts_x, y, part_w, h)
        for i, pin in enumerate(p["pins"]):
            anchors[(p["id"], pin)] = (parts_x, y + HEADER + PIN_GAP * i + PIN_GAP / 2)
        y += h + PART_GAP
    parts_bottom = y - PART_GAP if parts else top

    # Board, vertically centred against the parts column.
    bh = box_height(len(board["pins"]))
    by = top + max(0, (parts_bottom - top - bh) / 2)
    board["box"] = (board_x, by, board_w, bh)
    for i, pin in enumerate(board["pins"]):
        anchors[("board", pin)] = (board_x + board_w, by + HEADER + PIN_GAP * i + PIN_GAP / 2)

    diagram_bottom = max(parts_bottom, by + bh)
    width = parts_x + part_w + MARGIN

    # Boxes.
    for item, fill, stroke in [(board, "#e8f0fb", "#2b5797")] + [(p, "#f7f7f7", "#555555") for p in parts]:
        x, yy, w, h = item["box"]
        shapes.append(f'<rect x="{x}" y="{yy}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        shapes.append(f'<text x="{x + w / 2}" y="{yy + 22}" text-anchor="middle" font-weight="bold" font-size="14">{escape(item["name"])}</text>')
        on_right = item is board
        for pin in item["pins"]:
            ax, ay = anchors[(item["id"], pin)]
            tx = ax - 10 if on_right else ax + 10
            anchor = "end" if on_right else "start"
            shapes.append(f'<circle cx="{ax}" cy="{ay}" r="4" fill="{stroke}"/>')
            shapes.append(f'<text x="{tx}" y="{ay + 4}" text-anchor="{anchor}" font-size="12">{escape(pin)}</text>')

    # Wires: horizontal out of each pin to the wire's own lane, vertical along the lane.
    signal_i = 0
    wire_svg, badge_svg = [], []
    lane_start = board_x + board_w + 30
    lane_of = assign_lanes(wires, anchors)
    for n, w in enumerate(wires, 1):
        if w["color"]:
            color = w["color"]
        elif w["type"] == "power":
            color = POWER_COLOR
        elif w["type"] == "ground":
            color = GROUND_COLOR
        else:
            color = SIGNAL_COLORS[signal_i % len(SIGNAL_COLORS)]
            signal_i += 1
        w["color"] = color
        x1, y1 = anchors[w["a"]]
        x2, y2 = anchors[w["b"]]
        lx = lane_start + lane_of[n - 1] * LANE_GAP
        dash = ' stroke-dasharray="6 4"' if w["type"] == "ground" else ""
        wire_svg.append(f'<polyline points="{x1},{y1} {lx},{y1} {lx},{y2} {x2},{y2}" fill="none" '
                        f'stroke="{color}" stroke-width="2.5"{dash} stroke-linejoin="round"/>')
        my = (y1 + y2) / 2
        badge_svg.append(f'<circle cx="{lx}" cy="{my}" r="8" fill="white" stroke="{color}" stroke-width="1.5"/>'
                         f'<text x="{lx}" y="{my + 3.5}" text-anchor="middle" font-size="9" font-weight="bold">{n}</text>')

    # Legend.
    names = {"board": board["name"], **{p["id"]: p["name"] for p in parts}}
    ly = diagram_bottom + 40
    legend = [f'<text x="{MARGIN}" y="{ly}" font-weight="bold" font-size="14">Connections</text>']
    legend_texts = []
    ly += LEGEND_LINE + 4
    for n, w in enumerate(wires, 1):
        text = f'{n}. {names[w["a"][0]]} {w["a"][1]}  →  {names[w["b"][0]]} {w["b"][1]}'
        if w["note"]:
            text += f'  ({w["note"]})'
        legend_texts.append(text)
        legend.append(f'<rect x="{MARGIN}" y="{ly - 10}" width="14" height="4" fill="{w["color"]}"/>'
                      f'<text x="{MARGIN + 22}" y="{ly - 4}" font-size="12">{escape(text)}</text>')
        ly += LEGEND_LINE
    extra_notes = [f'{p["name"]}: {p["note"]}' for p in parts if p["note"]] + list(notes)
    if extra_notes:
        ly += 10
        legend.append(f'<text x="{MARGIN}" y="{ly}" font-weight="bold" font-size="14">Notes</text>')
        ly += LEGEND_LINE + 4
        for note in extra_notes:
            legend.append(f'<text x="{MARGIN}" y="{ly - 4}" font-size="12">• {escape(note)}</text>')
            ly += LEGEND_LINE
    key_y = ly + 10
    legend.append(
        f'<text x="{MARGIN}" y="{key_y}" font-size="11" fill="#555">'
        f'Red = power, black dashed = ground, other colours = signals. Numbers match the list above.</text>')

    legend_texts += extra_notes
    longest = max([len(t) for t in legend_texts] + [0])
    height = key_y + MARGIN
    width = int(max(width, MARGIN * 2 + 22 + longest * 6.8, 560))
    title_svg = (f'<text x="{MARGIN}" y="{MARGIN + 14}" font-weight="bold" font-size="18">{escape(title)}</text>'
                 if title else "")
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
        f'<rect width="100%" height="100%" fill="white"/>',
        title_svg, *wire_svg, *shapes, *badge_svg, *legend, "</svg>", ""])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wiring_json")
    ap.add_argument("-o", "--output", default="wiring.svg")
    args = ap.parse_args(argv)
    try:
        with open(args.wiring_json, encoding="utf-8") as f:
            data = json.load(f)
        svg = render(*load(data))
    except (WiringError, json.JSONDecodeError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
