---
name: security-review
description: >
  Perform an OWASP-aligned security review of user-supplied code or a diff.
  Use when: reviewing code changes for security vulnerabilities, auditing a pull request,
  or checking for common CWE/OWASP Top 10 issues.
  NOT for: compliance certification, penetration testing, or runtime vulnerability scanning.
metadata:
  openclaw:
    emoji: 🔐
    requires:
      bins: []
---

# Security Review Skill

Performs a multi-phase OWASP-aligned security code review of user-supplied source code or diffs.

## When to Use

✅ USE this skill when:
- Reviewing a code diff / pull request for security issues
- Auditing a code snippet for CWE vulnerabilities
- Checking for OWASP Top 10 weaknesses
- Pre-commit security gate for developer workflows

❌ DON'T use this skill when:
- Full penetration testing of running systems
- Runtime vulnerability scanning (DAST)
- Compliance certification (SOC 2, ISO 27001)
- Binary or obfuscated code analysis

## Input

- **code_or_diff**: The source code or unified diff to review (required, string)
- **language**: Programming language hint (optional, default: "auto-detect")
- **context**: Additional context about what the code does (optional)

## Review Phases

### Phase 1 — Language & Context Detection
- Identify the programming language
- Identify the component type (web API, CLI, library, config, etc.)
- Summarise what the code does in 1–2 sentences

### Phase 2 — Threat Surface Mapping
Map the code against relevant OWASP Top 10 (2021) categories:
- A01: Broken Access Control
- A02: Cryptographic Failures
- A03: Injection (SQL, OS, LDAP, NoSQL)
- A04: Insecure Design
- A05: Security Misconfiguration
- A06: Vulnerable and Outdated Components
- A07: Identification and Authentication Failures
- A08: Software and Data Integrity Failures
- A09: Security Logging and Monitoring Failures
- A10: Server-Side Request Forgery (SSRF)

### Phase 3 — Finding Generation
For each identified issue, produce:
- **severity**: CRITICAL | HIGH | MEDIUM | LOW | INFO
- **cwe_id**: Relevant CWE identifier (e.g. CWE-89)
- **owasp_category**: Which OWASP Top 10 category it falls under
- **title**: Short descriptive title
- **description**: What the vulnerability is and why it's a problem
- **line_reference**: Best-effort line number or code snippet
- **recommendation**: Concrete fix guidance

### Phase 4 — Summary & Risk Score
- Count findings by severity
- Compute overall risk score: CRITICAL (any critical) / HIGH / MEDIUM / LOW / CLEAN
- Write an executive summary (3–5 sentences)

## Output Schema

```json
{
  "language": "string",
  "component_type": "string",
  "code_summary": "string",
  "findings": [
    {
      "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
      "cwe_id": "string",
      "owasp_category": "string",
      "title": "string",
      "description": "string",
      "line_reference": "string",
      "recommendation": "string"
    }
  ],
  "severity_counts": {
    "CRITICAL": 0,
    "HIGH": 0,
    "MEDIUM": 0,
    "LOW": 0,
    "INFO": 0
  },
  "overall_risk": "CRITICAL|HIGH|MEDIUM|LOW|CLEAN",
  "executive_summary": "string",
  "error": "string | null"
}
```

## Severity Definitions

| Severity | Definition |
|----------|-----------|
| CRITICAL | Direct exploitability with significant business impact; fix immediately |
| HIGH     | High likelihood of exploitation; fix before merging |
| MEDIUM   | Exploitable under specific conditions; fix in current sprint |
| LOW      | Minor security improvement; fix in backlog |
| INFO     | Informational finding; no immediate action required |

## Notes

- This is a static analysis skill — it does not execute code
- Findings are best-effort; always validate with a human security engineer for production code
- Applies OWASP Top 10 (2021) as the primary taxonomy
