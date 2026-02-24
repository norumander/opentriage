"""Regex patterns for detecting Protected Health Information (PHI).

Detects: names (in context), dates of birth, MRNs, SSNs,
US addresses, phone numbers, email addresses.
"""

from __future__ import annotations

import re

# Date patterns: MM/DD/YYYY, YYYY-MM-DD, MM-DD-YYYY
DATE_PATTERN = re.compile(
    r"\b(?:"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|"
    r"\d{4}-\d{2}-\d{2}"
    r")\b"
)

# SSN: XXX-XX-XXXX
SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

# MRN: typically 6-10 digit numbers, often preceded by "MRN" or "#"
# Captures the full match including prefix to avoid leaving identifying context.
MRN_PATTERN = re.compile(r"((?:MRN|mrn|Medical Record)[:\s#]*\d{6,10})\b")

# US phone: (XXX) XXX-XXXX or XXX-XXX-XXXX or XXX.XXX.XXXX
PHONE_PATTERN = re.compile(
    r"\b(?:"
    r"\(\d{3}\)\s*\d{3}[-.]?\d{4}"
    r"|"
    r"\d{3}[-.\s]\d{3}[-.\s]\d{4}"
    r")\b"
)

# Email
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

# Name pattern: capitalized words near clinical context markers
# Matches "John Smith" but tries to avoid matching medical terms
# Uses case-insensitive flag only for the context marker prefix
NAME_CONTEXT_MARKERS = re.compile(
    r"(?i:(?:patient|name|mr\.|mrs\.|ms\.|dr\.))\s+"
    r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,1})",
)

# US address pattern (simplified): number + street + optional city/state/zip
ADDRESS_PATTERN = re.compile(
    r"\b\d{1,5}\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+"
    r"(?:St|Street|Ave|Avenue|Blvd|Boulevard|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court)"
    r"\.?\b",
    re.IGNORECASE,
)


def find_all_phi(text: str) -> list[str]:
    """Find all PHI matches in text.

    Returns a deduplicated list of matched PHI strings.
    Order: SSN > MRN > dates > phones > emails > names > addresses
    (most specific patterns first to avoid partial matches).
    """
    matches: list[str] = []

    # SSN (most specific)
    for match in SSN_PATTERN.finditer(text):
        matches.append(match.group())

    # MRN (capture group 1 for the number)
    for match in MRN_PATTERN.finditer(text):
        matches.append(match.group(1))

    # Dates
    for match in DATE_PATTERN.finditer(text):
        matches.append(match.group())

    # Phone numbers
    for match in PHONE_PATTERN.finditer(text):
        matches.append(match.group())

    # Emails
    for match in EMAIL_PATTERN.finditer(text):
        matches.append(match.group())

    # Names (context-dependent)
    for match in NAME_CONTEXT_MARKERS.finditer(text):
        matches.append(match.group(1))

    # Addresses
    for match in ADDRESS_PATTERN.finditer(text):
        matches.append(match.group())

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for m in matches:
        if m not in seen:
            seen.add(m)
            unique.append(m)

    return unique
