from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.enums import PronunciationMatchType


@dataclass(frozen=True, slots=True)
class PronunciationRuleSpec:
    source: str
    replacement: str
    match_type: PronunciationMatchType = PronunciationMatchType.WHOLE_WORD
    case_sensitive: bool = False
    priority: int = 100


@dataclass(frozen=True, slots=True)
class PronunciationResult:
    text: str
    replacements: int


class PronunciationEngine:
    def apply(
        self,
        text: str,
        rules: list[PronunciationRuleSpec] | tuple[PronunciationRuleSpec, ...],
    ) -> PronunciationResult:
        output = text
        replacement_count = 0
        for rule in sorted(rules, key=lambda item: (item.priority, -len(item.source))):
            output, count = self._apply_rule(output, rule)
            replacement_count += count
        return PronunciationResult(text=output, replacements=replacement_count)

    @staticmethod
    def _apply_rule(text: str, rule: PronunciationRuleSpec) -> tuple[str, int]:
        flags = 0 if rule.case_sensitive else re.IGNORECASE
        if rule.match_type is PronunciationMatchType.REGEX:
            pattern = re.compile(rule.source, flags)
        elif rule.match_type is PronunciationMatchType.WHOLE_WORD:
            pattern = re.compile(rf"(?<!\w){re.escape(rule.source)}(?!\w)", flags)
        else:
            pattern = re.compile(re.escape(rule.source), flags)
        return pattern.subn(rule.replacement, text)
