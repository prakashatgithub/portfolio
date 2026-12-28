# Frontend Specifics

## 1. Stack
| Concern | Choice |
|---------|--------|
| Framework | Streamlit 1.68 |
| Routing | Streamlit pages; project URL is the manifest `slug` |
| Styling | shared theme and helpers in `core/ui.py`; no per-project themes |
| UI tests | Streamlit AppTest |

## 2. Structure
The shell renders each project page in four steps: video, idea, numbers, demo. A project supplies the
content and `render_demo(ctx)`.

## 3. Screens
| Route | Screen | Stories |
|-------|--------|---------|
| `/study-career-guide` | Project page: numbers, failures, how it was built | US-GUIDE-6 |
| same, demo tab "Ask" | Question, answer, citations | US-GUIDE-1, 4, 5 |
| same, demo tab "Start from interests" | Choices, matches | US-GUIDE-2 |
| same, career detail | Facts, related majors, route in | US-GUIDE-3 |

## 4. UI conventions
- Every data screen handles loading, empty, error and success.
- Citations are numbered in the text and open to show the passage.
- A decline looks different from an answer and from an error.
- Offer three example questions so a visitor can start with one click.
- Language is plain and suits a 14-year-old.

## 5. Accessibility and performance
- NFR-7 applies. Meaning is never carried by colour alone.
- Other pages must not slow down because of a project: heavy imports go inside functions.
