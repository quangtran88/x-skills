# Code excerpt input

For a selection, use the exact text supplied. For a file, use a pinned Git object if the reviewer names a commit. Otherwise read the file bytes once and preserve them for the session. For pasted code, fingerprint the exact text as UTF-8, including final newlines, with SHA-256. Do not reread a mutable file as evidence for the original excerpt. Label the pin as an excerpt or file snapshot and record its origin if known.

Number the captured lines. Link to commit-specific lines, or link to the quoted lines under Proof when there is no durable source URL. Use a command for any available file inventory and fixed test evidence. Do not assume a repository or runtime surrounds the excerpt. List unknown callers, data, configuration, baseline and tests only where they affect the decision. Separate any author's description from the excerpt during the intent step.
