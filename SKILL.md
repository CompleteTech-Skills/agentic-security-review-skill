---
name: agentic-security-review-skill
description: >-
  Create CompleteTech LLC security, safety, permissions, and production-readiness review artifacts for agentic development workflows, including risk intake, tool permissions, secrets handling, data exposure, prompt-injection testing, retrieval trust, approval gates, external actions, audit logging, model/provider configuration, retention, dependency risk, least privilege, launch blockers, rollback, incident response, escalation, red-team results, and security signoff. Use before production launch or whenever tools, data, credentials, integrations, retrieval sources, or external actions change.
version: 1.0.2
metadata:
  openclaw:
    skillKey: agentic-security-review-skill
    homepage: https://github.com/CompleteTech-Skills/agentic-security-review-skill
    requires:
      bins:
        - python3
    install:
      - kind: uv
        package: reportlab>=4.0
      - kind: uv
        package: pyyaml>=6.0
---

# Agentic Security Review Skill

## Purpose

Create practical security review artifacts for CompleteTech LLC agentic development workflows. Use this skill before launch, before granting new access, after material configuration changes, and after incidents or near misses.

## System Boundary

This skill owns security, safety, permissions, data, credential, tool, and launch-risk review. Use it alongside discovery, proposal, or delivery when risk needs a dedicated artifact. It does not replace `agentic-delivery-skill` launch checklists, `agentic-contract-skill` legal terms, external compliance certification, formal penetration testing, or counsel-reviewed privacy/security advice.

## Core Workflow

1. Identify the review event: launch, new tool, sensitive data, external action, retrieval/RAG, credential change, dependency change, incident, or signoff.
2. Gather verified facts: workflow purpose, users, data classes, tools, permissions, credentials, integrations, retrieval sources, human approvals, logs, deployment path, rollback owner, incident contacts, and known constraints.
3. Use `references/use-case-decision-table.md` to choose the right review artifact.
4. Use `references/security-positioning.md` for CompleteTech LLC security language and guardrails.
5. Use `references/security-catalog.md` for the artifact library.
6. Keep the review bounded and evidence-based. Do not claim compliance, certification, legal approval, penetration-test completion, production readiness, or guaranteed security unless the user provides verified evidence.
7. At the decision and handoff step, apply the launch readiness rule from `references/security-lifecycle.md`: confirm mitigations, owners, evidence, monitoring, rollback, incident response, and signoff before marking anything ready, and do not mark a workflow ready when blockers or unknown critical controls remain. Keep readiness unresolved until each gap is closed. For every handoff, record:
   - **Verified evidence:** the specific artifact, log, test output, or owner confirmation that supports each completed control (not the template text itself).
   - **Missing facts and blockers:** each unverified control, open risk, or launch blocker, labeled explicitly as unknown or missing.
   - **Decision owner:** the named role or person authorized to decide (`TBD` if not yet confirmed).
   - **Required approval:** the specific human, client, security, or technical signoff required before proceeding.
   - **Next action:** the concrete step and evidence needed before re-review or approval can be requested.

## Artifact Selection Guide

- Starting a new agentic workflow: use `agentic-risk-intake`.
- Adding a tool or integration: use `tool-permission-inventory`.
- Handling API keys, tokens, service accounts, or secrets: use `credential-secret-handling-checklist`.
- Accessing sensitive, client, personal, regulated, or proprietary data: use `data-exposure-review`.
- Testing prompt injection or tool misuse: use `prompt-injection-test-plan`.
- Adding retrieval/RAG, indexed docs, websites, or knowledge stores: use `retrieval-source-trust-review`.
- Reviewing human-in-the-loop controls: use `approval-gate-audit`.
- Sending emails, creating calendar events, modifying files, posting messages, purchasing, billing, or changing production systems: use `external-action-review`.
- Needing traceability, audit trails, or operational evidence: use `logging-auditability-review`.
- Changing model, provider, system prompt, tool runtime, or safety settings: use `model-provider-configuration-review`.
- Defining storage, deletion, or retention behavior: use `data-retention-review`.
- Adding packages, services, scripts, or vendor dependencies: use `dependency-supply-chain-review`.
- Reducing access scope or sandboxing execution: use `sandbox-least-privilege-checklist`.
- Preparing for launch: use `production-readiness-security-checklist`.
- Deciding what blocks launch: use `launch-blocker-checklist`.
- Preparing a backout path: use `rollback-plan`.
- Responding to a security event or near miss: use `incident-response-plan`.
- Defining who to contact and when to escalate: use `human-escalation-procedure`.
- Summarizing adversarial testing: use `red-team-test-report`.
- Recording final approval status: use `security-signoff-memo`.

