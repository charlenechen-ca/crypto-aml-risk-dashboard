"""Conservative name-similarity candidates; never a sanctions determination."""

import re
import unicodedata

from rapidfuzz import fuzz

from src.clients.ofac import SOURCE_PAGE
from src.models import ScreeningCandidate


def normalize_name(value):
    decomposed = unicodedata.normalize("NFKD", value or "")
    ascii_value = decomposed.encode("ascii", "ignore").decode("ascii")
    return " ".join(re.findall(r"[a-z0-9]+", ascii_value.casefold()))


def name_score(query, candidate):
    query_normalized = normalize_name(query)
    candidate_normalized = normalize_name(candidate)
    if not query_normalized or not candidate_normalized:
        return 0.0
    if query_normalized == candidate_normalized:
        return 100.0
    ratio = fuzz.ratio(query_normalized, candidate_normalized)
    token_sort = fuzz.token_sort_ratio(query_normalized, candidate_normalized)
    # Subset-heavy token-set matches are capped to avoid presenting a short
    # generic name as an exact match for a much longer listed name.
    token_set = min(fuzz.token_set_ratio(query_normalized, candidate_normalized), 95.0) * 0.95
    return round(max(ratio, token_sort, token_set), 1)


def screen_name(query, entries, threshold=85, limit=5, entity_only=True):
    query = " ".join(query.split()).strip()
    if len(query) < 2:
        raise ValueError("Enter at least two characters to screen a name.")
    if not entries:
        raise ValueError("Load the OFAC SDN and alias files before screening.")
    threshold = max(0, min(float(threshold), 100))
    best_by_id = {}
    for entry in entries:
        if entity_only and entry.entry_type != "Entity":
            continue
        names = ((entry.name, "Primary name"),) + tuple(
            (alias, "Published alias") for alias in entry.aliases
        )
        for candidate_name, basis in names:
            score = name_score(query, candidate_name)
            if score < threshold:
                continue
            exact = normalize_name(query) == normalize_name(candidate_name)
            candidate = ScreeningCandidate(
                subject_name=query,
                matched_name=candidate_name,
                match_basis=basis,
                score=score,
                strength="Exact normalized name" if exact else "High similarity" if score >= 90 else "Review candidate",
                sanctions_id=entry.uid,
                listed_name=entry.name,
                entry_type=entry.entry_type,
                program=entry.program,
                source_url=SOURCE_PAGE,
            )
            previous = best_by_id.get(entry.uid)
            if previous is None or candidate.score > previous.score:
                best_by_id[entry.uid] = candidate
    ranked = sorted(best_by_id.values(), key=lambda item: (-item.score, item.sanctions_id))
    return ranked[: max(1, min(int(limit), 25))]
