import importlib.util
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('check_brief', ROOT / 'scripts/check_brief.py')
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)
SOURCE = 'https://example.com/team/repo/blob/' + 'a' * 40 + '/app.py#L1-L4'
SAMPLE = f'''## Header
Version studied: [aaaaaaa](https://example.com/team/repo/commit/{'a' * 40})
Attention: Routine because [the change](%s) updates a label. **checked by reading** (I read the linked evidence.)
Review path: One agent because the change is small.
Meaning check: Writer changed 0 product lines.
Wording pass: Writer.
Review request: Check the label.
User impact: The [new label](%s) names the action. **checked by reading**
# Product view
## What changes for users
- The [button label](#record-1) changes. **checked by reading**
## Plan fit
[The author](#record-2) requested a label change. **stated by the author** (The author says this.)
## Touched areas
Only [the label](#record-3) changes. **checked by reading**
## Product decisions
No decision needed.
## Not covered
Unchecked claims: 0.
No further coverage gaps recorded.
# Engineering evidence
## Not covered
Unchecked claims: 0.
No further coverage gaps recorded.
## Decisions for you
No decision needed.
## What users will see
- The [button label](%s) changes. **checked by reading** <a id="record-1"></a>
## Outside actions and changes to data and state
No change: Emails and other messages to people, Outside services, Database, Record states, Jobs, Settings, Flags, Dependencies, AI prompts, Running cost, as shown in [the changes](%s). **checked by reading**
## Scope against the plan
Plan: The author requested a label change. **stated by the author** <a id="record-2"></a>
No further scope gaps recorded.
## Proof
- Only [the label](%s) changes. **checked by reading** <a id="record-3"></a>
## Code design: look here first
- Does [the label](%s) describe the action?
Run: No useful command was found.
Approver's note (what I checked and what I decided): ______
Made with: Reading. Agents: 1 model. Skipped: none.
''' % ((SOURCE,) * 6)


def sketch(body='action -> label', note=None):
    if note is None:
        note = f'Sketch: Inspect [the call](%s) and check whether the label comes from elsewhere. **checked by reading**' % SOURCE
    return f'```text\n{body}\n```\n{note}\n'



def with_scope(*claims):
    product = []
    engineering = []
    for number, line in enumerate(claims, 4):
        marker = f'record-{number}'
        body = checker.BULLET.sub('', line)
        body = checker.LINK.sub(lambda link: link[1], body)
        product.append('- ' + re.sub(r'^([^ ]+)', rf'[\1](#{marker})', body))
        engineering.append(f'{line} <a id="{marker}"></a>')
    return SAMPLE.replace('## Touched areas', '\n'.join(product) + '\n## Touched areas').replace(
        'No further scope gaps recorded.', '\n'.join(engineering)
    )


