"""Package only tested Core SDK inputs. No credentials or GitHub writes."""

import hashlib
import os
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def package(inputs: Path, output: Path, tag: str, commit: str) -> Path:
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-(?:alpha|beta|rc)\.[1-9]\d*)?", tag):
        raise ValueError("Expected a Janus version tag")
    if not re.fullmatch("[0-9a-f]{40}", commit) or commit == "0" * 40:
        raise ValueError("Expected a commit SHA")
    core = inputs / "libs/core/include/OrbitSync/Core"
    files = {
        "LICENSE": inputs / "LICENSE",
        "NOTICE": inputs / "NOTICE",
        "lib/OrbitSyncCore.lib": inputs / "build/windows-msvc-release/libs/core/OrbitSyncCore.lib",
        **{f"include/OrbitSync/Core/{p.name}": p for p in core.glob("*.hpp")},
    }
    if "include/OrbitSync/Core/BuildInfo.hpp" not in files:
        raise ValueError("Missing Core API")
    if any(not p.is_file() or p.is_symlink() or not p.stat().st_size for p in files.values()):
        raise ValueError("Incomplete SDK inputs")
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"OrbitSyncCore-{tag}-windows-x64.zip"
    with ZipFile(archive, "x", ZIP_DEFLATED) as bundle:
        for name, source in sorted(files.items()):
            bundle.write(source, name)
        bundle.writestr("VERSION.txt", f"{tag}\n{commit}\n")
    with ZipFile(archive) as bundle:
        if bundle.testzip() or set(bundle.namelist()) != set(files) | {"VERSION.txt"}:
            raise ValueError("Invalid SDK archive")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output / "SHA256SUMS").write_text(
        f"{digest}  {archive.name}\n", encoding="ascii", newline="\n"
    )
    return archive


if __name__ == "__main__":
    print(
        package(Path("inputs"), Path("dist"), os.environ["GITHUB_REF_NAME"], os.environ["EXPECTED"])
    )
