# Gitee 平台操作（官方 CLI）

Gitee 上的 PR 创建、查询、评论、审查和合并默认统一使用官方 **Gitee CLI**。本文是 Gitee CLI/API 操作细节的单一来源，其他参考只链接本节，不再复制命令细节。用户明确选择 GitHub CLI 时按 [GitHub CLI 规范](github-cli.md) 执行。不要手工拼 PowerShell/curl API 请求，不要读取或猜测 Windows 凭据管理器、浏览器 Cookie 中的 Token，也不要加载 `computer-use` 通过网页自动化登录 Gitee。

## 一次性准备

Windows 推荐使用 **PowerShell** 检查。Node、npm 和 Gitee CLI 可能由 `fnm`、`nvm` 等 Node 版本管理器安装；如果当前 PowerShell 会话没有加载该版本管理器，`Get-Command gitee` 会找不到，但这不代表 CLI 未安装。

```text
npm install -g @gitee/gitee-cli
gitee auth login
gitee auth status --no-tui
```

CLI 使用 Personal Access Token（PAT），登录后自行保存凭据。Token 使用最小必要权限，不要打印、不要写进仓库或会话。非交互登录可把 `GITEE_TOKEN` 通过标准输入交给 `gitee auth login --with-token`。

操作前先检查 `gitee --version` 和 `gitee auth status --no-tui`，确认输出明确显示已登录；`auth status` 在未登录时也可能返回退出码 `0`，不能只看退出码。

Windows PowerShell 的检查顺序：

```powershell
# 1. 当前会话直接可用时
Get-Command gitee -ErrorAction SilentlyContinue
gitee --version
gitee auth status --no-tui

# 2. 找不到时，先加载 fnm 的 Node 环境
fnm env --use-on-cd --shell power-shell | Out-String | Invoke-Expression
Get-Command gitee -ErrorAction SilentlyContinue

# 3. 仍未出现在 PATH 时，可在 fnm 的默认 Node 环境中确认并执行 gitee.cmd
fnm exec --using default gitee.cmd --version
fnm exec --using default gitee.cmd auth status --no-tui

# 4. 如果 CLI 安装在别的 Node 版本下，用 fnm list 查看版本：
fnm list
fnm exec --using <版本> gitee.cmd --version
```

- 使用 `nvm` / `nvm-windows` 时，先按对应方式在当前 PowerShell 中切换到已安装 Node 的版本（如 `nvm use <版本>`），再检查 `gitee`。
- `fnm exec --using default gitee.cmd ...` 可以直接运行 fnm 默认 Node 下的 CLI；后续所有 `gitee` 命令前都可加同一前缀。不要在未加载或未检查 Node 版本管理器时直接断言“本机未安装 Gitee CLI”。
- 只有在 PowerShell 直接查找、加载 fnm/nvm 及检查其 Node 全局 bin 后仍找不到时，才按缺少 CLI 处理。

如果 CLI 确实未安装、输出未登录或登录失效：

- 只向用户报告缺少 CLI 或登录，并给出上面的一次性准备命令；
- 不查看、提取或复用 Git 凭据管理器的密码，不尝试浏览器 Cookie 或网页登录；
- 不循环尝试多套手工 API/网络方式；等待用户安装或登录后再继续。

在带 Gitee remote 的 Git 仓库内执行，或显式传入 `-R owner/repo`。默认从当前分支和 remote 推断源/目标分支；创建 PR 时应明确传入 `--head` 与 `--base`。

## 通用约束

- 所有命令加 `--no-tui`；支持的查询、创建、评论和合并命令加 `--json`。
- 禁止使用 `--ai`，避免进入交互式确认或分页器；标题、正文和评审意见由当前角色组织后通过参数传入。
- `gitee pr list`、`gitee pr view`、`gitee pr diff` 是只读查询，可以直接执行。
- 创建/更新 PR、评论、审查、合并、关闭等写操作必须遵守 SKILL 的“执行边界与提交确认”，先取得用户明确同意。
- 合并前还要完成本地评审面板、用户合并确认、目标分支与范围检查；不得因为 Gitee 上显示“测试通过”或可合并就直接合并。

## 常用命令

```text
gitee pr list --state open --base doc --json --no-tui
gitee pr view 1 --json --no-tui
gitee pr diff 1 --no-tui

gitee pr create --head doc-prd --base doc --title "补充产品需求文档" --body "文档变更说明" --json --no-tui

gitee pr comment 1 -b "技术评审通过：构建、测试和架构基线已核对。" --json --no-tui
gitee pr comment 1 -b "产品评审通过：范围和验收标准已核对。" --json --no-tui

gitee pr merge 1 --method merge --delete-branch --json --no-tui
```

- PR 编号是整数；先用 `pr list` / `pr view` 确认。
- `pr comment` 必须传 `-b`，`pr review` 如附带意见也传 `-b`，否则可能进入编辑器或分页器。
- Gitee 保护分支的 PR 可能同时要求正式审查批准和 PR 测试人通过；以 `pr merge` 的实际错误为准。若提示未通过审查或测试，在本地评审面板、实际检查和用户合并确认都完成后，用 `gitee pr review <编号> -b "<审查结论>" --no-tui` 记录批准，并用 `gitee api /repos/<owner>/<repo>/pulls/<编号>/test -X POST --no-tui` 记录测试人通过，再重试合并。不得用 `--force` 绕过；平台状态不能替代本地评审和用户确认。
- `pr merge` 使用 `--method merge` 保留合并记录，合并后删除任务分支；只有用户已经明确同意该 PR 的合并后才能执行。
- 遇到 `422` 且提示 PR 已存在时，用 `pr list --state open --head <源分支> --base <目标分支> --json --no-tui` 查找并复用已有 PR；遇到 `401/403` 报告缺少登录或权限，不要改走其他认证路径；遇到 `405/409` 报告保护分支条件或冲突，不要强制合并。

## Tag 与 Release

版本分支和标签同名时（例如都有 `v1.0.0`），直接 `git push origin v1.0.0` 会报 `src refspec ... matches more than one`。S5.2 必须明确推送标签引用：

```text
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin refs/tags/v1.0.0
git ls-remote --tags origin refs/tags/v1.0.0
```

通过 Gitee Release API 创建发布记录时，`target_commitish` 必填（缺少会返回 `HTTP 400: target_commitish is missing`）。用标签实际指向的提交 SHA：

```text
git rev-parse "v1.0.0^{commit}"
gitee api /repos/<owner>/<repo>/releases -X POST -f tag_name=v1.0.0 -f name=v1.0.0 -f target_commitish=<commit-sha> -f prerelease=false -f "body=<发布说明>" --no-tui
gitee api /repos/<owner>/<repo>/releases/tags/v1.0.0 --no-tui
```

- 先确认 `v<version>` 分支及 S5.1 保护已完成，再创建标签和 Release；分支与标签都保留，默认分支不合入发布改动。
- Release 创建成功后用上面的 GET 接口核对 `tag_name`、`target_commitish`，并在角色面板确认本地 state 已进入 `completed`。
