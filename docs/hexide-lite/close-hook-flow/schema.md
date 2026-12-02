# Close-hook request: schema and sources

There is no second schema. hexide-lite's close hook uses atm-bd-types (a required dependency) as atm-bd-lite's hook does. The source is atm-bd develop, `crates/atm-bd-types/src/wire.rs`.

## The envelope ATM sends today (atm-core `hook/request.rs`, read by `HookRequest.parse(stdin)`)

| Field | Type | Used by the hook |
|---|---|---|
| `hook` | `"task.assign" \| "task.start" \| "task.close"` | routing; anything else is `REQUEST_INVALID` |
| `phase` | string | phase file `.atm-bd/phase-<phase>.toml` |
| `caller.identity` | string | inbox and next-bead reads |
| `request.task_id` | string, required | the bead id |
| `request.task_op` | `{op: "close", outcome: completed\|refused\|cancelled, reason?: string}` | `outcome` decides close or give-back |
| `request.message_source` | `Inline(text) \| File \| Template` | `Inline` is the close report, which holds the evidence |
| `request.to`, `home_dir`, `current_dir`, `caller_team`, `dry_run` | as atm-core sends them | not used |

Serde deserializes it into `HookRequest`. A missing or ill-typed field is refused with `REQUEST_INVALID` (REQ-ABT-0011). There are no dict `.get()` chains.

**Where the report comes from.** Only an inline report reaches the hook: `atm task close <bead> completed --stdin`, or the MESSAGE argument. With `--file` or `--template`, atm-bd-types reads no report: ATM's Template source does carry the `--vars` object (`var_file_values`), but `wire.rs` ignores it. The existing fix row for `CLOSE_REPORT_NOT_INLINE` tells the dev to close with `--stdin`.

## Evidence: one fenced JSON block in the inline report

| Kind | Block | Type in atm-bd-types | Accessor |
|---|---|---|---|
| QA pass | `{"verdict": "PASS", "sha": "<sha>"}` | `QaPass {sha}` | `HookRequest.qa_pass()` |
| QA findings | `{"verdict": "FINDINGS", "sha": "<sha>", "findings": [{"id": "<bead>", "blocking": bool}]}` | `QaFail {sha, findings}` | `HookRequest.qa_findings()` |
| dev/fix | `{"fixed": "<sha>"}` | `FixEvidence` (atm-bd #35, #36) | `HookRequest.fix_evidence()` |

Unknown keys are rejected (`deny_unknown_fields`). A missing, duplicate or undecodable block is refused with `QA_VERDICT`.

## The addition to take to ab-lead: dev/fix close evidence

`Evidence` has no dev/fix commit variant. The smallest addition follows the QA one exactly:

```rust
// wire.rs
#[derive(Deserialize)] #[serde(deny_unknown_fields, untagged)]
enum RawFix { Fixed { fixed: String }, NotReproducible { not_reproducible: String } }

pub enum FixEvidence { Fixed(Sha), NotReproducible(String) }   // hook.rs, beside QaPass/QaFail
impl HookRequest { pub fn fix_evidence(&self) -> Result<FixEvidence, Refusal> }  // one fenced block, as verdict()
ErrorId::FixEvidence = "FIX_EVIDENCE"                          // with a fix row: close with --stdin and one block
```

- **Blocks:** `{"fixed": "<sha>"}` or `{"not_reproducible": "<test or evidence>"}`.
- **Python:** `FixEvidence` is exposed with `.sha` and `.not_reproducible`, like `QaPass`.
- **Records first:** a REQ-ABT record for the block and its ErrorId, then the crate change and a release. The hook doesn't check the sha (commit and path checks are QA's). It only requires that the dev sent it.

## Bead kind

The `stage:` label (`stage:dev`, `stage:fix`, `stage:qa`) is atm-bd's existing `Stage`. hexide-lite pours use these labels instead of `qa-check`, so the outer switch is `bead.stage` with no hexide-only label.
