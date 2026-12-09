"""Lecture du classeur : chaque onglet devient une liste de dictionnaires."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

SHEETS = (
    "CONFIG", "PAGES", "DOMAINES", "COLLECTIONS", "LIVRES",
    "AUTEURS", "CONTRIBUTIONS", "OFFRES", "PRESSE", "ACTUS",
)


@dataclass
class Workbook:
    path: Path
    sheets: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)

    def rows(self, name: str) -> list[dict[str, Any]]:
        return self.sheets.get(name, [])


def _read_sheet(ws) -> list[dict[str, Any]]:
    it = ws.iter_rows(values_only=True)
    try:
        header = next(it)
    except StopIteration:
        return []
    keys = [str(h).strip() if h is not None else "" for h in header]
    out: list[dict[str, Any]] = []
    for excel_row, values in enumerate(it, start=2):
        if values is None or all(v is None or str(v).strip() == "" for v in values):
            continue
        rec = {k: v for k, v in zip(keys, values) if k}
        rec["_row"] = excel_row
        out.append(rec)
    return out


def read_workbook(path: Path) -> Workbook:
    path = Path(path)
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        by_upper = {name.upper(): name for name in wb.sheetnames}
        result = Workbook(path=path)
        for sheet in SHEETS:
            real = by_upper.get(sheet)
            if real is None:
                result.missing.append(sheet)
                result.sheets[sheet] = []
            else:
                result.sheets[sheet] = _read_sheet(wb[real])
        return result
    finally:
        wb.close()
