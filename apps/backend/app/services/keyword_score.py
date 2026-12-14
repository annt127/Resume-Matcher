"""Offline keyword scoring of a CV against a job ad.

This needs no LLM and no API key. It answers one question: which of the
job ad's important words and phrases already appear in the CV, and which
are missing. It is a keyword-overlap indicator, not a prediction of how a
recruiter or a particular applicant tracking system will rank the CV.

How a keyword is chosen from the job ad:
- Any phrase from ``SECTOR_PHRASES`` (community services, mental health,
  advocacy and peer work) that appears in the ad. These count double.
- Two-word phrases that appear at least twice in the ad.
- Single words that appear at least twice in the ad, after removing
  common English words and job-ad boilerplate ("role", "apply", ...).

Matching ignores case, hyphens, Australian/US spelling differences
(organisation/organization) and simple word endings (advocate/advocacy is
NOT merged, but support/supporting/supported is).
"""

from __future__ import annotations

import re
from collections import Counter
from itertools import pairwise
from dataclasses import dataclass, field

# Phrases that matter in community-services, mental-health, advocacy and
# peer-work job ads. Only phrases that actually appear in a given job ad
# are scored, so a long list here never inflates or deflates a score.
SECTOR_PHRASES: tuple[str, ...] = (
    "lived experience",
    "lived and living experience",
    "peer support",
    "peer work",
    "peer worker",
    "peer workforce",
    "intentional peer support",
    "mental health",
    "psychosocial",
    "psychosocial disability",
    "recovery oriented",
    "recovery focused",
    "trauma informed",
    "person centred",
    "strengths based",
    "client centred",
    "self determination",
    "human rights",
    "social justice",
    "systemic advocacy",
    "individual advocacy",
    "self advocacy",
    "advocacy",
    "co design",
    "co production",
    "consumer",
    "consumer perspective",
    "carer",
    "family and carers",
    "suicide prevention",
    "harm reduction",
    "de escalation",
    "crisis support",
    "safety planning",
    "case notes",
    "case management",
    "care coordination",
    "support coordination",
    "service navigation",
    "referral pathways",
    "community services",
    "community engagement",
    "group facilitation",
    "facilitation",
    "active listening",
    "boundaries",
    "confidentiality",
    "duty of care",
    "mandatory reporting",
    "ndis",
    "ndis appeals",
    "disability",
    "neurodivergent",
    "neurodiversity",
    "autism",
    "lgbtiqa",
    "culturally safe",
    "cultural safety",
    "aboriginal and torres strait islander",
    "cald",
    "diversity and inclusion",
    "accessibility",
    "working with children check",
    "police check",
    "first aid",
    "certificate iv in mental health peer work",
    "certificate iv in mental health",
    "certificate iv in community services",
    "diploma of community services",
    "mental health first aid",
    "reflective practice",
    "supervision",
    "documentation",
    "report writing",
    "data entry",
    "crm",
    "microsoft office",
    "stakeholder engagement",
    "relationship building",
    "time management",
)

STOP_WORDS: frozenset[str] = frozenset(
    """
    a about above after again against all also am an and any are as at be because
    been before being below between both but by can could did do does doing down
    during each etc few for from further had has have having he her here hers him
    his how i if in into is it its itself just me more most my no nor not now of
    off on once only or other our ours out over own same she should so some such
    than that the their theirs them then there these they this those through to
    too under until up very was we were what when where which while who whom why
    will with would you your yours yourself within across per via including
    include includes eg ie may must might shall us well like
    """.split()
)

# Words that appear in almost every job ad and say nothing about the job.
JOB_AD_BOILERPLATE: frozenset[str] = frozenset(
    """
    role roles position positions job jobs work working worked team teams
    opportunity opportunities apply application applications applicant
    applicants candidate candidates successful please contact email phone
    company organisation organization employer employee employees staff
    people person day days week weeks hour hours year years month months
    time full new strong excellent great good ability able skills skill
    experience experienced knowledge understanding demonstrated required
    requirements requirement essential desirable preferred key including
    provide providing support supporting within based help make join
    looking seeking offer offering benefits salary package plus pay rate
    us we our you your services service program programs part across
    encouraged welcome welcomes identify identifies information details
    responsibilities responsibility duties include includes ensure using
    use high level levels other others value values available closing
    one two three contribute contributes contributing
    date dates commencing commence location locations melbourne victoria
    australia australian vic
    """.split()
)

_SPELLING_VARIANTS: tuple[tuple[str, str], ...] = (
    ("organization", "organisation"),
    ("organizations", "organisations"),
    ("centered", "centred"),
    ("center", "centre"),
    ("behavior", "behaviour"),
    ("programme", "program"),
    ("programmes", "programs"),
    ("prioritize", "prioritise"),
    ("recognize", "recognise"),
    ("specialize", "specialise"),
    ("utilize", "utilise"),
)

_TOKEN_RE = re.compile(r"[a-z0-9+#]+(?:'[a-z]+)?")


