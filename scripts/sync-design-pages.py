"""Write each diagram's generated Mermaid into the site/design pages that mark it."""
import pathlib, re, sys
root = pathlib.Path(__file__).resolve().parents[1]
for md in (root / "plugins/hexide-bd/diagrams").glob("*.md"):
    body = re.search(r"```mermaid\n(.*?)```", md.read_text(), re.S).group(1)
    block = f'<pre class="mermaid">\n{body}</pre>'.replace("&", "&amp;")
    pat = re.compile(rf"(<!-- BEGIN GENERATED MERMAID {md.stem} -->\n).*?(<!-- END GENERATED MERMAID -->)", re.S)
    for page in (root / "site/design").rglob("*.html"):
        text = page.read_text()
        new = pat.sub(lambda m: m.group(1) + block + "\n" + m.group(2), text)
        if new != text:
            if "--check" in sys.argv:
                sys.exit(f"{page} is out of date with {md.name}; run render.sh")
            page.write_text(new)
