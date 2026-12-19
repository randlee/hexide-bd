# Requirement: hexide-lite close hook is at most 100 lines

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-12-16  
**Owner:** Rand Lee  

---

## NFR-HXB-0001: hexide-lite close hook is at most 100 lines

**Status:** Draft  

### Requirement Statement

Definitions: hexide-lite is the profile of hexide-bd whose phase file registers its task-close hook. The task close is two hooks, dev/fix and QA, that share one ATM entry point. The hexide-lite task-close hook scripts are three files: the shared close policy `hexide_close_common.py`, the dev/fix hook `dev_fix_task_close.py` and the QA hook `qa_task_close.py`. A script's line count is the number that `wc -l` prints for that file.

**MUST NOT statements:**

- The line count of each hexide-lite task-close hook script MUST NOT exceed 100.

### Rationale

The owner's 08:50 statement says a limit of about 100 lines would have served the project, and the owner set the start at 100 lines for the close hook (anchor ANC-001).

### Success Criteria

**Acceptance Criteria:**

- [ ] A check runs `wc -l` on each hexide-lite task-close hook script and observes a number no greater than 100.