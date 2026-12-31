# GitHub 平台操作（可选，官方 CLI）

默认使用 Gitee CLI。只有用户明确选择 GitHub CLI，或当前仓库的 remote 明确是 `github.com` 时才使用 `gh`。不要擅自切换远端或把 Gitee 仓库改操作到 GitHub；未安装或未登录时只提示用户一次性准备，不读取系统凭据、Cookie，也不使用浏览器自动化登录。

## 一次性准备

按 [GitHub CLI 官方说明](https://cli.github.com/) 安装；Windows 可使用：

```text
winget install --id GitHub.cli
gh auth login
gh auth status
```

确认 `gh auth status` 的输出显示已登录。也可由用户设置 `GH_TOKEN` 或 `GITHUB_TOKEN`；Token 使用最小必要权限，不要打印或写入仓库。不要执行 `gh auth token`。

## 通用约束

- 先检查 `gh --version` 与 `gh auth status`。未安装、未登录或登录失效时，只给出一次性安装/登录提示并等待用户处理。
- 在带 GitHub remote 的 Git 仓库中执行，或用 `-R owner/repo` 明确指定仓库。
- 列表、查看、diff、创建、评论、审查和合并都使用非交互参数；禁止 `--web`、`--editor` 或 `--admin`。创建 PR 必须传入 `--title`、`--body`、`--head`、`--base`，不要依赖交互提示。
- `gh pr list`、`gh pr view`、`gh pr diff` 是只读查询，可以直接执行。
- 创建/更新 PR、发评论、审查、合并等写操作必须遵守 SKILL 的“执行边界与提交确认”，先取得用户明确同意；合并前还必须完成本地评审面板和用户合并确认。
- GitHub 的审查通过、测试状态或可合并标记只是辅助记录，不能替代本地评审面板和用户确认。

## 常用命令

```text
gh pr list --state open --base doc --json number,title,headRefName,baseRefName,url --limit 100
gh pr view 1 --json number,title,state,headRefName,baseRefName,url,mergeable
gh pr diff 1

gh pr create --head doc-prd --base doc --title "补充产品需求文档" --body "文档变更说明"

gh pr comment 1 --body "技术评审通过：构建、测试和架构基线已核对。"
gh pr comment 1 --body "产品评审通过：范围和验收标准已核对。"

gh pr merge 1 --merge --delete-branch
```

- PR 编号先用 `gh pr list` / `gh pr view` 确认。
- 平台要求正式审查批准时才用 `gh pr review <编号> --approve --body "<结论>"`；否则在 PR 评论中记录技术评审和产品评审。测试结果写在评审评论中。
- 合并固定使用 `--merge` 保留合并记录，合并后删除任务分支；不使用 `--squash`、`--rebase` 或 `--admin`。只有用户已明确确认该 PR 的合并后才能执行。
- 遇到 `401/403` 报告登录或权限不足；遇到合并被保护规则、必需检查或冲突阻止时报告原因，不强制合并。

## 保护分支只读核验

GitHub 项目的分支保护使用 [check-github-branch-protection.py](../scripts/check-github-branch-protection.py) 做只读核验，需要已登录的 GitHub CLI：

```text
python .agents/skills/project-development-workflow/scripts/check-github-branch-protection.py --repo <owner/repo> --branch <分支名>
```

- 校验分支存在、默认分支一致和 `protected` 标记；`--branch` 可重复。省略时检查已有的默认分支、`doc`、`arch`、`dev-<version>`、`v<version>`。
- 当 GitHub API 允许时，读取经典分支保护并检查 `allow_force_pushes`、`allow_deletions` 是否被允许；同时读取 `/rules/branches/<分支>` 的 Rulesets 规则，`deletion` 与 `non_fast_forward` 也视为禁止删除/强推。任一实际允许就 `FAIL`；输出中的 `source` 表示采用的来源（`classic`、`rulesets` 或 `classic+rulesets`）。
- 经典 protection 不存在且只能读取 Rulesets 时，使用 `deletion`、`non_fast_forward` 规则判断（此时 `source=rulesets`）。两者都无法读取时默认输出 `WARN` 并仅按 `protected` 标记 PASS；加 `--require-details` 则把明细不可读视为 `FAIL`，用于严格门禁。
- GitHub Free 的私有仓库目前不支持分支保护/rulesets（API 返回 403，需要改为 public 或升级 Pro）；真实核验前先确认仓库可见性或套餐。脚本只读，不会自行改可见性。
