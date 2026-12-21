"""Validate tracked repository inputs without following external paths."""

import argparse
import json
import posixpath
import re
import subprocess
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

DEVICE = re.compile(r"^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)", re.I)
SENSITIVE = re.compile(
    r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{36,}"
    r"|github_pat_[A-Za-z0-9_]{50,}|(?:AKIA|ASIA)[A-Z0-9]{16}"
    r"|[A-Z]:[\\/](?:Users|Documents and Settings)[\\/][^\\/\s<>]+[\\/]",
    re.I,
)
TEXT = {
    ".md",
    ".py",
    ".cpp",
    ".h",
    ".hpp",
    ".txt",
    ".cmake",
    ".ps1",
    ".yml",
    ".yaml",
    ".json",
    ".toml",
    ".lock",
    ".qml",
    ".js",
    ".ts",
    ".ini",
    ".sh",
    ".cfg",
}
BLOCK = {"thesis", "research", ".venv", ".env", "id_rsa", "id_ed25519", "cmakeuserpresets.json"}
PRIVATE = {".pem", ".pfx", ".key", ".p12", ".doc", ".docx", ".kdbx", ".ppk"}


def inventory(local: bool = False) -> set[str]:
    args = ["git", "ls-files", "-z", "--cached"]
    if local:
        args.extend(["--others", "--exclude-standard"])
    return set(subprocess.check_output(args).decode("utf-8").split("\0")) - {""}


def docs_only(paths: list[str]) -> bool:
    return bool(paths) and all(
        ("/" not in p and p.endswith(".md"))
        or (p.startswith("docs/") and p.endswith((".md", ".png", ".jpg", ".svg")))
        for p in paths
    )


def path_errors(files: set[str], release: bool) -> list[str]:
    errors = []
    seen: dict[str, str] = {}
    for name in sorted(files):
        parts = name.split("/")
        for i, part in enumerate(parts, 1):
            prefix = "/".join(parts[:i])
            key = unicodedata.normalize("NFC", prefix).casefold()
            if seen.setdefault(key, prefix) != prefix:
                errors.append(f"Case collision: {prefix!r}")
            if (
                not part
                or part.endswith((" ", "."))
                or DEVICE.match(part)
                or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
            ):
                errors.append(f"Invalid Windows path: {prefix!r}")
            if (
                part.lower() in BLOCK
                or Path(part).suffix.lower() in PRIVATE
                or (part.lower().startswith(".env.") and part != ".env.example")
            ):
                errors.append(f"Private path: {prefix!r}")
        if parts[-1] == ".gitkeep":
            folder = name.removesuffix(".gitkeep")
            if release or not folder or any(p.startswith(folder) and p != name for p in files):
                errors.append(f"Forbidden or redundant placeholder: {name!r}")
    return errors


def repository(files: set[str], release: bool) -> list[str]:
    errors = path_errors(files, release)
    for name in sorted(files):
        path = Path(name)
        if path.is_symlink() or not path.is_file():
            errors.append(f"Missing file or symbolic link: {name!r}")
            continue
        if path.name == ".gitkeep" and path.stat().st_size:
            errors.append(f"Nonempty placeholder: {name!r}")
        if path.suffix.lower() in TEXT or not path.suffix:
            try:
                text = path.read_text(encoding="utf-8-sig")
                if path.suffix == ".json":
                    json.loads(text)
            except UnicodeDecodeError as error:
                errors.append(f"Invalid UTF-8 in {name!r} at byte {error.start}")
                continue
            except json.JSONDecodeError as error:
                errors.append(f"Invalid JSON in {name!r} at {error.lineno}:{error.colno}")
                continue
            if SENSITIVE.search(text) or re.search(r"^(?:<{7}|>{7}|\|{7})(?:\s|$)", text, re.M):
                errors.append(f"Possible secret, local user path or conflict marker: {name!r}")
    if release:
        for name in ("LICENSE", "NOTICE", "CHANGELOG.md"):
            if name not in files or not Path(name).stat().st_size:
                errors.append(f"Missing distribution metadata: {name}")
    return errors


def markdown(files: set[str]) -> list[str]:
    pages = {}
    anchors: dict[str, set[str]] = {}
    errors = []
    for name in sorted(files):
        if not name.endswith(".md"):
            continue
        text = Path(name).read_text(encoding="utf-8-sig")
        body = re.sub(r"^(```|~~~).*?^\1[ \t]*$", "", text, flags=re.M | re.S)
        pages[name] = re.sub(r"`[^`\n]+`", "", body)
        headings = re.findall(r"^#{1,6}\s+(.+)$", body, re.M)
        anchors[name] = {
            re.sub(r"[^\w\- ]", "", title.lower().strip()).replace(" ", "-") for title in headings
        }
    if "README.md" not in pages or "docs/README.md" not in pages:
        errors.append("Missing documentation entry point")
    for name, body in pages.items():
        for raw in re.findall(r"\]\(\s*<?([^\s)>]+)>?(?:\s+['\"][^)]*['\"])?\s*\)", body):
            link = urlsplit(raw)
            if link.scheme in ("http", "https", "mailto"):
                continue
            dest = unquote(link.path)
            target = (
                posixpath.normpath(posixpath.join(posixpath.dirname(name), dest)) if dest else name
            )
            if (
                link.scheme
                or link.netloc
                or "\\" in dest
                or target.startswith("/")
                or (target not in files and not any(p.startswith(target + "/") for p in files))
                or (
                    target in anchors
                    and link.fragment
                    and unquote(link.fragment).lower() not in anchors[target]
                )
            ):
                errors.append(f"Broken local link in {name!r}: {raw!r}")
    print(f"Checked {len(pages)} Markdown files")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["repository", "docs", "scope", "release"])
    parser.add_argument("--local", action="store_true", help="Include non-ignored untracked files")
    args = parser.parse_args()
    if args.mode == "scope":
        import os

        base = os.environ["BASE_SHA"]
        if not re.fullmatch(r"[0-9a-f]{40}", base):
            raise SystemExit("Invalid PR base")
        paths = (
            subprocess.check_output(
                ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--"]
            )
            .decode()
            .split("\0")[:-1]
        )
        print("windows=" + str(not docs_only(paths)).lower())
        return
    files = inventory(args.local)
    if not files:
        raise SystemExit("Empty repository inventory")
    print(f"Inspecting {len(files)} files")
    errors = markdown(files) if args.mode == "docs" else repository(files, args.mode == "release")
    if errors:
        for error in errors:
            print(error)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
