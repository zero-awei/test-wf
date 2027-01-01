# Git 规范（v0.1）

分支和合并规则服务于流程门禁：**谁在什么节点能建哪种分支、能合到哪里**。没有对应角色或指派身份时，不执行 Git 写操作。

文中的 `master` / `main` 通常指默认分支；实际由已提交的 `.agents/project-workflow/config.json` 的 `defaultBranch` 决定，初始化或恢复时填入 `state.defaultBranch`。默认分支必须是项目自述分支，不能是 `doc`、`arch`、`doc-*`、`arch-*`、`dev-*`、`fun-*`、`fix-*`、`int-*` 或 `v<version>` 工作流分支。`state.defaultBranch` 与 `origin/HEAD`、Gitee 实际默认分支不一致时报告阻塞；远端默认分支改变后由组长更新 config 并同步 state，再用 `git remote set-head origin -a` 刷新 `origin/HEAD`。

本规范只约束本地/控制台流程，不授权自动提交。执行 `git add`、`git commit`、`git push`、创建或更新 PR/MR、发表或修改评审意见、设置审查/测试状态、合并、打标签或发布前，必须先按 SKILL 的“执行边界与提交确认”征得用户明确同意；未获同意只输出命令、预览或建议，不执行提交、不自动操作 Gitee 等平台。

本规范只做 Git 流程和分支权限约束，不负责内容生成。创建分支、准备工作区或满足某个阶段权限，不代表获得编写文档、架构、代码或测试的授权；这些内容工作必须由用户明确指定具体任务后再执行。反过来，用户确认执行对应阶段/角色任务时，按模板复制/叠加目录、替换占位符属于必须完成的初始化动作，不能用本边界拒绝。S2.1 只叠加架构模板 README，不自动选择技术栈、生成工程骨架代码、安装依赖或运行构建测试。

## 项目级技能必须入库

`.agents/skills/` 是项目级交付物，必须随初始基线提交并推送到默认分支，不能只留在本机工作区，也不能被忽略规则跳过。技能目录里的 `SKILL.md`、`references/`、`assets/` 都要入库；项目级共享设定 `.agents/project-workflow/config.json` 同样必须入库，本地的 `state.json` 不提交。

初始化仓库（S0.1）或把 `.agents` 复制进空仓库后，在仓库根目录执行：

```text
git check-ignore -v .agents/skills/project-development-workflow/SKILL.md
git add .agents/skills .agents/project-workflow/.gitignore
git ls-files -- .agents/skills .agents/project-workflow/.gitignore
```

- `git check-ignore` 应无输出（退出码 `1` 表示未被忽略）；`git ls-files` 应列出 `SKILL.md` 及技能资源。
- 如果技能文件被忽略，先在 `.gitignore` 末尾加入 `!.agents/` 和 `!.agents/**`（模板已带这两条），再重新执行上面的检查。不能因为 `.agents` 是隐藏目录、工具默认忽略或全局忽略，就跳过不提交。
- 禁止把 `.agents/` 或 `.agents/skills/` 写入 `.gitignore`、`.git/info/exclude` 或全局忽略后置之不理。
- 唯一不提交的是本地进度 `.agents/project-workflow/state.json`，由 `.agents/project-workflow/.gitignore` 单独忽略；不要因此忽略整个 `.agents/` 或 `.agents/project-workflow/`，也不要把状态文件提交。
- 完成 S0.1 前要确认默认分支和远端也能看到 `.agents/skills/` 下的技能文件，不能只在本地目录里存在。

## 1. 分支关系

```text
默认分支 master / main（仅自述文件和仓库根文件）
├── doc（组长创建；只维护 documents/）
│   └── doc-<topic> × N（任务执行人创建；只改 documents/）──合并回 doc
└── arch（技术官在需求确定后创建；只维护 <projects-dir>/，默认 projects/）
    ├── arch-<topic> × N（任务执行人创建；只改 <projects-dir>/）──合并回 arch
    └── dev-1.0.0（首版；从 arch 创建；只改 <projects-dir>/）
        ├── fun-<feature>-<owner> ─┐
        ├── fix-<issue> ───────────┴──合并回 dev-1.0.0
        └── v1.0.0（从 dev-1.0.0 创建并合并最新 doc，S4 验收通过后在该分支打标签发布）
```

