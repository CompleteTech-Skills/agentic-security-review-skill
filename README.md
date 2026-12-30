<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="agentic-security-review-skill by CompleteTech LLC" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)
<!-- showcase:nav:end -->

<div align="center">

# Agentic Security Review Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-1E3A8A)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-005ADD)
![License MIT](https://img.shields.io/badge/license-MIT-64748B)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
<!-- showcase:tagline:generated sha256=bdf912d78d2b4b9638d609ec731454dd9d02483e6d27631f1abf6ea7d2b36436 -->
**Create branded CompleteTech LLC security, safety, and launch-readiness review PDFs for agentic workflows.**
<!-- showcase:tagline:end -->

</div>

---

A CompleteTech LLC Codex skill for creating security, safety, permissions, and production-readiness review artifacts for agentic development workflows.

## About

Part of the CompleteTech LLC agentic services skill library. This skill creates practical review artifacts for permissions, data exposure, credentials, tools, retrieval, external actions, launch risk, rollback, and incident response.

Use it to choose a template for a workflow change or security event, fill in its placeholders, and produce a draft for human review. The output does not establish compliance, legal approval, penetration-test completion, or production readiness.

## OpenClaw / ClawHub Metadata

- Skill key: `agentic-security-review-skill` (`metadata.openclaw.skillKey` in `SKILL.md`)
- Version-ready metadata: `1.0.2` (`SKILL.md`)
- Homepage: https://github.com/CompleteTech-Skills/agentic-security-review-skill
- README: https://github.com/CompleteTech-Skills/agentic-security-review-skill#readme
- Runtime binaries: `python3`
- Python packages: `reportlab>=4.0` (from `requirements.txt`); optional PNG preview: `pypdfium2>=4.30` and `pillow>=13.0.0`
- `SKILL.md` also lists `pyyaml>=6.0`, which the quality validator uses to read YAML. `requirements.txt` does not list it.
- Package kind: `catalog-renderer`; entry points are `scripts/render_security_review.py` and `scripts/render_pdf.py` (`skill-package.json`)
- Package network mode: `local` (`skill-package.json`)
- Intended registry/discovery tags: `latest`, `completetech`, `codex-skill`, `agentic-development`, `agentic-workflows`, `security-review`, `permissions`, `launch-readiness`, `pdf`, `pdf-generator`
- License: repository code, templates, and documentation use MIT. ClawHub publishes skills under MIT-0; the ClawHub text bundle is used under ClawHub's publishing terms (see `CLAW_HUB_PUBLISHING.md`).
- ClawHub status: the repository is prepared for ClawHub publishing. Publishing needs explicit approval and an authenticated owner (see `CLAW_HUB_PUBLISHING.md`).
- Brand assets: CompleteTech LLC names, logos, seals, and brand assets are reserved; see `BRAND_ASSETS.md`.

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).

```mermaid
flowchart LR
  A[Workflow or change event] --> B[Tools, data, credentials, and actions]
  B --> C[Risk review artifact]
  C --> D[Controls, logs, approvals, and rollback]
  D --> E{Launch blocked?}
  E -->|Yes| F[Blockers and remediation]
  E -->|No| G[Security signoff memo]
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef gate fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  class A,B,C,D source;
  class E gate;
  class F,G output;
```

## What It Does

- Selects the right review artifact by launch event, tool change, data exposure, credential change, retrieval source, external action, incident, or signoff need.
- Drafts risk intakes, permission inventories, secrets checklists, data exposure reviews, prompt-injection test plans, retrieval trust reviews, approval audits, external action reviews, logging reviews, model/provider reviews, retention reviews, dependency reviews, least-privilege checklists, production-readiness checklists, launch blockers, rollback plans, incident plans, escalation procedures, red-team reports, and signoff memos.
- Keeps reviews practical, bounded, auditable, and implementation-focused.
- Helps an agent identify when human approval, client approval, or technical escalation is required.

## Contents

- `SKILL.md` - operating instructions and artifact-selection guide.
- `references/security-catalog.md` - reusable security review artifact templates.
- `references/use-case-decision-table.md` - quick guide for choosing the right artifact.
- `references/security-lifecycle.md` - flow from intake through launch, change review, and post-incident follow-up.
- `references/security-positioning.md` - CompleteTech LLC security language and guardrails.
- `references/template-index.json` - machine-readable artifact metadata for the 20 templates.
- `scripts/render_security_review.py` - deterministic artifact listing and rendering helper.
- `scripts/render_pdf.py` - branded CompleteTech PDF generator (Markdown -> PDF + optional PNG preview).
- `scripts/validate_quality.py` - lint, compile, parse, diagram, and smoke-test checks (see `QUALITY.md`).
- `scripts/validate_package.py` - read-only validation of a full skill checkout.
- `requirements.txt` - Python dependencies for branded PDF rendering.
- `skill-package.json` - package kind, entry points, and network mode.
- `agents/openai.yaml` - Codex display name and default prompt; implicit invocation is intentionally off ([policy note](agents/README.md)).
- `tests/` - tests for the package validator.
- `QUALITY.md`, `CLAW_HUB_PUBLISHING.md`, `BRAND_ASSETS.md` - quality checks, ClawHub publishing status, and brand boundaries.
- `assets/` - images, the diagram source, and rendered examples (see Assets).
- `examples/` - a placeholder folder (`examples/README.md`) reserved for runnable example inputs, overrides, or notes.

## Quick Start

From the repository root, install the packages in `requirements.txt` (this includes the optional PNG packages) and list the templates:

```bash
pip install -r requirements.txt
python3 scripts/render_security_review.py --list
```