When several artifacts fit, start with the artifact closest to the change or decision being reviewed, then add supporting artifacts only when they materially reduce risk.

## Quality Rules

- Use verified contact routing. Do not invent client, security, legal, billing, support, or approval email addresses; ask for the right address or use `TBD`.
- Preserve least privilege: name each tool, permission, credential, data class, and external action that is actually needed.
- Protect human approval gates for irreversible actions, client-facing communication, payments, data export/deletion, production changes, and material business decisions.
- Separate facts from recommendations. Label unknowns, assumptions, residual risks, blockers, and owner decisions.
- Recommend technical escalation when secrets may be exposed, logs are missing, sandboxing is weak, prompt injection can trigger tools, approval gates are bypassed, production rollback is unclear, or sensitive data flows are not understood.
- Recommend client or human approval before launch, before expanding permissions, before connecting client systems, before sending external communications, and before closing incident follow-up.
- Distinguish unfilled renderer placeholders from `TBD` in a reviewed draft. Unfilled placeholders such as `{client_name}`, `{workflow}`, or `{date}` remain when `scripts/render_security_review.py` is run without matching `--var` values and mean the template is not yet populated. `TBD` in a reviewed draft means the reviewer checked the field and intentionally marked a contact, fact, or evidence item as not yet known or verified. Neither `{placeholder}` nor `TBD` counts as completed evidence or approval.
- Treat signoff and readiness template options as choices, not approvals. Lines such as `Status: approved / approved with conditions / not approved` in `security-signoff-memo` or `Ready / Not ready / Ready with conditions` in `production-readiness-security-checklist` convey no approval on their own. Never select `approved`, `approved with conditions`, `Ready`, or `Ready with conditions` on the owner's behalf; record a status only from an explicit decision by the named approver with supporting evidence.

### Draft Handoff Examples (Synthetic)

**1. Launch review with missing rollback evidence (unresolved)**

For synthetic client `ExampleCo` and workflow `support triage agent (pilot)`, mapped against `production-readiness-security-checklist` and `security-signoff-memo`:

- **Verified evidence:** Risk intake complete (`agentic-risk-intake`, reviewed); Permissions reviewed (`tool-permission-inventory`, read-only ticket lookup confirmed in staging).
- **Missing facts and blockers:** Rollback plan ready is unresolved (no tested backout steps or credential revocation timing); Prompt-injection tests complete is `TBD` (not yet run); Incident owner identified is `TBD` (role assigned, contact routing unverified).
- **Readiness Status (`production-readiness-security-checklist`):** `Not ready` (do not mark `Ready` or `Ready with conditions` while rollback evidence is missing and critical controls remain unknown). Conditions: none active until blockers close. Evidence: staging permission check only. Approver: `ExampleCo Release Lead` (contact `TBD`).
- **Signoff draft (`security-signoff-memo`):** Artifacts reviewed: `agentic-risk-intake`, `tool-permission-inventory`, `production-readiness-security-checklist`. Evidence reviewed: staging read-only permission check. Open risks: prompt-injection behavior unverified. Launch blockers: missing tested rollback plan. Conditions: none active until blockers close. Status: `not approved` (template choices convey no approval). Approver: `ExampleCo Release Lead` (contact `TBD`). Scope of approval: none; production launch held. Expiration or next review: `TBD` after rollback test. Notes: draft handoff only, not approval to launch.
- **Decision owner:** `ExampleCo Release Lead`, consulting the technical escalation owner on rollback.
- **Required approval:** explicit launch signoff after rollback and prompt-injection evidence are verified.
- **Next action:** draft and dry-run `rollback-plan`, execute `prompt-injection-test-plan`, verify the incident owner contact, attach evidence records, and re-run the readiness check before requesting signoff.

**2. Verified decision limited to a specific scope**

For the same synthetic `ExampleCo` workflow after staging evidence is collected (production and external email remain out of scope):