`1.0.0` 是示例版本号。`doc-<topic>`、`arch-<topic>` 是由任务决定的迭代分支，不是固定清单：`doc-res`、`doc-prd`、`doc-flow`、`doc-proto` 与 `arch-view`、`arch-data`、`arch-comp`、`arch-fight` 只是命名示例。

基线规则：

- `doc`、`arch` 都从创建时最新的默认分支切出；`arch` 由技术官在 S1 需求确定后创建；`doc` 和 `arch` 都不合入默认分支。
- `doc-<topic>` 从 `doc` 创建；`arch-<topic>` 从 `arch` 创建；都只合并回各自的父分支。
- 首个版本开发分支从最新的 `arch` 创建；后续每个版本的开发分支以上一版 `dev-<prev>` 为基线创建，再合并最新的 `arch`。
- `v<version>` 从对应的 `dev-<version>` 创建，并合并最新的 `doc` 分支；不直接从默认分支或其他开发分支创建。只有 S4 的全部验收通过后才创建定版分支，定版阶段不再执行验收；随后在 `v<version>` 分支上打标签发布，不合入默认分支。
- 默认分支（通常 `master` / `main`，以 config 的 `defaultBranch` 为准并填入 `state.defaultBranch`）基本上不动，只在组长维护项目自述、根级配置、`.agents/` 项目级技能文件、两个 PR 描述模板或 `.github/workflows/` 服务端门禁工作流时直接修改；不接收 `doc`、`arch`、`dev-*`、`v*` 的合并。
- 允许把最新的默认分支合并进阶段或任务分支，用于同步根 README、LICENSE、`.gitignore`、`.agents/**`、两个 PR 描述模板、`.github/workflows/**` 和 `preview/**`；不得把这些默认分支职责文件在任务分支中改成与当前默认分支不同的内容。阶段/任务分支的任何内容都不反向合入默认分支。
- `master` 不含 `documents/` 和 `<projects-dir>/`；`doc` 分支只维护 `documents/`，`arch`、`dev-*` 及任务分支只维护 `<projects-dir>/`。所有分支只修改职责范围内的文件，不删除、覆盖或顺手修改其他范围的文件。
- `<projects-dir>/` 是 `arch` 和开发分支的项目目录名。S0.1 由组长询问用户确定并写入 `config.projectsDir`（可直接采用默认 `projects`），由 config 填入 `state.projectsDir`，同时替换根 README 中的 `{{projectsDir}}`；S2.1 及后续阶段只使用该名称，技术官不再改名或更新根 README。`arch`、`arch-<topic>`、`dev-*`、`fun-*`、`fix-*` 一律使用该名称。
- 阶段分支渐进创建，不能提前一口气建好。

### 分支内容模板

- 默认分支 `master` / `main`：参考模板仓库的 `master` 分支，只放通用项目自述和仓库根文件，不含 `documents/` 和 `<projects-dir>/`。项目级根 `README.md` 使用[项目 README 模板](../assets/project-template/master/README.md)，标题为 `# 🚀 {{项目名}}`，一级、二级、三级标题前保留 emoji 前缀；忽略配置使用模板的 [.gitignore](../assets/project-template/master/.gitignore)，许可使用 [LICENSE](../assets/project-template/master/LICENSE)，自述配图使用 [preview/README.md](../assets/project-template/master/preview/README.md) 占位，初始化时原样带入。初始化根 README 时同时替换 `{{项目名}}` 和在 S0.1 已确认的 `{{projectsDir}}`。
- 默认分支只在维护自述、根级配置、`preview/`、`.agents/` 项目级技能文件、PR 描述模板或 `.github/workflows/` 服务端门禁工作流时由组长直接改动，不从其他分支合并。
- 项目配置：`assets/project-template/master/.agents/project-workflow/config.json` 提供项目级稳定设定的模板；S0.1 替换占位符并提交，初始化/恢复时填入 state 同名字段。
- PR 描述模板：`assets/project-template/master/` 同时提供 `.gitee/PULL_REQUEST_TEMPLATE.md` 和 `.github/PULL_REQUEST_TEMPLATE.md`，S0.1 随默认分支基线带入；它只记录人工门禁，不自动运行检查或替代用户合并确认。
- 初始化时把根 README 标题和正文里的 `{{项目名}}` 替换为实际项目名。
- `doc`：以 [documents/README.md](../assets/project-template/doc/documents/README.md) 为索引的 `doc` 分支文档模板（目录和 [项目需求文档模板](../assets/project-template/doc/documents/项目需求文档.md) 参考模板仓库的 `doc` 分支）。它只包含叠在 `master` 基线上的 `documents/`，不重复携带 `master` 已有的根 README、LICENSE、`.gitignore`；S0.2 用模板新增/叠加 `documents/`，只改 `documents/`，不碰 `<projects-dir>/`、根 README 等范围外文件；之后由文档任务把实际内容逐步合并进来；不复制参考分支的进度图、外部 PDF/ZIP 资料包和已填写的业务内容。
- `arch`：以 [projects/README.md](../assets/project-template/arch/projects/README.md) 为入口的 `arch` 分支模板，是在 `master` 基线上的项目目录叠加层，模板目录名默认 `projects`，README 标题固定为 `# 项目架构说明`。S2.1 技术官按 S0.1 已确认的 `state.projectsDir`（例如 `projects`、`src`、`apps`）把模板目录叠加为该名称，不再重新指定目录名、更新 `state.projectsDir` 或根 README。只叠加该目录，不创建、修改或删除 `documents/`。
- `dev-*`、`fun-*`、`fix-*`：只修改继承自 `arch` 的 `<projects-dir>/` 内容；`v<version>` 通过合并引入 `dev-<version>` 的 `<projects-dir>/` 与 `doc` 的 `documents/`，用于 S4 验收通过后的定版发布。

