# Glossary

Domain terms used across specs and code. Code uses these names verbatim (class names,
file names, fields). Add a term before using it in a spec.

## Site

| Term        | Definition                                                                   | Code name     | Not to be confused with |
|-------------|------------------------------------------------------------------------------|---------------|-------------------------|
| Visitor     | Anyone viewing the portfolio site.                                           | n/a           | Student                 |
| Admin       | Prakash, signed in to the admin console.                                     | `admin`       |                         |
| Access code | A code the admin gives a visitor to unlock the live demos.                   | `AccessCode`  |                         |
| Project     | One AI project with its own page: video, idea, numbers and demo.             | `Project`     |                         |
| Demo        | The part of a project page a visitor can try.                                | `render_demo` |                         |

## Study and career guide (GUIDE)

| Term          | Definition                                                                              | Code name      | Not to be confused with |
|---------------|-----------------------------------------------------------------------------------------|----------------|-------------------------|
| Student       | The person the guide is written for: a US high schooler. A visitor plays this role.     | n/a            | Visitor                 |
| Career        | An occupation described in the published sources.                                       | `Career`       | Job opening             |
| Major         | A college field of study.                                                               | `Major`        | Career                  |
| Interest area | One of six kinds of work a student may enjoy (see BR-GUIDE-6).                          | `InterestArea` | School subject          |
| Source        | A US government publication or data set the guide draws on.                             | `Source`       | Passage                 |
| Passage       | A short piece of one source, about one career or major.                                 | `Passage`      | Source                  |
| Citation      | The link between a statement in an answer and the passage that supports it.             | `Citation`     | Source                  |
| Answer        | The guide's reply to a question, with its citations.                                    | `Answer`       | Decline                 |
| Decline       | A reply that says the guide can't answer, and why. It makes no factual claim.           | `Decline`      | Error                   |
| Snapshot      | The dated copy of all sources that the guide currently uses.                            | `Snapshot`     |                         |
| Test set      | The fixed list of questions, with expected results, used to measure the guide.          | `test set`     | Automated tests         |
