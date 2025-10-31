# Project Decisions

This document records all user answers to pre-implementation questions.

## User Answers (received October 14, 2025)

**1. Dataset / demo files:**
- Answer: C - mixed (both text/CSV and small images)

**2. Metadata persistence choice:**
- Answer: A - CSV (with future option B - SQLite noted for future implementation)

**3. Key persistence & protection:**
- Answer: A - Files under /keys/ (local, unencrypted) — simplest for demo
- Note: User would like option C (local KMS simulation) in future

**4. Frontend complexity:**
- Answer: B - No (minimal HTML/CSS/JS, no React)

**5. TLS for UI:**
- Answer: Agent decision - Plain HTTP on localhost (sufficient for local demo)
- Rationale: Simpler setup for local development; HTTPS can be added later if needed

**6. Repo access / delivery format:**
- Answer: C - Build in current workspace directory

**7. Demo & documentation expectations:**
- Answer: README.md required
- Other deliverables (run_demo.sh, docker-compose.yml, demo_video, final_report.pdf) are optional
- Note: run_demo.sh and docker-compose.yml will be included as they are core to project functionality

**8. CI / Tests:**
- Answer: A - Yes (unit tests + GitHub Actions workflow)

---

## Implementation Notes

All decisions above will guide the implementation. Future enhancements (SQLite metadata, KMS for keys, HTTPS) are noted but not required for initial delivery.