## 2. 分支权限表

| 分支 | 职责范围 | 从哪创建 | 谁创建 | 合并去向 | 谁合并 |
| --- | --- | --- | --- | --- | --- |
| 默认分支（通常 `master` / `main`） | 自述文件、仓库根文件、`preview/` 自述配图、`.agents/` 项目级技能文件、两个 PR 描述模板（`.gitee/PULL_REQUEST_TEMPLATE.md`、`.github/PULL_REQUEST_TEMPLATE.md`）和可选的 `.github/workflows/` 服务端门禁工作流；不含 `documents/`、`<projects-dir>/` | 仓库初始分支 | 不新建 | — | 仅组长维护自述、根级配置、`preview/`、`.agents/`、PR 描述模板或 CI 工作流时直接更新 |
| `doc` | `documents/` | 默认分支 | 组长（S0.2） | 合入 `v<version>`（S5.1），不合入默认分支 | 组长 |
| `doc-<topic>` | `documents/` | `doc` | 任务执行人 `executor` | `doc` | 文档整合人 |
| `arch` | `<projects-dir>/` | 默认分支 | 技术官（S2.1，需求确定后） | 不合入默认分支 | — |
| `arch-<topic>` | `<projects-dir>/` | `arch` | 任务执行人 `executor` | `arch` | 技术官 |
| `dev-<version>` | `<projects-dir>/` | 首版：`arch`；后续：上一版 `dev-<prev>` 再合并最新 `arch` | 组长（S3.1） | 不合入默认分支 | — |
| `fun-<feature>-<owner>` | `<projects-dir>/` | `dev-<version>` | 任务执行人 `executor` | `dev-<version>` | 开发整合人 |
| `fix-<issue>` | `<projects-dir>/` | `dev-<version>` | 任务执行人 `executor` | `dev-<version>` | 开发整合人 |
| `int-<source-branch>`（临时整合） | 与源任务分支相同 | 已通过评审的源任务提交 | 该阶段整合人 | 源任务原来的目标分支 | 该阶段整合人 |
| `v<version>` | `<projects-dir>/`（来自 `dev-<version>`）+ `documents/`（来自 `doc`） | `dev-<version>`，并合并最新 `doc` | 组长（S5.1） | 不合入默认分支（S4 验收通过后在该分支打标签发布） | — |

补充约束：

