from __future__ import annotations

import re
from dataclasses import dataclass
from functools import total_ordering

_VERSION_PATTERN = re.compile(
    r"^(?P<major>0|[1-9]\d*)"
    r"\.(?P<minor>0|[1-9]\d*)"
    r"\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z.-]+))?$"
)


@total_ordering
@dataclass(frozen=True, slots=True)
class ApplicationVersion:
    major: int
    minor: int
    patch: int
    prerelease: str | None = None

    @classmethod
    def parse(cls, value: str) -> ApplicationVersion:
        match = _VERSION_PATTERN.fullmatch(value.strip())

        if match is None:
            raise ValueError(f"Invalid application version: {value}")

        return cls(
            major=int(match.group("major")),
            minor=int(match.group("minor")),
            patch=int(match.group("patch")),
            prerelease=match.group("prerelease"),
        )

    def __str__(self) -> str:
        stable_version = f"{self.major}.{self.minor}.{self.patch}"

        if self.prerelease is None:
            return stable_version

        return f"{stable_version}-{self.prerelease}"

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, ApplicationVersion):
            return NotImplemented

        self_numbers = (
            self.major,
            self.minor,
            self.patch,
        )

        other_numbers = (
            other.major,
            other.minor,
            other.patch,
        )

        if self_numbers != other_numbers:
            return self_numbers < other_numbers

        if self.prerelease is None:
            return False

        if other.prerelease is None:
            return True

        return self.prerelease < other.prerelease


CURRENT_VERSION = ApplicationVersion.parse("8.0.0")
