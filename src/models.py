"""Shared domain models with no third-party dependencies."""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class EntityRecord:
    lei: str
    legal_name: str
    status: str
    jurisdiction: str
    category: str
    legal_form: str
    registration_authority: str
    registration_id: str
    city: str
    country: str
    source_url: str
    retrieved_at: str

    def public_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class SanctionsEntry:
    uid: str
    name: str
    entry_type: str
    program: str
    remarks: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class ScreeningCandidate:
    subject_name: str
    matched_name: str
    match_basis: str
    score: float
    strength: str
    sanctions_id: str
    listed_name: str
    entry_type: str
    program: str
    source_url: str

    def public_dict(self):
        return asdict(self)


@dataclass
class EntityBundle:
    subject: EntityRecord
    direct_parent: EntityRecord | None
    ultimate_parent: EntityRecord | None
    source_records: dict[str, Any] = field(default_factory=dict)

    def entities(self):
        seen = set()
        output = []
        for entity in (self.subject, self.direct_parent, self.ultimate_parent):
            if entity and entity.lei not in seen:
                output.append(entity)
                seen.add(entity.lei)
        return output