- 阶段分支创建人：`doc`、`dev-*`、`v*` 由组长创建；`arch` 由技术官在需求确定后创建。
- 迭代任务分支（`doc-<topic>`、`arch-<topic>`、`fun-*`、`fix-*`）由任务执行人 `executor` 在当前阶段允许的父分支上自由创建，不依赖任务登记或任务列表；其他角色不因身份自动获得创建权。只有整合人能合入阶段分支，不能由提交人顺手合并。
- 后续版本的 `dev-<version>` 不能直接从默认分支创建；必须以上一版 `dev-<prev>` 为基线，再合并最新 `arch`。
- `doc`、`arch`、`dev-*`、`v*` 都不合入默认分支。日常功能/修复先合入 `dev-*`；S4 完成全部验收后再由 `v*` 定版并打标签发布，不再在 `v*` 分支上验收。
- 创建 `v<version>` 时，组长必须在 `dev-<version>` 的基础上合并最新的 `doc`；S5 只做定版，不再接收缺陷修复或执行验收，发现验收未通过时应留在 S4 完成修复和验收。
- 默认分支只由组长在维护自述、根级配置、`preview/`、`.agents/` 项目级技能文件、PR 描述模板或 `.github/workflows/` 服务端门禁工作流时直接修改；不要把阶段分支、任务分支或版本分支合入默认分支。
- 任务分支只合回自己的父分支，不跨 `doc` / `arch` / `dev-*` 合并，不把任务分支持续保留为长期分支。
- `tech-lead` 负责创建 `arch` 并作为架构整合人；具体 `arch-<topic>` 任务由任务执行人 `executor` 执行。
- 所有分支只修改自己职责范围内的文件，不删除、覆盖或顺手格式化范围外文件或目录。尤其是 `doc` 分支模板只有 `documents/`，不得删除或修改 `<projects-dir>/`；`arch`、`dev-*` 及任务分支不得修改 `documents/` 或根 README。
- `v<version>` 合并最新 `doc` 时只带入 `documents/` 的更新，`<projects-dir>/` 保持来自 `dev-<version>`，不得因合并 `doc` 而删除 `<projects-dir>/`。

## 3. 命名

- 只用小写 ASCII 字母、数字和连字符 `-`，语义短词，避开下划线、空格、中文、斜杠、大写和日期。
- 版本号用 `x.y.z`：开发分支 `dev-1.0.0`，版本分支和标签 `v1.0.0`。
- 功能任务：`fun-<feature>-<owner>`，例如 `fun-login-zs`；`<owner>` 是执行人的小写缩写或组内约定代号。
- 修复任务：`fix-<issue>`，例如 `fix-login`、`fix-order-filter`。
- 文档迭代分支：`doc-<topic>`，例如 `doc-prd`、`doc-flow`、`doc-proto`、`doc-res`；数量和主题由用户、外部任务平台或项目需要决定，不要求全部创建，也不在 `state.json` 登记。
- 架构迭代分支：`arch-<topic>`，例如 `arch-view`、`arch-data`、`arch-comp`、`arch-fight`；数量和主题由用户、外部任务平台或架构需要决定，不要求全部创建，也不在 `state.json` 登记。
- 不自行发明 `feature/...`、`bugfix/...`、`v1.0.0-hotfix` 等规则。需要新类型时先改本规范和技能。

## 4. 创建、提交与合并

### 创建

1. 先确认当前节点、角色、父分支存在，且工作区没有要带入新分支的无关改动。
2. 获取远端最新引用后，从指定的父分支创建：`doc-<topic>` 基于 `doc`，`arch-<topic>` 基于 `arch`，功能/修复分支基于 `dev-<version>`；首个 `dev-<version>` 基于 `arch`，后续版本基于上一版 `dev-<prev>` 创建后再合并最新 `arch`。
3. 先按 SKILL 的“执行边界与提交确认”取得用户对推送的明确同意，再推送新分支并设置上游；只推送本次节点/任务需要的分支，不顺手创建后续阶段分支。

参考命令（`<base>`、`<branch>` 换成实际值；远端名不是 `origin` 时一并替换）：

```text
git fetch origin
git switch -c <branch> origin/<base>
git push -u origin <branch>
```

### 提交

- 执行 `git add` 或 `git commit` 前，必须先向用户展示拟提交的改动、当前分支和将执行的提交动作，并取得用户明确同意；未同意时只给命令、预览或建议，不暂存、不提交。
- 提交日志要让人直接看出本次做了什么。首版示例：`完成登录页原型`、`修复订单筛选问题`、`新增架构数据视图`。
- 一个提交只做一个主题；不要把无关改动、密钥、构建产物或本地 IDE 文件混进来。仓库已有更严格规范时遵守仓库规范。
- 提交前运行项目要求的检查/测试；文档任务至少检查文件可打开、引用和关键结论齐全。
- 暂存本次改动后、执行 `git commit` 前，必须运行下节的“分支范围检查（`--staged`）”；输出不是 `PASS` 就不提交。

