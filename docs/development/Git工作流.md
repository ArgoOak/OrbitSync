# Git 工作流

## 分支与合并

| 分支 | 起点 | 用途及去向 |
|---|---|---|
| `master` | 长期保留 | 稳定版本，只接收同仓库的发布或热修复 PR |
| `develop` | 长期保留 | 日常整合，接收任务 PR 及同仓库发布、热修复或 `master` 回同步 |
| `feature/`、`fix/`、`refactor/`、`docs/`、`test/`、`perf/`、`build/`、`ci/`、`chore/` | `develop` | 后接单段任务名，完成检查后向 `develop` 提交 PR |
| `spike/<实验>` | `develop` | 只做探索，复用成果提取到普通任务分支，不能直接合入长期分支 |
| `release/X.Y.Z` | `develop` | 冻结、验收、合入 `master`，发布修正同步回 `develop` |
| `hotfix/X.Y.Z` | `master` | 生产修复合入 `master`，同步回 `develop` 并核对在途发布 |

任务名由小写 ASCII 字母、数字和分隔单词的单连字符组成，完整分支名最多 100 字符，不加用户名层。示例为 `feature/m01-t003-version-info`。外部贡献者通过 Fork 从普通任务分支向 `develop` 提交 PR。版本分支只用无前导零的三段数字，预发布后缀只放在标签中。

## 分支保护

上游采用 Janus v0.1.0 的组织规则。规则集限定引用操作与前缀，Janus 在 PR 时精确检查名称、仓库身份和合并方向。创建起点由开发者核对。仅提交工作流文件不会激活服务器端规则。

| 规则集 | 配置 |
|---|---|
| `protect-master` | 禁止删除和强推，必须走 PR、解决讨论、与目标同步，只允许 Merge commit。必需检查为 `janus-branch-policy-master`、`janus-governance`、`janus-quality` |
| `protect-develop` | 禁止删除和强推，必须走 PR、解决讨论，允许 Merge commit 或 Squash。必需检查为 `janus-branch-policy-develop`、`janus-governance`、`janus-quality` |
| `restrict-branch-names` | 只放行表内短期分支前缀，禁止重新创建长期分支 |
| `restrict-merge` | 两个长期分支仅指定维护者可通过 PR 更新，保护规则仍单独生效 |
| `restrict-release-management`、`protect-release-history` | 只有指定维护者能创建、更新和删除发布、热修复分支，任何人都不能强推 |
| `restrict-tag-names`、`restrict-tag-creation`、`protect-tag-history` | 只允许指定维护者创建 `v*`，禁止修改和删除 |

两个保护规则都不设绕过，所需批准数为 0，状态来源限定 GitHub Actions。合并授权使用 For pull requests only，发布分支管理与创建标签使用 Always allow，保留操作记录。合并前逐项核对必需检查，不跳过失败项。

## 提交与发布

1. 核对分支、差异和来源，只暂存任务路径。排除私人材料、凭据、编译输出和机器配置。
2. 按[目录占位规则](../../AGENTS.md#目录占位)核对文件，运行 `git diff --cached --check` 和对应检查。提交摘要使用中文。PR 标题采用 `类型(范围): 描述`，范围可省略，完整标题最多 100 字符，例如 `ci: 增加核心库构建检查`。
3. 采用 Janus Standard。标题不合规阻断，提交首行不合规给出警告。日常提交仍沿用同一格式。按[持续集成与发布流程](../deployment/持续集成与发布流程.md)验证版本、制品及发布条件。
4. 推送、发布、改写历史和删除重要内容按授权范围执行。

---

[文档地图](../README.md) · [当前进度](../planning/STATUS.md)
