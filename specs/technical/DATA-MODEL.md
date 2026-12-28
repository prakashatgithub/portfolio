# Data Model

> Entities, relationships and the rules for changing them. The guide's data is a read-only snapshot
> *(CHG-0001, proposed)*. Access codes are stored by `core/access_codes.py`.

## 1. Entities

### Snapshot
| Field | Type | Rules |
|-------|------|-------|
| id | text | PK, build date `YYYY-MM-DD` |
| schema_version | int | the app refuses a version it doesn't know |
| embedding_model | text | must match the model the app loads |

### Source
| Field | Type | Rules |
|-------|------|-------|
| id | text | PK: `ooh`, `onet`, `cip`, `cip_soc` |
| name, publisher | text | required, shown in citations |
| edition | text | required, e.g. O*NET version number |
| url | text | required |
| license, credit | text | required, wording the source asks for (AC-GUIDE-4.2) |
| retrieved_on | date | required |
| sha256 | text | checksum of the downloaded file |

### Career
| Field | Type | Rules |
|-------|------|-------|
| id | text | PK, slug of the OOH profile |
| title | text | required |
| soc_codes | text list | one or more 2018 SOC codes |
| summary | text | required |
| median_pay_usd | int | null when not published |
| pay_note | text | published wording when pay is capped or hourly |
| pay_year | int | required when pay is present (BR-GUIDE-7) |
| typical_education | enum | education ladder in §3 |
| growth_pct, growth_period | number, text | null when not published |
| url | text | link to the OOH page |

### Major
| Field | Type | Rules |
|-------|------|-------|
| cip_code | text | PK, 6-digit 2020 CIP. Series that aren't college majors are left out (basic skills, leisure, high school diplomas, medical residencies) |
| title, definition | text | required |

### CareerMajor
| Field | Type | Rules |
|-------|------|-------|
| career_id | text | FK → Career, PK part |
| cip_code | text | FK → Major, PK part |

### InterestRating
| Field | Type | Rules |
|-------|------|-------|
| career_id | text | FK → Career, PK part |
| interest_area | enum | six values in BR-GUIDE-6, PK part |
| rating | number | 1 to 7, O*NET occupational interest scale; mean over the career's SOC codes |

### Passage
| Field | Type | Rules |
|-------|------|-------|
| id | text | PK, stable: source, subject and section |
| source_id | text | FK → Source |
| career_id / cip_code | text | exactly one is set |
| section | text | e.g. `how-to-become-one`, `pay` |
| text | text | wording as published, 40 to 300 words; shorter only when the whole section is |
| url | text | required |
| embedding | blob | 384 float32 values |

Answer, Citation and Decline exist only in memory during a visit (BR-GUIDE-5).

## 2. Relationships
```
Source 1 ──< Passage >── 1 Career or Major
Career >──< Major        (CareerMajor)
Career 1 ──< InterestRating (0 or 6)
```

## 3. Constraints
- Education ladder, lowest first: no formal credential, high school diploma, some college,
  postsecondary certificate, associate's, bachelor's, master's, doctoral or professional (AC-GUIDE-2.2).
- A career with no interest ratings is left out of matches but can still be asked about.
- The build fails if a source yields no rows, a required field is empty or a foreign key is broken.
  It reports how many careers lack ratings or majors.

## 4. Change rules
- The snapshot is replaced as a whole, never edited in place.
- A field change bumps `schema_version` and ships with a rebuilt snapshot in the same change.

## 5. Data retention and privacy
- The snapshot holds no personal data.
- Questions stay in the visitor's session memory and are gone when it ends. They are sent to the
  Anthropic API to be answered, and the page says so.
