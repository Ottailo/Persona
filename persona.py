#!/usr/bin/env python3
"""Persona: Deterministic humanizer linter, ATS CV scorer, and SVG validator."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

AI_CLICHES = (
    "delve",
    "leverage",
    "leveraging",
    "leveraged",
    "robust",
    "seamless",
    "seamlessly",
    "crucial",
    "pivotal",
    "showcase",
    "showcasing",
    "underscore",
    "tapestry",
    "testament",
    "landscape",
    "additionally",
    "utilize",
    "utilizing",
    "utilized",
    "meticulous",
    "intricate",
    "cutting-edge",
    "state-of-the-art",
    "game-changer",
    "synergy",
    "spearhead",
    "spearheaded",
    "passionate",
    "seasoned",
    "results-driven",
    "detail-oriented",
    "elevate",
    "unlock",
    "fostering",
    "highlighting",
    "comprehensive",
    "realm",
    "streamline",
    "empower",
    "harness",
    "vibrant",
    "enhance",
    "groundbreaking",
    "world-class",
    "best-in-class",
    "renowned",
    "stunning",
    "breathtaking",
    "moreover",
    "furthermore",
)

FLUFF_PHRASES = (
    "let's dive in",
    "here's what you need to know",
    "here's the thing",
    "at its core",
    "let that sink in",
    "in today's fast-paced world",
    "it is important to note",
    "to be clear, i'm not saying",
)

ENGAGEMENT_BAIT = (
    r"\bthoughts\?",
    r"\bagree\?",
    r"\bwhat do you think\?",
)

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "will", "have", "has", "had", "not", "but", "you", "your", "our", "all",
    "can", "into", "about", "more", "than", "such", "their", "they", "who",
    "what", "when", "where", "which", "while", "also", "other", "using",
    "experience", "years", "work", "working", "team", "teams", "role", "ability",
    "strong", "good", "skills", "build", "building", "system", "systems",
    "seeking", "looking", "hiring", "required", "preferred", "candidate",
    "position", "responsibilities", "requirements", "engineer", "backend",
}


def _strip_code_and_urls(text: str) -> str:
    cleaned = re.sub(r"```[\s\S]*?```", " ", text)
    cleaned = re.sub(r"`[^`\n]+`", " ", cleaned)
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    return cleaned


def lint_humanize(text: str, max_chars: int | None = None) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []

    def add(level: str, code: str, message: str, line: int | None = None) -> None:
        item: dict[str, Any] = {"level": level, "code": code, "message": message}
        if line is not None:
            item["line"] = line
        findings.append(item)

    if max_chars is not None and len(text) > max_chars:
        add("FAIL", "max-chars", f"Text length {len(text)} exceeds max_chars={max_chars}.")

    prose = _strip_code_and_urls(text)
    for lineno, raw_line in enumerate(prose.splitlines(), start=1):
        if "\u2014" in raw_line or " \u2013 " in raw_line or " -- " in raw_line:
            add("FAIL", "em-dash", "Em-dash/en-dash detected; use period, comma, or colon.", line=lineno)

        for word in AI_CLICHES:
            if re.search(rf"(?i)\b{re.escape(word)}\b", raw_line):
                add("FAIL", "ai-cliche", f"AI cliché word '{word}' detected.", line=lineno)

        for phrase in FLUFF_PHRASES:
            if phrase in raw_line.lower():
                add("FAIL", "fluff-staging", f"Staged fluff phrase '{phrase}' detected.", line=lineno)

        if re.search(r"(?i)\bnot just\b.{1,60}\bbut\b|\bit's not\b.{1,40}\bit's\b|\bisn't just about\b", raw_line):
            add("WARN", "not-x-but-y", "Contrast framing ('Not X, but Y') detected; state the point directly.", line=lineno)

        if re.search(r"(?i)^(?:great question|certainly|of course|sure,|absolutely!)|(?:i hope this helps|let me know if|would you like me to|feel free to|happy to help)", raw_line.strip()):
            add("FAIL", "chatbot-tell", "Chatbot opener/closer detected.", line=lineno)

        if re.search(r"(?i),\s*(?:highlighting|underscoring|emphasizing|ensuring|reflecting|showcasing|fostering|cultivating|contributing to)\b", raw_line):
            add("WARN", "ing-rider", "Trailing participial '-ing' rider detected; split into a concrete sentence.", line=lineno)

        if re.search(r"(?i)\b(?:could|may|might)\s+(?:potentially|possibly|arguably)\b", raw_line):
            add("WARN", "stacked-hedge", "Stacked hedge ('might potentially') detected.", line=lineno)

        if re.search(r"(?i)\bplays a (?:pivotal|crucial|key|vital) role\b|\bmarks a (?:significant|major) milestone\b", raw_line):
            add("WARN", "inflation", "Empty significance inflation phrase detected.", line=lineno)

        if re.match(r"^\s*[-*]\s+\*\*[^*]+:\*\*", raw_line):
            add("WARN", "bold-colon-list", "Bold-colon list template ('- **Label:**') detected.", line=lineno)

        for bait_pat in ENGAGEMENT_BAIT:
            if re.search(bait_pat, raw_line, re.IGNORECASE):
                add("FAIL", "engagement-bait", "Engagement-bait closer detected.", line=lineno)

    # Repeated consecutive sentence openings (3+ sentences starting with the same word)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose.strip()) if s.strip()]
    openers = [re.match(r"([A-Za-z]+)", s).group(1).lower() for s in sents if re.match(r"([A-Za-z]+)", s)]
    for a, b, c in zip(openers, openers[1:], openers[2:]):
        if a == b == c:
            add("WARN", "repeated-opening", f"3+ consecutive sentences start with '{a}'.")
            break

    fail_count = sum(1 for f in findings if f["level"] == "FAIL")
    warn_count = sum(1 for f in findings if f["level"] == "WARN")
    score = max(0, 100 - fail_count * 15 - warn_count * 5)
    return {
        "command": "humanize-lint",
        "score": score,
        "facts": {"chars": len(text), "lines": len(text.splitlines())},
        "findings": findings,
        "summary": {"fail": fail_count, "warn": warn_count, "pass": 1 if fail_count == 0 else 0},
    }


def _extract_keywords(jd_text: str) -> list[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9.+#/-]{1,}", jd_text)
    seen: dict[str, str] = {}
    for tok in tokens:
        clean = tok.strip(".,;:/()-")
        low = clean.lower()
        if len(clean) < 2 or low in STOPWORDS:
            continue
        # Prioritize technical/proper tokens (uppercase, symbols, or >=4 chars)
        if any(c.isupper() for c in clean) or any(c in ".+#" for c in clean) or len(clean) >= 5:
            seen.setdefault(low, clean)
    return list(seen.values())[:30]


def check_ats(cv_text: str, jd_text: str | None = None) -> dict[str, Any]:
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    # Strip HTML tags if HTML input is passed
    is_html = "<html" in cv_text.lower() or "<body" in cv_text.lower()
    if is_html:
        for tag in ("table", "svg", "canvas", "img"):
            if re.search(rf"(?i)<{tag}\b", cv_text):
                add("FAIL", f"parser-hostile-{tag}", f"HTML contains <{tag}> which breaks ATS text extraction.")
        plain = re.sub(r"<[^>]+>", "\n", cv_text)
    else:
        plain = cv_text

    if re.search(r"(?m)^\|.+\|\s*$", plain):
        add("FAIL", "parser-hostile-table", "Pipe table detected; use single-column plain text or standard bullets.")

    if re.search(r"[★●▪✅🚀🔥]", plain):
        add("WARN", "decorative-symbols", "Decorative symbols/emojis found; ATS parsers may misread them.")

    required_sections = {
        "experience": r"(?im)^(?:#+\s*)?(?:professional\s+|work\s+)?experience\b",
        "skills": r"(?im)^(?:#+\s*)?(?:technical\s+)?skills\b",
        "education": r"(?im)^(?:#+\s*)?education\b",
    }
    present_sections: list[str] = []
    for name, pattern in required_sections.items():
        if re.search(pattern, plain):
            present_sections.append(name)
        else:
            add("FAIL", f"missing-section-{name}", f"Missing standard ATS section header: {name.title()}.")

    if re.search(r"(?im)^(?:#+\s*)?projects\b", plain):
        present_sections.append("projects")

    bullets = [ln.strip() for ln in plain.splitlines() if re.match(r"^\s*[-*•]\s+\S+", ln)]
    quantified = [b for b in bullets if re.search(r"\d+", b)]
    quant_ratio = round(len(quantified) / len(bullets), 2) if bullets else 0.0
    if not bullets:
        add("WARN", "no-bullets", "No bullet points detected in CV.")
    elif quant_ratio < 0.4:
        add("WARN", "low-quantification", f"Only {len(quantified)}/{len(bullets)} bullets include concrete numbers/dates/scale.")
    else:
        add("PASS", "quantification-ok", f"{len(quantified)}/{len(bullets)} bullets include concrete numbers/scale.")

    keyword_match_pct: float | None = None
    missing_keywords: list[str] = []
    if jd_text is not None:
        jd_kws = _extract_keywords(jd_text)
        if jd_kws:
            plain_low = plain.lower()
            matched = [kw for kw in jd_kws if re.search(rf"(?<!\w){re.escape(kw.lower())}(?!\w)", plain_low)]
            missing_keywords = [kw for kw in jd_kws if kw not in matched]
            keyword_match_pct = round(100.0 * len(matched) / len(jd_kws), 1)
            if keyword_match_pct < 40.0:
                add("WARN", "low-jd-match", f"JD keyword match is {keyword_match_pct}% ({len(matched)}/{len(jd_kws)}).")
            else:
                add("PASS", "jd-match-ok", f"JD keyword match is {keyword_match_pct}% ({len(matched)}/{len(jd_kws)}).")

    fail_count = sum(1 for f in findings if f["level"] == "FAIL")
    warn_count = sum(1 for f in findings if f["level"] == "WARN")
    pass_count = sum(1 for f in findings if f["level"] == "PASS")
    score = max(0, 100 - fail_count * 25 - warn_count * 10)

    return {
        "command": "ats-check",
        "score": score,
        "facts": {
            "sections_present": present_sections,
            "bullet_count": len(bullets),
            "quantified_bullets": len(quantified),
            "quantification_ratio": quant_ratio,
            "keyword_match_pct": keyword_match_pct,
            "missing_keywords": missing_keywords[:15],
        },
        "findings": findings,
        "summary": {"fail": fail_count, "warn": warn_count, "pass": pass_count},
    }


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def check_svg(svg_path: Path) -> dict[str, Any]:
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    raw = svg_path.read_text(encoding="utf-8")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        add("FAIL", "invalid-xml", f"Invalid SVG XML: {exc}")
        return {
            "file": svg_path.name,
            "score": 0,
            "facts": {},
            "findings": findings,
            "summary": {"fail": 1, "warn": 0, "pass": 0},
        }

    if _strip_ns(root.tag) != "svg":
        add("FAIL", "not-svg-root", f"Root element is <{_strip_ns(root.tag)}>, expected <svg>.")

    vb_raw = root.get("viewBox")
    vb: list[float] | None = None
    if not vb_raw:
        add("FAIL", "missing-viewbox", "Missing viewBox attribute (e.g. viewBox=\"0 0 256 256\").")
    else:
        parts = re.split(r"[\s,]+", vb_raw.strip())
        if len(parts) != 4:
            add("FAIL", "invalid-viewbox", f"viewBox '{vb_raw}' must have 4 numbers.")
        else:
            try:
                vb = [float(x) for x in parts]
                if vb[2] <= 0 or vb[3] <= 0:
                    add("FAIL", "invalid-viewbox-size", "viewBox width and height must be > 0.")
                elif any(abs(v - round(v)) > 1e-6 for v in vb):
                    add("INFO", "fractional-viewbox", "viewBox uses fractional coordinates; integers are cleaner.")
                else:
                    add("PASS", "viewbox-ok", f"viewBox='{vb_raw}' valid.")
            except ValueError:
                add("FAIL", "invalid-viewbox", f"viewBox '{vb_raw}' contains non-numeric values.")

    counts: dict[str, int] = {}
    colors: set[str] = set()
    for elem in root.iter():
        tag = _strip_ns(elem.tag)
        counts[tag] = counts.get(tag, 0) + 1
        for attr in ("fill", "stroke"):
            val = (elem.get(attr) or "").strip()
            if val and val.lower() not in ("none", "transparent", "currentcolor", "inherit") and not val.startswith("url("):
                colors.add(val.lower())

    if counts.get("text", 0) or counts.get("tspan", 0):
        add("FAIL", "live-text", "Contains <text>/<tspan>; convert all mark typography to outlined <path>s.")
    if counts.get("image", 0):
        add("FAIL", "raster-image", "Contains <image>; logo master must be pure vector.")
    if counts.get("foreignObject", 0):
        add("FAIL", "foreign-object", "Contains <foreignObject>; not portable.")
    if counts.get("filter", 0):
        add("WARN", "filter", "Contains <filter>; avoid blur/shadow filters in master marks.")
    if counts.get("linearGradient", 0) + counts.get("radialGradient", 0) > 0:
        add("WARN", "gradient", "Contains gradient(s); keep a flat-color master.")
    if not counts.get("title", 0):
        add("INFO", "missing-title", "Missing <title> element for accessibility.")
    if len(colors) > 4:
        add("WARN", "many-colors", f"Uses {len(colors)} distinct colors; keep <= 4 for recall.")
    elif len(colors) == 0 and counts.get("path", 0) + counts.get("circle", 0) + counts.get("rect", 0) > 0:
        add("INFO", "implicit-fill", "No explicit fill/stroke color attributes; relies on default black.")

    for marker in ("sodipodi", "inkscape:", "sketch:"):
        if marker in raw:
            add("INFO", "editor-metadata", f"Editor metadata '{marker}' present; strip before delivery.")
            break

    if re.search(r"\d+\.\d{4,}", raw):
        add("INFO", "high-precision", "Coordinates with 4+ decimals found; round to 0-2 decimals.")

    fail_count = sum(1 for f in findings if f["level"] == "FAIL")
    warn_count = sum(1 for f in findings if f["level"] == "WARN")
    pass_count = sum(1 for f in findings if f["level"] == "PASS")
    score = max(0, 100 - fail_count * 30 - warn_count * 10)

    return {
        "file": svg_path.name,
        "score": score,
        "facts": {"viewBox": vb, "elements": counts, "colors": sorted(colors)},
        "findings": findings,
        "summary": {"fail": fail_count, "warn": warn_count, "pass": pass_count},
    }


PASSIVE_VOICE_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being)\s+"
    r"(?:[a-z]+ed|built|made|done|sent|written|driven|given|taken|shown|known|seen|found|kept|held|run|set)\b",
    re.IGNORECASE,
)

ACTION_VERBS_RE = re.compile(
    r"\b(?:built|cut|shipped|reduced|measured|tested|fixed|wrote|deployed|migrated|launched|designed|automated|saved)\b",
    re.IGNORECASE,
)


def score_voice(text: str) -> dict[str, Any]:
    """Score prose for burstiness, active voice, AI-word density, and concrete facts."""
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    prose = _strip_code_and_urls(text).strip()
    sentences = [s.strip() for s in re.split(r"[.!?]+(?:\s+|$)", prose) if s.strip()]
    sent_lengths = [len(s.split()) for s in sentences]
    total_words = sum(sent_lengths)

    if len(sent_lengths) >= 2:
        mean_len = total_words / len(sent_lengths)
        variance = sum((n - mean_len) ** 2 for n in sent_lengths) / len(sent_lengths)
        stddev = math.sqrt(variance)
        burstiness_cv = stddev / mean_len if mean_len > 0 else 0.0
    elif len(sent_lengths) == 1:
        mean_len = float(sent_lengths[0])
        stddev = 0.0
        burstiness_cv = 0.0
    else:
        mean_len = 0.0
        stddev = 0.0
        burstiness_cv = 0.0

    if not sentences:
        add("FAIL", "empty-text", "No prose sentences found to score.")
    else:
        if len(sentences) >= 4 and burstiness_cv < 0.22:
            add("WARN", "low-burstiness", f"Sentence lengths are overly uniform (CV={burstiness_cv:.2f}, stddev={stddev:.1f}). Vary short and medium sentences.")
        else:
            add("PASS", "burstiness-ok", f"Sentence burstiness CV={burstiness_cv:.2f} (avg {mean_len:.1f} words/sentence).")
        if mean_len > 25.0:
            add("WARN", "long-sentences", f"Average sentence length is {mean_len:.1f} words (STE80 target <= 25).")

    # Active voice ratio
    passive_sentences = sum(1 for s in sentences if PASSIVE_VOICE_RE.search(s))
    active_ratio = round((len(sentences) - passive_sentences) / len(sentences), 2) if sentences else 0.0
    if sentences and active_ratio < 0.70:
        add("FAIL", "low-active-voice", f"Active voice ratio is {active_ratio:.2f} ({passive_sentences}/{len(sentences)} passive); target >= 0.70.")
    elif sentences:
        add("PASS", "active-voice-ok", f"Active voice ratio is {active_ratio:.2f}.")

    # Banned AI-word & fluff density per 100 words
    banned_hits = 0
    for word in AI_CLICHES:
        banned_hits += len(re.findall(rf"(?i)\b{re.escape(word)}\b", prose))
    for phrase in FLUFF_PHRASES:
        banned_hits += prose.lower().count(phrase)
    banned_hits += prose.count("\u2014") + prose.count("\u2013")
    banned_density = round((banned_hits * 100.0 / total_words), 2) if total_words > 0 else 0.0
    if banned_hits > 0:
        add("FAIL", "banned-ai-density", f"Found {banned_hits} banned AI/fluff/dash hit(s) ({banned_density}/100 words).")
    else:
        add("PASS", "zero-banned-words", "Zero banned AI words or fluff phrases.")

    # Concrete fact score (numbers, action verbs, proper nouns)
    num_hits = len(re.findall(r"\b\d+(?:[.,]\d+)?%?\b", prose))
    verb_hits = len(ACTION_VERBS_RE.findall(prose))
    proper_hits = len(re.findall(r"(?<!^)\b[A-Z][a-zA-Z0-9]{2,}\b", prose))
    raw_fact_points = num_hits * 20 + verb_hits * 15 + min(proper_hits, 5) * 5
    concrete_fact_score = min(100, raw_fact_points)
    if concrete_fact_score < 30:
        add("WARN", "low-concrete-facts", f"Concrete fact score is {concrete_fact_score}/100; add specific numbers, tools, or outcomes.")
    else:
        add("PASS", "concrete-facts-ok", f"Concrete fact score is {concrete_fact_score}/100.")

    fail_count = sum(1 for f in findings if f["level"] == "FAIL")
    warn_count = sum(1 for f in findings if f["level"] == "WARN")
    pass_count = sum(1 for f in findings if f["level"] == "PASS")
    score = max(0, 100 - fail_count * 25 - warn_count * 10)

    return {
        "command": "voice-score",
        "score": score,
        "facts": {
            "sentence_count": len(sentences),
            "word_count": total_words,
            "avg_sentence_words": round(mean_len, 2),
            "sentence_length_stddev": round(stddev, 2),
            "burstiness_cv": round(burstiness_cv, 2),
            "active_voice_ratio": active_ratio,
            "banned_word_count": banned_hits,
            "banned_word_density": banned_density,
            "concrete_fact_score": concrete_fact_score,
        },
        "findings": findings,
        "summary": {"fail": fail_count, "warn": warn_count, "pass": pass_count},
    }


def lint_star(md_text: str) -> dict[str, Any]:
    """Validate STAR interview or case-study story balance and metric/evidence density."""
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    sections: dict[str, list[str]] = {"situation": [], "task": [], "action": [], "result": []}
    current: str | None = None
    label_re = re.compile(
        r"^\s*(?:#{1,4}\s*|\*\*|-\s*\*\*)?(Situation|Task|Action|Result)\b(?:\*\*|:)?\s*(.*)$",
        re.IGNORECASE,
    )

    for raw_line in md_text.splitlines():
        m = label_re.match(raw_line)
        if m:
            current = m.group(1).lower()
            remainder = m.group(2).strip().lstrip(":").strip()
            if remainder:
                sections[current].append(remainder)
        elif current is not None and raw_line.strip():
            if not re.match(r"^\s*#{1,4}\s+", raw_line):
                sections[current].append(raw_line.strip())

    word_counts = {k: len(" ".join(v).split()) for k, v in sections.items()}
    total_words = sum(word_counts.values())
    missing = [k for k, wc in word_counts.items() if wc == 0]

    if missing:
        add("FAIL", "missing-star-sections", f"Missing STAR section(s): {', '.join(m.title() for m in missing)}.")
    else:
        add("PASS", "all-star-sections", "All 4 STAR sections (Situation, Task, Action, Result) present.")

    balance_pct = {
        k: round((100.0 * wc / total_words), 1) if total_words > 0 else 0.0
        for k, wc in word_counts.items()
    }

    if total_words > 0 and not missing:
        setup_pct = balance_pct["situation"] + balance_pct["task"]
        if setup_pct > 50.0:
            add("WARN", "bloated-setup", f"Situation+Task is {setup_pct:.1f}% of story (aim <= 45%); trim setup.")
        if balance_pct["action"] < 30.0:
            add("WARN", "thin-action", f"Action is only {balance_pct['action']:.1f}% of story (aim >= 35% on your execution).")
        if balance_pct["result"] < 15.0:
            add("WARN", "thin-result", f"Result is only {balance_pct['result']:.1f}% of story (aim >= 15% with outcomes).")

    # Metric / evidence check in Result and Action
    result_text = " ".join(sections["result"])
    action_text = " ".join(sections["action"])
    result_metrics = len(re.findall(r"\b\d+(?:[.,]\d+)?%?(?:\s*(?:ms|s|x|k|m|days?|hours?|minutes?|users?|requests?))?", result_text, re.IGNORECASE))
    action_metrics = len(re.findall(r"\b\d+(?:[.,]\d+)?%?", action_text))
    if word_counts["result"] > 0 and result_metrics == 0:
        add("FAIL", "unquantified-result", "Result section contains zero concrete numbers, percentages, or measurable metrics.")
    elif result_metrics > 0:
        add("PASS", "result-metrics-ok", f"Result includes {result_metrics} quantified metric/evidence token(s).")

    # Individual ownership check ("I " vs "we ")
    i_count = len(re.findall(r"\bI\b", action_text))
    we_count = len(re.findall(r"\bwe\b", action_text, re.IGNORECASE))
    if word_counts["action"] > 0 and i_count == 0 and we_count > 0:
        add("WARN", "no-i-ownership", "Action uses 'we' without 'I'; clarify your individual contribution.")

    # AI cliché check
    cliche_hits = [w for w in AI_CLICHES if re.search(rf"(?i)\b{re.escape(w)}\b", md_text)]
    if cliche_hits:
        add("WARN", "star-ai-cliches", f"AI clichés in STAR story: {', '.join(cliche_hits)}.")

    fail_count = sum(1 for f in findings if f["level"] == "FAIL")
    warn_count = sum(1 for f in findings if f["level"] == "WARN")
    pass_count = sum(1 for f in findings if f["level"] == "PASS")
    score = max(0, 100 - fail_count * 25 - warn_count * 10)

    return {
        "command": "star-lint",
        "score": score,
        "facts": {
            "sections_found": [k for k, wc in word_counts.items() if wc > 0],
            "word_counts": word_counts,
            "balance_pct": balance_pct,
            "result_metric_count": result_metrics,
            "action_metric_count": action_metrics,
            "i_count": i_count,
            "we_count": we_count,
        },
        "findings": findings,
        "summary": {"fail": fail_count, "warn": warn_count, "pass": pass_count},
    }


def check_fidelity(original: str, rewrite: str) -> dict[str, Any]:
    """Verify a rewrite preserved numbers, URLs, and inline code/snake_case tokens (ste_check --compare pattern)."""
    orig_nums = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", original))
    new_nums = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", rewrite))
    orig_urls = {u.rstrip(".,;:!?)\"]'") for u in re.findall(r"https?://\S+", original)}
    new_urls = {u.rstrip(".,;:!?)\"]'") for u in re.findall(r"https?://\S+", rewrite)}
    orig_code = set(re.findall(r"`([^`\n]+)`", original))
    new_code = set(re.findall(r"`([^`\n]+)`", rewrite))

    dropped_numbers = sorted(orig_nums - new_nums)
    dropped_urls = sorted(orig_urls - new_urls)
    dropped_code = sorted(orig_code - new_code)
    passed = not dropped_numbers and not dropped_urls and not dropped_code
    return {
        "command": "fidelity-check",
        "passed": passed,
        "dropped_numbers": dropped_numbers,
        "dropped_urls": dropped_urls,
        "dropped_code": dropped_code,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="persona", description="Persona humanizer, ATS CV, and SVG verification CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    hum_p = sub.add_parser("humanize-lint", help="Detect AI clichés, em-dashes, and fluff")
    hum_src = hum_p.add_mutually_exclusive_group(required=True)
    hum_src.add_argument("--file", help="Path to text/markdown file")
    hum_src.add_argument("--text", help="Inline text to lint")
    hum_p.add_argument("--max-chars", type=int, default=None, help="Optional character limit")
    hum_p.add_argument("--json", action="store_true", help="Emit JSON output")

    ats_p = sub.add_parser("ats-check", help="Score CV structure, quantification, and JD keyword match")
    ats_p.add_argument("--file", required=True, help="Path to CV text/markdown/HTML file")
    ats_p.add_argument("--jd", help="Optional path to job description text file")
    ats_p.add_argument("--json", action="store_true", help="Emit JSON output")

    svg_p = sub.add_parser("svg-check", help="Validate SVG viewBox, paths, and logo constraints")
    svg_p.add_argument("files", nargs="+", help="One or more SVG files")
    svg_p.add_argument("--json", action="store_true", help="Emit JSON output")

    voice_p = sub.add_parser("voice-score", help="Score prose burstiness, active voice, AI-word density, and concrete facts")
    voice_p.add_argument("text_arg", nargs="?", help="Inline text or path to text file")
    voice_p.add_argument("--file", help="Path to text/markdown file")
    voice_p.add_argument("--text", help="Inline text to score")
    voice_p.add_argument("--json", action="store_true", help="Emit JSON output")

    star_p = sub.add_parser("star-lint", help="Validate STAR interview/case-study story balance and metrics")
    star_p.add_argument("file_arg", nargs="?", help="Path to Markdown STAR story")
    star_p.add_argument("--file", help="Path to Markdown STAR story")
    star_p.add_argument("--json", action="store_true", help="Emit JSON output")

    fid_p = sub.add_parser("fidelity-check", help="Verify rewrite preserved numbers, URLs, and inline code from original")
    fid_p.add_argument("--original", required=True, help="Path to original text/markdown")
    fid_p.add_argument("--rewrite", required=True, help="Path to rewritten text/markdown")
    fid_p.add_argument("--json", action="store_true", help="Emit JSON output")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "humanize-lint":
        text = Path(args.file).read_text(encoding="utf-8") if args.file else args.text
        report = lint_humanize(text, max_chars=args.max_chars)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"[Persona:humanize-lint] score={report['score']}/100 "
                  f"(fail={report['summary']['fail']} warn={report['summary']['warn']})")
            for f in report["findings"]:
                loc = f"L{f['line']} " if "line" in f else ""
                print(f"  [{f['level']}] {loc}{f['code']}: {f['message']}")
        return 1 if report["summary"]["fail"] > 0 else 0

    if args.command == "ats-check":
        cv_text = Path(args.file).read_text(encoding="utf-8")
        jd_text = Path(args.jd).read_text(encoding="utf-8") if args.jd else None
        report = check_ats(cv_text, jd_text=jd_text)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"[Persona:ats-check] score={report['score']}/100 "
                  f"(fail={report['summary']['fail']} warn={report['summary']['warn']})")
            for f in report["findings"]:
                print(f"  [{f['level']}] {f['code']}: {f['message']}")
        return 1 if report["summary"]["fail"] > 0 else 0

    if args.command == "svg-check":
        results = [check_svg(Path(p)) for p in args.files]
        total_fail = sum(r["summary"]["fail"] for r in results)
        if args.json:
            print(json.dumps({"command": "svg-check", "results": results, "total_fail": total_fail}, indent=2))
        else:
            for r in results:
                print(f"[Persona:svg-check] {r['file']} score={r['score']}/100 "
                      f"(fail={r['summary']['fail']} warn={r['summary']['warn']})")
                for f in r["findings"]:
                    print(f"  [{f['level']}] {f['code']}: {f['message']}")
        return 1 if total_fail > 0 else 0

    if args.command == "voice-score":
        if args.file:
            text = Path(args.file).read_text(encoding="utf-8")
        elif args.text is not None:
            text = args.text
        elif args.text_arg:
            p = Path(args.text_arg)
            text = p.read_text(encoding="utf-8") if p.exists() and p.is_file() else args.text_arg
        else:
            print("voice-score requires text, --text, or --file", file=sys.stderr)
            return 2
        report = score_voice(text)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"[Persona:voice-score] score={report['score']}/100 "
                  f"(fail={report['summary']['fail']} warn={report['summary']['warn']})")
            for f in report["findings"]:
                print(f"  [{f['level']}] {f['code']}: {f['message']}")
        return 1 if report["summary"]["fail"] > 0 else 0

    if args.command == "star-lint":
        src_file = args.file or args.file_arg
        if not src_file:
            print("star-lint requires a markdown file path or --file", file=sys.stderr)
            return 2
        md_text = Path(src_file).read_text(encoding="utf-8")
        report = lint_star(md_text)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"[Persona:star-lint] score={report['score']}/100 "
                  f"(fail={report['summary']['fail']} warn={report['summary']['warn']})")
            for f in report["findings"]:
                print(f"  [{f['level']}] {f['code']}: {f['message']}")
        return 1 if report["summary"]["fail"] > 0 else 0

    if args.command == "fidelity-check":
        orig = Path(args.original).read_text(encoding="utf-8")
        rew = Path(args.rewrite).read_text(encoding="utf-8")
        report = check_fidelity(orig, rew)
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
