"""Asynchronous orchestration utilities.

This module implements the :class:`Orkestra` class which provides a
minimal-yet-featureful orchestration layer for asynchronous workloads.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, Iterable, MutableMapping, Optional, Sequence
import asyncio


@dataclass
class TaskContext:
    """Context passed to task factories during execution.

    Attributes
    ----------
    name:
        Name of the task being executed.
    dependencies:
        Mapping of dependency task names to their computed results.
    shared:
        Shared mutable mapping that can be used to exchange information
        between tasks.
    orchestrator:
        Reference to the orchestrator executing the task. This allows
        advanced scenarios such as registering additional tasks at
        runtime.
    """

    name: str
    dependencies: MutableMapping[str, Any]
    shared: MutableMapping[str, Any]
    orchestrator: "Orkestra"


@dataclass
class TaskSpec:
    """Definition of a task known by :class:`Orkestra`."""

    name: str
    factory: Callable[[TaskContext], Awaitable[Any]]
    dependencies: Sequence[str] = field(default_factory=tuple)
    description: Optional[str] = None


class Orkestra:
    """A lightweight asynchronous task orchestrator.

    The orchestrator works with dependency aware tasks. Each task is
    defined by an asynchronous factory function returning the result of
    that task. When :meth:`run` is invoked the orchestrator resolves the
    dependency graph and schedules all required tasks using ``asyncio``.
    Results are cached so repeated dependencies do not trigger duplicate
    computation.
    """

    def __init__(self) -> None:
        self._tasks: Dict[str, TaskSpec] = {}
        self._results: Dict[str, Any] = {}
        self._locks: Dict[str, asyncio.Lock] = {}

    # ------------------------------------------------------------------
    # Registration utilities
    # ------------------------------------------------------------------
    def add_task(
        self,
        name: str,
        factory: Callable[[TaskContext], Awaitable[Any]],
        *,
        dependencies: Optional[Iterable[str]] = None,
        description: Optional[str] = None,
    ) -> None:
        """Register a new task with the orchestrator.

        Parameters
        ----------
        name:
            Unique identifier for the task.
        factory:
            Asynchronous callable producing the result of the task.
        dependencies:
            Optional iterable of task names that must be completed before
            this task executes.
        description:
            Optional human readable description, mainly for debugging and
            documentation purposes.
        """

        if name in self._tasks:
            raise ValueError(f"Task '{name}' already registered")

        deps = tuple(dependencies or ())
        self._tasks[name] = TaskSpec(name=name, factory=factory, dependencies=deps, description=description)
        self._locks[name] = asyncio.Lock()

    def task(
        self,
        name: str,
        *,
        dependencies: Optional[Iterable[str]] = None,
        description: Optional[str] = None,
    ) -> Callable[[Callable[[TaskContext], Awaitable[Any]]], Callable[[TaskContext], Awaitable[Any]]]:
        """Decorator-style API for registering tasks."""

        def decorator(factory: Callable[[TaskContext], Awaitable[Any]]):
            self.add_task(name, factory, dependencies=dependencies, description=description)
            return factory

        return decorator

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    async def _execute_task(
        self,
        name: str,
        *,
        shared: MutableMapping[str, Any],
        visited: Optional[set[str]] = None,
    ) -> Any:
        if name not in self._tasks:
            raise KeyError(f"Task '{name}' is not registered")

        if name in self._results:
            return self._results[name]

        visited = visited or set()
        if name in visited:
            raise RuntimeError(f"Circular dependency detected at task '{name}'")
        visited.add(name)

        spec = self._tasks[name]
        dependencies: Dict[str, Any] = {}

        for dep in spec.dependencies:
            dependencies[dep] = await self._execute_task(dep, shared=shared, visited=visited)

        lock = self._locks[name]
        async with lock:
            # Check result again after acquiring lock in case another
            # concurrent coroutine has already produced it.
            if name in self._results:
                visited.discard(name)
                return self._results[name]

            context = TaskContext(name=name, dependencies=dependencies, shared=shared, orchestrator=self)
            result = await spec.factory(context)
            self._results[name] = result
            visited.discard(name)
            return result

    async def run(
        self,
        *,
        targets: Optional[Sequence[str]] = None,
        context: Optional[MutableMapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute the requested targets and return their results.

        Parameters
        ----------
        targets:
            Optional collection specifying which tasks should be executed.
            If omitted, all known tasks are considered targets.
        context:
            Optional mutable mapping shared across tasks. When omitted, a
            new dictionary is created. Tasks can use this to exchange
            configuration or results that do not belong to the task output
            itself.
        """

        shared: MutableMapping[str, Any] = context or {}
        self._results.clear()

        target_names = tuple(targets or self._tasks.keys())
        results: Dict[str, Any] = {}

        for name in target_names:
            results[name] = await self._execute_task(name, shared=shared)

        return results

    def describe(self) -> Dict[str, TaskSpec]:
        """Return a dictionary describing all registered tasks."""

        return dict(self._tasks)


__all__ = ["Orkestra", "TaskContext", "TaskSpec"]