### 分支范围检查（提交与合并前必做）

使用 [check-branch-scope.py](../scripts/check-branch-scope.py) 按当前分支检查改动路径。它只做路径门禁，不是 Git 权限系统；发现越界就停止，不能把越界改动夹带进提交或 MR。

```text
python .agents/skills/project-development-workflow/scripts/check-branch-scope.py --staged
python .agents/skills/project-development-workflow/scripts/check-branch-scope.py --base <父分支>
```

- Windows 上没有 `python` 命令时，把 `python` 换成 `py -3`。
- `--staged`：提交前检查暂存区改动。
- `--base <父分支>`：提交后、整合前检查完整提交范围（`<父分支>...HEAD`）；合并前由整合人再运行一次。
- `--branch <分支>`：不在该分支工作区时显式指定要检查的分支。
- 默认分支读取 `state.defaultBranch`（由 config 的 `defaultBranch` 填入）；缺失或为空时报错，与 `origin/HEAD` 不一致时返回失败。默认分支的职责范围和同步例外都按该名称判断。
- 未传 `--projects-dir` 时，脚本读取 `.agents/project-workflow/state.json` 的 `projectsDir`（由 config 填入）；state 缺失或字段为空时报错。显式传入 `--projects-dir <目录>` 时以显式值为准，必填时使用 S0.1 确认的实际目录名。
- 检查前会核对 state 与 config 的 `project`、`defaultBranch`、`projectsDir`、`assignments`；不一致时报错。运行 `sync-state-from-config.py` 可只读校验，`--apply` 只把 config 这四个字段同步进现有 state。
- 脚本返回 `0` 并输出 `PASS` 表示通过；返回 `1` 并逐条列出越界路径表示不合规，不能提交或合并。

#### 自动触发（S0.1 默认安装，可显式豁免）

技能每次启动、每个新 clone 或新 worktree 都要检查 hook；默认必须安装并输出 `PASS`，只有用户明确授权时才可记录当前 worktree 豁免。使用 [install-git-hooks.py](../scripts/install-git-hooks.py)：

```text
python .agents/skills/project-development-workflow/scripts/install-git-hooks.py --check
python .agents/skills/project-development-workflow/scripts/install-git-hooks.py
```

`--check` 只检查、不修改：只有 hook 文件存在、内容与技能自带版本一致、可执行（非 Windows）、且本仓库的 `core.hooksPath` 指向 `<git-dir>/project-workflow-hooks` 时才输出 `PASS`。输出 `FAIL` 时立即运行不带 `--check` 的脚本安装或刷新，再检查一次。安装脚本会把技能自带的 `pre-commit` 以 LF 换行复制到 `<git-dir>/project-workflow-hooks/`，并把 `core.hooksPath` 指向该目录。

**默认不询问是否豁免**：新仓库、新 clone、新 worktree 的 `--check` 输出 `FAIL` 时直接安装，不向用户提供“是否豁免”的选项。只有用户先主动、明确要求当前 worktree 不安装 hook，才可记录豁免；不得为了省事、环境受限或避免提示而主动建议豁免。

用户明确要求当前工作副本不启用 hook 时，才可运行下面命令并填写用户授权的真实原因：

```text
python .agents/skills/project-development-workflow/scripts/install-git-hooks.py --exempt --reason "<用户授权说明>"
```

豁免记录在 `<git-dir>/project-workflow-hook-exemption.json`，仅当前 worktree 生效、不提交；之后 `--check` 输出 `EXEMPT` 并以 0 退出，启动时不得再安装或反复提示。hook 和 `--check` 都会校验标记的 `policy` 为 `disabled-by-user` 且 `reason` 非空；无效标记会阻止提交。`--exempt` 会同时移除本技能安装的 `pre-commit`，并在 `core.hooksPath` 指向该 hook 时撤销配置。若检测到同一仓库有多个 linked worktree 共享 `core.hooksPath`，它不删除共享文件，而是保留其他 worktree 的 hook，并让 hook 读取当前 worktree 的豁免标记后直接放行。豁免存在时普通安装会报错，只有用户再次明确要求后运行 `install-git-hooks.py --clear-exemption` 才恢复安装；清除豁免时若 `core.hooksPath` 已指向内容一致的有效 hook，则沿用该共享路径，不改写到当前 worktree 的私有路径。不得自行创建豁免，也不要把豁免复制到其他 clone/worktree。

