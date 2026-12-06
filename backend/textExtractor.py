from pypdf import PdfReader
import io
import re
from typing import Dict, List

headings = [
    "Kurskod",
    "Kursens benämning",
    "Högskolepoäng",
    "Utbildningsnivå",
    "Successiv fördjupning",
    "Huvudområde",
    "Beslut om fastställande",
    "Behörighetskrav",
    "Lärandemål",
    "Innehåll",
    "Kurslitteratur och övriga läromedel",
    "Examination",
    "Betyg",
    "Kvalitetsuppföljning",
    "Kursbevis",
    "Övrigt",
]

def extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts).strip()


def _normalize_spaces(text: str) -> str:
    """Collapse newline+space artifacts from pypdf into spaces, keep double-spaces as separators."""
    text = re.sub(r'\n[ \t]+', ' ', text)
    text = re.sub(r'[ \t]{2,}', '  ', text)
    return text


def split_into_sections(text: str, headings: List[str]) -> Dict[str, str]:
    normalized = _normalize_spaces(text)

    def heading_to_regex(h: str) -> str:
        words = [re.escape(w) for w in h.split()]
        # Words may be separated by 1-2 spaces in the PDF
        return r"[ \t]{1,2}".join(words)

    heading_alts = [heading_to_regex(h) for h in headings]
    headings_group = "|".join(heading_alts)

    # Match heading when preceded by:
    #   - 2+ spaces (normal section separator)
    #   - a period + space (sentence end before heading)
    #   - a closing paren + space
    #   - start of string or newline
    # And followed by:
    #   - 2+ spaces, colon, or newline
    pattern = re.compile(
        rf"(?:(?<=  )|(?<=\. )|(?<=\) )|(?:^|\n))(?P<h>{headings_group})(?=  |:|\n|$)",
        re.MULTILINE
    )

    matches = list(pattern.finditer(normalized))
    if not matches:
        return {}

    sections: Dict[str, str] = {}

    for i, m in enumerate(matches):
        raw_h = m.group("h")
        norm_raw_h = re.sub(r"[ \t]+", " ", raw_h).strip().lower()

        canonical = None
        for h in headings:
            if h.lower() == norm_raw_h:
                canonical = h
                break
        if canonical is None:
            canonical = re.sub(r"[ \t]+", " ", raw_h).strip()

        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(normalized)

        # Strip leading colon/spaces from content
        content = normalized[start:end].lstrip(" \t:")
        # Collapse internal whitespace to single spaces
        content = re.sub(r"[ \t]{2,}", " ", content).strip()

        # Keep the first non-empty match if a heading word shows up again later
        if content and not sections.get(canonical):
            sections[canonical] = content

    return sections


def basic_analysis(text: str) -> dict:
    """Which template sections were found, so missing ones can be reported."""
    sections = split_into_sections(text, headings)
    found = [h for h in headings if sections.get(h, "").strip()]
    missing = [h for h in headings if h not in found]
    return {"found_sections": found, "missing_sections": missing}
