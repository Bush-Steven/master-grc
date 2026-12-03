# Security gates before production

- Authenticate every protected API request.
- Authorize each action against organization membership and role.
- Enforce tenant isolation in application queries and PostgreSQL RLS.
- Keep evidence buckets private and issue short-lived signed URLs.
- Validate upload size, MIME type and file signature; scan files for malware.
- Use append-only audit events for security-sensitive changes.
- Store secrets in a managed secret store, never in source control.
- Configure HTTPS, restrictive CORS, rate limiting and secure headers.
- Back up data, encrypt backups and test restoration.
- Run automated tests for cross-tenant access denial.
- Complete an independent security review before onboarding paying customers.
