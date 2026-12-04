#!/usr/bin/env python3
"""Check the Markdown form of an elih brief. Read stdin or pass a file path."""
import argparse
import re
import sys
from pathlib import Path

HEADINGS = (
    "Header",
    "Not covered",
    "Decisions for you",
    "What users will see",
    "Outside actions and changes to data and state",
    "Scope against the plan",
    "Proof",
    "Code design: look here first",
)
PRODUCT_LAYER = "# Product view"
ENGINEERING_LAYER = "# Engineering evidence"
PRODUCT_SECTIONS = {
    "What changes for users": "What users will see",
    "Plan fit": "Scope against the plan",
    "Touched areas": "Proof",
    "Product decisions": "Decisions for you",
    "Not covered": "Not covered",
}
AREAS = (
    "Emails and other messages to people", "Outside services", "Database",
    "Record states", "Jobs", "Settings", "Flags", "Dependencies",
    "AI prompts", "Running cost",
)
LABELS = {
    "checked by running": "(I ran the linked command.)",
    "checked by reading": "(I read the linked evidence.)",
    "stated by the author": "(The author says this.)",
    "not checked": "(I could not verify this.)",
}
LINK = re.compile(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")
LABEL = re.compile(r"\*\*(" + "|".join(LABELS) + r")\*\*", re.IGNORECASE)
EVIDENCE = re.compile(r'^> <a id="(evidence-[1-9][0-9]*)"></a>\s*(.*)$')
RECORD = re.compile(r' <a id="(record-[1-9][0-9]*)"></a>$')
OWNER = re.compile(r"^\*\*(?:Product|Engineering|Release)\*\* ")
SHA = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"
VERSION = re.compile(rf"https://[^/]+/.+/(?:commit|commits)/({SHA})$")
BLOB = re.compile(rf"https://[^/]+/.+/(?:blob|src)/{SHA}/.+#(?:L\d+(?:-L?\d+)?|lines-\d+(?::\d+)?)$")
CHECK = re.compile(
    r"https://[^/]+(?:/[^/#?]+)*(?:/(?:actions/runs|runs|checks|builds)/\d+"
    r"|/checks\?check_run_id=\d+|/(?:pipelines|job)/(?:[^/#?]+/)*\d+)(?:[/#?&].*)?$"
)
BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
GAP = re.compile(r"^(?:(?:Missing|Partly done|Contradicts the plan|Outside the request)\b|Mechanical:)")
AREA = re.compile(r"\b(?:" + "|".join(AREAS) + r")\b", re.IGNORECASE)
AREA_ORDER = {area.lower(): position for position, area in enumerate(AREAS)}
ABBREVIATION = re.compile(r"\b(?:a\.m\.|p\.m\.|e\.g\.|i\.e\.|vs\.|etc\.|U\.S\.)", re.IGNORECASE)
COVERAGE_COUNT = re.compile(r"Unchecked claims: ([0-9]+)\.")
COVERAGE_NOTE = re.compile(r"This count includes [\w -]+ (?:above|below)\.")
NO_COVERAGE_GAPS = "No further coverage gaps recorded."
NO_SCOPE_GAPS = "No further scope gaps recorded."
OUTCOME = r"(?:ship|accept|reject|land|sign off|request changes)"
VERDICT_WORDS = re.compile(
    r"\b(?:approv(?:e[ds]?|ing|als?)|merg(?:e[ds]?|ing)|block(?:s|ed|ing|ers?)?|(?:un)?safe(?:ly)?)\b"
    r"|\b(?:looks? good|all clear|risk[- ]free|nothing (?:else )?(?:is )?wrong"
    r"|no (?:(?:known|remaining) )?(?:issues|problems)|no[- ]go)\b"
    r"|\b(?:verdict|final disposition|overall result):",
    re.IGNORECASE,
)
DISPOSITION = re.compile(
    rf"(?:^|[.!?]\s+)(?:please\s+)?(?:(?:just|simply|immediately)\s+)?{OUTCOME}\b"
    rf"|(?:^|[.!?]\s+)(?:(?:you|we)\s+)?(?:should|must|go ahead and|ready to|okay to)\s+{OUTCOME}\b"
    r"|\b(?:it|this|the change) (?:is|seems|looks) (?:ready|good)\b"
    r"|^(?:(?:overall|review|change|result)(?: result)?[: ]+)?(?:pass(?:ed)?|fail(?:ed)?|go)[.!]?$",
    re.IGNORECASE,
)
REVIEW_PATHS = {
    "One agent because ": False,
    "Several agents because ": True,
    "Serial checks because the several-agent path did not run in full: ": True,
}
MEANING_CHECK = re.compile(r"Meaning check: (Critic|Writer) changed (?:0|[1-9][0-9]*) product lines?\.")
FACTUAL_REASON = re.compile(
    r"\b(?:because|since|given that|seeing that|as shown by|considering that)\b"
    r"|[,;]\s+(?:(?:and|as|but|while)\s+)?(?:all|it|the|they|this|we|which|whose)\b",
    re.IGNORECASE,
)
QUESTION_START = re.compile(
    r"^(?:am|are|can|could|did|do|does|has|have|how|is|may|must|should|was|were|what|when|where|which|who|why|will|would)\b",
    re.IGNORECASE,
)
STATEMENT_START = re.compile(r"^(?:a|an|i|it|the|this|that|these|those|they|there|we)\b", re.IGNORECASE)
NOTE = "Approver's note (what I checked and what I decided): ______"
PROVENANCE = re.compile(r"Made with: .+\. Agents: [1-9][0-9]*[^.]*.+\. Skipped: .+")


def sentences(text):
    text = LINK.sub(lambda match: match[1], text)
    text = re.sub(r"^\*\*[^*]+\*\*[.:]?(?:\s+and\s+\*\*[^*]+\*\*[.:]?)*\s+", "", text)
    text = ABBREVIATION.sub(lambda match: match[0].replace(".", "\x01"), text)
    return [part for part in re.split(r"(?<=[.!?])\s+", text) if re.search(r"\w", part)]


def sections(lines, errors):
    headings = [line[3:] for line in lines if line.startswith("## ")]
    if not lines or lines[0] != "## Header" or tuple(headings) != HEADINGS:
        errors.append("Use the eight required headings in order and begin with Header.")
        return {}
    result = {}
    for line in lines:
        if line.startswith("## "):
            result[line[3:]] = []
        else:
            result[next(reversed(result))].append(line)
    return result


def split_layers(lines, errors):
    markers = [(i, line) for i, line in enumerate(lines) if line in (PRODUCT_LAYER, ENGINEERING_LAYER)]
    if [line for _, line in markers] != [PRODUCT_LAYER, ENGINEERING_LAYER]:
        errors.append("Place Product view before Engineering evidence, after the Header.")
        return lines, None, {}
    (start, _), (end, _) = markers
    product = lines[start + 1:end]
    engineering = []
    records = {}
    section = ""
    for line in lines[end + 1:]:
        if line.startswith("## "):
            section = line[3:]
        anchor = RECORD.search(line)
        if anchor:
            line = line[:anchor.start()]
            if anchor[1] in records:
                errors.append(f"Duplicate engineering record {anchor[1]}.")
            records[anchor[1]] = (section, line)
        engineering.append(line)
    if any(line.startswith("## ") for line in lines[1:start]):
        errors.append("Place Product view directly after the Header.")
    return lines[:start] + engineering, product, records


def record_claim(line):
    body = BULLET.sub("", line.strip())
    body = OWNER.sub("", body)
    body = re.sub(r"^(?:Plan|Question|Recommended|Strongest case against): ", "", body)
    parts = LABEL.split(body, maxsplit=1)
    return LINK.sub(lambda match: match[1], parts[0]).strip(), parts[1] if len(parts) > 1 else ""


def check_product(lines, engineering, records, errors):
    headings = [line[3:] for line in lines if line.startswith("## ")]
    if not lines or lines[0] != "## What changes for users" or headings != list(PRODUCT_SECTIONS):
        errors.append("Use all five Product view headings in order.")
        return
    empty_lines = {
        "What changes for users": "No user-facing change to describe.",
        "Product decisions": "No decision needed.",
        "Not covered": NO_COVERAGE_GAPS,
    }
    used = set()
    questions = []
    needs_premise = False
    section = ""
    counts = dict.fromkeys(PRODUCT_SECTIONS, 0)
    for line in lines:
        if line.startswith("## "):
            section = line[3:]
            continue
        matching = PRODUCT_SECTIONS[section]
        content = BULLET.sub("", line.strip())
        if section == "Not covered" and COVERAGE_COUNT.fullmatch(content):
            if counts[section] or content != next(iter(engineering[matching]), ""):
                errors.append("Use the same unchecked count first in both Not covered sections.")
            counts[section] += 1
            continue
        counts[section] += 1
        if content == empty_lines.get(section) and content in engineering[matching]:
            continue
        if section == "Product decisions":
            if OWNER.match(content) and content.endswith("?") and not LABEL.search(content):
                if needs_premise:
                    errors.append("Give each product question a linked premise.")
                questions.append(OWNER.sub("", content))
                needs_premise = True
                continue
            if not questions:
                errors.append("Start each product decision with an owner-tagged question.")
            needs_premise = False
        links = LINK.findall(content)
        target = links[0][1][1:] if len(links) == 1 and links[0][1].startswith("#") else ""
        if target not in records or records[target][0] != matching:
            errors.append(f"Link each {section} statement to its engineering line.")
            continue
        if target in used:
            errors.append(f"Use engineering record {target} once in the Product view.")
        used.add(target)
        claim = record_claim(content)
        if not claim[1] or claim != record_claim(records[target][1]):
            errors.append(f"Copy the complete statement and label from {target}.")
    if not all(counts.values()) or counts["Touched areas"] != 1:
        errors.append("Fill all product sections and use one Touched areas line.")
    decision_questions = [line for line in engineering["Decisions for you"] if line.startswith("Question:")]
    if questions != [record_claim(line)[0] for line in decision_questions] or needs_premise:
        errors.append("Repeat each engineering question with its owner and linked premises.")
    if any(LABEL.search(line) for line in decision_questions):
        errors.append("Keep factual premises on linked, labelled lines outside product questions.")
    top_gaps = lines[lines.index("## Not covered") + 1:]
    bottom_gaps = [line for line in engineering["Not covered"][1:] if not COVERAGE_NOTE.fullmatch(line)]
    if (not top_gaps or top_gaps[0] != next(iter(engineering["Not covered"]), "")
        or len(top_gaps[1:]) != len(bottom_gaps)):
        errors.append("Repeat the complete Not covered list and count in both layers.")
    if used != set(records):
        errors.append("Use every marked engineering record in the Product view.")
    for matching in ("What users will see", "Scope against the plan", "Not covered"):
        marked = {line for section, line in records.values() if section == matching}
        if any(LABEL.search(line) and line not in marked for line in engineering[matching]):
            errors.append(f"Include each {matching} claim in the Product view.")


def require_prefixes(lines, prefixes, name, errors):
    if tuple(line.split(":", 1)[0] for line in lines) != prefixes:
        errors.append(f"{name} needs these lines in order: {', '.join(prefixes)}.")


def items(lines):
    result = []
    for line in lines:
        if line[:1].isspace() and result and BULLET.match(result[-1][0]):
            result[-1].append(line.strip())
        else:
            result.append([line])
    return result


def check_section_limits(parts, errors):
    limits = {
        "What users will see": (5, 2),
        "Scope against the plan": (5, 2), "Proof": (8, 1),
        "Code design: look here first": (3, 2),
    }
    for name, (item_limit, sentence_limit) in limits.items():
        points = items(parts[name])
        if name == "Scope against the plan":
            mechanical = [item for item in points[1:] if BULLET.match(item[0]) and BULLET.sub("", item[0]).startswith("Mechanical:")]
            if len(mechanical) > 1:
                errors.append("Use at most one Mechanical: line in Scope.")
            for item in mechanical:
                body = LINK.sub(lambda match: match[1], LABEL.split(BULLET.sub("", item[0]))[0])
                if not re.match(r"Mechanical: (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\b(?:[\s-]+[\w-]+)*\s+[A-Za-z][\w-]*", body, re.IGNORECASE):
                    errors.append("Give Mechanical: a space, count and kind.")
                if len(item) > 1:
                    errors.append("Use no continuation lines under a Mechanical: bullet.")
                if sum(len(sentences(BULLET.sub("", LABEL.split(line)[0]))) for line in item) > sentence_limit:
                    errors.append("Scope Mechanical: bullet has more than 2 sentences.")
            points = [item for item in points[1:] if BULLET.match(item[0])]
            points = [item for item in points if not BULLET.sub("", item[0]).startswith("Mechanical:")]
            reverts = [item for item in points if BULLET.sub("", item[0]).startswith("A plain revert ")]
            if len(reverts) > 1:
                errors.append("Use one short revert note under Scope.")
            points = [item for item in points if item not in reverts]
            for item in points:
                if not GAP.match(BULLET.sub("", item[0])):
                    errors.append("Start scope gaps with one of the four gap marks.")
        if name == "Proof":
            points = [item for item in points if not item[0].startswith(">")]
        if name == "Code design: look here first":
            points = points[:-3]
            for item in points:
                if item[0] == "No specific place was available.":
                    continue
                if not any(BLOB.fullmatch(target) or target.startswith("#evidence-")
                           for line in item for _, target in LINK.findall(line)) or not any("?" in LINK.sub("", line) for line in item):
                    errors.append("Give an exact link and a question for each place to look.")
        if len(points) > item_limit:
            errors.append(f"{name} has more than {item_limit} points.")
        for number, item in enumerate(points, 1):
            total = sum(len(sentences(BULLET.sub("", LABEL.split(line)[0]))) for line in item)
            if total > sentence_limit:
                errors.append(f"{name}, point {number}, has more than {sentence_limit} sentences.")

    decisions = parts["Decisions for you"]
    starts = [i for i, line in enumerate(decisions) if line.startswith("### ")]
    if not starts:
        if not decisions or not decisions[0].startswith("No decision needed."):
            errors.append("Use a decision heading or say No decision needed.")
        elif len(decisions) > 2 or sum(len(sentences(LABEL.split(line)[0])) for line in decisions) > 2:
            errors.append("Give one short reason when no decision is needed.")
    elif starts[0] != 0 or len(starts) > 5:
        errors.append("Start with a decision heading and use at most five decisions.")
    for start, end in zip(starts, starts[1:] + [len(decisions)]):
        block = decisions[start + 1:end]
        markers = ("Question:", "Recommended:", "Strongest case against:")
        closing = block[-3:]
        if len(closing) < 3 or any(not line.startswith(prefix + " ") or not line[len(prefix):].strip()
                                   for line, prefix in zip(closing, markers)):
            errors.append(f"{decisions[start][4:]} needs one question, recommendation and challenge in order.")
        elif not LINK.sub("", LABEL.split(closing[0])[0]).rstrip().endswith("?"):
            errors.append("End the decision question with a question mark.")
        for line in closing:
            prefix, _, body = line.partition(":")
            if prefix not in ("Question", "Recommended", "Strongest case against") or LABEL.search(line):
                continue
            body = LINK.sub(lambda match: match[1], body).strip()
            if (prefix == "Strongest case against" or FACTUAL_REASON.search(body)
                or len(sentences(body)) > 1
                or prefix == "Question" and not QUESTION_START.match(body)
                or prefix == "Recommended" and STATEMENT_START.match(body)):
                errors.append(f"Label the factual reason on the {prefix} line.")
        if any(not LABEL.search(line) for line in block[:-3]):
            errors.append("Label each decision's factual reasons.")
        if sum(len(sentences(LABEL.split(line)[0])) for line in block) > 8:
            errors.append(f"{decisions[start][4:]} has more than eight sentences.")


def strip_sketches(text, errors):
    lines = text.splitlines()
    kept = list(lines)
    section = ""
    in_product = False
    place = None
    used_places = set()
    count = 0
    notes = set()
    contents = set()
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        if line in (PRODUCT_LAYER, ENGINEERING_LAYER):
            in_product = line == PRODUCT_LAYER
            section = ""
        if line.startswith("## "):
            section = line[3:]
        opening = re.fullmatch(r"\s*(`{3,})([^`~]*)", line)
        if opening:
            count += 1
            if in_product or section != HEADINGS[-1] or place is None:
                errors.append(f"Line {index + 1}: put each sketch directly under a code design place.")
            elif place in used_places:
                errors.append(f"Line {index + 1}: use at most one sketch per place.")
            else:
                used_places.add(place)
            start = index
            fence = opening[1]
            index += 1
            while index < len(lines):
                candidate = lines[index].strip()
                if re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + r",}", candidate):
                    break
                if (candidate in (PRODUCT_LAYER, ENGINEERING_LAYER, NOTE)
                    or candidate in ("## " + heading for heading in HEADINGS)
                    or candidate.startswith(("Run:", "Made with:"))):
                    break
                index += 1
            closed = index < len(lines) and bool(re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + r",}", lines[index].strip()))
            if not closed:
                errors.append(f"Line {start + 1}: close the sketch fence.")
                kept[start] = ""
                place = None
                index = start + 1
                continue
            if index - start - 1 > 12:
                errors.append(f"Line {start + 1}: use at most 12 lines in a sketch.")
            if not any(line.strip() for line in lines[start + 1:index]):
                errors.append(f"Line {start + 1}: a sketch cannot be empty.")
            contents.update(range(start + 1, index))
            for position in range(start, index + 1):
                kept[position] = ""
            if index + 1 >= len(lines) or not lines[index + 1].lstrip().startswith("Sketch:"):
                errors.append(f"Line {start + 1}: follow the fence with a Sketch: line.")
            else:
                sketch = lines[index + 1].strip()
                if not re.match(r"Sketch: \S", sketch) or not re.search(r"[A-Za-z0-9]", LABEL.split(sketch[7:])[0]):
                    errors.append(f"Line {index + 2}: give Sketch: a space and prose.")
                marks = list(LABEL.finditer(sketch))
                if len(marks) != 1 or marks[0][1] not in ("checked by reading", "not checked"):
                    errors.append(f"Line {index + 2}: use one reading or not checked label on the sketch.")
                elif marks[0][1] == "checked by reading" and not any(BLOB.fullmatch(target) or re.fullmatch(r"#evidence-[1-9][0-9]*", target) for _, target in LINK.findall(sketch)):
                    errors.append(f"Line {index + 2}: link the sketch to pinned source lines or an evidence anchor.")
                notes.add(index + 1)
            index += 1
            continue
        if section == HEADINGS[-1] and line.strip() and not line.startswith("## "):
            if not line.lstrip().startswith("Sketch:"):
                if BULLET.match(line) or not line[:1].isspace():
                    place = index if not line.startswith(("Run:", "Made with:")) and line not in (NOTE, "No specific place was available.") else None
            else:
                if index not in notes:
                    place = None
        else:
            place = None
        index += 1
    if count > 3:
        errors.append("Use at most three sketches.")
    return "\n".join(kept), notes, contents


