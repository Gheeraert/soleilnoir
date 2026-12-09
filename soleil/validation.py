"""Signalements produits pendant la lecture du classeur."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

BLOCKING = "bloquant"
WARNING = "alerte"
INFO = "info"


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    sheet: str
    row: int | None
    message: str


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)

    def add(self, severity: str, code: str, sheet: str, row: int | None, message: str) -> None:
        self.issues.append(Issue(severity, code, sheet, row, message))

    def block(self, code: str, sheet: str, row: int | None, message: str) -> None:
        self.add(BLOCKING, code, sheet, row, message)

    def warn(self, code: str, sheet: str, row: int | None, message: str) -> None:
        self.add(WARNING, code, sheet, row, message)

    @property
    def blocking(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == BLOCKING]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == WARNING]

    def write_csv(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["gravité", "code", "onglet", "ligne", "message"])
            for i in self.issues:
                w.writerow([i.severity, i.code, i.sheet, i.row or "", i.message])

    def summary(self) -> str:
        return f"{len(self.blocking)} erreur(s) bloquante(s), {len(self.warnings)} alerte(s)"
