---
description: Import findings from a scan you already ran into Unizo and see which are real Exposures (W3)
argument-hint: "<report path> [<report path> ...] [evaluate]"
---

Import the findings of a scan the user already ran into Unizo with the `unizo-import-scan` skill. This does not run a
scanner.

Arguments: `$ARGUMENTS`

- One or more paths to scan reports: SARIF 2.1.0, or Gitleaks, Semgrep, Trivy or Snyk Open Source JSON. With no
  path, use findings already in this conversation if there are any; otherwise ask the user for a report, and if they
  have none, tell them to run their scanner with JSON or SARIF output first.
- `evaluate` stops after the look-first read (`evaluate_scan_findings`): what Unizo already knows, with nothing
  imported.

Follow the skill's steps in order: orient, collect, map, look first, import, outcome, then the ordinary flow. Never
open a report in chat or send a secret's value or a code snippet; map reports through a script in the scratchpad,
and send secrets as fingerprints. Confirm with the user before `import_scan_findings` and before
`start_investigation`. If the import tools are not on this connection, say so and offer the skill's read-only
cross-check.
