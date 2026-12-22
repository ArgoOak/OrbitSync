"""Keep scenario coordinates separate from algorithm progress."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType


@dataclass(frozen=True, slots=True)
class IndexSet:
    """Map unique string IDs to zero-based positions in snapshot order."""

    ids: tuple[str, ...]
    _positions: Mapping[str, int] = field(init=False, repr=False, compare=False)

    def __init__(self, ids: Sequence[str]) -> None:
        if isinstance(ids, (str, bytes, bytearray)) or not isinstance(ids, Sequence):
            raise TypeError("Expected an ordered sequence of IDs")
        ordered = tuple(ids)
        positions: dict[str, int] = {}
        for position, identifier in enumerate(ordered):
            if not isinstance(identifier, str):
                raise TypeError(f"Expected a string ID at position {position}")
            if not identifier or identifier.strip() != identifier:
                raise ValueError(f"Empty or untrimmed ID at position {position}")
            if identifier in positions:
                raise ValueError(
                    f"Duplicate ID at positions {positions[identifier]} and {position}"
                )
            positions[identifier] = position
        object.__setattr__(self, "ids", ordered)
        object.__setattr__(self, "_positions", MappingProxyType(positions))

    def __len__(self) -> int:
        return len(self.ids)

    def position(self, identifier: str) -> int:
        """Return the zero-based position, raising KeyError for an unknown ID."""
        return self._positions[identifier]

    def id_at(self, position: int) -> str:
        """Return an ID, rejecting negative positions and non-integer inputs."""
        if isinstance(position, bool) or not isinstance(position, int):
            raise TypeError("Expected an integer position")
        if position < 0 or position >= len(self):
            raise IndexError(position)
        return self.ids[position]


@dataclass(frozen=True, slots=True, kw_only=True)
class ScenarioIndices:
    """Freeze the satellite, task, station and slot axes of one scenario."""

    satellites: IndexSet
    tasks: IndexSet
    stations: IndexSet
    slots: IndexSet

    def __init__(
        self,
        *,
        satellites: Sequence[str],
        tasks: Sequence[str],
        stations: Sequence[str],
        slots: Sequence[str],
    ) -> None:
        object.__setattr__(self, "satellites", IndexSet(satellites))
        object.__setattr__(self, "tasks", IndexSet(tasks))
        object.__setattr__(self, "stations", IndexSet(stations))
        object.__setattr__(self, "slots", IndexSet(slots))


@dataclass(frozen=True, slots=True, kw_only=True)
class IterationIndex:
    """Locate one outer, CBBA or ADMM event independently of physical time."""

    outer: int
    cbba_round: int | None = None
    admm_step: int | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("outer", self.outer),
            ("cbba_round", self.cbba_round),
            ("admm_step", self.admm_step),
        ):
            if value is None and name != "outer":
                continue
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError(f"{name} must be an integer")
            if value < 0:
                raise ValueError(f"{name} must be non-negative")
        if self.cbba_round is not None and self.admm_step is not None:
            raise ValueError("An event cannot belong to both CBBA and ADMM")
