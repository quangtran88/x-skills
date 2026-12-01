# Branch or diff input

Confirm which comparison the reviewer wants. Use their base if given. For a named branch, resolve the repository's default branch when it is unambiguous and state the comparison. If there are several plausible bases, ask. Resolve named refs to full commit IDs with `git rev-parse --verify --end-of-options REF^{commit}`. Compute the merge base for a branch comparison, then diff that commit against the pinned head. Inspect divergence or multiple merge bases before calling the comparison complete.

Use `git diff --no-ext-diff --no-textconv --name-status BASE HEAD --` and `--numstat` for inventory. Read hunks with the same options. Read exact committed lines with `git show SHA:path` and number them. Compare dependency manifests, migrations, settings and tests from these objects. Keep a record of binary, generated or omitted files and absent test results.

For a supplied patch or live working-tree diff, capture the exact bytes and hash those bytes with SHA-256. State which comparison was captured, including staged, unstaged and untracked coverage. A plain `git diff` omits staged and untracked work. Include them only if the requested scope calls for them. Pin the byte snapshot and any base commit whose source you use. Never reconstruct a later working-tree view as if it were the captured diff. If the source is unavailable beyond the patch, say where that limits conclusions.

Cite immutable commit lines or numbered lines of pinned evidence retained in the session. On follow-up, resolve the same refs or hash the same diff again and report movement. Open author commit messages only during the intent step.
