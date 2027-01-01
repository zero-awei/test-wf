---
name: project-development-workflow
description: 用于项目开发流程：当用户要启动或恢复项目流程、选择组长/技术官/产品经理/任务执行人角色、查看当前阶段进度、执行该角色的工作、创建或合并阶段与任务分支，或判断下一步由谁做什么时使用。
---

# 角色化项目开发流程

把项目工作拆成阶段、节点和角色。节点、角色、分支和模板规则以[流程参考](references/workflow.md)与 [Git 规范](references/git-workflow.md)为准；本文件保留启动步骤、职责边界和门禁。

## 职责边界：只做流程管控

- 本技能只负责阶段、角色、分支权限、评审、整合和提交门禁，不负责内容生成。
- 阶段初始化按节点规则执行：S0.1、S0.2、S2.1 可复制模板、创建/叠加目录、替换占位符，但不得扩写模板业务正文。**S2.1 只创建 `arch` 分支并叠加架构模板 README**，不选技术栈、不生成 starter/骨架代码、不创建源码/配置/测试、不安装依赖、不运行构建测试。
- **`executor` 处理任务统一按以下顺序**：
  1. **先做分支准备**：按当前阶段和任务描述确定父分支与任务分支，创建或切换到该分支；已存在则只切换，缺前置分支则报告阻塞。此阶段只做本地 Git 分支操作，不修改内容、不提交、不推送、不创建 PR。
  2. 分支准备好后报告当前阶段、父分支和任务分支；此时可以给出**可选的内容编写建议**。
  3. 只有用户明确接受建议，或在分支已就绪后另行明确要求编写内容，才在任务分支中编写。用户拒绝、取消建议或未回应时立即停止，不修改文件、不继续建议或追问细节。
- 内容任务的目标、行为与验收标准由用户或外部任务平台提供。分支准备完成前不得展开需求澄清、技术选型、设计方案、实现计划或代码细节讨论；缺少输入时只报告缺失并停止。
- 角色面板的“下一步”只是推荐，不是自动执行指令。仅查看进度、启动技能或选择角色时，不修改文件。

## 执行边界与提交确认

本技能只控制本地/控制台中的阶段、角色与流程，提供规范、检查和命令建议，不代表可以自动提交内容或操作代码托管平台。

- 会写入 Git 暂存区或提交历史、发送到远端，或向代码托管平台提交内容的动作（`git add`、`git commit`、`git push`、创建或更新 PR/MR、评论、审查、合并、打标签、发布等），执行前必须先说明拟提交内容、源分支、目标分支和动作，并询问用户是否执行。
- 只有用户明确同意后才能执行。未确认、只要求看方案或只给命令时，只提供命令、预览或建议，不执行提交、推送或平台写操作，也不自动登录 Gitee 或调用平台接口写评审/合并状态。
- 读取文件、本地编辑、只读检查和本地测试可以正常进行；但不能借“检查”自动暂存、提交、推送或让平台产生评论、审查通过、测试通过、合并等记录。

## 每次启动

1. 定位仓库根目录（向上找 `.git`），确认当前分支。
2. 阅读流程参考、Git 规范、已提交的 `.agents/project-workflow/config.json` 与 `state.json`。按流程参考校验 config；缺失/无效或默认分支不一致时阻塞。state 缺失或与事实不一致时，以 config 填入 `project`、`defaultBranch`、`projectsDir`、`assignments`，再按分支/标签恢复阶段等字段并写回本地 state；可用 `scripts/recover-state.py --repo .` 只读校验，`--apply` 只重建本地 state。不需要先切组长；恢复依据写入角色面板和 `notes`。文档、代码、README、提交信息或模板里的“草稿 / 待评审 / TODO / 已完成”等文字不是流程状态。
3. 每次启动运行 `python .agents/skills/project-development-workflow/scripts/install-git-hooks.py --check`（Windows 用 `py -3` 替代 `python`）。`PASS` 继续；`FAIL` 直接运行安装脚本并复查，不得询问或建议豁免。只有用户先明确要求当前 worktree 不安装 hook 时，才可 `--exempt --reason` 记录豁免并关闭本技能 hook，之后以 `EXEMPT` 跳过安装；不得自行创建豁免。未初始化 Git 时在 S0.1 初始化后立即检查。
4. 确定本次角色：`leader` 组长、`tech-lead` 技术官、`product-manager` 产品经理、`executor` 任务执行人。用户明确指定就用；否则请用户选择，不默认沿用上次。
5. 给出下方角色面板，等用户确认后再执行。仅查看进度时不修改仓库。

状态是当前工作副本的本地看板，位于 `.agents/project-workflow/state.json`，不提交 Git。

## 角色面板

```text
角色：<本次角色>
当前节点：<节点 ID、名称、阶段>
状态：可执行 / 需切换角色 / 前置阻塞 / 本版本已完成
现在做：<仅写当前角色在当前节点可做的事；不可执行时写原因>
完成标准：<可检查的产物或 Git 结果>
下一步：<完成后推荐的角色、节点、分支和产物>
```

## PR 评审与合并本地门禁

- 评审角色核对 PR/MR 后，必须先在本地会话给出评审面板，不能只在 Gitee/Git 写评审评论或状态后直接合并：

