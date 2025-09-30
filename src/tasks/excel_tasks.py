"""Task definitions for orchestrating Excel workloads."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, MutableMapping, Optional, Sequence

from ..orchestration.orchestrator import Orkestra, TaskContext
from ..excel.workbook import ReadRequest, WorkbookManager, WriteRequest


@dataclass
class ExcelWorkflowConfig:
    """Configuration container for the Excel orchestration workflow."""

    workbook_path: Path
    data_only: bool = False
    create_if_missing: bool = True
    read_requests: Sequence[ReadRequest] = field(default_factory=tuple)
    write_requests: Sequence[WriteRequest] = field(default_factory=tuple)
    save_path: Optional[Path] = None


def register_excel_workflow(
    orchestrator: Orkestra,
    *,
    config_key: str = "excel_config",
    manager_key: str = "workbook_manager",
) -> None:
    """Register tasks implementing the Excel workflow on the orchestrator."""

    @orchestrator.task("load_workbook", description="Load the Excel workbook from disk")
    async def load_workbook(context: TaskContext) -> WorkbookManager:
        config = _get_config(context.shared, config_key)
        manager = WorkbookManager(config.workbook_path, data_only=config.data_only)
        await manager.load(create_if_missing=config.create_if_missing)
        context.shared[manager_key] = manager
        return manager

    @orchestrator.task(
        "read_cells",
        dependencies=("load_workbook",),
        description="Read configured ranges from the workbook",
    )
    async def read_cells(context: TaskContext) -> List[List[List[object]]]:
        config = _get_config(context.shared, config_key)
        manager = _get_manager(context.shared, manager_key)
        if not config.read_requests:
            return []
        return await manager.read(config.read_requests)

    @orchestrator.task(
        "write_cells",
        dependencies=("load_workbook",),
        description="Write configured ranges to the workbook",
    )
    async def write_cells(context: TaskContext) -> Sequence[WriteRequest]:
        config = _get_config(context.shared, config_key)
        manager = _get_manager(context.shared, manager_key)
        if not config.write_requests:
            return ()
        return await manager.write(config.write_requests)

    @orchestrator.task(
        "save_workbook",
        dependencies=("load_workbook", "write_cells"),
        description="Persist the workbook to disk",
    )
    async def save_workbook(context: TaskContext) -> Path:
        config = _get_config(context.shared, config_key)
        manager = _get_manager(context.shared, manager_key)
        target_path = config.save_path or config.workbook_path
        return await manager.save(path=target_path)


# ----------------------------------------------------------------------
def _get_config(shared: MutableMapping[str, object], key: str) -> ExcelWorkflowConfig:
    try:
        config = shared[key]
    except KeyError as exc:  # pragma: no cover - guard clause
        raise KeyError(
            "Excel workflow configuration missing from shared context"
        ) from exc

    if not isinstance(config, ExcelWorkflowConfig):  # pragma: no cover - guard clause
        raise TypeError("Shared configuration must be an ExcelWorkflowConfig instance")
    return config


def _get_manager(shared: MutableMapping[str, object], key: str) -> WorkbookManager:
    try:
        manager = shared[key]
    except KeyError as exc:  # pragma: no cover - guard clause
        raise KeyError("Workbook manager missing from shared context") from exc

    if not isinstance(manager, WorkbookManager):  # pragma: no cover - guard clause
        raise TypeError("Shared manager must be a WorkbookManager instance")
    return manager


__all__ = ["ExcelWorkflowConfig", "register_excel_workflow"]
