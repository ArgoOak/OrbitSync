# Security policy

DB-001 is a design baseline. There is no supported production release yet.

If private vulnerability reporting is enabled, use the repository Security tab. Otherwise ask the maintainer for a private contact channel without publishing details. Include the affected commit, platform, expected behavior and minimal synthetic reproduction. Remove credentials, private archives, personal paths and memory dumps.

Treat imported projects as untrusted data. Never execute embedded code or install plugins while opening a project. Report an unexpected network call, a path escaping an extraction directory, or an unsigned update being accepted as a security issue.

See the [security design](docs/architecture/安全与隐私架构.md) for planned safeguards.
