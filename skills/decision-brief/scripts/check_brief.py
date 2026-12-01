#!/usr/bin/env python3
"""Check the decision brief's Markdown form. Read stdin, or pass a file path."""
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
LINK = re.compile(r"\[([^\]]+)\]\(([^()\s]+)\)")
LABEL = re.compile(r"\*\*(" + "|".join(LABELS) + r")\*\*", re.IGNORECASE)
EVIDENCE = re.compile(r'^> <a id="(evidence-[1-9][0-9]*)"></a>\s+(.+)$')
VERSION = re.compile(r"https://[^/]+/[^/]+/[^/]+/commit/([0-9a-f]{40,64})$")
BLOB = re.compile(r"https://[^/]+/[^/]+/[^/]+/blob/[0-9a-f]{40,64}/.+#L[1-9][0-9]*(?:-L[1-9][0-9]*)?$")
CHECK = re.compile(r"https://[^/]+/[^/]+/[^/]+/(?:actions/runs|runs|checks)/[1-9][0-9]*(?:[/#?].*)?$")
ABBREVIATION = re.compile(r"\b(?:a\.m\.|p\.m\.|e\.g\.|i\.e\.|vs\.|etc\.|U\.S\.)", re.IGNORECASE)
NOTE = "Approver's note (what I checked and what I decided): ______"
PROVENANCE = re.compile(r"Made with: .+\. Agents: [1-9][0-9]*[^.]*.+\. Skipped: .+")


def sentences(text):
    text = LINK.sub(lambda match: match[1], text)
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


def require_prefixes(lines, prefixes, name, errors):
    if tuple(line.split(":", 1)[0] for line in lines) != prefixes:
        errors.append(f"{name} needs these lines in order: {', '.join(prefixes)}.")


def check_section_limits(parts, errors):
    limits = {
        "Not covered": (4, 2), "What users will see": (5, 2),
        "Scope against the plan": (5, 2), "Proof": (8, 1),
        "Code design: look here first": (3, 2),
    }
    for name, (item_limit, sentence_limit) in limits.items():
        items = []
        for line in parts[name]:
            if line.startswith("- "):
                items.append([line[2:]])
            elif items and line.startswith("  "):
                items[-1].append(line.strip())
        if len(items) > item_limit:
            errors.append(f"{name} has more than {item_limit} points.")
        for number, item in enumerate(items, 1):
            total = sum(len(sentences(LABEL.split(line)[0])) for line in item)
            if total > sentence_limit:
                errors.append(f"{name}, point {number}, has more than {sentence_limit} sentences.")

    decisions = parts["Decisions for you"]
    starts = [i for i, line in enumerate(decisions) if line.startswith("### ")]
    if not starts:
        if not decisions or decisions[0] != "No decision needed.":
            errors.append("Use a decision heading or say No decision needed.")
    elif len(starts) > 5:
        errors.append("Use at most five decisions.")
    for start, end in zip(starts, starts[1:] + [len(decisions)]):
        block = decisions[start + 1:end]
        markers = tuple(line.split(":", 1)[0] for line in block
                        if line.startswith(("Question:", "Recommended:", "Strongest case against:")))
        if markers != ("Question", "Recommended", "Strongest case against"):
            errors.append(f"{decisions[start][4:]} needs one question, recommendation and challenge in order.")
        if sum(len(sentences(LABEL.split(line)[0])) for line in block) > 8:
            errors.append(f"{decisions[start][4:]} has more than eight sentences.")


