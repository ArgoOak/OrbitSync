# Contributing

Start with the [current milestone](docs/planning/STATUS.md) and [development rules](docs/development/Git工作流.md). Pick a task with satisfied prerequisites. Keep a review focused on one behavior. See [CI checks](docs/deployment/持续集成与发布流程.md) for local commands. Use a conventional PR title such as `fix: handle empty selections` (100 characters maximum).

Fork the project, start a branch such as `feature/version-info` from the upstream `develop` branch, and open a pull request against `develop`. Use one of `feature`, `fix`, `refactor`, `test`, `docs`, `perf`, `build`, `ci` or `chore` followed by a single task name. Extract reusable work from `spike` branches into task branches. The maintainer handles releases and hotfixes. Only same-repository `release/*` or `hotfix/*` pull requests may enter `master`.

1. Use a topic branch for cross-module changes. Preserve unrelated edits.
2. Describe the motivating scenario, requirement ID, decision record and compatibility impact.
3. Review staged paths with `git diff --cached --name-status` and run `git diff --cached --check`. Report the actual tests, OS and toolchain. Name the checks you could not run.
4. Include a deterministic example for solver changes or screenshots at two scales for UI changes. Synthetic datasets only.
5. Follow the [directory rules](AGENTS.md#目录占位) when adding, moving or removing files. Update the relevant task and documentation. Do not commit local paths, keys, private research data, or machine-specific presets.

Implementation comments and Python docstrings use English. Design documents and commit summaries use Chinese. Check the [security policy](SECURITY.md) before reporting vulnerabilities.
