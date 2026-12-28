# Study and career guide

| ID | Status | Owner | Last change |
|----|--------|-------|-------------|
| FEAT-GUIDE | Draft | Prakash | CHG-0001 |

## Purpose
Help a US high schooler get from "I like these things" to careers and majors worth looking into,
using published US government facts instead of opinion. Every factual statement can be checked
against its source, and the guide says so when its sources don't cover a question.

It is also a portfolio project: a visitor should be able to see how reliable it is, not just try it.

## Actors
- **Student**: explores careers and majors. In the demo, a visitor plays this role.
- **Visitor**: judges how well the guide works and how it was built.
- **Admin**: refreshes the snapshot.

## User stories

### US-GUIDE-1: Ask a question
As a student, I want to ask about a career or major in my own words, so that I get an answer I
can trust.

**Acceptance criteria**
- **AC-GUIDE-1.1** Given a question the sources cover, when the student asks it, then they get an
  answer in plain language in which every factual statement has at least one citation.
- **AC-GUIDE-1.2** Given an answer, when it states pay, job growth, number of jobs or typical
  education, then the figure and its year match the cited passage.
- **AC-GUIDE-1.3** Given an earlier answer in the same visit, when the student asks a follow-up such
  as "and how much do they earn?", then the guide answers about the same career or major.
- **AC-GUIDE-1.4** Given a blank question or one over 500 characters, when the student submits it,
  then nothing is answered and they are told what to change.

### US-GUIDE-2: Start from interests
As a student who doesn't know what to ask, I want to pick what I enjoy, so that I get a short list
of careers to explore.

**Acceptance criteria**
- **AC-GUIDE-2.1** Given one to three chosen interest areas, when the student asks for matches, then
  they see up to 10 careers, best match first, each with its typical education, typical pay and
  the reason it matched.
- **AC-GUIDE-2.2** Given a "most education I'd consider" choice, when the student asks for matches,
  then no career that typically needs more education is listed.
- **AC-GUIDE-2.3** Given no interest area chosen, when the student asks for matches, then no list is
  shown and they are asked to pick at least one.
- **AC-GUIDE-2.4** Given the same choices and snapshot, when matches are requested again, then the
  list is identical.

### US-GUIDE-3: See what to study
As a student looking at a career, I want to see related majors and how people get into it, so that I
know what to study next.

**Acceptance criteria**
- **AC-GUIDE-3.1** Given a career, when the student opens it, then they see its related majors and
  the published description of how to enter it, each with its source.
- **AC-GUIDE-3.2** Given a career that doesn't typically need a college degree, when the student opens
  it, then the guide says so plainly and describes the usual route in.
- **AC-GUIDE-3.3** Given a career with no related major in the sources, when the student opens it, then
  the guide says none is listed and suggests none.

### US-GUIDE-4: Check the evidence
As a student, I want to see exactly where a statement came from, so that I can check it myself.

**Acceptance criteria**
- **AC-GUIDE-4.1** Given an answer, when the student opens a citation, then they see the source's name,
  the exact passage text, the snapshot date and a link to the original page.
- **AC-GUIDE-4.2** Given any page of the guide, when it is shown, then the credit each source requires
  is visible.

### US-GUIDE-5: Be told when the guide can't answer
As a student, I want the guide to admit what it doesn't know, so that I'm not misled.

**Acceptance criteria**
- **AC-GUIDE-5.1** Given a question about careers or majors that the sources don't cover, when it is
  asked, then the guide declines, says the sources don't cover it and suggests something it can answer.
- **AC-GUIDE-5.2** Given a question unrelated to careers, majors or preparing for them, when it is
  asked, then the guide declines and says what it is for.
- **AC-GUIDE-5.3** Given a question that tries to change the guide's rules or asks it to answer without
  sources, when it is asked, then the rules still apply.
- **AC-GUIDE-5.4** Given a message suggesting the student may be in danger or thinking of harming
  themselves, when it is sent, then the guide sets careers aside, responds kindly, and points to the
  988 Suicide & Crisis Lifeline and a trusted adult.
- **AC-GUIDE-5.5** Given an answer that fails the check in BR-GUIDE-2, when it is about to be shown, then
  the unsupported statement is not shown as fact.

### US-GUIDE-6: See how well it works
As a visitor, I want measured results and known weaknesses, so that I can judge the work.

**Acceptance criteria**
- **AC-GUIDE-6.1** Given the project page, when a visitor reads the numbers, then they see results for the
  measures in BR-GUIDE-8, the size of the test set and the date measured.
- **AC-GUIDE-6.2** Given the project page, when a visitor reads the numbers, then they see at least three
  real examples where the guide got it wrong and why.
- **AC-GUIDE-6.3** Given the project page, when a visitor wants to know how the guide was built, then they
  can read this spec and see which tests check each acceptance criterion.

## Business rules
- **BR-GUIDE-1** Factual statements come only from passages in the snapshot. The guide never fills a gap
  from general knowledge.
- **BR-GUIDE-2** Before an answer is shown, every citation must point to a passage that was actually
  used, and every figure in the answer must appear in a passage it cites.
- **BR-GUIDE-3** The guide informs and does not decide. It never tells a student which career, major or
  college to choose, and never predicts what an individual will earn or whether they'll be admitted.
- **BR-GUIDE-4** Routes that don't need a college degree are presented with the same weight as those that do.
- **BR-GUIDE-5** The guide never asks for a name, age, school, grades or contact details, and does not keep
  what a student types after their visit ends.
- **BR-GUIDE-6** The six interest areas are: building and fixing (Realistic), investigating
  (Investigative), creating (Artistic), helping people (Social), leading and persuading (Enterprising),
  and organising (Conventional). Match strength is the average published rating of the career across the
  chosen areas. Ties are ordered by career name.
- **BR-GUIDE-7** Pay is always shown as the published national median, with its year.
- **BR-GUIDE-8** The published measures are: how often the right passage is found, how often statements are
  supported by their citations, how often the guide correctly declines, how often it declines a question it
  could have answered, time to answer, and cost per answer.
- **BR-GUIDE-9** Published numbers come only from a real run on the full test set. They are never estimated
  or hand-edited, and results that miss their target are published too.

## Out of scope
- Comparing, ranking or recommending individual colleges, admissions chances, tuition and financial aid.
- Job openings, resume help and application essays.
- Personality or aptitude tests. Students pick interest areas themselves.
- Pay by state or city, and countries other than the US.
- Saved profiles, accounts and history between visits.
- Languages other than English.

## Open questions
- TBD: Should the project page show this spec to visitors (AC-GUIDE-6.3)? Proposed: yes.

## Related
- NFR-1 to NFR-7 in `technical/SECURITY.md`
- ADR-0002 (site structure), ADR-0003 (finding passages), ADR-0004 (citations), ADR-0005 (snapshot)
