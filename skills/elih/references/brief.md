# Brief format

Use one brief with the header, product layer, then engineering evidence. The provenance line goes last. Limits are ceilings. Use one short line for an empty part.

## Evidence labels

End each factual claim with exactly one bold lowercase label on the same line. Put one factual sentence on that line. Opinion, questions, instructions and version or process metadata have their own lines. Keep a claim and its evidence together in every section, including the header and decisions.

| Label | Meaning to write on first use |
| --- | --- |
| **checked by running** | (I ran the linked command.) |
| **checked by reading** | (I read the linked evidence.) |
| **stated by the author** | (The author says this.) |
| **not checked** | (I could not verify this.) |

Write the claim, then `. **label**`. Add the meaning in parentheses immediately after its first label. On later uses leave the meaning off. Keep labels separate from the prose sentence. Use “checked by reading” for outcomes reported by CI, and “checked by running” only for commands you ran. Link your own runs to retained command output under Proof. Link other checked claims to exact pinned source lines, a specific result or retained output. Link author statements to their source when possible. Link words already in the sentence. A link's text is normally two to four plain words. Encode spaces and parentheses in URLs when necessary.

For evidence with no durable address, cite an enclosing line of pinned evidence in Proof via a link like `[the changed files](#evidence-1)`. At the end of Proof add a blockquoted line beginning `> <a id="evidence-1"></a>`, then give the source and exact relevant lines or the command, exit status and exact output. Put each continuation on a blockquoted line. Use a distinct positive integer for each anchor. Quote only what supports the claim and leave out sensitive text. Do not cite an anchor if the needed evidence cannot be shown. When command output is partial, make that explicit. Prefer immutable source or check links to keep the brief short.

## Header

Use seven short lines with these prefixes, in order. Give no recommendation above the coverage gaps.

1. `Version studied:` Link the seven-character head to the full commit, or link the short snapshot hash to an evidence anchor showing the full hash. Put base or snapshot details on this line if needed.
2. `Attention:` Start with Routine, Needs attention, or Always in depth. Name the rule that applies and the observation that meets it. If you raised the level, say “raised because” and name the reason. Keep the line to one labelled sentence.
3. `Review path:` Write “One agent because …” or “Several agents because …” and give the reason. If the highest path could not run in full, write “Serial checks because the several-agent path did not run in full: …” and say why.
4. `Meaning check:` Write “Critic changed N product lines.” or “Writer changed N product lines.” Include zero when no product line changed.
5. `Wording pass:` Write “Separate helper.” or “Writer.” The wording helper counts in the final agent total.
6. `Review request:` Say what to inspect. For deep review ask the reviewer to open the evidence and form a view first.
7. `User impact:` Give the effect and its limits in one labelled sentence.

## Product layer

After the header print `# Product view` and these `##` headings in order:

1. **What changes for users**. Copy the user effects from below in plain words.
2. **Plan fit**. Copy the plan and every gap from below, including work that is missing, partial or outside the request.
3. **Touched areas**. One sentence on what could change a product decision, such as data, access, cost, dependencies, settings or messages. Put the same sentence under Proof below.
4. **Product decisions**. Copy each engineering `Question:` without the prefix. Start it with a bold owner tag, **Product**, **Engineering** or **Release**. Keep factual premises on their own linked, labelled lines below the question. Include every condition or gap that changes the decision.
5. **Not covered**. Repeat the full list and the same unchecked count below.

For each copied line append a unique anchor to its engineering original, after the label and any label definition, for example `<a id="record-1"></a>`. In the product line link an ordinary phrase to `#record-1` and use the same words and label as below. Copy the sentence without any engineering prefix such as `Plan:`. Leave out technical links and paths in the product layer. Use the empty line from below when there is nothing to list. The wording pass flags hard words only. Edit both copies together and recheck the meaning.

## Engineering evidence

Print `# Engineering evidence` and use the following seven `##` sections in order. Link claims to pinned sources or exact output and add technical detail here.

## Not covered

Start with `Unchecked claims: N.` Count the **not checked** labels in the header and engineering record once. The product view repeats that count. List every specific coverage gap, without a cap, in one sentence per line with the **not checked** label. Include excluded areas and missing evidence. For a secret-bearing or .env file, name it and say its contents were not read. When there are no recorded gaps, use “No further coverage gaps recorded.”

## Decisions for you

