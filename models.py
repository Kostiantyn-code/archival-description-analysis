"""Archival entries, classification categories and data-quality issues."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Issue:
    level: str
    row: int | None
    case_id: str
    field: str
    value: str
    message: str
    sheet_name: str = ""


CATEGORY_RULE_FIELDS = ('strong_phrases', 'strong_terms', 'context_only_phrases', 'context_only_terms', 'contextual_terms', 'context_rules', 'exclude_phrases', 'review_terms')


@dataclass
class Category:
    id: str
    label: str
    macroblock: str
    minimum_score: int
    strong_phrases: list[str] = field(default_factory=list)
    strong_terms: list[str] = field(default_factory=list)
    context_only_phrases: list[str] = field(default_factory=list)
    context_only_terms: list[str] = field(default_factory=list)
    contextual_terms: list[str] = field(default_factory=list)
    context_rules: list[dict[str, Any]] = field(default_factory=list)
    exclude_phrases: list[str] = field(default_factory=list)
    review_terms: list[str] = field(default_factory=list)
    export_filename: str = ""
    concepts: list[dict[str, Any]] = field(default_factory=list)
    concept_rules: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class ConceptMatch:
    matches: dict[str, list[str]]
    rule_id: str = ""

    def evidence(self) -> str:
        if self.rule_id:
            terms = "; ".join(f"{key}={' | '.join(forms)}" for key, forms in self.matches.items())
            return f"concept_rule:{self.rule_id}: {terms}"
        key, forms = next(iter(self.matches.items()))
        return f"concept:{key}: {' | '.join(forms)}"


@dataclass
class Record:
    excel_row: int
    sheet_name: str
    case_id_raw: str
    case_id_normalized: str
    title_raw: str
    dates_raw: str
    pages_raw: str
    notes_raw: str
    status: str
    section_year: int | None
    source_archive: str = ""
    source_fond: str = ""
    source_inventory: str = ""
    source_id: str = ""
    language: str = "uk"
    detected_language: str = "undetermined"
    language_source: str = "sheet_setting"
    section_label: str = ""
    thematic_section: str = ""
    start_year: int | None = None
    end_year: int | None = None
    pages: int | None = None
    categories: list[str] = field(default_factory=list)
    category_labels: list[str] = field(default_factory=list)
    macroblocks: list[str] = field(default_factory=list)
    scores: dict[str, int] = field(default_factory=dict)
    evidence: dict[str, list[str]] = field(default_factory=dict)
    context_categories: list[str] = field(default_factory=list)
    context_category_labels: list[str] = field(default_factory=list)
    context_evidence: dict[str, list[str]] = field(default_factory=dict)
    review_flags: list[str] = field(default_factory=list)
    subject_matches: dict[str, list[ConceptMatch]] = field(default_factory=dict)
    context_matches: dict[str, list[ConceptMatch]] = field(default_factory=dict)
    inherited_categories: set[str] = field(default_factory=set)

    def has_valid_dates(self, minimum: int, maximum: int) -> bool:
        if self.start_year is None:
            return False
        end = self.start_year if self.end_year is None else self.end_year
        return minimum <= self.start_year <= end <= maximum

    @property
    def record_uid(self) -> str:
        """Source, sheet and physical row identify a record within a workbook."""
        return f"{self.source_id}:{self.sheet_name}:{self.excel_row}"
