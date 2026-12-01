# Code excerpt input

For a selection, use the exact text supplied. For a file, use a pinned Git object if the reviewer names a commit. Otherwise read the file bytes once and preserve them for the session. For pasted code, fingerprint the exact text as UTF-8, including final newlines, with SHA-256. Do not reread a mutable file as evidence for the original excerpt. Label the pin as an excerpt or file snapshot and record its origin if known.

Separate any description around the excerpt before the source reads. Save it for the intent step and share only the numbered source lines with readers. Link to commit-specific lines, or link to the quoted lines under Proof when there is no durable source URL. Use a command for any available file inventory and fixed test evidence. List unknown callers, data, configuration, baseline and tests where they affect the decision.