Use up to five decision blocks, most important first. Each has a short `###` headline. Write what happens and to whom in at most three factual sentences. Write why it matters in at most two sentences. Use one direct question starting `Question:` and one reviewer check starting `Recommended:`. Give factual reasons on labelled lines, including any factual premise in a question or recommendation. Add one labelled sentence starting `Strongest case against:` for the strongest challenge to that check or its reasoning. Cite the evidence for checked facts. Keep a decision understandable without the other sections. If none requires judgment, use “No decision needed.” and one short reason.

## What users will see

At most five bullet points, one or two sentences each, by kind of user. Indent a second labelled line under its bullet. If there is no evidenced change, write “No user-facing change to describe.”

Trial until 17 Dec 2026 (Quang, hub item 158). For a visible change, look for a screenshot, recording or mock-up. Check the pinned pull request's body, comments and linked files. If one exists, link it in the first engineering bullet using two to four plain words. Label it “stated by the author” unless you checked the screen yourself. Do not take screenshots yourself. Mirror that bullet through a record link in the product layer.

## Outside actions and changes to data and state

Cover these ten areas in order. Use an entry beginning with the bold area name and up to three sentences about each change or uncertainty.

Emails and other messages to people, Outside services, Database, Record states, Jobs, Settings, Flags, Dependencies, AI prompts, Running cost.

List areas whose lack of change is supported together in one final `No change:` line. Cite the evidence for that statement and label it. The word check skips the required area names on this line. For an unknown area, state what is missing and use “not checked”. If several areas share that gap, put their names together in the same bold heading.

## Scope against the plan

Start with a labelled `Plan:` line naming the plan or saying where it was unavailable. List up to five gaps, at most two sentences each. Start each gap with “Missing”, “Partly done”, “Contradicts the plan” or “Outside the request”. Label every scope claim, including prose outside the list. If the comparison yielded no gaps, use “No further scope gaps recorded.” Give a supported claim about what a plain revert would undo here or under Proof if it matters.

Trial until 17 Dec 2026 (Quang, hub item 158): Group mechanical edits into one labelled line starting “Mechanical:” with a count and kind. Mechanical edits include renames, import moves, formatting and generated files. Spell out only changes that carry risk. Use a bullet in Engineering evidence and link its record from Plan fit.

## Proof

At most eight bullets, one claim per bullet with a label. Include what each result actually exercised. End with needed evidence excerpts in blockquotes that start with an anchor. If there is no proof to add, write “No further proof to add.”

## Code design: look here first

Give at most three places. Link each to exact source or a retained evidence anchor and ask one question. If there is no source location, write “No specific place was available.” Add a standalone `Run:` line with the existing command and the result to look for. If there is no useful command, say why. Use commands the reviewer can run on the pinned version with their normal safe test setup.

Each place may have one small code-shaped sketch directly under its line. Use a fenced block of at most 12 lines for pseudocode, a call tree or a structural before-and-after. Keep each line inside the fence to at most 12 words. Follow the fence immediately with a “Sketch:” line saying what to inspect and what would prove it wrong. Use one sentence and exactly one evidence label on that line. Use “checked by reading” only after tracing every arrow, branch and order against linked lines of pinned source. Otherwise use “not checked”. Put any unchecked point that could change the decision on its own labelled line beside the decision or in Not covered. Never put code, logs or error text inside an image. Sketches belong only in this engineering section.

Trial until 17 Dec 2026 (Quang, hub item 158): For work across services or with waits, a sketch may use numbered steps. For a structural change, use a structural before-and-after. Mechanical edits need no picture.

End with `Approver's note (what I checked and what I decided): ______` and a single `Made with:` line. Use the pattern “Made with: [stages]. Agents: [count and models]. Skipped: [stages and reasons or none].”

## Wording

Write full sentences in common words. Aim for under 20 words. Keep each under 26 words. Use no semicolons or overall word limit. Cover user effects, plan fit, evidence and what a revert cannot undo. Include architecture, database, jobs, cost, settings, contracts, outside actions, AI, permissions and integration rules when touched. Keep code names out of paragraphs. Name a setting someone must set by hand once, in the Settings entry. Explain unfamiliar terms at first use. Use the same words for the same thing.

The whole brief guides the reviewer. Give no verdict or assurance, and leave out words like “approve”, “merge”, “block” and “safe”, even in headings or quoted evidence. Point to the source instead if a quote would include one. You can report the result of a named check.
