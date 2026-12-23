# Security Validation & Remediation Report

This report documents the intentional vulnerabilities introduced on the `demo/vulnerable` branch (`0c1d7b8`) to validate the CI/CD security gates, alongside the hardened implementation maintained on `main`.

## Vulnerability & Control Matrix

| # | Vulnerability (in `demo/vulnerable`) | Risk / CWE | Detecting Tool(s) | Hardened Fix (in `main`) |
| :- | :--- | :--- | :--- | :--- |
| 1 | **SQL Injection** — f-string SQL query in `app/demo_vuln.py` (`f"SELECT * FROM n WHERE t={q}"`) | Critical — CWE-89 | Bandit (`B608`), Semgrep | Parameterized SQLite queries (`?` placeholders) in `app/main.py`, covered by `test_sqli_payload_is_neutralized` |
| 2 | **Command Injection** — `subprocess.call(x, shell=True)` in `app/demo_vuln.py` | Critical — CWE-78 | Bandit (`B602`), Semgrep | Removed shell execution entirely; avoid `shell=True` and pass explicit argument lists when subprocesses are required |
| 3 | **Hardcoded Secret** — fake `API_KEY` string (`demo-not-real-key-9f8e7d6c5b4a3210`) in `app/demo_vuln.py` | High — CWE-798 | Gitleaks (`generic-api-key`) | Read `SECRET_KEY` from environment variables with `secrets.token_hex(32)` runtime fallback; never commit secrets |
| 4 | **Vulnerable Dependency** — pinned outdated `requests==2.19.1` in `requirements.txt` | High — CWE-1104 / CVEs | Trivy FS | Removed unused vulnerable package and enabled weekly Dependabot updates (`.github/dependabot.yml`) |
| 5 | **Container Running as Root** — commented out `# USER appuser` in `Dockerfile` | High — CWE-250 | Hadolint (`DL3002`), Trivy Config (`DS002`) | Dedicated unprivileged user `appuser` (`uid=999`), verified with `docker exec <container> id` |

## Additional Defense-in-Depth Controls on `main`

- **HTTP Security Headers:** Enforced via Flask `after_request` hook (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`, `Permissions-Policy`) and verified by `test_security_headers`.
- **Container Attack-Surface Reduction:** Multi-stage `Dockerfile` (`builder` → `python:3.12-slim`), `--no-cache-dir`, `.dockerignore` excluding `.git`, tests, and docs, plus `HEALTHCHECK`.
- **Supply Chain Visibility:** CycloneDX SBOM (`sbom-cyclonedx.json`) generated and archived on every build for downstream auditing.
- **Dynamic Verification:** OWASP ZAP baseline scan run against the live containerized API exported from the build job (`zap-dast-report` artifact).
- **CI Least Privilege:** Workflow scoped to `permissions: contents: read`.

## Pipeline Troubleshooting Log

| Issue Encountered | Root Cause | Resolution |
| :--- | :--- | :--- |
| `Unable to resolve action aquasecurity/trivy-action@0.28.0` | Missing/invalid release tag format | Updated all 4 steps to `aquasecurity/trivy-action@v0.36.0` |
| `Gitleaks: fatal: ambiguous argument 'ea114e0...^..6a31028...'` | First push included the root commit, which has no parent for `^` range syntax | Confirmed zero leaks in partial scan; subsequent pushes have a valid parent commit and pass |
| `Node.js 20 is deprecated` warnings | Older pinned action major versions | Tracked via Dependabot PRs (`checkout`, `setup-python`, `upload-artifact`, `download-artifact`, `hadolint-action`) |

## Next Steps / Potential Enhancements

- Pin GitHub Actions to immutable commit SHAs instead of mutable version tags.
- Add container image signing and provenance verification with **Cosign** (Sigstore).
- Enable GitHub branch protection rules requiring all 5 status checks to pass before merging to `main`.
- Export SARIF reports directly to the GitHub **Security → Code scanning** tab.
