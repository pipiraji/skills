# Review rules

Last synced with Anthropic's *Skill authoring best practices*: 2026-12-10. Update this date whenever the rules are checked against the source document again.

## Contents

- How to read this file
- Required components
- Script rules
- Manual rules
- Testing evidence

## How to read this file

- Severity: E = must fix, W = should fix, O = optional.
- Source: **Anthropic** names a section of the best-practices document. **Team** marks a convention of this team, not from that document.
- **N/A**: any manual rule may be judged not applicable when the skill's purpose genuinely does not need it (for example, no bundled assets means M-ASSETS is N/A). Record N/A with a one-line reason. N/A is not a way to hide a gap: if the skill's own text implies the need (it mentions a template it does not ship), report it.
- **Skill scope**: judge what the skill folder declares. Files outside it (agent definitions, project-level instruction files) are not reviewed; report them under "Not verified" when the skill depends on them.
- **Form, not substance**: check that completion criteria, self-check items, and preference rules exist and are measurable. Do not judge whether skill-specific numbers or business rules are correct; that belongs to the skill author and the evals.

## Required components

Every skill is reported against these four components (status: Present, Partial, Missing, or N/A with reason).

| Component | Meaning | Rules that feed the status |
| --- | --- | --- |
| Instructions | Work order, completion criteria, rules users often correct (tone, format, exceptions), limits | M-WORKFLOW, M-DONE, M-PREFS, M-BOUNDS, M-SELFMOD, M-IDEMPOTENT, BODY-LEN |
| Metadata | `name` and one-line `description` at the top | FM-NAME, FM-NAME-DIR, FM-DESC, FM-DESC-POV, FM-DESC-WHEN, M-DESC |
| Toolbox | Reusable templates, examples, scripts, plus a rule to reuse them | M-ASSETS, M-SCRIPT-INTENT, M-DEPS, SCRIPT-RISK, FILE-ORPHAN |
| Pre-delivery checks | Measurable pass criteria the AI checks before handing over, plus how to report results | M-SELFCHECK, M-INDEP, VAGUE-CRITERIA |

## Script rules (`scripts/lint_skill.py`)