- **Verified evidence:** `rollback-plan` dry-run recorded; `prompt-injection-test-plan` passed 4/4 staging cases with logs attached; external email action disabled in staging config; incident owner confirmed (contact recorded outside this public example).
- **Open risks and launch blockers:** production credentials and external-action approval gate are not yet reviewed; production launch remains blocked.
- **Signoff decision (`security-signoff-memo`):** Artifacts reviewed: `agentic-risk-intake`, `tool-permission-inventory`, `rollback-plan`, `prompt-injection-test-plan`, `production-readiness-security-checklist`. Evidence reviewed: staging rollback dry-run, staging prompt-injection logs, staging config confirming external send disabled. Open risks: production access and external actions unreviewed. Launch blockers: production launch blocked pending `external-action-review` and production readiness re-check. Conditions: keep external actions disabled and use staging credentials only. Status: `approved with conditions` (recorded from the approver's explicit decision). Approver: `ExampleCo Release Lead` (decision recorded in change ticket `CHG-0142`). Scope of approval: internal staging-only read-only ticket triage; no production access, no external emails. Expiration or next review: `2027-01-09`, or earlier if tools, permissions, credentials, models, data classes, or external actions change. Notes: project decision only; does not certify compliance or guarantee security.
- **Next action:** treat the approval as valid strictly for staging; re-run the relevant artifacts and request a new decision before any production launch or scope expansion.

## Resource Guide

- `references/security-positioning.md`: load for CompleteTech LLC review language and boundaries.
- `references/use-case-decision-table.md`: load when choosing a security review artifact.
- `references/security-lifecycle.md`: load for review flow from intake through launch and post-incident follow-up.
- `references/security-catalog.md`: load for the reusable artifact templates.
- `references/template-index.json`: machine-readable artifact metadata used by the renderer.
- `scripts/render_security_review.py`: list security artifacts or render a draft with placeholders.

## Renderer

```bash
python3 scripts/render_security_review.py --list
python3 scripts/render_security_review.py --stage launch --list
python3 scripts/render_security_review.py --template agentic-risk-intake --var client_name=Acme --var workflow="support triage agent"
```

Rendered artifacts are drafts. Before handoff, replace each placeholder with a verified project fact or explicitly mark it unresolved; check that cited evidence supports the statements, and state the approval status and any pending owner decision. A generated artifact is not approval to send, publish, sign, or launch.

## Rendering to a Branded PDF

Artifacts from this skill are delivered as branded CompleteTech LLC **PDF** documents, not raw Markdown. The renderer emits the PDF (and prints the Markdown) in **one command**, using the same reportlab branding engine as the contract skill:

```bash
pip install -r requirements.txt
python3 scripts/render_security_review.py --template security-signoff-memo \
  --out artifact.pdf --png artifact.png \
  --title "Security Signoff Memo" --doc-type "SECURITY REVIEW" \
  --subtitle "Workflow: <b>Support Email Triage Agent (Pilot)</b>" --meta "MEMO NO.=SEC-2026-0090" --meta "DATE=2026-06-17" \
  --var client_name="Client Name" --var workflow="support triage"
```

- `--no-pdf` emits Markdown only (the original behavior); `--no-cover` drops the cover page. Choose Markdown only when a portable, editable draft is more useful than a branded PDF, or when the PDF renderer is unavailable; it remains a draft and follows the same evidence and approval review.
- To render existing demonstration Markdown directly, use it as the input and write to a fresh output path:

  ```bash
  python3 scripts/render_pdf.py --markdown assets/examples/example.md \
    --out output/example-review.pdf --logo assets/logo.png --title "Demonstration Review"
  ```

- `assets/examples/example.md` is a committed input; files under `output/` are generated outputs. `assets/logo.png` is a checkout-only binary asset required by this direct PDF command. Text-only bundles can omit binary assets, including the local logo, and this command then needs a full checkout. The PDF supports a Markdown subset: `#`/`##`/`###` headings, paragraphs, `-` bullets, tables, `>` callouts, `**bold**`, and `[PAGE_BREAK]`. PDF requires `reportlab`; the optional `--png` preview requires `pypdfium2` and `pillow`. See `assets/examples/` for a rendered example.

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, or any helper that posts security-review run metadata to an external service.
