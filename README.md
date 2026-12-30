# Persona

Deterministic voice linting, ATS resume checking, STAR story validation, and SVG mark verification CLI.

## What It Does

* `humanize-lint`: Detects AI clichés, chatbot openers/closers, `-ing` riders, stacked hedges, repeated openings, em-dashes, staged fluff, and engagement bait in drafts.
* `fidelity-check`: Verifies humanizer rewrites preserved numbers, URLs, and inline code from the original draft.
* `voice-score`: Measures sentence-length burstiness, active-voice ratio, banned-phrase density, and concrete facts.
* `ats-check`: Audits resumes for standard ATS section headers, parser-hostile tables/symbols, bullet quantification, and job-description keyword coverage.
* `star-lint`: Validates interview and case-study stories for Situation/Task/Action/Result balance, evidence, and ownership language.
* `svg-check`: Validates brand SVG marks for XML integrity, `viewBox` attributes, and clean geometry without embedded text or raster tags.

## Usage

```bash
python persona.py humanize-lint --file ./draft.txt
python persona.py voice-score --file ./post.md
python persona.py ats-check --file ./resume.md --jd ./job.txt
python persona.py star-lint --file ./story.md
python persona.py svg-check --file ./logo.svg
```

## Tests

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```
