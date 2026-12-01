# Security and privacy notes

| Area | What is implemented |
|---|---|
| Authentication | bcrypt password hashes, short-lived JWT access tokens, same error for unknown email and wrong password |
| Authorisation | Every record has an owner. Services return 404 for other users' records. Admins can manage accounts but cannot read recruiters' candidate data. RAG retrieval is filtered by owner (and optionally job) |
| Uploads | Extension, size, and content checks (PDF magic bytes; DOCX must be a zip containing `word/document.xml`); random UUID filenames; files kept outside any served directory with mode 600; downloads only through an authorised endpoint; per-file error handling; duplicates detected by SHA-256 |
| Secrets | `GEMINI_API_KEY`, `JWT_SECRET`, `DATABASE_URL` come from environment variables; `.env` is git-ignored; the key is sent in a header from the backend only and never returned to the browser |
| Data minimisation | Candidate lists exclude email and phone; the AI and ML receive sanitized text only; audit logs hold ids and actions, not personal data |
| Deletion | `DELETE /candidates/{id}` removes database rows (cascade), stored files and FAISS vectors |
| Prompt injection | Documents are placed in delimited untrusted-data blocks; delimiter characters are stripped; fixed system rules forbid following document instructions; suspicious phrases are flagged to the recruiter; scores never depend on the LLM; AI output must validate against a schema and every quoted claim is checked against the resume text |
| Human oversight | Pipeline stages change only through an authenticated recruiter action; AI output is labelled advisory |

## Not covered (add before production use)
HTTPS and secure headers at the proxy, rate limiting and lockout, refresh tokens or httpOnly cookies, malware scanning of uploads, encryption at rest, a retention policy, and a legal review of candidate-data processing for your jurisdiction.
