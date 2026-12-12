# Agent rules

- Every GitHub comment, review, PR description and issue comment an agent posts ends with a signature line `-- <ATM_IDENTITY>@<ATM_TEAM>` (e.g. `-- arch-ai@sc-ai`), because all agents post as randlee (Rand, 9 Dec 11:48 PT).

## Upstream gaps
Code that works around a missing feature or a bug in an upstream tool (sc-compose, atm-core, atm-bd) links a GitHub issue filed on that tool's repo, in a comment at the workaround, and the issue is filed in the same PR. A PR with an unlinked workaround is not approved. Delete the workaround when the upstream release that fixes it lands.
