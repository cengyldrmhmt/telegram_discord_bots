"""Example entry-point showcasing asynchronous Excel orchestration."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Sequence

from .excel.workbook import ReadRequest, WriteRequest
from .orchestration.orchestrator import Orkestra
from .tasks.excel_tasks import ExcelWorkflowConfig, register_excel_workflow


async def build_demo_workflow(targets: Sequence[str] | None = None) -> None:
    """Create a demo workflow that writes and reads values from Excel."""

    workbook_path = Path("data/demo.xlsx")
    workbook_path.parent.mkdir(parents=True, exist_ok=True)

    orchestrator = Orkestra()
    register_excel_workflow(orchestrator)

    config = ExcelWorkflowConfig(
        workbook_path=workbook_path,
        read_requests=[ReadRequest(sheet="Sheet", cell_range="A1:C2")],
        write_requests=[
            WriteRequest(
                sheet="Sheet",
                start_cell="A1",
                values=[
                    ["Task", "Owner", "Status"],
                    ["Write demo", "Async bot", "✅"],
                ],
            )
        ],
    )

    shared_context = {"excel_config": config}
    results = await orchestrator.run(targets=targets, context=shared_context)

    workbook_location = results.get("save_workbook")
    if workbook_location:
        print(f"Workbook saved to {workbook_location}")

    read_data = results.get("read_cells")
    if read_data:
        print("Read data from workbook:")
        for matrix in read_data:
            for row in matrix:
                print("\t".join(str(cell) if cell is not None else "" for cell in row))


if __name__ == "__main__":
    try:
        asyncio.run(build_demo_workflow(targets=("save_workbook", "read_cells")))
    except ModuleNotFoundError as exc:  # pragma: no cover - dependency feedback
        raise SystemExit(str(exc))
