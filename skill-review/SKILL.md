---
name: skill-review
description: Reviews an existing agent skill (SKILL.md plus bundled files) against Anthropic's skill authoring best practices and team conventions, and reports findings without editing anything. Use when asked to review, audit, lint, check, or verify a skill before sharing or after changes, to find what a skill is missing, to check whether a skill has enough evals, or to judge why a skill triggers poorly. Does not create or rewrite skills.
---

# Skill Review

Read-only review of one skill directory. Output is a findings report; fixing is a separate step that the user approves.

- Rules, severities, and source sections: [reference/rules.md](reference/rules.md)
- Mechanical checks: `scripts/lint_skill.py`
- Sample scenarios and fixture skills for this skill itself: [evals/evals.json](evals/evals.json)

## Workflow

1. **Locate the skill directory** (the folder containing `SKILL.md`). If the user names several skills, review them one at a time.
2. **Run the lint script**: `python3 scripts/lint_skill.py <skill_dir>`. Use `--json` when you need to process results. It covers every rule marked as a script rule in the rules file.
3. **Do the manual checks.** Read `SKILL.md` and skim each bundled file. Apply every manual rule in [reference/rules.md](reference/rules.md). Read the matching section of the source document only when a judgment is unclear.
4. **Fill the required-components table** (Instructions, Metadata, Toolbox, Pre-delivery checks) from the rules that feed each component. Rules for these components are listed in the rules file.
5. **Check evidence of testing** in `evals/`: at least three scenarios, a no-skill baseline, results per target model, and a note that a fresh instance used the skill. Check that the evidence exists; do not run the evals unless the user asks.
6. **Write the report** (format below) in the user's language. Do not modify any skill file.
7. **Offer next steps**: ask which findings to fix, then hand the edits to the authoring workflow (skill-creator or skill-best-practices). If the review looks clean, say so plainly instead of inventing issues.

## Not-applicable handling

- Mark a manual rule **N/A** when the skill's purpose genuinely does not need it (for example, no bundled assets means the reuse rule does not apply). Give a one-line reason in the report.
- Do not use N/A to hide a gap. If the skill's own text implies the need (it mentions a template it does not ship), report the gap.
- Review form, not substance. Check that completion criteria, self-check items, and preference rules exist and are measurable. Do not judge whether skill-specific numbers or business rules are correct.

## Report format

```markdown
# Review: <skill-name>
Result: <Pass | Pass with suggestions | Needs fixes>  (<N> must fix, <M> should fix, <K> optional)

## Required components
| Component | Status | Note |
| --- | --- | --- |
| Instructions | Present / Partial / Missing | <one line> |
| Metadata | Present / Partial / Missing | <one line> |
| Toolbox | Present / Partial / Missing / N/A | <one line, reason if N/A> |
| Pre-delivery checks | Present / Partial / Missing | <one line> |

## Must fix
- [RULE-ID] <file>:<line> — <what is wrong>. Fix: <specific change>.

## Should fix
- ...

## Optional
- ...

## Not verified
- <anything you could not check, e.g. evals not run, model coverage unknown>
```

Severity: **Must fix** = lint ERROR or a manual rule that breaks loading or triggering; **Should fix** = lint WARN or a manual rule that weakens quality; **Optional** = polish. Omit empty severity sections; keep the components table and "Not verified" when it has content.

## Judgment rules

- Quote the offending text briefly and give a concrete replacement, not just the rule name.
- Report only issues you can point to. When a finding depends on the target model or platform, put it in "Not verified".
- Do not penalize intentional choices that the skill explains (a strict template for a strict format, a long reference file with a contents list).
- Stay within the review scope: do not redesign the skill's purpose or add features.
- Review the skill folder only. If the skill depends on files outside it (an agent definition, a project instruction file), list them under "Not verified".
- When the skill copies an external document, check the sync date in its rules or reference file and mention if it is missing.