def check(text):
    errors = []
    original_lines = text.splitlines()
    text, sketch_notes, sketch_contents = strip_sketches(text, errors)
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    lines, product, records = split_layers(lines, errors)
    parts = sections(lines, errors)
    if not parts:
        return errors
    if product is not None:
        check_product(product, parts, records, errors)

    proof = parts["Proof"]
    anchors = {}
    current = None
    for line in proof:
        anchor = EVIDENCE.fullmatch(line)
        if anchor:
            if anchor[1] in anchors:
                errors.append(f"Duplicate evidence anchor {anchor[1]}.")
            current = anchor[1]
            anchors[current] = anchor[2]
        elif line.startswith(">") and current:
            anchors[current] += "\n" + line[1:].strip()
        elif line.startswith(">"):
            errors.append("Start quoted proof with an evidence anchor.")
        else:
            current = None
    for anchor, evidence in anchors.items():
        if not evidence.strip():
            errors.append(f"Evidence anchor {anchor} has no content.")

    header = parts["Header"]
    prefixes = ("Version studied", "Attention", "Review path", "Review request", "User impact")
    if product is not None:
        prefixes = prefixes[:3] + ("Meaning check", "Wording pass") + prefixes[3:]
    require_prefixes(header, prefixes, "Header", errors)
    versions = LINK.findall(header[0]) if header else []
    found_version = False
    for short, target in versions:
        if not re.fullmatch(r"[0-9a-f]{7}", short):
            continue
        commit = VERSION.fullmatch(target)
        snapshot = anchors.get(target[1:], "") if target.startswith("#") else ""
        found_version |= bool((commit and commit[1].startswith(short))
                              or any(pin.startswith(short) for pin in re.findall(rf"\b{SHA}\b", snapshot)))
    if not found_version:
        errors.append("Link the seven-character version to its full commit or snapshot hash.")
    if len(header) < 2 or not re.match(r"Attention: (Routine|Needs attention|Always in depth)\b", header[1]):
        errors.append("Start the attention line with one of the three levels.")
    if len(header) == len(prefixes):
        if not all(LABEL.search(line) for line in (header[1], header[-1])):
            errors.append("Label the attention reason and user impact.")
        deep = header[1].startswith("Attention: Always in depth")
        path = header[2][len("Review path: "):]
        if not any(deep == in_depth and path.startswith(prefix) and re.search(r"\w", path[len(prefix):])
                   for prefix, in_depth in REVIEW_PATHS.items()):
            errors.append("Name the path that ran and why. Reserve several agents or a disclosed serial fallback for Always in depth.")
        if product is not None:
            meaning = MEANING_CHECK.fullmatch(header[3])
            if not meaning:
                errors.append("Name the critic or writer and the number of product lines changed in Meaning check.")
            elif (path.startswith("Several agents because ") and meaning[1] != "Critic"
                  or path.startswith("One agent because ") and meaning[1] != "Writer"):
                errors.append("Use the critic for the several-agent meaning check and the writer for the one-agent check.")
            if header[4] not in ("Wording pass: Separate helper.", "Wording pass: Writer."):
                errors.append("Name who did the wording pass in the Header.")
        if not header[-2][len("Review request:"):].strip():
            errors.append("Give a review request.")
        if deep and not re.search(r"\b(?:first|before)\b", header[-2], re.IGNORECASE):
            errors.append("Ask for an independent first look on an in-depth change.")
    gaps = parts["Not covered"]
    unchecked = COVERAGE_COUNT.fullmatch(gaps[0]) if gaps else None
    coverage = gaps[1:]
    if coverage and COVERAGE_NOTE.fullmatch(coverage[0]):
        coverage = coverage[1:]
    if not coverage or (NO_COVERAGE_GAPS in coverage and coverage != [NO_COVERAGE_GAPS]):
        errors.append("List coverage gaps or use only the no-gaps line.")
    scope = parts["Scope against the plan"]
    if not scope or not scope[0].startswith("Plan:"):
        errors.append("Start the scope section with Plan:.")
    closing = parts["Code design: look here first"]
    if len(closing) < 3 or not re.match(r"Run: \S", closing[-3]) or sum(line.startswith("Run:") for line in closing) != 1:
        errors.append("Include one non-empty Run: line before the approver's note.")
    if len(closing) < 2 or closing[-2] != NOTE or not PROVENANCE.fullmatch(closing[-1]):
        errors.append("End with the approver's note and the Made with / Agents / Skipped line.")
    elif len(header) == len(prefixes):
        agents = int(re.search(r"\. Agents: (\d+)", closing[-1])[1])
        wording_helper = int(product is not None and header[4] == "Wording pass: Separate helper.")
        if (path.startswith("One agent because ") and agents != 1 + wording_helper
            or path.startswith("Several agents because ") and agents < 3 + wording_helper
            or agents <= wording_helper):
            errors.append("Make the review path agree with the agents reported.")

    areas, ordered_entries = [], []
    settings_lines = set()
    no_change_seen = False
    entries = []
    for line in parts[HEADINGS[4]]:
        if BULLET.sub("", line).startswith(("**", "No change:")) or not entries:
            entries.append([line])
        else:
            entries[-1].append(line)
    for entry in entries:
        content = BULLET.sub("", entry[0])
        if content.startswith("No change:"):
            heading = LINK.sub("", LABEL.split(content)[0])
            if no_change_seen:
                errors.append("List unchanged areas together once.")
            no_change_seen = True
        else:
            prefix = re.match(r"\*\*[^*]+\*\*[.:]?(?:\s+and\s+\*\*[^*]+\*\*[.:]?)*", content)
            heading = prefix[0] if prefix else ""
            first = AREA.search(heading)
            if first:
                ordered_entries.append(AREA_ORDER[first[0].lower()])
            if no_change_seen:
                errors.append("Put the No change line after the individual entries.")
        entry_areas = AREA.findall(heading)
        areas.extend(area.lower() for area in entry_areas)
        if "settings" in (area.lower() for area in entry_areas) and not content.startswith("No change:"):
            settings_lines.update(entry)
        if sum(len(sentences(BULLET.sub("", LABEL.split(line)[0]))) for line in entry) > 3:
            errors.append("Use at most three sentences per outside-action entry.")
    if sorted(areas) != sorted(area.lower() for area in AREAS):
        errors.append("Name each of the ten outside-action areas exactly once.")
    if ordered_entries != sorted(ordered_entries):
        errors.append("Put outside-action entries in the order shown in the format.")

    limit_lines = [line.rstrip() for index, line in enumerate(text.splitlines()) if line.strip() and index not in sketch_notes]
    limit_engineering, _, _ = split_layers(limit_lines, [])
    check_section_limits(sections(limit_engineering, []), errors)
    seen = set()
    unchecked_count = 0
    active_section = ""
    in_product = False
    for number, raw in enumerate(text.splitlines(), 1):
        in_sketch = number - 1 in sketch_contents
        line = original_lines[number - 1].strip() if in_sketch else raw.rstrip()
        if not in_sketch and line in (PRODUCT_LAYER, ENGINEERING_LAYER):
            in_product = line == PRODUCT_LAYER
            continue
        if not in_product and not in_sketch:
            line = RECORD.sub("", line)
        plain = LINK.sub(lambda match: match[1], line)
        if in_sketch and len(re.findall(r"\S*\w\S*", plain)) > 12:
            errors.append(f"Line {number}: a sketch line exceeds 12 words.")
        prose = re.sub(r"^(?:>\s*|#+\s*|[-*+]\s+)", "", plain.replace("**", ""))
        value = re.sub(r"^[\w '\-]+:\s+", "", prose)
        verdict = VERDICT_WORDS.search(plain) or DISPOSITION.search(value)
        if verdict:
            errors.append(f"Line {number}: guide the reviewer without a verdict or assurance ({verdict[0]!r}).")
        if not in_sketch and line.startswith("## "):
            active_section = line[3:]
            continue
        if not line.strip() or (line.startswith(">") and active_section == "Proof"):
            continue
        if line.startswith("### ") and active_section == "Decisions for you":
            continue
        if line.startswith(("Run:", "Made with:")) or line == NOTE:
            if active_section != HEADINGS[-1] or line not in closing[-3:]:
                errors.append(f"Line {number}: put the run instruction, note and provenance at the end.")
            continue
        if line.lstrip().startswith(("##", ">")):
            errors.append(f"Line {number}: use the required heading and evidence format.")
            continue
        links = LINK.findall(line)
        if not line.startswith("Version studied:"):
            masked = LINK.sub("\x00", LABEL.split(line)[0])
            for fragment in re.split(r"(?<=[.!?])\s+", masked):
                if "\x00" in fragment and not re.search(r"\w", fragment):
                    errors.append(f"Line {number}: put the link inside the sentence.")
            if re.search(r"\([\x00\s,]+\)", masked):
                errors.append(f"Line {number}: put the link inside the sentence.")
        for words, target in links:
            if re.search(r"[/\\]|\.\w{1,6}\b|\bL\d+\b", words):
                errors.append(f"Line {number}: use plain words for the link.")
            if target.startswith("#") and target[1:] not in (records if in_product else anchors):
                errors.append(f"Line {number}: missing evidence anchor {target}.")
        if active_section == HEADINGS[0] and re.search(r"\bI (?:recommend|suggest)\b", plain, re.IGNORECASE):
            errors.append(f"Line {number}: keep recommendations out of the Header.")
        if ";" in plain:
            errors.append(f"Line {number}: use separate sentences in place of a semicolon.")
        if chr(96) in plain and not in_sketch and not (active_section == HEADINGS[4] and line in settings_lines):
            errors.append(f"Line {number}: code marks are reserved for manual settings.")
        prose = LABEL.split(line)[0]
        recommendation_text = BULLET.sub("", prose) if in_sketch else prose
        if active_section != HEADINGS[2] and re.search(r"(?:^|:\s+)(?:Recommended|Recommendation|Strongest case against):", recommendation_text):
            errors.append(f"Line {number}: put recommendations and challenges after the gaps, in a decision.")
        if prose.startswith("No change:"):
            prose = AREA.sub("", prose)
        for sentence in sentences(prose):
            if len(re.findall(r"\S*\w\S*", sentence)) > 25:
                errors.append(f"Line {number}: a sentence exceeds 25 words.")
        if in_sketch:
            continue
        marks = list(LABEL.finditer(line))
        if active_section == HEADINGS[1] and line in coverage and line != NO_COVERAGE_GAPS:
            if not any(mark[1] == "not checked" for mark in marks):
                errors.append(f"Line {number}: label each coverage gap not checked.")
        if not marks:
            if (active_section in (HEADINGS[3], HEADINGS[4], "Proof")
                and line not in ("No user-facing change to describe.", "No further proof to add.")
                or active_section == HEADINGS[5] and line != NO_SCOPE_GAPS):
                errors.append(f"Line {number}: label the claim.")
            continue
        label = marks[0][1]
        expected = (" " + LABELS[label]) if label in LABELS and label not in seen else ""
        if (len(marks) != 1 or label not in LABELS or line[marks[0].end():] != expected
            or not re.search(r"""[.!?]['"’”]? $""", line[:marks[0].start()])):
            errors.append(f"Line {number}: use one lowercase label at the end and explain it on first use only.")
        seen.add(label)
        if not in_product:
            unchecked_count += sum(mark[1] == "not checked" for mark in marks)
        retained_output = any(target.startswith("#") and target[1:] in (records if in_product else anchors)
                              for _, target in links)
        reading_link = any(BLOB.fullmatch(target) or CHECK.fullmatch(target) for _, target in links)
        if label.startswith("checked by") and not (retained_output or label == "checked by reading" and reading_link):
            errors.append(f"Line {number}: link the checked claim to exact lines or a result.")
        if len(sentences(prose)) > 1:
            errors.append(f"Line {number}: give each labelled claim its own line.")

    if not unchecked or int(unchecked[1]) != unchecked_count:
        errors.append(f"Set Unchecked claims to {unchecked_count}, the number of printed not checked labels.")
    return errors


def main():
    parser = argparse.ArgumentParser(prog="elih", description=__doc__)
    parser.add_argument("brief", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        text = args.brief.read_text(encoding="utf-8") if args.brief else sys.stdin.read()
    except (OSError, UnicodeError) as error:
        parser.exit(2, f"elih: {error}\n")
    errors = check(text)
    if errors:
        print("\n".join(f"elih: {error}" for error in errors), file=sys.stderr)
        return 1
    print("elih: Brief format passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