Filter the list with `--stage` or `--type`, for example `python3 scripts/render_security_review.py --stage launch --list`.

Render a template with your verified values. This command prints the filled Markdown and writes a PDF to `output/agentic-risk-intake.pdf` by default:

```bash
python3 scripts/render_security_review.py --template agentic-risk-intake \
  --var client_name=Acme \
  --var workflow="support triage agent"
```

If reportlab is not installed, the script prints the Markdown and a skip message instead of a PDF.

- `--no-pdf` prints Markdown only.
- `--markdown-out PATH` saves the Markdown. The file is written only when the PDF step runs, so `--no-pdf` and a missing reportlab both skip it.
- `--out PATH` sets the PDF path.
- `--png PATH` writes a PNG preview of all pages. It needs `pypdfium2` and `pillow`.
- `--watermark TEXT` sets the watermark. The default is `DEMO DRAFT`; `--watermark ""` disables it.
- `--no-cover` drops the cover page.

Unfilled fields stay as placeholders such as `{workflow}`. Rendered artifacts are drafts. Replace placeholders with verified workflow, data, tool, permission, credential, approval, logging, rollback, and incident-response details before use.

## Example

<p align="center">
  <img src="assets/examples/example.png" alt="Security Signoff Memo preview" width="60%">
</p>

Example files: [Markdown](assets/examples/example.md) · [PDF](assets/examples/example.pdf) · [DOCX](assets/examples/example.docx).

**Security signoff memo: Northwind Trading Co. — pilot launch decision**

- Scope, least-privilege permissions, and data classes for the sandbox pilot.
- Risk findings with severity and status (prompt injection mitigated; PII-in-logs open).
- Conditional GO: one finding must close before the acceptance demonstration.
- Not a compliance certification, penetration test, or legal approval.

The committed example uses curated demonstration data for the Northwind Trading Co. support-triage pilot. It is not a real client engagement. The renderer uses the same reportlab branding as the contract skill and can make a similar artifact. The command below writes to `output/`, so it leaves the committed example files unchanged. Add `--var key=value` for each placeholder, such as `client_name`, `workflow` and `date`; without them the output keeps the placeholders.

```bash
python3 scripts/render_security_review.py --template security-signoff-memo \
  --out output/security-signoff-memo.pdf \
  --png output/security-signoff-memo.png \
  --markdown-out output/security-signoff-memo.md \
  --title "Security Signoff Memo" --doc-type "SECURITY REVIEW" \
  --subtitle "Workflow: <b>Support Email Triage Agent (Pilot)</b>" \
  --meta "MEMO NO.=SEC-2026-0090" --meta "DATE=2026-06-17"
```

## Assets

- `assets/logo.png` is the default PDF logo. `assets/logo-dark.png` is a second logo file; no script uses it.
- `assets/examples/` holds the demonstration artifacts and the example preview.
- `assets/social-preview.png` is the repository's live social preview image.
- `assets/PROMPTS.md` records the provenance of the showcase artwork, including `assets/icon.png`.
- `docs/images/banner.png` is the README banner, and `docs/images/card.svg` is the repository card.
- The ClawHub bundle leaves out PNG, PDF, and DOCX files (`.clawhubignore`).
- Brand names, logos, seals, and other brand assets are reserved. See [BRAND_ASSETS.md](BRAND_ASSETS.md).

## Brand Notes

Use a direct, concrete, low-hype tone. Present security review as practical risk reduction for bounded agentic workflow implementation: name the access, verify the evidence, protect human approvals, limit permissions, document logs, define rollback, and make launch blockers explicit. Do not claim formal compliance, certification, legal approval, penetration-test completion, production readiness, or guaranteed security unless verified evidence is provided.

## Runtime Permissions

The renderer runs locally. It reads `references/security-catalog.md` and `references/template-index.json`. It writes only the PDF, PNG and Markdown files at the paths you pass. By default the PDF goes to `output/`, which `scripts/render_security_review.py` creates. Rendering needs no credentials and no external service. Installing packages with pip contacts the configured package index.

The skill tells the agent to gather verified facts and to keep human approval for consequential actions (`SKILL.md`).

## Network Boundary

This skill is local-only. It does not include outbound network helpers, callbacks, or any helper that posts security-review run metadata to an external service. The package metadata declares `network_mode: local`. Package installation and repository checkout may contact their configured package index or Git remote; that is separate from rendering a review.

## Source

- [Skill instructions](SKILL.md)
- [Package contract tests](tests/test_package_contract.py)
- [Quality checks](QUALITY.md)

## License

Code, templates, and documentation are licensed under the MIT License. CompleteTech LLC names, logos, seals, and brand assets are reserved and are not licensed for reuse except to identify this project. See `LICENSE` and `BRAND_ASSETS.md`.

<!-- showcase:credit:start -->
<!-- generated-by: github-showcase-skill v=1.0.0 std=ct-std-v1 -->
<p align="center"><sub>README styled with <a href="https://github.com/CompleteTech-Skills/github-showcase-skill">github-showcase-skill</a> by CompleteTech LLC · <a href="https://github.com/CompleteTech-Skills/github-showcase-skill#quick-start">Get the skill</a></sub></p>
<!-- showcase:credit:end -->

<!-- showcase:footer:start -->
<p align="center">
  <a href="https://www.complete.tech">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png">
      <img src="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png" alt="CompleteTech LLC" width="200">
    </picture>
  </a>
  <br>
  Built by <a href="https://www.complete.tech">CompleteTech LLC</a> · Innovation at Every Integration
</p>
<!-- showcase:footer:end -->
