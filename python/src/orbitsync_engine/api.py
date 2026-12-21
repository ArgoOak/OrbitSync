"""Read installed engine metadata without initializing a solver or a GUI."""

import platform
from dataclasses import dataclass
from importlib.metadata import version

DISTRIBUTION = "orbitsync-engine"
__version__ = version(DISTRIBUTION)


@dataclass(frozen=True, slots=True)
class EngineInfo:
    """Package and Python runtime identifiers for diagnostics."""

    name: str
    version: str
    python_implementation: str
    python_version: str


def get_engine_info() -> EngineInfo:
    """Return the same identifiers used by the CLI and module entry points."""
    return EngineInfo(
        name=DISTRIBUTION,
        version=__version__,
        python_implementation=platform.python_implementation(),
        python_version=platform.python_version(),
    )