def normalise(text: str) -> str:
    """Lowercase, unify spelling variants and turn punctuation into spaces."""
    lowered = text.lower().replace("’", "'")
    lowered = re.sub(r"[-/–—_]", " ", lowered)
    for variant, canonical in _SPELLING_VARIANTS:
        lowered = re.sub(rf"\b{variant}\b", canonical, lowered)
    return lowered


def tokenise(text: str) -> list[str]:
    """Split normalised text into word tokens."""
    return _TOKEN_RE.findall(normalise(text))


def stem(word: str) -> str:
    """Very light suffix stripping so support/supporting/supported match."""
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > len(suffix) + 3 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def _stem_phrase(phrase: str) -> tuple[str, ...]:
    return tuple(stem(t) for t in tokenise(phrase))


def _contains(haystack: list[str], needle: tuple[str, ...]) -> bool:
    n = len(needle)
    if n == 0:
        return False
    first = needle[0]
    for i, tok in enumerate(haystack[: len(haystack) - n + 1]):
        if tok == first and tuple(haystack[i : i + n]) == needle:
            return True
    return False


def _count(haystack: list[str], needle: tuple[str, ...]) -> int:
    n = len(needle)
    return sum(
        1 for i in range(len(haystack) - n + 1) if tuple(haystack[i : i + n]) == needle
    )


def _is_content_word(word: str) -> bool:
    return (
        len(word) > 2
        and not word.isdigit()
        and word not in STOP_WORDS
        and word not in JOB_AD_BOILERPLATE
    )


@dataclass
class Keyword:
    """One keyword or phrase taken from a job ad."""

    text: str
    weight: int
    mentions: int
    sector: bool
    found_in_cv: bool = False


@dataclass
class ScoreResult:
    """The outcome of scoring one CV against one job ad."""

    score: int
    band: str
    keywords: list[Keyword] = field(default_factory=list)

    @property
    def matched(self) -> list[Keyword]:
        return [k for k in self.keywords if k.found_in_cv]

    @property
    def missing(self) -> list[Keyword]:
        return [k for k in self.keywords if not k.found_in_cv]


def extract_keywords(job_text: str, max_keywords: int = 40) -> list[Keyword]:
    """Pick the important words and phrases from a job ad."""
    tokens = [stem(t) for t in tokenise(job_text)]
    keywords: dict[tuple[str, ...], Keyword] = {}

    # 1. Sector phrases that appear in the ad. Longest first, and a shorter
    #    phrase is only kept if it also appears outside the longer ones
    #    (so "mental health" still counts next to "certificate iv in
    #    mental health peer work" when the ad uses it on its own too).
    covered: set[tuple[str, ...]] = set()
    for phrase in sorted(SECTOR_PHRASES, key=lambda p: -len(p)):
        stemmed = _stem_phrase(phrase)
        mentions = _count(tokens, stemmed)
        inside_longer = sum(
            _count(tokens, big) * _count(list(big), stemmed) for big in covered
        )
        if mentions - inside_longer <= 0:
            continue
        keywords[stemmed] = Keyword(phrase, 2, mentions, sector=True)
        covered.add(stemmed)

    # 2. Repeated two-word phrases made only of content words.
    bigrams = Counter(
        (a, b)
        for a, b in pairwise(tokens)
        if _is_content_word(a) and _is_content_word(b)
    )
    surface = _surface_forms(job_text)
    for (a, b), count in bigrams.most_common():
        if count < 2:
            break
        key = (a, b)
        if key in keywords or any(_contains(list(big), key) for big in covered):
            continue
        keywords[key] = Keyword(
            f"{surface.get(a, a)} {surface.get(b, b)}", 1, count, sector=False
        )
        covered.add(key)

    # 3. Repeated single content words not already inside a phrase.
    unigrams = Counter(t for t in tokens if _is_content_word(t))
    for word, count in unigrams.most_common():
        if count < 2:
            break
        key = (word,)
        if key in keywords or any(word in big for big in covered):
            continue
        keywords[key] = Keyword(surface.get(word, word), 1, count, sector=False)

    ranked = sorted(
        keywords.values(), key=lambda k: (-k.weight, -k.mentions, k.text)
    )
    return ranked[:max_keywords]


def _surface_forms(text: str) -> dict[str, str]:
    """Map each stem to the first way it was written in the text."""
    forms: dict[str, str] = {}
    for tok in tokenise(text):
        forms.setdefault(stem(tok), tok)
    return forms


def band_for(score: int) -> str:
    """Plain-language label for a score."""
    if score >= 70:
        return "Strong match"
    if score >= 50:
        return "Fair match"
    return "Low match"


def score_cv(cv_text: str, job_text: str, max_keywords: int = 40) -> ScoreResult:
    """Score a CV against a job ad by weighted keyword overlap (0-100)."""
    cv_tokens = [stem(t) for t in tokenise(cv_text)]
    keywords = extract_keywords(job_text, max_keywords=max_keywords)
    for kw in keywords:
        kw.found_in_cv = _contains(cv_tokens, _stem_phrase(kw.text))
    total = sum(k.weight for k in keywords)
    got = sum(k.weight for k in keywords if k.found_in_cv)
    score = round(100 * got / total) if total else 0
    return ScoreResult(score=score, band=band_for(score), keywords=keywords)
