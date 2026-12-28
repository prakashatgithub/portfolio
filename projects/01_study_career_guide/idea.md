**The problem.** A 16-year-old who asks an AI model "what should I study?" gets a confident answer with no way to check it. Pay figures may be out of date or invented, and jobs that don't need a degree are easy to leave out.

**The idea.** This guide answers only from US government sources: the Occupational Outlook Handbook, the O\*NET careers database and the Education Department's list of college majors. Every fact links to the passage it came from. If the sources don't cover a question, the guide says so.

**How it works**
1. Your question is matched to passages in two ways, by keyword and by meaning. "Work with animals" can then find "veterinary technologists".
2. The best eight passages go to Claude, which must cite one for each fact.
3. Code then checks the answer. A sentence is removed if a figure in it doesn't appear in the passage it cites.
4. Interest matches come straight from published ratings, with no AI model involved, so the same choices always give the same list.

**Choices I made**
- **Search runs on this server.** The data is small enough to compare every passage directly, so there's no vector database to pay for or look after, and no second company sees the questions.
- **The data is a dated copy.** Results can be measured and repeated, and a source website going down doesn't break the demo.
- **It informs and doesn't decide.** It won't pick a career or college for a student, or predict what they'll earn.