class BriefTests(unittest.TestCase):
    def assert_error(self, text, message):
        self.assertTrue(any(message in error for error in checker.check(text)), checker.check(text))

    def test_original_sample(self):
        self.assertEqual(checker.check(SAMPLE), [])
        original = ROOT / 'scripts/check_brief.py'
        result = subprocess.run([sys.executable, '-I', original], input=SAMPLE, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_sketch(self):
        text = SAMPLE.replace('Run: No useful', sketch('action -> `label`') + 'Run: No useful')
        self.assertEqual(checker.check(text), [])

    def test_sketch_in_decisions(self):
        text = SAMPLE.replace('No decision needed.\n', 'No decision needed.\n' + sketch())
        self.assert_error(text, 'put each sketch directly under a code design place')

    def test_thirteen_lines(self):
        text = SAMPLE.replace('Run: No useful', sketch('\n'.join(['step'] * 13)) + 'Run: No useful')
        self.assert_error(text, 'use at most 12 lines in a sketch')

    def test_missing_sketch_line(self):
        text = SAMPLE.replace('Run: No useful', '```\nstep\n```\nRun: No useful')
        self.assert_error(text, 'follow the fence with a Sketch: line')

    def test_two_labels(self):
        text = SAMPLE.replace('Run: No useful', sketch(note='Sketch: Inspect the step. **checked by reading** **not checked**') + 'Run: No useful')
        self.assert_error(text, 'use one reading or not checked label on the sketch')

    def test_four_sketches(self):
        place = f'- Does [the label]({SOURCE}) describe the action?\n'
        text = SAMPLE.replace(place, place + sketch() + sketch() + (place + sketch()) * 2)
        self.assert_error(text, 'Use at most three sketches.')

    def test_two_sketches_one_place(self):
        text = SAMPLE.replace('Run: No useful', sketch() + sketch() + 'Run: No useful')
        self.assert_error(text, 'use at most one sketch per place')

    def test_mechanical_scope(self):
        text = with_scope(f'- Mechanical: Three files were renamed in [the change]({SOURCE}). **checked by reading**')
        self.assertEqual(checker.check(text), [])

    def test_backtick_outside_fence(self):
        text = SAMPLE.replace('No decision needed.', 'No decision `needed`.')
        self.assert_error(text, 'code marks are reserved for manual settings')

    def test_fence_checks_verdict_and_recommendation_and_length(self):
        text = SAMPLE.replace('Run: No useful', sketch('Final verdict: looks good, safe to approve and merge immediately; all clear.\nRecommended: ship this now ' + 'word ' * 37) + 'Run: No useful')
        for message in ('verdict or assurance', 'put recommendations and challenges', 'a sentence exceeds 25 words'):
            self.assert_error(text, message)

    def test_checked_sketch_needs_pinned_source_lines(self):
        text = SAMPLE.replace('Run: No useful', sketch(note='Sketch: Inspect the step. **checked by reading**') + 'Run: No useful')
        self.assert_error(text, 'link the checked claim to exact lines or a result')

    def test_not_checked_sketch(self):
        note = 'Sketch: Inspect the path and see whether another step occurs. **not checked** (I could not verify this.)'
        text = SAMPLE.replace('Unchecked claims: 0.', 'Unchecked claims: 1.').replace('Run: No useful', sketch(note=note) + 'Run: No useful')
        self.assertEqual(checker.check(text), [])

    def test_blank_before_fence_fails(self):
        text = SAMPLE.replace('Run: No useful', '\n' + sketch() + 'Run: No useful')
        self.assert_error(text, 'put each sketch directly under a code design place')

    def test_unclosed_fence_fails(self):
        text = SAMPLE.replace('Run: No useful', '```\nstep\nRun: No useful')
        self.assert_error(text, 'close the sketch fence')

    def test_anchor_is_valid_sketch_evidence(self):
        note = 'Sketch: Inspect [the call](#evidence-1) and check the label. **checked by reading**'
        text = SAMPLE.replace('## Code design: look here first', '> <a id="evidence-1"></a> Pinned source lines show the call.\n## Code design: look here first')
        self.assertEqual(checker.check(text.replace('Run: No useful', sketch(note=note) + 'Run: No useful')), [])

    def test_indented_fences(self):
        note = f'Sketch: Inspect [the call]({SOURCE}) and check the label. **checked by reading**\n'
        for fence in ('```',):
            text = SAMPLE.replace('Run: No useful', f'  {fence}text\n  action -> label\n  {fence}\n' + note + 'Run: No useful')
            self.assertEqual(checker.check(text), [])
            self.assert_error(text.replace(note, ''), 'follow the fence with a Sketch: line')

    def test_original_tilde_brief_is_preserved(self):
        text = SAMPLE.replace('Run: No useful', '  ~~~\n  action -> label\n  ~~~\nRun: No useful')
        original = ROOT / 'scripts/check_brief.py'
        result = subprocess.run([sys.executable, '-I', original], input=text, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(checker.check(text), [])

    def test_unclosed_fence_does_not_hide_footer(self):
        text = SAMPLE.replace('Run: No useful', '```text\naction -> label\nRun: No useful')
        errors = checker.check(text)
        self.assertTrue(any('close the sketch fence' in error for error in errors))
        self.assertFalse(any('approver' in error or 'Run: line' in error for error in errors), errors)

    def test_no_place_cannot_have_sketch(self):
        text = SAMPLE.replace(f'- Does [the label]({SOURCE}) describe the action?', 'No specific place was available.')
        self.assert_error(text.replace('Run: No useful', sketch() + 'Run: No useful'), 'put each sketch directly under a code design place')

    def test_line_numbers_remain_original(self):
        text = SAMPLE.replace('Run: No useful', '```text\naction -> label\n```\nSketch: Inspect the call; check it. **checked by reading**\nRun: No useful')
        number = next(i for i, line in enumerate(text.splitlines(), 1) if line.startswith('Sketch:'))
        self.assert_error(text, f'Line {number}: use separate sentences')

    def test_empty_sketch_and_note(self):
        text = SAMPLE.replace('Unchecked claims: 0.', 'Unchecked claims: 1.').replace('Run: No useful', '```text\n```\nSketch:. **not checked** (I could not verify this.)\nRun: No useful')
        self.assert_error(text, 'a sketch cannot be empty')
        self.assert_error(text, 'give Sketch: a space and prose')

    def test_mechanical_format_and_count(self):
        text = SAMPLE.replace('No further scope gaps recorded.', '- Mechanical:. **stated by the author**\n- Mechanical: Four files. **stated by the author**')
        self.assert_error(text, 'Use at most one Mechanical: line in Scope.')
        self.assert_error(text, 'Give Mechanical: a space, count and kind.')
        text = with_scope(*(['- Missing item. **stated by the author**'] * 5), '- Mechanical: Three files were renamed. **stated by the author**')
        self.assertEqual(checker.check(text), [])

    def test_unchecked_note_stays_one_sentence(self):
        note = 'Sketch: Inspect the path and check whether it retries. Retry order was not verified. **not checked** (I could not verify this.)'
        text = SAMPLE.replace('Unchecked claims: 0.', 'Unchecked claims: 1.').replace('Run: No useful', sketch(note=note) + 'Run: No useful')
        self.assert_error(text, 'give each labelled claim its own line')

    def test_duplicate_note_is_still_a_place(self):
        note = f'Sketch: Inspect [the call]({SOURCE}) and check the label. **checked by reading**'
        text = SAMPLE.replace('Run: No useful', sketch(note=note) + note + '\nRun: No useful')
        self.assert_error(text, 'Give an exact link and a question for each place to look.')

    def test_picture_sources_are_documented(self):
        guidance = (ROOT / 'references/brief.md').read_text()
        self.assertIn("pull request's body, comments and linked files", guidance)
        self.assertIn('“stated by the author” unless you checked the screen yourself', guidance)

    def test_indented_dispositions_in_sketch(self):
        for content in ('  you should ship this now', '  please accept this change', '  pass'):
            text = SAMPLE.replace('Run: No useful', sketch(content) + 'Run: No useful')
            self.assert_error(text, 'guide the reviewer without a verdict or assurance')

    def test_check_run_is_not_sketch_source(self):
        note = 'Sketch: Inspect [the workflow run](https://example.com/team/repo/actions/runs/123) and check the label. **checked by reading**'
        text = SAMPLE.replace('Run: No useful', sketch(note=note) + 'Run: No useful')
        self.assert_error(text, 'link the sketch to pinned source lines or an evidence anchor')

    def test_mechanical_link_and_legacy_nonbullet(self):
        bullet = f'- Mechanical: 3 [renamed files]({SOURCE}) changed. **checked by reading**'
        self.assertEqual(checker.check(with_scope(bullet)), [])
        line = 'Mechanical: formatting edits only. **stated by the author**'
        text = with_scope(line)
        original = ROOT / 'scripts/check_brief.py'
        result = subprocess.run([sys.executable, '-I', original], input=text, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(checker.check(text), [])

    def test_sketch_words_are_counted_per_line(self):
        body = 'One short unlabelled sentence here. Second short sentence with `code` and ; here. Third short sentence here. Fourth short sentence here. Fifth short sentence here.'
        text = SAMPLE.replace('Run: No useful', sketch(body) + 'Run: No useful')
        self.assert_error(text, 'a sketch line exceeds 12 words')
        self.assert_error(text, 'use separate sentences in place of a semicolon')
        text = SAMPLE.replace('Run: No useful', sketch('  - Recommended: check the result') + 'Run: No useful')
        self.assert_error(text, 'put recommendations and challenges after the gaps')

    def test_mechanical_continuations_and_sentence_cap(self):
        bullet = f'- Mechanical: Three files were renamed in [the change]({SOURCE}). **checked by reading**'
        continuation = '\n  Extra line one. **stated by the author**\n  Extra line two. **stated by the author**\n  Extra line three. **stated by the author**'
        text = SAMPLE.replace('No further scope gaps recorded.', bullet + continuation)
        self.assert_error(text, 'Use no continuation lines under a Mechanical: bullet.')
        self.assert_error(text, 'Scope Mechanical: bullet has more than 2 sentences.')

    def test_indented_sketch_note(self):
        block = f'  ```text\n  action -> label\n  ```\n  Sketch: Inspect [the call]({SOURCE}) and check the label. **checked by reading**\n'
        self.assertEqual(checker.check(SAMPLE.replace('Run: No useful', block + 'Run: No useful')), [])

    def test_trial_sentence_word_limit(self):
        guidance = (ROOT / 'references/brief.md').read_text()
        trial = next(line for line in guidance.splitlines() if line.startswith('Trial until') and 'visible change' in line)
        self.assertTrue(all(len(sentence.split()) < 26 for sentence in checker.sentences(trial)))


if __name__ == '__main__':
    unittest.main()