Windows 没有 `python` 命令时同样改用 `py -3`。安装后，每次正常执行 `git commit` 都会触发 `pre-commit` hook，对暂存区运行 `check-branch-scope.py --staged`；输出 `FAIL` 时 Git 会直接拒绝这次提交。安装出来的 hook 放在 Git 目录下，不受项目的换行符配置影响。

`pre-commit` hook 调用范围检查脚本时不传 `--projects-dir`，脚本会自动读取当前仓库 `state.json` 的 `projectsDir`，因此使用 `plane-war` 等自定义目录名时也能按正确范围检查。

这是本地 Git hook：新 clone 不会继承 `core.hooksPath`，所以每次技能启动都必须先执行上面的 `--check`；未获用户明确豁免时，`FAIL` 就安装。同一仓库的 linked worktree 可能共享本地 `core.hooksPath`：如果它指向同一份内容有效的本技能 hook，`--check` 会按共享路径报告 `PASS`，不得覆盖成另一路径。`EXEMPT` 仅表示用户明确豁免当前 worktree；共享 hook 会读取当前 worktree 的标记并跳过豁免者。`git commit --no-verify` 或改动 `core.hooksPath` 仍然可以绕过，因此项目规则禁止绕过。要形成服务端硬门禁，还需要在 Gitee MR/PR 门禁或 CI 中对完整分支范围运行同一检查脚本，并保护 `doc`、`arch`、`dev-*`、`v*` 分支。

| 正在检查的分支 | 允许改动的路径（默认目录名） |
| --- | --- |
| 默认分支（config 的 `defaultBranch` → `state.defaultBranch`，通常 `master` / `main`） | `README.md`、`LICENSE`、`.gitignore`、`.agents/**`、`.gitee/PULL_REQUEST_TEMPLATE.md`、`.github/PULL_REQUEST_TEMPLATE.md`、`.github/workflows/**`、`preview/**`（`.agents/project-workflow/state.json` 始终不允许提交） |
| `doc` 或 `doc-<topic>` | 仅 `documents/**` |
| `arch` 或 `arch-<topic>` | 仅 `<projects-dir>/**`（默认 `projects/**`） |
| `dev-*`、`fun-*`、`fix-*` | 仅 `<projects-dir>/**`（默认 `projects/**`） |
| `int-<source-branch>` | 与源任务分支相同：`int-doc-*` 仅 `documents/**`；`int-arch-*`、`int-fun-*`、`int-fix-*` 仅 `<projects-dir>/**` |
| `v<version>` | `documents/**` 和 `<projects-dir>/**`（来自 `dev-*` 与 `doc` 的合并） |

检查范围示例：

- `doc-<topic>` 对比 `--base doc`；`arch-<topic>` 对比 `--base arch`；`fun-*` / `fix-*` 对比 `--base dev-<version>`。
- `int-<source-branch>` 按其源任务分支原来的目标分支做对比；临时分支合并目标分支后，把该目标分支作为 `--base`。
- `doc` / `arch` 创建分支时对比默认分支；`dev-<version>` 对比上一版 `dev-<prev>`（首版对比 `arch`）；`v<version>` 对比 `dev-<version>`。
- 根 README、`documents/`、`<projects-dir>/` 等只要有一条不在上表范围内，就不得提交或合并。
- **同步默认分支例外**：在非默认分支上，`README.md`、`LICENSE`、`.gitignore`、`.agents/**`、两个 PR 描述模板、`.github/workflows/**`、`preview/**` 若由合并默认分支带入且提交内容与当前默认分支一致，允许通过范围检查（输出会显示 `default_synced=N`）。若同名文件内容与默认分支不一致，仍视为越界；`state.json` 永远不允许提交或合并。

### 合并

