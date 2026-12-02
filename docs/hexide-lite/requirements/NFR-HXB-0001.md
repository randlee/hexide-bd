# Requirement: hexide-lite close hook is at most 100 lines

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-11-30  
**Owner:** Rand Lee  

---

## NFR-HXB-0001: hexide-lite close hook is at most 100 lines

**Status:** Draft  

### Requirement Statement

Definitions: hexide-lite is the profile of hexide-bd whose phase file registers its task-close hook. The hexide-lite task-close hook script is the one file that profile registers as its task-close hook. Its line count is the number that `wc -l` prints for that file.

**MUST NOT statements:**

- The line count of the hexide-lite task-close hook script MUST NOT exceed 100.

### Rationale

The owner's 08:50 statement says a limit of about 100 lines would have served the project, and the owner set the start at 100 lines for the close hook (anchor ANC-001).

### Success Criteria

**Acceptance Criteria:**

- [ ] A check runs `wc -l` on the hexide-lite task-close hook script and observes a number no greater than 100.