def check(text):
    errors = []
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    parts = sections(lines, errors)
    if not parts:
        return errors

    proof = parts["Proof"]
    anchors = {}
    for line in proof:
        anchor = EVIDENCE.fullmatch(line)
        if anchor:
            if anchor[1] in anchors:
                errors.append(f"Duplicate evidence anchor {anchor[1]}.")
            anchors[anchor[1]] = anchor[2]

    header = parts["Header"]
    require_prefixes(header, ("Version studied", "Attention", "Review request", "User impact"), "Header", errors)
    version = LINK.search(header[0]) if header else None
    commit = VERSION.fullmatch(version[2]) if version else None
    snapshot = anchors.get(version[2][1:], "") if version else ""
    if not version or not re.fullmatch(r"[0-9a-f]{7}", version[1]) or not (
        (commit and commit[1].startswith(version[1]))
        or (version[2].startswith("#") and re.search(r"\b" + version[1] + r"(?:[0-9a-f]{33}|[0-9a-f]{57})\b", snapshot))
    ):
        errors.append("Link the seven-character version to its full commit or snapshot hash.")
    if len(header) < 2 or not re.match(r"Attention: (Routine|Needs attention|Always in depth)\b", header[1]):
        errors.append("Start the attention line with one of the three levels.")
    if len(header) == 4 and not all(LABEL.search(header[i]) for i in (1, 3)):
        errors.append("Label the attention reason and user impact.")
    gaps = parts["Not covered"]
    unchecked = re.fullmatch(r"Unchecked claims: ([0-9]+)\.", gaps[0]) if gaps else None
    scope = parts["Scope against the plan"]
    if not scope or not scope[0].startswith("Plan:"):
        errors.append("Start the scope section with Plan:.")
    closing = parts["Code design: look here first"]
    if sum(line.startswith("Run:") for line in closing) != 1:
        errors.append("Include one Run: line.")
    if len(closing) < 2 or closing[-2] != NOTE or not PROVENANCE.fullmatch(closing[-1]):
        errors.append("End with the approver's note and the Made with / Agents / Skipped line.")

    area_lines = parts["Outside actions and changes to data and state"]
    area_pattern = r"\b(?:" + "|".join(AREAS) + r")\b"
    areas = []
    for line in area_lines:
        content = line.removeprefix("- ")
        if content.startswith("No change:"):
            heading = LABEL.split(content)[0]
        else:
            heading = re.match(r"\*\*([^*]+)\*\*", content)
            heading = heading[1] if heading else ""
        areas.extend(re.findall(area_pattern, heading, re.IGNORECASE))
        if len(sentences(LABEL.split(content)[0])) > 3:
            errors.append("Use at most three sentences per outside-action entry.")
    if sorted(area.lower() for area in areas) != sorted(area.lower() for area in AREAS):
        errors.append("Name each of the ten outside-action areas exactly once.")

    check_section_limits(parts, errors)
    seen = set()
    unchecked_count = 0
    active_section = ""
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            active_section = line[3:]
        if (not line.strip() or line.startswith(("#", "Run:"))
                or (line.startswith("> ") and active_section == "Proof")
                or line == NOTE or line.startswith("Made with:")):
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
            if target.startswith("#") and target[1:] not in anchors:
                errors.append(f"Line {number}: missing evidence anchor {target}.")
        plain = LINK.sub(lambda match: match[1], line)
        if ";" in plain:
            errors.append(f"Line {number}: use separate sentences in place of a semicolon.")
        if chr(96) in plain and not (active_section == HEADINGS[4] and "**Settings**" in plain):
            errors.append(f"Line {number}: code marks are reserved for manual settings.")
        prose = LABEL.split(line)[0]
        for sentence in sentences(prose):
            if len(re.findall(r"\S*\w\S*", sentence)) > 25:
                errors.append(f"Line {number}: a sentence exceeds 25 words.")
        marks = list(LABEL.finditer(line))
        if not marks:
            if ((active_section in (HEADINGS[3], HEADINGS[4], HEADINGS[5], "Proof")
                 and line.startswith("- ")) or line.startswith("No change:")):
                errors.append(f"Line {number}: label the claim.")
            continue
        label = marks[0][1]
        expected = (" " + LABELS[label]) if label in LABELS and label not in seen else ""
        if len(marks) != 1 or label not in LABELS or line[marks[0].end():] != expected:
            errors.append(f"Line {number}: use one lowercase label at the end and explain it on first use only.")
        seen.add(label)
        unchecked_count += label == "not checked"
        if label.startswith("checked by") and not any(
            BLOB.fullmatch(target) or CHECK.fullmatch(target)
            or (target.startswith("#") and target[1:] in anchors) for _, target in links
        ):
            errors.append(f"Line {number}: link the checked claim to exact lines or a result.")
        if len(sentences(prose)) > 1:
            errors.append(f"Line {number}: give each labelled claim its own line.")

    if not unchecked or int(unchecked[1]) != unchecked_count:
        errors.append(f"Set Unchecked claims to {unchecked_count}, the number of printed not checked labels.")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        text = args.brief.read_text(encoding="utf-8") if args.brief else sys.stdin.read()
    except (OSError, UnicodeError) as error:
        parser.exit(2, f"{error}\n")
    errors = check(text)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Brief format passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