- 只通过 MR/PR 合并到表中指定的目标分支；MR 标题和说明写清节点/任务、验收结果和关联文档或问题。
- 合并前必须按 SKILL 的“PR 评审与合并本地门禁”在本地展示评审面板，并由整合人向用户发出明确的合并确认问题、等待用户明确同意；未得到本地确认不得合并。Gitee/Git 的“审查通过”“测试通过”、可合并标记或自动评论不能替代本地评审面板和用户确认。
- Gitee 保护分支的服务端审查/测试门禁处理以 [Gitee CLI 规范](gitee-cli.md) 为准。本地评审、实际检查和用户合并确认仍需独立完成；不得用 `--force` 绕过，也不能用平台状态反向替代本地门禁。
- 合并前核实：用户已明确确认、目标分支正确、评审通过、分支范围检查 `PASS`、检查通过、没有未提交改动混入；任一不满足不得合并。
- 合并的提交必须是已通过评审的 head SHA；源分支评审后又新增提交的，原评审失效，须重新评审。
- 默认保留合并记录（MR 合并提交或 `--no-ff`），不把共享分支历史改写成直线；任务分支合并后删除远端和本地分支。阶段分支和版本分支保留。
- 不能因时间紧、角色自称有权限或口头同意就跳过整合人/评审。合并权限以本规范、远端保护和流程状态为准。

### 保护分支清单

以下长期分支一经创建并推送，就必须设置保护：**禁止强制推送和删除**，按下列角色维护或合并。`v<version>` 在 S5.1 创建并推送后立即保护，不能等发布时才补。

| 保护分支 | 允许维护/合并 |
| --- | --- |
| 默认分支（通常 `master` / `main`） | 只允许组长直接维护自述、根级配置、`preview/`、`.agents/`、PR 描述模板和 `.github/workflows/` 服务端门禁工作流；不接收阶段分支合并 |
| `doc` | 只接受文档整合人合并 |
| `arch` | 只接受技术官合并 |
| `dev-<version>` | 只接受开发整合人合并 |
| `v<version>` | 只由组长定版维护和发布 |

`doc-*`、`arch-*`、`fun-*`、`fix-*` 任务分支和 `int-*` 临时集成分支不设为长期保护分支；按流程合并/清理后删除。

设置保护后做只读核验。Gitee 使用 [check-branch-protection.py](../scripts/check-branch-protection.py)，需要已登录的 Gitee CLI：

```text
python .agents/skills/project-development-workflow/scripts/check-branch-protection.py --repo <owner/repo>
python .agents/skills/project-development-workflow/scripts/check-branch-protection.py --repo <owner/repo> --branch <分支名>
```

- 默认检查远端已存在的默认分支、`doc`、`arch`、`dev-<version>`、`v<version>` 是否带 `protected` 标记；`--branch` 可重复，指定后这些分支必须存在，适合阶段/版本分支创建并推送后立即核验。
- 默认分支读取 `state.defaultBranch`（由 config 填入）；与 Gitee 实际 `default_branch` 不一致或任一方为工作流分支时报错。
- **限制：** Gitee API 只暴露 `protected` 布尔值，读不到“禁止强制推送/删除、可推送/可合并成员”明细。脚本会输出 `WARN`；这些明细必须在 Gitee 仓库设置中人工确认，未确认前不能把保护门禁视为完成。

