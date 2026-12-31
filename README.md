<p align="center">
  <img src="assets/banner.svg" alt="Persona Voice & Brand Studio Banner" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-ec4899?style=flat-square" alt="Version 2.0.0" />
  <img src="https://img.shields.io/badge/tier-audit--studio-f472b6?style=flat-square" alt="Audit Studio" />
  <img src="https://img.shields.io/badge/license-MIT-10b981?style=flat-square" alt="MIT License" />
</p>

# Persona

**Strip AI-tell fluff out of prose, verify ATS resumes, and keep SVG marks clean.**

If an LLM rewrites your email or README and quietly drops a number, swaps a URL, or slips in *"pivotal, seamless, robust"* — **Persona** catches it. It also validates single-column ATS resume hygiene, STAR interview stories, and geometric SVG logos (`viewBox`, outlined paths, zero embedded rasters).

## Quickstart

```bash
git clone https://github.com/Ottailo/Persona.git
cd Persona
python setup/install.py --check
python setup/install.py core
```

## Deterministic Gates (`persona.py`)

* `humanize-lint` / `voice-score`: Flags AI-tell phrases, flat sentence cadence, and corporate buzzwords.
* `fidelity-check`: Verifies rewrites never drop or mutate numbers, URLs, or inline code tokens.
* `ats-check` / `star-lint`: Audits ATS single-column resume structure, keyword alignment, and STAR story completeness.
* `svg-check`: Validates `viewBox`, outlined paths, color discipline, and zero raster `<image>` embeds in SVGs.

## Works Anywhere

Runs on stdlib Python — clone into `~/Downloads/Persona` or any content/brand repo and run immediately.

## Tests

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```
