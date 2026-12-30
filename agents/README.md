# Codex Adapter Policy (`agents/openai.yaml`)

[`openai.yaml`](openai.yaml) is the Codex-specific adapter metadata for this skill. Its `policy.allow_implicit_invocation: false` setting is an **intentional policy exception**: this skill prepares security, safety, permissions, and launch-readiness review drafts for human review, so it is configured to require explicit selection in Codex rather than automatic invocation.

## Adapter Fields and Explicit Invocation in Codex

The adapter defines three `interface` fields and one `policy` field:

- `interface.display_name`: `"Agentic Security Review Skill"` — the human-readable name shown for the skill.
- `interface.short_description`: `"Review agentic workflow security"` — a brief summary of the skill's purpose.
- `interface.default_prompt`: `"Use $agentic-security-review-skill to choose and draft the right security review artifact for an agentic development workflow."` — a starter prompt that invokes the skill explicitly with its activation key, `agentic-security-review-skill` (written as `$agentic-security-review-skill` in Codex).
- `policy.allow_implicit_invocation`: `false` — keeps Codex from implicitly activating the skill when the user has not explicitly selected it.

Keep `policy.allow_implicit_invocation` set to `false` unless the repository owner explicitly approves a policy change.

### Synthetic Explicit-Invocation Example

The following synthetic request mirrors `interface.default_prompt` using the actual activation key (`$agentic-security-review-skill`):

```text
Use $agentic-security-review-skill to choose and draft the right security review artifact for a synthetic "ExampleCo" support-triage workflow before staging launch. Return a Markdown-only draft and leave unknown owners, dates, and contacts as placeholders.
```

## Other Harnesses

`agents/openai.yaml` is a Codex-specific adapter file. It cannot be relied on to enforce skill selection or implicit-invocation policy in other harnesses, including:

- Claude Code
- Copilot CLI
- Hermes
- OpenClaw
- OpenCode
- Pi

No claim is made here about harness-specific settings, automatic discovery behavior, or compatibility scan results for those tools. Treat explicit selection, scope checks, and human review as workflow requirements regardless of which harness is used.

## Portable Manual Workflow

Use this same manual workflow across Codex and any other harness:

1. **Read the instructions.** Open [`../SKILL.md`](../SKILL.md) to confirm system boundaries, required facts, and quality rules. Use [`../references/use-case-decision-table.md`](../references/use-case-decision-table.md) to choose the artifact and [`../references/security-positioning.md`](../references/security-positioning.md) for CompleteTech LLC guardrails.
2. **Gather verified inputs.** Record only verified facts for the workflow being reviewed (purpose, users, data classes, tools, permissions, credentials, retrieval sources, external actions, approval gates, logging, rollback owner, and incident contacts). Do not invent names, addresses, dates, or compliance claims; keep unknown facts visible as placeholders or `TBD`.
3. **List the local catalog.** From the repository root, run the read-only catalog listing:

   ```bash
   python3 scripts/render_security_review.py --list
   ```

4. **Render a Markdown-only draft.** Pass `--no-pdf` (and omit `--out`, `--png`, and `--markdown-out`) so the renderer prints the draft to stdout without writing files. Example with synthetic inputs:

   ```bash
   python3 scripts/render_security_review.py --template agentic-risk-intake --no-pdf \
     --var client_name=ExampleCo \
     --var workflow="synthetic support-triage agent"
   ```

   Unfilled placeholders such as `{prepared_by}` and `{date}` remain visible in the output so missing facts stay explicit.
5. **Require human approval.** Regardless of harness, obtain explicit human review and approval before consequential actions—including launching, expanding permissions, connecting client systems, sending external communications, exporting or deleting data, changing production systems, or closing incident follow-up.

See [`../README.md`](../README.md) for full repository overview, optional PDF rendering instructions, and local-only network boundaries.