GitHub 的保护分支只读核验脚本用法、输出含义和限制见 [GitHub CLI 规范](github-cli.md#保护分支只读核验)。

### 可选：服务端硬门禁

本地 `pre-commit` hook 和 `git commit --no-verify` 可以被绕过；当前技能默认只约束本地流程。需要多人强约束时，可让 Gitee Go、GitHub Actions 或其他 CI 在 PR/MR 上对完整分支范围运行 `check-branch-scope.py --branch <源分支> --base <目标分支> --head <源提交>`，并把该结果设为必需检查。此技能不默认创建或启用平台 CI，启用前需在对应平台验证脚本可运行且不会绕过本地评审和用户合并确认。

GitHub Actions 示例：[assets/ci/github-actions-branch-scope.yml](../assets/ci/github-actions-branch-scope.yml)。复制到 `.github/workflows/` 并推送至受保护分支；该工作流只检出**受信任的 base commit** 来运行本技能的脚本，再单独 fetch PR head，仅把 head 作为 `--head` 提交 SHA 进行比较，不执行 PR 中的脚本代码。工作流在 CI 中运行 `prepare-ci-state.py` 从 config 生成临时 `state.json`（不提交），然后执行：

```text
python .agents/skills/project-development-workflow/scripts/check-branch-scope.py --repo . --branch "$PR_BRANCH" --base "$BASE_SHA" --head "$HEAD_SHA"
```

启用步骤：把工作流提交到默认分支；在 GitHub 分支保护或 Rulesets 中把状态检查 `branch-scope` 设为必需；再在有本地 hook 的 clone 里用 `git commit --no-verify` 提交一个越界改动并开 PR，确认远端检查失败且不能合并。默认分支职责范围允许 `.github/workflows/**`；其他分支只能原样同步默认分支的工作流，不能自行改写。CI 门禁只提供路径范围的硬阻断，仍不能代替本地评审、用户确认和完整目标分支校验。

### 集成冲突与临时集成分支

并行任务修改同一文件导致 PR 与目标分支冲突时，不得直接写目标分支，也不得改动持续迭代的原任务分支；由该阶段整合人使用临时集成分支完成集成：

1. 取已通过评审的源分支提交 S（记下 head SHA）。源分支若在评审后又有新提交，先重新评审，不能把未评审提交带入本次集成。
2. 从 S 创建临时分支 `int-<source-branch>`（例如 `int-fun-register-awei`、`int-doc-prd`），归整合人管理。
3. 在临时分支合并最新目标分支。只要出现冲突，**先停下来，不得自行解决或选择 ours/theirs**；必须用本地“集成冲突确认”逐项列出冲突文件、位置、目标分支改动、源分支改动、影响和可选处理，再询问用户选择。只有用户明确选择后才能按选择解决、自检；不得默认采用任一方改动。即使看起来是机械冲突也必须先确认。
4. 按提交确认规则推送临时分支，向同一目标分支开新的集成 PR；关闭原 PR 并注明被该集成 PR 替代。原任务分支保持不动，可继续迭代，但它的新增提交不属于本次集成，需另开任务分支/PR。
5. 新的集成 PR 重新走该阶段的技术/产品评审、本地确认和用户合并确认；只有新 PR 批准且 head SHA 未变时才能合并到目标分支，合并后删除临时分支。
6. 集成 PR 合并、临时分支清理完成后，询问用户是否删除原任务源分支以清理已整合分支。用户同意且确认源分支没有未纳入本次集成的后续提交后，按提交确认规则删除其本地和远端分支；用户不同意或仍有后续提交时保留，不能擅自删除。

若 PR 本身无冲突且仍指向已评审的 head SHA，可按正常合并门禁直接合并原 PR。

#### 集成冲突确认（本地提示，必须等待用户选择）

```text
PR/MR：<编号与链接>
临时集成分支：<int-...>
目标分支：<目标分支>
冲突 1：
  文件：<路径>
  位置：<函数/代码段/行>
  目标分支改动：<...>
  源分支改动：<...>
  影响：<...>
  可选处理：<保留目标 / 保留源 / 合并两者 / 其他（请说明）>
……
请逐项确认采用哪种处理方式。
```

用户未选择前不修改冲突内容、不提交、不推送；不能以“看起来没有业务影响”为由自动决定。用户的选择写入提交说明/PR 评论，随后在临时集成分支完成解决并重新送审。

### 远程仓库

- 默认仍优先推荐 Gitee；用户明确选择 GitHub CLI，或仓库 remote 本身就是 GitHub 时可使用 `gh`。已有远端不擅自切换，工具选择也不要反向改动远端平台。
- 推送前确认远端地址和权限；权限不足时报告阻塞，不通过改远端或绕过保护来“完成”。

### 平台 CLI 操作

默认使用官方 Gitee CLI 处理 Gitee PR；用户明确选择 GitHub CLI，或 remote 为 GitHub 时使用官方 `gh`。规范分别见 [Gitee CLI 规范](gitee-cli.md) 和 [GitHub CLI 规范](github-cli.md)。Windows 使用 PowerShell 检查 CLI；Gitee CLI 可能装在 `fnm`/`nvm` 管理的 Node 环境中，先按规范激活或使用 `fnm exec` 查找，不能只凭当前 PATH 没有 `gitee` 就判定未安装。不要用浏览器自动化、Cookie 会话、Windows 凭据管理器或手工 curl/API 代替对应 CLI。CLI 或登录缺失时只提示用户一次性准备，不继续尝试其他认证方式。