| ID | Sev | Rule | Source |
| --- | --- | --- | --- |
| FM-NAME | E | `name` present, ≤64 chars, lowercase letters/digits/hyphens, no XML tags, no `anthropic`/`claude`; vague names warn | Anthropic: Skill structure |
| FM-NAME-DIR | W | `name` equals the directory name (verify the platform's requirement) | Anthropic: Skill structure |
| FM-DESC | E | `description` present, ≤1,024 chars, no XML tags | Anthropic: Skill structure |
| FM-DESC-POV | W | `description` is third person | Anthropic: Writing effective descriptions |
| FM-DESC-WHEN | W | `description` says when to use the skill | Anthropic: Writing effective descriptions |
| BODY-LEN | E | `SKILL.md` body ≤500 lines | Anthropic: Progressive disclosure patterns |
| LINK-BROKEN | E | Every relative link resolves | Anthropic: Progressive disclosure patterns |
| LINK-ANCHOR | W | Every `#anchor` matches a heading | Anthropic: Progressive disclosure patterns |
| LINK-NESTED | W | Reference files do not link to other reference files | Anthropic: Avoid deeply nested references |
| FILE-ORPHAN | W | Every bundled file is linked or mentioned from `SKILL.md` | Anthropic: Progressive disclosure patterns |
| REF-TOC | W | Reference files over 100 lines have a contents list near the top | Anthropic: Structure longer reference files with a table of contents |
| PATH-BACKSLASH | W | Paths use forward slashes | Anthropic: Avoid Windows-style paths |
| TIME-SENS | W | No "before/after <date>" style instructions | Anthropic: Avoid time-sensitive information |
| EVAL-COUNT | W | At least three eval scenarios exist | Anthropic: Build evaluations first |
| PLACEHOLDER | W | No unfinished placeholder markers left in markdown files | Team |
| SCRIPT-RISK | W | Bundled scripts avoid or document destructive deletes, dynamic shell/code execution, run-time network access, and run-time package installs | Team |
| VAGUE-CRITERIA | W | Sections about checks, criteria, or completion avoid vague wording ("properly", "appropriately", "sufficiently", "as needed") | Team |

## Manual rules

| ID | Sev | Check | Source |
| --- | --- | --- | --- |
| M-DESC | W | Description names the job and concrete trigger terms; does not overlap with sibling skills' triggers | Anthropic: Writing effective descriptions |
| M-CONCISE | W | No paragraph the model already knows or that does not change behavior | Anthropic: Concise is key |
| M-FREEDOM | W | Instruction specificity matches fragility (exact commands only for fragile steps) | Anthropic: Set appropriate degrees of freedom |
| M-TERMS | W | One term per concept throughout | Anthropic: Use consistent terminology |
| M-DEFAULT | W | One recommended default with an escape hatch, not a menu of options | Anthropic: Common patterns |
| M-EXAMPLES | O | Concrete input/output examples where style or format matters; examples that models might copy carry a "do not copy surface details" notice | Anthropic: Examples pattern; Team (notice) |
| M-WORKFLOW | W | Multi-step tasks have a checklist; quality-critical steps have a validation loop; risky batch work uses plan, validate, execute | Anthropic: Workflows and feedback loops |
| M-DISCLOSURE | W | `SKILL.md` says when to read each bundled file; domains split into separate files | Anthropic: Progressive disclosure patterns |
| M-SCRIPT-INTENT | W | Each script is marked run or read; errors handled in the script; constants explained | Anthropic: Advanced skills with executable code |
| M-DEPS | W | Required packages listed; no install instructions that the target environment cannot satisfy | Anthropic: Package dependencies |
| M-MCP | W | MCP tools use fully qualified names | Anthropic: MCP tool references |
| M-DELIVERY | O | File names describe their content | Anthropic: Progressive disclosure patterns |
| M-DONE | W | The instructions state when the work counts as finished (a completion condition, not only a step list) | Team |
| M-PREFS | W | A place exists for rules users often correct (tone, format, signature style, exceptions); for skills with no such rules, N/A | Team |
| M-ASSETS | W | Existing templates, examples, or scripts are bundled and the instructions say to reuse them instead of recreating; for skills needing none, N/A | Team |
| M-SELFCHECK | W | Pre-delivery checks are measurable (numbers, "zero violations", named formats) and say how results are reported to the user | Team |
| M-BOUNDS | W | The skill states what it must not do or touch (scope, deletion, external contact, decisions reserved for people); tool grants named in the skill are least-privilege | Team |
| M-INDEP | W | Important pre-delivery checks are not left only to the producing step: the skill names a separate checker (script, agent, or user review); a named checker is read-only and may answer "no issues found" | Team |
| M-SELFMOD | W | If the skill can change its own rules or criteria, a human approval step comes first and automatic model invocation is prevented (verify the platform's mechanism); otherwise N/A | Team |
| M-IDEMPOTENT | W | For repeated or scheduled use, the skill records processed items and ends with "nothing new" when there are none; for one-shot skills, N/A | Team |

## Testing evidence

| ID | Sev | Check | Source |
| --- | --- | --- | --- |
| T-BASELINE | W | A no-skill baseline is recorded | Anthropic: Build evaluations first |
| T-MODELS | W | Results exist for each model the skill will run on | Anthropic: Test with all models you plan to use |
| T-FRESH | W | A fresh instance used the skill on a real task | Anthropic: Develop skills iteratively with Claude |
| T-OBSERVE | O | Notes on unexpected paths, missed links, over-used or ignored files | Anthropic: Observe how Claude navigates Skills |

Suggested location for evidence: `evals/results.md`. Absence is reported under "Not verified" unless the user says testing happened elsewhere.
