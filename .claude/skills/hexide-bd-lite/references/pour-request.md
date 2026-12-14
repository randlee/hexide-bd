# Pour request

`sc-compose bead pour --request <formula_name>.request.json --json`, run from the repository root; name the request file after the formula it pours (e.g. `hexide-wave.request.json`) so `atm-bd compile` can see which formula each pour uses. Pass no formula argument. Put `rendered_formula` outside `.beads/formulas/`: that selects graph pour. A file in `.beads/formulas/` must be named `<formula_name>.formula.toml`, otherwise sc-compose refuses with `BEADS_FORMULA_OUTSIDE_ACTIVE_REGISTRY`. List values such as `work` go in `compose_variables`, because `--var` passes strings only. Fields: `sc-compose help bead`.

```json
{
  "schema": "sc-compose/beads/v1",
  "operation": "pour",
  "working_directory": "<absolute repository root>",
  "template": ".atm-bd/hexide-bd-base/formulas/hexide-wave.formula.toml.j2",
  "rendered_formula": "<absolute repository root>/.atm-bd/hexide-wave-<phase>-<wave>.formula.toml",
  "formula_name": "hexide-wave",
  "compose_variables": {"phase": "<x>", "wave": "<n>", "branch": "<branch>", "base_commit": "<sha>", "phase_lead": "<lead>", "work": [{"id": "fix_1", "title": "<title>", "description": "<what>", "dev": "<member>", "stage": "fix", "line_budget": -12}]},
  "bead_variables": {},
  "pour_authorization": "CreatePersistentBeads"
}
```

Other formulas: change `template`, `rendered_formula` and `formula_name`, and pass the variables in their `required_variables`.

Every wave `work` item and hotfix `clear` issue requires an integer `line_budget`: net production lines (negative for removals; zero is allowed). Pour refuses missing or noninteger budgets before creating beads; the architect compares their sum with the wave’s actual net delta at triage.
