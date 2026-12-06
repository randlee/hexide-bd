"""Draw each diagram yaml as the design pages' column-style SVG, between the page's markers."""

import html
import pathlib
import re
import sys

import yaml

root = pathlib.Path(__file__).resolve().parents[1]
W, H, GAP = 300, 56, 26


def svg(d):
    dec = {x["id"]: x for x in d["decisions"]}
    out, boxes, lines = d["outcomes"], [], []

    def label(o):
        return "reject" if o["result"] == "refused" else o["result"]

    def box(x, y, title, sub, cls):
        boxes.append((x, y, title, sub, cls))
        return y + H

    def chain(node, x, y, cls):  # follow one column until it splits or ends
        while True:
            if node in out:
                o = out[node]
                sub = o.get("message") or ""
                acts = " + ".join(o.get("actions") or [])
                return box(
                    x,
                    y,
                    o["result"],
                    "; ".join(s for s in (sub, acts) if s),
                    "n-teal" if o["result"] != "refused" else "n-red",
                )
            n = dec[node]
            title, _, sub = n["ask"].replace("#124;", "|").partition("<br/>")
            exits = [e for e in n["edges"] if e["to"] in out and len(n["edges"]) > 1]
            go = [e for e in n["edges"] if e not in exits]
            sub = sub or "; ".join(
                f"{e['when'].capitalize()}: {label(out[e['to']])}" for e in exits
            )
            y = box(x, y, title, sub, cls)
            if len(go) == 1:
                lines.append((x, y, x, y + GAP))
                y += GAP
                node = go[0]["to"]
                continue
            cols = [
                x - (len(go) - 1) * (W + 40) / 2 + i * (W + 40) for i in range(len(go))
            ]
            for e, cx, c in zip(go, cols, ("n-pur", "n-cor", "n-amb")):
                lines.append((x, y, cx, y + GAP))
                ey = box(cx, y + GAP, e["when"].replace("#124;", "|"), "", c)
                lines.append((cx, ey, cx, ey + GAP))
                chain(e["to"], cx, ey + GAP, c)
            return y

    chain(d["start"], 340, 20, "n-gry")
    width = max(b[0] for b in boxes) + W / 2 + 20
    height = max(b[1] for b in boxes) + H + 20
    parts = [
        f'<svg width="100%" viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="{html.escape(d["hook"])}">',
        '<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" stroke="context-stroke" stroke-width="1.5"/></marker></defs>',
    ]
    for x1, y1, x2, y2 in lines:
        mid = (y1 + y2) / 2
        parts.append(
            f'<path class="ln" d="M{x1:.0f} {y1} L{x1:.0f} {mid} L{x2:.0f} {mid} L{x2:.0f} {y2 - 2}" marker-end="url(#ah)"/>'
        )
    for x, y, t, s, c in boxes:
        ty = y + (18 if s else H / 2)
        parts.append(
            f'<g class="{c}"><rect x="{x - W / 2:.0f}" y="{y}" width="{W}" height="{H}" rx="8" stroke-width="0.5"/>'
            f'<text x="{x:.0f}" y="{ty}" text-anchor="middle" dominant-baseline="central" font-size="14" font-weight="500">{html.escape(t)}</text>'
            + (
                f'<text x="{x:.0f}" y="{y + 38}" text-anchor="middle" dominant-baseline="central" font-size="11">{html.escape(s)}</text>'
                if s
                else ""
            )
            + "</g>"
        )
    return "\n".join(parts + ["</svg>"])


for y in (root / "plugins/hexide-bd/diagrams").glob("*.yaml"):
    pat = re.compile(
        rf"(<!-- BEGIN GENERATED DIAGRAM {y.stem} -->\n).*?(<!-- END GENERATED DIAGRAM -->)",
        re.DOTALL,
    )
    for page in (root / "site/design").rglob("*.html"):
        text = page.read_text()
        if not pat.search(text):
            continue
        drawn = svg(yaml.safe_load(y.read_text()))
        new = pat.sub(lambda m, d=drawn: m.group(1) + d + "\n" + m.group(2), text)
        if new != text:
            if "--check" in sys.argv:
                sys.exit(f"{page} is out of date with {y.name}; run render.sh")
            page.write_text(new)
