"""Version-one application contracts. This module has no GUI dependencies.

Identity, selection, commands and result queries have one owner each. Adapters
must validate their complete input before mutating authoritative project state.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


class EventHook(Generic[T]):
    def __init__(self) -> None:
        self._listeners: list[Callable[[T], None]] = []

    def subscribe(self, callback: Callable[[T], None]) -> Callable[[], None]:
        self._listeners.append(callback)

        def unsubscribe() -> None:
            if callback in self._listeners:
                self._listeners.remove(callback)
        return unsubscribe

    def emit(self, value: T) -> None:
        for callback in tuple(self._listeners):
            callback(value)


class EntityKind(str, Enum):
    SURFACE = "surface"
    MATERIAL = "material"
    SOURCE = "source"
    POINT_RECEIVER = "point_receiver"
    SURFACE_RECEIVER = "surface_receiver"
    FITTING_ZONE = "fitting_zone"
    VOLUME = "volume"
    METHOD = "method"
    OTHER = "other"


@dataclass(frozen=True)
class EntityRef:
    project_id: str
    scenario_id: str
    entity_id: str
    kind: EntityKind


@dataclass(frozen=True)
class PropertySpec:
    key: str
    label: str
    value_type: str
    unit: str = ""
    minimum: float | None = None
    maximum: float | None = None
    read_only: bool = False
    choices: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class PropertyValue:
    spec: PropertySpec
    value: Any
    provenance: str = "project"


class ValueState(str, Enum):
    SHARED = "shared"
    MIXED = "mixed"
    MISSING = "missing"


@dataclass(frozen=True)
class SharedValue:
    state: ValueState
    value: Any = None


def shared_value(values: list[Any]) -> SharedValue:
    if not values or any(value is None for value in values):
        return SharedValue(ValueState.MISSING)
    if all(value == values[0] for value in values):
        return SharedValue(ValueState.SHARED, values[0])
    return SharedValue(ValueState.MIXED)


@dataclass(frozen=True)
class Entity:
    ref: EntityRef
    label: str
    properties: dict[str, PropertyValue] = field(default_factory=dict)
    native_key: str = ""


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    severity: Severity = Severity.ERROR
    entities: tuple[EntityRef, ...] = ()
    property_key: str | None = None
    method: str | None = None


class ValidationError(ValueError):
    def __init__(self, issues: str | list[ValidationIssue]) -> None:
        if isinstance(issues, str):
            issues = [ValidationIssue("invalid", issues)]
        self.issues = tuple(issues)
        super().__init__("; ".join(issue.message for issue in issues))


class SelectionModel:
    """The sole selection authority for the currently editable context."""
    def __init__(self, project_id: str, scenario_id: str,
                 validator: Callable[[EntityRef], None] | None = None) -> None:
        self.project_id, self.scenario_id = project_id, scenario_id
        self.changed: EventHook[tuple[EntityRef, ...]] = EventHook()
        self._items: tuple[EntityRef, ...] = ()
        self._validator = validator

    @property
    def items(self) -> tuple[EntityRef, ...]:
        return self._items

    def set(self, items: list[EntityRef] | tuple[EntityRef, ...]) -> None:
        unique = tuple(dict.fromkeys(items))
        if any(item.project_id != self.project_id or
               item.scenario_id != self.scenario_id for item in unique):
            raise ValidationError("Selection belongs to a different project or scenario")
        if self._validator is not None:
            for item in unique:
                self._validator(item)
        if unique != self._items:
            self._items = unique
            self.changed.emit(unique)


@dataclass
class EditCommand:
    label: str
    apply: Callable[[], None]
    revert: Callable[[], None]


class CommandStack:
    """Atomic user-intention commands; callers prepare validated deltas first."""
    def __init__(self) -> None:
        self.changed: EventHook[None] = EventHook()
        self._commands: list[EditCommand] = []
        self._index = 0
        self._clean_index: int | None = 0
        self._groups: list[list[EditCommand]] = []

    @property
    def dirty(self) -> bool:
        return self._clean_index != self._index

    @property
    def undo_label(self) -> str:
        return self._commands[self._index - 1].label if self._index else ""

    @property
    def redo_label(self) -> str:
        return self._commands[self._index].label if self._index < len(self._commands) else ""

    def execute(self, command: EditCommand) -> None:
        command.apply()
        if self._groups:
            self._groups[-1].append(command)
            return
        self._record(command)

    def _record(self, command: EditCommand) -> None:
        if self._clean_index is not None and self._clean_index > self._index:
            self._clean_index = None
        del self._commands[self._index:]
        self._commands.append(command)
        self._index += 1
        self.changed.emit(None)

    @contextmanager
    def transaction(self, label: str):
        """Apply validated component commands as one observable, reversible edit."""
        commands=[];self._groups.append(commands)
        try:
            yield
        except BaseException:
            self._groups.pop()
            for command in reversed(commands):command.revert()
            raise
        else:
            self._groups.pop()
            if not commands:return
            def apply():
                done=[]
                try:
                    for c in commands:c.apply();done.append(c)
                except BaseException:
                    for c in reversed(done):c.revert()
                    raise
            def revert():
                for c in reversed(commands):c.revert()
            combined=EditCommand(label,apply,revert)
            if self._groups:self._groups[-1].append(combined)
            else:self._record(combined)

    def undo(self) -> None:
        if self._index:
            self._commands[self._index - 1].revert()
            self._index -= 1
            self.changed.emit(None)

    def redo(self) -> None:
        if self._index < len(self._commands):
            self._commands[self._index].apply()
            self._index += 1
            self.changed.emit(None)

    def mark_clean(self) -> None:
        self._clean_index = self._index
        self.changed.emit(None)


@dataclass(frozen=True)
class GeometryCorrespondence:
    old: tuple[EntityRef, ...]
    new: tuple[EntityRef, ...]
    relation: str  # matched/new/removed/split/merged/ambiguous
    evidence: str


@dataclass(frozen=True)
class EngineCapabilities:
    method_id: str
    label: str
    requires_mesh: bool
    outputs: tuple[str, ...]
    supports_fitting_zones: bool = False
    supports_directivity: bool = False


@dataclass(frozen=True)
class ArtifactRecord:
    relative_path: str
    sha256: str
    size: int


@dataclass(frozen=True)
class RunSnapshot:
    run_id: str
    project_id: str
    scenario_id: str
    directory: Path
    method_id: str
    executable: Path
    executable_sha256: str
    artifacts: tuple[ArtifactRecord, ...]
    expected_outputs: tuple[str, ...]
    created_at: str
    provenance: str = "captured"
    runtime_identity: str = ""


class JobState(str, Enum):
    QUEUED = "queued"
    VALIDATING = "validating"
    PREPARING = "preparing"
    MESHING = "meshing"
    RUNNING = "running"
    POSTPROCESSING = "postprocessing"
    SUCCEEDED = "succeeded"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


TERMINAL_STATES = frozenset({JobState.SUCCEEDED, JobState.CANCELLED,
                            JobState.FAILED, JobState.INTERRUPTED})


@dataclass(frozen=True)
class JobEvent:
    run_id: str
    state: JobState
    message: str = ""
    progress: float | None = None
    timestamp: str = ""


@dataclass(frozen=True)
class ProcessStage:
    state: JobState
    argv: tuple[str, ...]
    expected_outputs: tuple[str, ...] = ()
    python: bool = False


@dataclass(frozen=True)
class Quantity:
    quantity_id: str
    label: str
    unit: str
    reference: str | None
    weighting: str = "unknown"
    source_basis: str = "unknown"
    receiver_domain: str = "unknown"
    bandwidth: str = "unknown"
    temporal_convention: str = "unknown"
    derivation: str = "raw"
    aggregation: str = "none"


@dataclass(frozen=True)
class ResultColumn:
    label: str
    values: tuple[float | int | str | None, ...]
    quantity: Quantity | None = None
    axis: str | None = None


@dataclass(frozen=True)
class ResultDataset:
    dataset_id: str
    run_id: str
    path: Path
    columns: tuple[ResultColumn, ...]
    integrity_sha256: str
    provenance: str = "unknown"
    receiver_id: str | None = None
    position: tuple[float, float, float] | None = None
    validity: str = "valid"


@dataclass(frozen=True)
class ResultQuery:
    run_id: str | None = None
    dataset_id: str | None = None
    quantity_id: str | None = None
    band_hz: float | None = None
    source_id: str | None = None
    receiver_id: str | None = None
    time_index: int | None = None


class ResultQueryController:
    """One shared query; a generation token rejects stale asynchronous loads."""
    def __init__(self) -> None:
        self.query = ResultQuery()
        self.generation = 0
        self.changed: EventHook[ResultQuery] = EventHook()
        self.loaded: EventHook[ResultDataset] = EventHook()
        self.dataset: ResultDataset | None = None

    def set(self, query: ResultQuery) -> int:
        if query != self.query:
            self.query = query
            self.generation += 1
            self.dataset = None
            self.changed.emit(query)
        return self.generation

    def accept(self, generation: int, dataset: ResultDataset) -> bool:
        if generation != self.generation or dataset.run_id != self.query.run_id or \
                (self.query.dataset_id is not None and dataset.dataset_id != self.query.dataset_id):
            return False
        if self.query.receiver_id is not None and dataset.receiver_id != self.query.receiver_id:
            return False
        self.dataset = dataset
        self.loaded.emit(dataset)
        return True


@dataclass(frozen=True)
class ExportRequest:
    run_ids: tuple[str, ...]
    dataset_ids: tuple[str, ...]
    destination: Path
    format: str = "csv"
    exact: bool = True


@dataclass(frozen=True)
class ExtensionAction:
    action_id: str
    label: str
    api_version: int
    entity_kinds: tuple[EntityKind, ...]
    callback: Callable[..., Any]
