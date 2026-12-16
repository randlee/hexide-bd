"""Generate the design pages' diagram and tables from a diagram yaml (the spec).

A page marks each generated part with <!-- BEGIN GENERATED <part> <yaml stem> --> ...
<!-- END GENERATED -->, where <part> is DIAGRAM, STATES or ERRORS. --check fails on drift.
"""

import html
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
W, H, GAP = 300, 56, 26
STATES = ["closed", "open", "in_progress", "hooked", "blocked", "deferred", "pinned"]


def walk(d, facts):
    """Follow the spec for one set of facts; return the outcome id."""
    dec = {x["id"]: x for x in d["decisions"]}
    node = d["start"]
    while node in dec:
        edges = dec[node]["edges"]
        hit = [
            e
            for e in edges
            if e.get("given") and all(facts.get(k) == v for k, v in e["given"].items())
        ]
        node = (hit or [e for e in edges if e.get("baseline")])[0]["to"]
    return node


def cell(d, o):
    out = d["outcomes"][o]
    if out["result"] == "refused":
        return f"reject: {out['error']}"
    return "accept" + (f" ({out['note']})" if out.get("note") else "")


def states(d):
    base = d["baseline"]
    cols = [
        ("completed, caller is assignee", {"request": "completed", "claim": "caller"}),
        (
            "completed, caller is not assignee",
            {"request": "completed", "claim": "other"},
        ),
        (
            "refused / cancelled, caller is assignee",
            {"request": "refused", "claim": "caller"},
        ),
        (
            "refused / cancelled, caller is not assignee",
            {"request": "refused", "claim": "other"},
        ),
    ]
    rows = [
        "<table><tr><th>Bead status</th>"
        + "".join(f"<th>{c}</th>" for c, _ in cols)
        + "</tr>"
    ]
    for s in STATES:
        tds = "".join(
            f"<td>{html.escape(cell(d, walk(d, {**base, **f, 'bead': s})))}</td>"
            for _, f in cols
        )
        rows.append(f"<tr><td><code>{s}</code></td>{tds}</tr>")
    return "\n".join(rows + ["</table>"])


def errors(d):
    rows = [
        "<table><tr><th>Id</th><th>When</th><th>Remedy shown to the caller</th></tr>"
    ]
    for o in d["outcomes"].values():
        if o.get("error"):
            rows.append(
                f"<tr><td><code>{html.escape(o['error'])}</code></td><td>{html.escape(o['when'])}</td><td>{html.escape(o['remedy'])}</td></tr>"
            )
    return "\n".join(rows + ["</table>"])


def layout(d):
    """Walk the spec's page boxes: (boxes, lines, links); links join box indexes."""
    dec = {x["id"]: x for x in d["decisions"]}
    out, boxes, lines, links = d["outcomes"], [], [], []

    def nxt(node):  # skip decisions that are not on the page, along their baseline edge
        while node in dec and "page" not in dec[node]:
            node = next(e for e in dec[node]["edges"] if e.get("baseline"))["to"]
        return node

    def box(x, y, title, sub, cls, parent):
        if parent is not None:
            links.append((parent, len(boxes)))
        boxes.append((x, y, title, sub, cls))
        return y + H

    def chain(node, x, y, cls, parent=None):
        node = nxt(node)
        if node in out:
            o = out[node]
            sub = "; ".join(
                filter(None, [o.get("note"), " + ".join(o.get("actions", []))])
            )
            return box(x, y, o.get("page", o["result"]), sub, "n-teal", parent)
        page = dec[node]["page"]
        y = box(x, y, page["title"], page.get("sub", ""), cls, parent)
        me = len(boxes) - 1
        forward = [
            e
            for e in dec[node]["edges"]
            if nxt(e["to"]) not in out or out[nxt(e["to"])]["result"] != "refused"
        ]
        targets = {}
        for e in forward:
            targets.setdefault(nxt(e["to"]), []).append(e["when"])
        if len(targets) == 1:
            lines.append((x, y, x, y + GAP))
            return chain(next(iter(targets)), x, y + GAP, cls, me)
        cols = [
            x - (len(targets) - 1) * (W + 40) / 2 + i * (W + 40)
            for i in range(len(targets))
        ]
        for (to, whens), cx, c in zip(
            targets.items(), cols, ("n-pur", "n-cor", "n-amb")
        ):
            lines.append((x, y, cx, y + GAP))
            ey = box(cx, y + GAP, " | ".join(whens), "", c, me)
            lines.append((cx, ey, cx, ey + GAP))
            chain(to, cx, ey + GAP, c, len(boxes) - 1)
        return y

    chain(d["start"], 0, 20, "n-gry")
    return boxes, lines, links


def mermaid(d):
    """The page diagram as Mermaid, for the ADR."""
    boxes, _, links = layout(d)

    def esc(t):
        return t.replace('"', "#quot;").replace("<", "#lt;").replace(">", "#gt;")

    rows = ["```mermaid", "flowchart TD"]
    for i, (_, _, t, s, _) in enumerate(boxes):
        rows.append(f'  b{i}["{esc(t)}' + (f"<br/>{esc(s)}" if s else "") + '"]')
    rows += [f"  b{a} --> b{b}" for a, b in links]
    return "\n".join(rows + ["```"])


def diagram(d):
    boxes, lines, _ = layout(d)
    left = min(b[0] for b in boxes) - W / 2 - 20
    boxes = [(x - left, *rest) for x, *rest in boxes]
    lines = [(a - left, b, c - left, e) for a, b, c, e in lines]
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
        sub = (
            f'<text x="{x:.0f}" y="{y + 38}" text-anchor="middle" dominant-baseline="central" font-size="12">{html.escape(s)}</text>'
            if s
            else ""
        )
        parts.append(
            f'<g class="{c}"><rect x="{x - W / 2:.0f}" y="{y}" width="{W}" height="{H}" rx="8" stroke-width="0.5"/>'
            f'<text x="{x:.0f}" y="{ty}" text-anchor="middle" dominant-baseline="central" font-size="14" font-weight="500">{html.escape(t)}</text>{sub}</g>'
        )
    return "\n".join([*parts, "</svg>"])


def rules(d):
    found = sorted(
        (e["rule"] for x in d["decisions"] for e in x["edges"] if e.get("rule")),
        key=lambda r: r[0],
    )
    seen, items = set(), []
    for n, when, then in found:
        if (n, when) not in seen:
            seen.add((n, when))
            items.append(
                f"<li>{html.escape(when[0].upper() + when[1:])} &rarr; <strong>{html.escape(then)}</strong></li>"
            )
    return "<ol>\n" + "\n".join(items) + "\n</ol>"


PARTS = {"DIAGRAM": diagram, "RULES": rules}

if __name__ == "__main__":
    for spec in (ROOT / "plugins/hexide-bd/diagrams").glob("*.yaml"):
        for page in (ROOT / "site/design").rglob("*.html"):
            text = new = page.read_text()
            for part, make in PARTS.items():
                pat = re.compile(
                    rf"(<!-- BEGIN GENERATED {part} {spec.stem} -->\n).*?(<!-- END GENERATED -->)",
                    re.DOTALL,
                )
                if pat.search(new):
                    made = make(yaml.safe_load(spec.read_text()))
                    new = pat.sub(
                        lambda m, made=made: m.group(1) + made + "\n" + m.group(2), new
                    )
            if new != text:
                if "--check" in sys.argv:
                    sys.exit(
                        f"{page} is out of date with {spec.name}; run scripts/render_diagrams.py"
                    )
                page.write_text(new)
