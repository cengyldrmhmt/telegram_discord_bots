"""Asynchronous helpers built on top of :mod:`openpyxl`."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Sequence, Any, Optional

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
except ModuleNotFoundError as exc:  # pragma: no cover - import guard
    raise ModuleNotFoundError(
        "The 'openpyxl' package is required. Install it with 'pip install openpyxl'."
    ) from exc


@dataclass
class WriteRequest:
    """Describes a range of values to write into a worksheet."""

    sheet: str
    start_cell: str
    values: Sequence[Sequence[Any]]


@dataclass
class ReadRequest:
    """Describes a range to read from a worksheet."""

    sheet: str
    cell_range: str


class WorkbookManager:
    """Wraps an :class:`openpyxl.Workbook` instance with async utilities."""

    def __init__(self, path: Path, *, data_only: bool = False) -> None:
        self.path = Path(path)
        self.data_only = data_only
        self._workbook: Optional[Workbook] = None

    # ------------------------------------------------------------------
    async def load(self, *, create_if_missing: bool = True) -> Workbook:
        """Load the workbook from disk, optionally creating a new one."""

        def _load() -> Workbook:
            if self.path.exists():
                return load_workbook(self.path, data_only=self.data_only)
            if not create_if_missing:
                raise FileNotFoundError(f"Workbook '{self.path}' not found")
            workbook = Workbook()
            workbook.save(self.path)
            return load_workbook(self.path, data_only=self.data_only)

        self._workbook = await asyncio.to_thread(_load)
        return self._workbook

    # ------------------------------------------------------------------
    async def read(self, requests: Iterable[ReadRequest]) -> List[List[List[Any]]]:
        """Read one or more ranges from the workbook.

        Returns a list containing the matrix for each request in the
        provided order.
        """

        workbook = await self._ensure_workbook()

        def _read() -> List[List[List[Any]]]:
            results: List[List[List[Any]]] = []
            for request in requests:
                sheet = workbook[request.sheet]
                matrix: List[List[Any]] = []
                for row in sheet[request.cell_range]:
                    matrix.append([cell.value for cell in row])
                results.append(matrix)
            return results

        return await asyncio.to_thread(_read)

    # ------------------------------------------------------------------
    async def write(self, requests: Iterable[WriteRequest]) -> List[WriteRequest]:
        """Write the provided values to the workbook."""

        workbook = await self._ensure_workbook()

        def _write() -> List[WriteRequest]:
            written: List[WriteRequest] = []
            for request in requests:
                sheet = workbook[request.sheet]
                start_col_letter, start_row = coordinate_from_string(request.start_cell)
                start_col = column_index_from_string(start_col_letter)
                for row_offset, row in enumerate(request.values):
                    for col_offset, value in enumerate(row):
                        sheet.cell(row=start_row + row_offset, column=start_col + col_offset, value=value)
                written.append(request)
            return written

        return await asyncio.to_thread(_write)

    # ------------------------------------------------------------------
    async def save(self, *, path: Optional[Path] = None) -> Path:
        """Persist the workbook to disk."""

        workbook = await self._ensure_workbook()
        target_path = Path(path) if path else self.path

        def _save() -> Path:
            workbook.save(target_path)
            return target_path

        return await asyncio.to_thread(_save)

    # ------------------------------------------------------------------
    async def _ensure_workbook(self) -> Workbook:
        if self._workbook is None:
            raise RuntimeError("Workbook not loaded. Call 'load' first.")
        return self._workbook


__all__ = ["WorkbookManager", "ReadRequest", "WriteRequest"]
