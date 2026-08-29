# Security

The subject matter is attacks on ML, so the platform itself is built to treat course content as
**data, never instructions**.

## Threat model & mitigations
- **Prompt injection from course documents** — ingested notebook/PDF text is retrieved as context
  and never treated as system instructions. The offline tutor composes from evidence and cannot be
  "instructed" by document content. LLM providers receive strict grounding instructions.
- **Malicious notebook code / unrestricted shell execution** — notebook code is **never executed**
  during ingestion or viewing. Sensitive commands (`kubectl`, `docker`, `helm`, `rm`, network calls)
  are statically flagged for display only. Real execution would require an explicit, sandboxed,
  future feature.
- **Secret exposure / provider keys** — secrets live only in the API service environment, never in
  the web app or the repo. `.gitignore` excludes `.env`. `.env.example` documents variables with no
  values. Nothing logs secret values.
- **SSRF** — provider base URLs are configured by the operator (env), not user input. `NIM_BASE_URL`
  is operator-controlled.
- **XSS / unsafe Markdown** — tutor/answer content is rendered as plain text (React escapes by
  default); we do not `dangerouslySetInnerHTML` untrusted content.
- **Path traversal / arbitrary file upload** — ingestion only reads within `course-materials`;
  experiment import accepts pasted JSON/CSV text, not filesystem paths.
- **API abuse / cost** — every provider call is traced; the cost dashboard and a monthly token
  budget setting support governance. Offline defaults mean no accidental spend.
- **Sensitive telemetry** — `ProviderTrace` records token/latency metadata, not prompt content by
  default.

## Recommended hardening for production
Add authentication/authorization in front of the API (the demo uses a simple `X-Learner` header),
enable rate limiting, run the DB with least-privilege credentials, and pin/scan dependencies
(`pip-audit`, `npm audit`). See [ROADMAP](ROADMAP.md).
