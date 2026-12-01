# Running a check

Read-only evidence commands such as Git inventory and GitHub check lookups can run directly. Reviewed commands and tests execute code. Run them only when all of the following are true:

- The host already provides an execution boundary that blocks network access and reads or writes outside the files, runtime and scratch paths needed for this check. The reviewed working tree, home directory, credentials and live services are inaccessible. Scrub inherited environment variables and use a fresh scratch home. A temporary directory or a cleared environment alone does not provide this boundary.
- Export only needed files from the pinned commit or captured snapshot into a disposable directory. Keep dependency caches read-only if needed. Leave out credentials, secret-bearing files, unrelated paths and deployment configuration. Use synthetic input and test doubles. Check imports, hooks and the full command before running it. Keep setup, dependency installs and live services out of the check.
- Run the existing focused test or command in that disposable directory. For a claim that behavior changed, compare the same probe at both pinned versions or limit the wording to what the run showed. Keep the exact command, version, exit status and relevant output, including failures. Remove the disposable copy when finished.

If the host lacks those controls or the check needs setup, use read evidence, label any unproven behavior, and give the reviewer the check to run. Never run reviewed code in its original checkout.
