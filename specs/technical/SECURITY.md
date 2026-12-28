# Security and Non-Functional Requirements

## 1. Authentication
- Admin: 6-digit authenticator code, each accepted once. Session length from `ADMIN_SESSION_MINUTES`.
- Visitors: no accounts. Demos that call a model need an access code unless `DEMO_GATE=open`.
- 3 wrong codes block the IP and browser session for 5 minutes.

## 2. Roles and permissions
| Role | Can |
|------|-----|
| visitor | read every page |
| visitor with access code | run live demos, within budgets |
| admin | manage codes, pause demos, view usage |

## 3. Input and output safety
- Validate visitor input at the page boundary, and cap its length.
- Text from visitors or sources is escaped before it is placed in HTML.
- Source passages are data. The prompt tells the model to ignore instructions inside passages or
  questions that conflict with its rules (AC-GUIDE-5.3).
- Limits on calls per IP, daily tokens and daily cost apply to every model call.

## 4. Data protection
- Secrets come only from environment variables. Access codes are stored as hashes.
- Never log visitor text, codes or keys.
- The guide may be used by minors: BR-GUIDE-5 applies to every change.

## 5. Dependencies and licences
- Python dependencies are pinned in `requirements.txt`.
- Data source terms, checked 2026-12-28:

| Source | Terms | What we must do |
|--------|-------|-----------------|
| BLS Occupational Outlook Handbook | Public domain, except photographs | Cite BLS. Use text and figures only, no photos |
| O*NET 31.1 database | CC BY 4.0 | Credit O*NET and USDOL/ETA, link the licence, state our changes |
| NCES CIP 2020 and CIP-SOC crosswalk | US government work; confirm on the download page during the build | Cite NCES |

- The CIP-SOC crosswalk is based on matching descriptions, not on what graduates actually do. The page
  says "related majors", never "majors that lead to".

## 6. Non-functional requirements
Targets for NFR-1 to NFR-5 are proposals until the first measured run. Results are published either way (BR-GUIDE-9).

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-1 | Right passage among the 8 used | ≥ 90% of answerable test questions |
| NFR-2 | Cited statements supported by their citation | ≥ 95% |
| NFR-3 | Correct declines / wrong declines | ≥ 90% of unanswerable / ≤ 10% of answerable questions |
| NFR-4 | Time to full answer | half within 6 s, 95% within 12 s |
| NFR-5 | Cost per answer | average ≤ $0.04 |
| NFR-6 | Hosting | whole site stays under $20 a month; guide adds ≤ 400 MB memory |
| NFR-7 | Accessibility | WCAG 2.2 AA for guide screens |
