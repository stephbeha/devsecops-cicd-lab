# Security Policy

## Scope

This repository is an educational **DevSecOps CI/CD lab** containing a sample Flask REST API (`main` branch) and an intentionally vulnerable demonstration branch (`demo/vulnerable`).

> Do **not** deploy the `demo/vulnerable` branch to any environment. It exists solely to verify that CI/CD security gates fail closed on known vulnerability classes.

## Reporting a Vulnerability

If you discover a security issue in the hardened `main` branch or workflow configuration:

1. Do not open a public issue containing exploit details for real credentials or infrastructure.
2. Report it privately via GitHub **Security → Advisories → Report a vulnerability** (or contact the repository owner directly).
3. Include a concise description, reproduction steps, and potential impact.

## Automated Security Controls

- Weekly dependency updates via **Dependabot** (`pip`, `docker`, `github-actions`).
- Automated secret scanning, SAST, SCA, IaC, container image scanning, SBOM generation, and DAST on every push and pull request.
