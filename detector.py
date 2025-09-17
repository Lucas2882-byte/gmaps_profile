import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

KEYWORD_PATTERNS = [
    r"\bprofil\s+limité\b",
    r"\bprofil\s+restreint\b",
    r"\bcompte\s+limité\b",
    r"\bprofil\s+privé\b",
    r"\blimited\s+profile\b",
    r"\brestricted\s+profile\b",
    r"\bthis\s+profile\s+is\s+limited\b",
    r"\bprofile\s+not\s+available\b",
    r"\bnot\s+available\b",
    r"\bce\s+profil\s+n'?est\s+pas\s+disponible\b",
    r"\bce\s+contenu\s+n'?est\s+pas\s+disponible\b",
    r"\bthese\s+contributions\s+are\s+hidden\b",
]

@dataclass
class Analysis:
    input_url: str
    final_url: Optional[str]
    http_status: Optional[int]
    title: Optional[str]
    matched_keywords: list
    is_limited: Optional[bool]
    rationale: str
    snippet: Optional[str]
    content_length: Optional[int]
    domain_ok: bool
    error: Optional[str]

def _domain_is_maps(u: str) -> bool:
    try:
        host = urlparse(u).netloc.lower()
    except Exception:
        return False
    return any(h in host for h in ["google.com", "google.fr"]) and "/maps/" in u

def _fetch(url: str, accept_language: Optional[str], timeout: int) -> requests.Response:
    headers = {"User-Agent": UA}
    if accept_language:
        headers["Accept-Language"] = accept_language
    # Disable redirects capture? Keep redirect to capture consent pages
    resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
    return resp

def _text_snippet(text: str, match: re.Match, radius: int = 120) -> str:
    start = max(0, match.start() - radius)
    end = min(len(text), match.end() + radius)
    return re.sub(r"\s+", " ", text[start:end]).strip()

def _analyze_html(html: str) -> (list, Optional[str], int):
    soup = BeautifulSoup(html, "lxml")
    title = (soup.title.string.strip() if soup.title and soup.title.string else None)
    body_text = soup.get_text(separator=" ").lower()
    matched = []
    snippet = None
    for pat in KEYWORD_PATTERNS:
        m = re.search(pat, body_text, flags=re.IGNORECASE)
        if m:
            matched.append(pat)
            if not snippet:
                snippet = _text_snippet(body_text, m)
    return matched, title, len(html)

def analyze_profile(url: str, accept_language: Optional[str] = None, timeout: int = 10) -> Dict[str, Any]:
    if not _domain_is_maps(url):
        return asdict(Analysis(
            input_url=url, final_url=None, http_status=None, title=None,
            matched_keywords=[], is_limited=None,
            rationale="URL hors domaine Google Maps (attendu: https://www.google.*/*/maps/contrib/.../reviews).",
            snippet=None, content_length=None, domain_ok=False, error=None
        ))
    try:
        resp = _fetch(url, accept_language, timeout)
        html = resp.text or ""
        matched, title, clen = _analyze_html(html)

        # Heuristics for "limited"
        limited = None
        rationale_parts = []
        if resp.status_code in (404, 410):
            limited = True
            rationale_parts.append(f"Code HTTP {resp.status_code} (profil non disponible).")
        if "consent" in (resp.url or "").lower():
            rationale_parts.append("Redirection vers une page de consentement détectée — le statut est incertain.")
        if matched:
            limited = True
            rationale_parts.append(f"Mots‑clés indicatifs trouvés: {', '.join(matched)}.")
        # If page clearly shows contributions/posts counters typical of normal profiles, mark as not limited
        indicators_normal = ["contributions", "avis", "reviews", "photos"]
        # only weak signal; don't override explicit match
        if limited is None:
            normal_hits = sum(1 for w in indicators_normal if w in (html.lower()))
            if normal_hits >= 2 and resp.status_code == 200:
                limited = False
                rationale_parts.append("Signaux de profil actif détectés (contenu d’avis/photos).")

        if limited is None:
            rationale_parts.append("Aucun signal décisif — statut **inconnu**.")

        snippet = None
        if matched:
            # create human-readable snippet
            text_lower = BeautifulSoup(html, "lxml").get_text(separator=" ").lower()
            m = re.search(matched[0], text_lower, flags=re.IGNORECASE)
            if m:
                snippet = _text_snippet(text_lower, m)

        return asdict(Analysis(
            input_url=url,
            final_url=resp.url,
            http_status=resp.status_code,
            title=title,
            matched_keywords=matched,
            is_limited=limited,
            rationale=" ".join(rationale_parts),
            snippet=snippet,
            content_length=clen,
            domain_ok=True,
            error=None
        ))
    except Exception as e:
        return asdict(Analysis(
            input_url=url, final_url=None, http_status=None, title=None,
            matched_keywords=[], is_limited=None,
            rationale="Erreur réseau/parse pendant l’analyse.",
            snippet=None, content_length=None, domain_ok=True, error=str(e)
        ))

def pretty_result(result: Dict[str, Any]) -> str:
    status = result.get("is_limited")
    if status is True:
        badge = '<span style="background:#fde047;color:#7a5200;padding:4px 8px;border-radius:8px;font-weight:600;">Profil limité (probable)</span>'
    elif status is False:
        badge = '<span style="background:#86efac;color:#064e3b;padding:4px 8px;border-radius:8px;font-weight:600;">Profil non limité (probable)</span>'
    else:
        badge = '<span style="background:#e5e7eb;color:#111827;padding:4px 8px;border-radius:8px;font-weight:600;">Statut inconnu</span>'

    lines = [
        f"<p>{badge}</p>",
        "<ul>",
        f"<li><b>URL analysée :</b> {result.get('input_url')!s}</li>",
        f"<li><b>URL finale :</b> {result.get('final_url')!s}</li>",
        f"<li><b>Code HTTP :</b> {result.get('http_status')!s}</li>",
        f"<li><b>Titre :</b> {result.get('title')!s}</li>",
        f"<li><b>Longueur contenu :</b> {result.get('content_length')!s}</li>",
        "</ul>",
        f"<p><b>Raisonnement :</b> {result.get('rationale') or ''}</p>",
    ]
    if result.get("snippet"):
        lines.append(f"<details><summary>Voir l’extrait détecté</summary><pre style='white-space:pre-wrap'>{result['snippet']}</pre></details>")
    return "\n".join(lines)