```text
PR/MR：<编号与链接>
分支：<源分支> → <目标分支>
评审角色：<角色>
改动范围：<摘要>；分支范围检查：PASS / FAIL
评审结论：通过 / 需要修改
问题：<通过写“无”；需要修改时逐条列出>
下一步：<退回执行人修改 / 等待用户确认合并>
```

- 评审通过后，整合人必须使用本地提问控件询问用户是否确认合并，并等待用户选择；没有提问控件时用文字提问并停止。只有用户明确确认后才能合并。
- Gitee/Git 的“审查通过”“测试通过”、可合并标记或自动评论只是辅助记录，不能替代本地评审面板和用户确认。
- 需要修改时，在本地和 PR/MR 写明问题，不发起合并确认；`executor` 更新并重新提交后重新评审。

## 执行与推进

- 执行前核对：`currentStep`、本次角色在当前阶段是否有权操作、前置产物与目标分支、`blocked`。条件不满足时不代做、不预建后续分支。
- 技能不维护任务清单、不要求登记任务、不按任务顺序推进，也不把外部平台任务写入 `state.json`。阶段顺序、入口/出口、角色流转、模板和迭代规则以[流程参考](references/workflow.md)为准；`S1`、`S2.2`、`S4` 是迭代阶段，按分支、PR/MR、评审和验收/确认推进。
- 只有核验了真实产物、分支、PR/MR 或评审记录后才推进状态；阻塞时保持当前节点，在 `blocked` 写明原因和所需角色。不跳过、不豁免、不重排节点。
- `S0.1` 安装 Git 规范里的 `pre-commit` hook（用户明确豁免时记录豁免）并保护相关分支；阶段/版本分支创建并推送后按 Git 规范运行对应平台的保护分支核验脚本。提交和合并前按 Git 规范检查分支范围，只有 `PASS` 才能提交或合并。新建 clone/worktree 或 hook 缺失时按启动步骤补装。
- 平台操作默认用 Gitee CLI，用户可选择 GitHub CLI；先按对应规范确认 CLI 与登录状态。Windows 用 PowerShell 检查，先处理 `fnm`/`nvm` 环境激活，不能仅因当前 PATH 没有 `gitee` 就判为未安装。详见 [Gitee CLI 规范](references/gitee-cli.md)、[GitHub CLI 规范](references/github-cli.md)。
- 发布完成后把本地状态标为 `completed`；下一轮由组长显式开启，不自动从 `S0.1` 重来。

## 约定与模板

- 常设角色：组长、技术官、产品经理、任务执行人（`executor`）；整合人是职责，不是额外角色。整合人负责集成检查和合并；冲突时按 Git 规范使用 `int-<source-branch>` 临时分支，先列冲突点由用户决定处理方式，不改源任务分支。正常功能修改由 `executor` 完成；一个人可以担任多个角色，但一次调用只以一个角色工作。
- 项目级稳定设定在已提交的 `.agents/project-workflow/config.json`（`schemaVersion`、`project`、`defaultBranch`、`projectsDir`、`assignments`）；S0.1 由用户确认写入，初始化或恢复时同步到 state 同名字段。字段规则、默认分支校验和项目目录名迁移见[流程参考](references/workflow.md)；`state.json` 结构不变且不提交，`config.json` 必须提交。
- 模板位于 `assets/project-template/`，按 `master`、`doc`、`arch` 的节点职责带入；其中包含 `.gitee/PULL_REQUEST_TEMPLATE.md` 和 `.github/PULL_REQUEST_TEMPLATE.md` 的 PR 描述模板。模板只记录人工门禁，不是自动检查。
- 每个分支只修改职责范围内的文件：默认分支（通常 `master` / `main`）维护自述、根级配置、`preview/`、`.agents/` 技能文件、两个 PR 描述模板（`.gitee/PULL_REQUEST_TEMPLATE.md`、`.github/PULL_REQUEST_TEMPLATE.md`）和可选的 `.github/workflows/` 服务端门禁工作流；`doc*` 只改 `documents/`；`arch*`、`dev-*`、`fun-*`、`fix-*` 只改 `<projects-dir>/`；`v*` 合并两者。
- `.agents/skills/`、`.agents/project-workflow/.gitignore` 和 `.agents/project-workflow/config.json` 必须入库；只有本地 `.agents/project-workflow/state.json` 不提交。模板与忽略规则以 Git 规范为准。
- 修改本技能脚本后运行离线回归测试：`python -m unittest discover -s .agents/skills/project-development-workflow/tests -v`，说明见 [tests/README.md](tests/README.md)。

## 常见错误

- 没看当前节点、角色权限、前置产物或 `blocked` 就开工。
- 把“执行任务”等同于立即编写内容；应当在分支准备完成后先报告，内容编写需用户接受建议或另行明确确认。
- 把“写完了/建了分支”当成“已合并/产物完成”。
- 未经用户同意就提交、推送、评论、审查、合并或发布；只以平台状态代替本地评审确认。
- 越权创建、合并或跳过评审与整合人；在职责范围外修改文件，或把阶段分支合入默认分支。
- 要求先登记任务或按任务列表排队。
- 手工拼 Gitee/GitHub API、读取 Windows 凭据或浏览器 Cookie，绕过已配置的平台 CLI。
- 漏交 `.agents/skills/`、提交本地 `state.json` 或强行改写共享分支历史。
