#!/bin/sh
# Re-render every diagram (md next to the code, html under site/diagrams/) from its yaml.
set -e
cd "$(dirname "$0")"
site=../../../site/diagrams
mkdir -p "$site"
for y in *.yaml; do
  n=${y%.yaml}
  python3 -c "import json,sys,yaml; d=yaml.safe_load(open('$y')); d['hook_file']='$y'; json.dump(d,sys.stdout)" > ".$n.vars.json"
  sc-compose render --file flow.md.j2 --var-file ".$n.vars.json" --output "$n.md" >/dev/null 2>&1
  sc-compose render --file flow.html.j2 --var-file ".$n.vars.json" --output "$site/hexide-bd-$n.html" >/dev/null 2>&1
  python3 ../../../scripts/sync-diagram-adrs.py --vars ".$n.vars.json" --markdown "$n.md" --adr-root ../../../docs/hexide-bd/adr
  rm -f ".$n.vars.json"
done
python3 ../../../scripts/sync-design-pages.py
