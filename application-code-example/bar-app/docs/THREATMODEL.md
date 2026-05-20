# Threat Model (STRIDE quickstart)


| Asset               | Threat (STRIDE)                 | Mitigation                                           |
|---------------------|---------------------------------|------------------------------------------------------|
| Service endpoints   | Spoofing / Tampering            | OIDC to cloud, HTTPS only, authn/authz at gateway    |
| Container image     | Tampering / Repudiation         | CI-only builds, signed images (Sigstore), provenance |
| Secrets             | Information Disclosure          | Use GCP Secret Manager via OIDC                      |
| Supply chain        | Tampering                       | Pre-commit (ruff/black/bandit), dependency scanning  |
| Availability        | DoS                             | Autoscaling at platform, rate limits if needed       |


**Notes:** expand with data flows, trust boundaries, and abuse cases as service grows.
