# 流程节点与角色（v0.1）

本文件定义当前节点的负责人、完成条件和状态字段。`SKILL.md` 负责启动和门禁，这里负责“具体轮到谁、做什么、怎么算完成”。

**职责边界：** 本文件只规定阶段、角色、分支、评审和整合门禁，不负责内容生成；阶段模板初始化按节点规则执行。`executor` 的任务流程见下节和 SKILL。

## 1. 角色与职责

| 代码 | 角色 | 负责 |
| --- | --- | --- |
| `leader` | 组长 | 仓库基线；创建 `doc`、`dev-*`、`v*` 阶段分支；版本规划与阶段推进；发布；默认的开发整合人 |
| `product-manager` | 产品经理 | 产品设计规划、需求确认；检查并处理文档 PR；产品验收；默认的文档整合人 |
| `tech-lead` | 技术官 | 需求确定后创建 `arch`；架构方案设计、架构整合；技术评审与技术验收 |
| `executor` | 任务执行人 | 在当前阶段允许的父分支上自由创建 `doc-*`、`arch-*`、`fun-*`、`fix-*` 分支，完成文档、架构或开发实现并提交 MR/PR |

- `executor` 是第四种常设角色（任务执行人），负责各类主分支上的迭代执行。整合人是职责，不是额外角色。一个人可以担任多个角色，但一次调用只以一个角色工作。
- 阶段分支的创建人固定：`doc`、`dev-*`、`v*` 由组长创建；`arch` 由技术官创建。
- 进入当前阶段后，切换到**任务执行人 `executor`** 即可在本阶段允许的父分支与目录范围内自由创建一个或多个任务分支，无需预先登记任务或等待任务列表；其他角色不因身份自动获得任务分支创建权，需要执行时切换到 `executor`。
- `doc-res`、`doc-prd`、`doc-flow`、`doc-proto` 和 `arch-view`、`arch-data`、`arch-comp`、`arch-fight` 只是命名示例；实际创建哪些分支由用户、外部任务平台或项目需要决定，不是固定清单，也不在 `state.json` 登记。
- `assignments.docIntegrator` 与 `assignments.devIntegrator` 由组长指定并写入 `config.json`，默认分别为 `product-manager` 与 `leader`；可从 `leader` / `tech-lead` / `product-manager` 改派，`executor` 不担任整合人。整合人负责核对评审、范围与目标分支，取得用户合并确认并合并；PR 冲突按 Git 规范用临时 `int-<source-branch>` 分支处理，先列冲突点等待用户选择，不修改源任务分支或目标分支。
- `arch` 的整合固定由 `tech-lead` 负责；版本发布由 `leader` 在 `v<version>` 分支上收口。
- 默认分支（通常 `master` / `main`，以 config 的 `defaultBranch` 为准并填入 `state.defaultBranch`）是项目自述分支，基本上不动；只保留根 README、LICENSE、`.gitignore`、`.agents/`、两个 PR 描述模板、可选 `.github/workflows/` 服务端门禁工作流等根级内容，以及用于存放自述配图的 `preview/`，不含 `documents/` 和 `<projects-dir>/`（默认 `projects/`）。只有组长维护项目自述、PR 描述模板、CI 工作流或 `.agents/` 项目级技能时才修改它。允许将最新默认分支合并进阶段或任务分支以同步这些基线文件，但只能带入与当前默认分支一致的职责文件；`doc`、`arch`、`dev-*`、`v*` 都不合入默认分支。
- 所有分支只修改自己职责范围内的文件：`doc` 及 `doc-<topic>` 只维护 `documents/`；`arch`、`arch-<topic>`、`dev-*`、`fun-*`、`fix-*` 只维护 `<projects-dir>/`；`v*` 只通过合并 `dev-*` 与 `doc` 的成果形成。不得删除、覆盖或顺手修改其他范围的文件（例如 `doc` 分支不要碰 `<projects-dir>/`）；默认分支只维护自述、根级配置、`preview/` 自述配图、`.agents/` 项目级技能文件（不含 `state.json`）、两个 PR 描述模板和 `.github/workflows/` 服务端门禁工作流。
- 每次提交前（`--staged`）和整合人合并前（完整分支范围）必须按 [Git 规范的分支范围检查](git-workflow.md#分支范围检查提交与合并前必做)运行脚本；只有 `PASS` 才能提交或合并。
- 每次技能启动都要检查本工作副本的 `pre-commit` hook：`PASS` 或安装了再继续；`FAIL` 直接安装，不得主动询问是否要豁免，新仓库、新 clone、新 worktree 检查为 `FAIL` 也直接安装。只有 `EXEMPT` 表示用户先明确授权当前 worktree 豁免，才可跳过安装并关闭本技能已安装的 hook，不能自行豁免或扩展到其他 clone/worktree。阶段/版本分支创建并推送后按 Git 规范运行对应平台的保护分支核验脚本。
- 下文的 `<projects-dir>/` 指架构/开发目录名。组长在 S0.1 创建基线时询问用户确认目录名，可直接采用默认值 `projects`；确认后写入 `config.projectsDir`，由 config 填入 `state.projectsDir`，并把根 README 中的 `{{projectsDir}}` 全部替换为该名称。S2.1 及后续阶段只读取这个已确认值，技术官不再改目录名或反向维护项目自述文件；确需迁移时另立明确迁移任务，并同步 config、所有相关分支、README 与 state。
- `executor` 只负责执行，不负责产品验收、技术评审、技术验收或整合；需要这些职责时由对应角色执行。

## 2. 节点总表

静态节点按 `S0.1 → S0.2 → S1 → S2.1 → S2.2 → S3.1 → S4 → S5.1 → S5.2` 推进。其中 `S1`、`S2.2`、`S4` 是按实际需要反复迭代的阶段，不是固定子清单，也没有任务数组或逐项状态机。

**任务不归技能管理。** 用户或其他任务平台可以给执行人派工作，但技能不要求登记任务、不记录任务认领/排期/逐项状态，也不按任务列表顺序推进。技能只限定：当前处于哪个阶段、所选角色能做什么、哪些父分支能创建哪些任务分支、文件范围、谁的 PR 需要谁评审、谁能整合以及何时可以进入下一阶段。分支、合并记录和 PR/评审记录是事实来源；阶段出口看实际 PR 与阶段产物是否处理完，不看任务清单。

**提交由用户决定。** 本技能只控制本地/控制台流程，不自动提交或操作代码托管平台。`git add`、`git commit`、`git push`、创建或更新 PR/MR、发表或修改评审意见、设置审查/测试状态、合并、创建标签或发布前，必须按 SKILL 的“执行边界与提交确认”向用户展示拟提交内容、分支与目标并询问是否提交；得到用户明确同意后才能执行，否则只给命令、本地预览和建议，不自动登录或调用平台接口。

### 执行人的任务流程

`executor` 处理任务时固定按以下顺序，适用于 S1、S2.2、S4：

1. **先做分支准备。** 按当前阶段和任务描述确定任务类型、父分支与分支名：
   - S1：从 `doc` 创建或切换到 `doc-<topic>`；
   - S2.2：从 `arch` 创建或切换到 `arch-<topic>`；
   - S4：从 `dev-<version>` 创建或切换到 `fun-<feature>-<owner>` 或 `fix-<issue>`。
2. 分支已存在时只切换到现有分支，不重置、重建或覆盖；当前阶段的前置分支缺失时不创建，记录为阻塞并报告缺失的前置阶段。
3. 分支准备阶段只做本地创建/切换，不修改任何文件，不自动提交、推送或创建 PR/MR，也不展开需求澄清、技术选型、设计方案、实现计划或代码细节讨论。
4. 分支准备好后报告当前阶段、父分支和任务分支；此时可以给出**可选的内容编写建议**。只有用户明确接受建议，或在分支就绪后另行明确要求编写内容，才在任务分支中开始内容工作。用户拒绝、取消建议或未回应时立即停止，不改文件、不继续建议或追问。
5. 内容目标、行为与验收标准由用户或外部任务平台提供。分支准备完成前不要主动展开内容讨论；缺少输入时只报告缺失并停止。

阶段初始化节点（S0.1、S0.2、S2.1 的模板复制与目录叠加）仍按对应节点规则执行。

### S0 仓库就绪

| 节点 | 名称 | 负责角色 | 要做什么 / 完成条件 | 下一步 |
| --- | --- | --- | --- | --- |
| S0.1 | 仓库基线 | 组长 | 以模板仓库的 `master` 为项目基线：复制模板中的 `LICENSE`、`.gitignore` 等根级文件；按模板生成根 `README.md`；**询问用户确认项目名称、默认分支、项目目录名和整合人**（目录名可直接采用默认值 `projects`；整合人默认 `product-manager` / `leader`），用这些值替换根 README 与 config 模板中的 `{{项目名}}`、`{{projectsDir}}`、`{{defaultBranch}}`，把 `project`、`defaultBranch`、`projectsDir`、`assignments` 写入已提交的 `.agents/project-workflow/config.json`，并由 config 填入 `state.json` 的 `project`、`defaultBranch`、`projectsDir`、`assignments`；保留 `preview/` 自述配图占位。默认分支不创建 `documents/` 和 `<projects-dir>/`。把 `.agents/skills/`、`.agents/project-workflow/.gitignore` 与 `.agents/project-workflow/config.json` 纳入初始提交，运行 Git 规范里的 `install-git-hooks.py` 安装 `pre-commit` hook（或记录用户明确授权的当前 worktree 豁免），确认 `core.hooksPath` 或豁免标记；确认远端、首个版本号，推送初始基线并在远端保护默认分支，按 Git 规范运行保护分支核验脚本。完成 = 远端可访问、根自述与 `preview/` 占位存在、根 README 中的目录名与 `config.projectsDir`（及同步的 `state.projectsDir`）一致、默认分支不含 `documents/` 和 `<projects-dir>/`、`.agents/skills/` 与 `config.json` 已提交、`pre-commit` 已安装或已有用户明确豁免，且保护规则已确认（API 可核验存在和 `protected` 标记，明细需人工确认）。 | S0.2 |
| S0.2 | 创建产品阶段分支 | 组长 | 从最新默认分支创建 `doc` 并保留 `.agents/`；只在 `master` 基线上叠加 `assets/project-template/doc/` 的文档模板，新增/更新 `documents/`（使用模板的 `documents/README.md` 作为文档索引）；根 README、LICENSE、`.gitignore` 直接继承 `master`，不重复复制；**不要创建、修改或删除 `<projects-dir>/`**；核对 `config.assignments`（`docIntegrator` 默认产品经理、`devIntegrator` 默认组长；如需改派，由组长在默认分支更新 config 并同步 state）；推送 `doc`。完成 = `doc` 包含文档模板并已在远端存在，`<projects-dir>/` 未被触碰。 | S1 |

远程仓库没有强制指定；默认仍优先 Gitee，用户可以选择 GitHub CLI，已有远端不擅自更换。平台 PR 操作使用对应官方 CLI（默认 Gitee CLI，用户可选 GitHub CLI），规范见 [Gitee CLI 规范](gitee-cli.md) 和 [GitHub CLI 规范](github-cli.md)。无权设置保护时记录为阻塞，不能口头算完成。

模板口径：`master` 参考模板仓库的 `master` 分支，只放通用自述和根级文件，不放 `documents/` 和 `<projects-dir>/`；项目级根模板见 [README.md](../assets/project-template/master/README.md)，标题为 `# 🚀 {{项目名}}`，其一级、二级、三级标题前保留 emoji 前缀；忽略配置见 [.gitignore](../assets/project-template/master/.gitignore)，许可见 [LICENSE](../assets/project-template/master/LICENSE)，自述配图目录见 [preview/README.md](../assets/project-template/master/preview/README.md)，初始化时原样带入。初始化时把根 README 标题和正文里的 `{{项目名}}` 替换成实际项目名，并在 S0.1 询问确认后把 `{{projectsDir}}` 替换为实际目录名（可直接采用默认 `projects`）；config 模板中的 `{{项目名}}`、`{{defaultBranch}}`、`{{projectsDir}}` 也由 S0.1 使用用户确认值替换。README 中出现的英文单词、目录名和分支名用反引号包裹（例如 `documents`、`projects`、`doc`），避免编辑器的拼写检查出现红色波浪线。

`doc` 分支模板见 [documents/README.md](../assets/project-template/doc/documents/README.md)，是在 `master` 基线上的文档叠加层，目录结构与格式参考模板仓库的 `doc` 分支，含 [项目需求文档模板](../assets/project-template/doc/documents/项目需求文档.md)、业务流程、项目原型、参考资料占位，以及 [版本计划目录](../assets/project-template/doc/documents/版本计划/README.md)。版本计划目录统一放置 Markdown 说明、示例图和从参考 `doc` 分支复制的 MindMaster 源文件；说明直接嵌入示例图，解释二级功能节点、三级子功能/子主题节点和版本角标的含义，并提示可使用 MindMaster 辅助画图。模板只包含 `documents/`，不包含 `master` 已有的根 README、LICENSE 和 `.gitignore`。S0.2 从 `master` 创建 `doc` 后只新增/叠加 `documents/`，保留 `.agents/` 与继承的根文件，不创建、修改或删除 `<projects-dir>/`；不带入参考分支的进度图、外部 PDF/ZIP 资料包和其他已填写的业务内容。

`arch` 分支模板见 [projects/README.md](../assets/project-template/arch/projects/README.md)，是在 `master` 基线上的项目目录叠加层，模板目录名默认是 `projects`，模板 README 标题固定为 `# 项目架构说明`。S2.1 技术官按 S0.1 已确认的 `state.projectsDir`（例如 `projects`、`src`、`apps`）把模板目录叠加为该名称，不再重新指定目录名，也不更新根 README 或 `state.projectsDir`。只叠加这个目录，不创建、修改或删除 `documents/`；默认分支本来也没有这两个业务目录。

S0.1 还必须把项目级技能和项目配置纳入初始提交并推送：`.agents/skills/`（含 `SKILL.md`、`references/`、`assets/`）、`.agents/project-workflow/.gitignore` 和 `.agents/project-workflow/config.json` 必须入库，不能把 `.agents/`、`.agents/skills/` 或 `config.json` 加入忽略规则。复制 `.agents` 后按 [Git 规范的项目级技能检查](git-workflow.md#项目级技能必须入库) 验证；`.agents/project-workflow/state.json` 是唯一的本地例外，由同目录 `.gitignore` 单独忽略，不提交。

### S1 产品设计（文档迭代）

- 入口：S0.2 已完成且 `doc` 已存在。切为 `executor` 后，可在本阶段从 `doc` 自由创建一个或多个 `doc-<topic>` 分支；数量、主题、先后和是否并行由执行人与实际任务来源决定，无需预先登记任务或按队列推进。
- 执行规范：内容开始后，`executor` 在已准备好的 `doc-<topic>` 中编写或修订 `documents/` 下的文档并自检；提交、推送、开 MR/PR 前按 SKILL 的提交确认规则取得同意，PR 目标为 `doc`。具体事项可由用户或外部任务平台指定；技能不保存任务清单、不规定任务顺序。
- 评审与整合：产品经理核对未关闭的文档 PR/MR，并按 SKILL 的“PR 评审与合并本地门禁”展示评审结果。通过后由整合人取得用户明确合并确认，再合并到 `doc` 并删除任务分支；需要修改时 `executor` 更新同一分支后重新评审。默认整合人为产品经理，改派后由对应整合人处理。
- 阶段出口：当前阶段需要处理的文档 PR/MR 已全部处理完、没有待处理的开放 PR/MR，并且（产品经理确认文档已满足需求，**或用户明确确认文档完成并要求开始架构阶段**）后，S1 出口成立；给出“可以开启架构阶段”的提示，把 `S1` 追加到 `completedSteps`，`currentStep` 设为 `S2.1`，由技术官开始架构阶段。文档正文中的“草稿 / 待评审 / 已完成”等字样不能用来否定用户的明确确认。以 `doc` 分支作为产品文档基线，不把 `doc` 合入默认分支。
- `doc-<topic>` 不是固定清单；`doc` 及 `doc-<topic>` 分支只修改 `documents/` 下的文件，不要改动根 README、`<projects-dir>/` 或任何其他范围的文件。

### S2 架构设计（动态架构迭代）

| 节点 | 名称 | 负责角色 | 要做什么 / 完成条件 | 下一步 |
| --- | --- | --- | --- | --- |
| S2.1 | 创建架构阶段分支并叠加架构模板 | 技术官 | 在 S1 完成、产品经理给出“可以开启架构阶段”的提示后，从最新默认分支创建 `arch`。技术官读取 S0.1 已确认的 `state.projectsDir`（不重新命名目录），只把 `assets/project-template/arch/` 的架构模板 README 叠加为 `<projects-dir>/README.md`（README 标题固定为 `# 项目架构说明`）。推送 `arch`；不创建、修改或删除 `documents/`，需求文档仍在 `doc` 分支维护，不合入默认分支；不再更新 `state.projectsDir` 或根 README。**S2.1 只完成分支与模板初始化：不得自行选择技术栈、生成 starter/骨架代码、创建 `package.json` / 配置文件 / 源码 / 测试、安装依赖或运行构建测试；这些内容必须由用户另行明确要求。** 完成 = `arch` 已在远端存在，包含已确认名称的项目目录和架构模板 README，目录名与 S0.1 的 `state.projectsDir` 一致。 | S2.2 |

### S2.2 架构迭代

- 入口：S2.1 已完成、`arch` 已包含按模板叠加的 `<projects-dir>/README.md`。切为 `executor` 后，可在本阶段从 `arch` 自由创建一个或多个 `arch-<topic>` 分支；数量和主题由用户、外部任务平台或架构需要决定，无需预先登记任务或按列表顺序推进，可并行。
- 执行规范：内容开始后，`executor` 在已准备好的 `arch-<topic>` 的 `<projects-dir>/` 内编写或修订架构设计、代码或技术验证材料并自检；提交、推送、开 MR/PR 前按 SKILL 的提交确认规则取得同意，PR 目标为 `arch`。
- 评审与整合：技术官核对未关闭的架构 PR/MR，并按 SKILL 的“PR 评审与合并本地门禁”展示评审结果。通过后由技术官取得用户明确合并确认，再合并到 `arch` 并删除任务分支；需要修改时 `executor` 更新后重新评审。
- 阶段出口：当前阶段需要处理的架构 PR/MR 已全部处理完、没有待处理的开放 PR/MR，并且（技术官确认架构基线可以输出，或用户明确确认架构完成并要求开始开发）后，S2.2 出口成立；给出“可以开启开发阶段”的提示，把 `S2.2` 追加到 `completedSteps`，`currentStep` 设为 `S3.1`，由组长开始开发阶段准备。`arch` 分支不合入默认分支。
- `arch`、`arch-<topic>` 分支只修改 `<projects-dir>/` 下的文件；不要改动根 README、`documents/` 或任何其他范围的文件。

### S3 开发阶段准备

| 节点 | 名称 | 负责角色 | 要做什么 / 完成条件 | 下一步 |
| --- | --- | --- | --- | --- |
| S3.1 | 开发分支构建 | 组长 | 在 S2.2 完成、技术官给出“可以开启开发阶段”的提示后，确认版本号并由组长先完成开发分支构建：首版从最新的 `arch` 创建并推送 `dev-<version>`；后续版本以上一版 `dev-<prev>` 为基线创建并推送 `dev-<version>`，再合并最新的 `arch`；确认 `devIntegrator`（从 `leader` / `tech-lead` / `product-manager` 中指定）。S3.1 不登记任务清单，具体工作项由用户或外部任务平台给出。完成 = `dev-<version>` 已在远端存在且包含正确基线（首版来自 `arch`；后续版本来自上一版 `dev-<prev>` 加最新 `arch`）、`devIntegrator` 已确认。 | S4 |

在 S3.1 完成前，`executor` 不得创建 `fun-*` / `fix-*` 分支或执行开发/修复任务。S3.1 的完成以 `dev-<version>` 实际存在、基线正确且 `devIntegrator` 已确认为准，不登记任务；`fun-*` / `fix-*` 在 S4 按执行人任务流程创建。若 `dev-<version>` 已存在且用户明确确认构建完成并要求开始开发，可把 `S3.1` 加入 `completedSteps`、设 `currentStep = S4`；缺少该分支时不能仅凭文字确认进入 S4。

### S4 开发实施与验收

- 入口：S3.1 完成、`currentStep = S4` 后，`executor` 才可在本阶段从 `dev-<version>` 自由创建一个或多个开发或缺陷修复分支：功能用 `fun-<feature>-<owner>`，修复用 `fix-<issue>`。具体事项可由用户或外部任务平台指定；技能不登记任务、不规定先后顺序、不记录逐项任务状态，可并行推进。
- 执行与 PR：内容开始后，`executor` 在任务分支实现或返工、自测；提交、推送、开 MR/PR 前按 SKILL 的提交确认规则取得同意，PR 目标为 `dev-<version>`。有测试要求就附结果；代码或修复改变后，原有评审结论失效。`dev-*`、`fun-*`、`fix-*` 只修改 `<projects-dir>/` 下的实现与测试，不改根 README、`documents/` 或其他范围。
- 逐 PR 评审：技术官对照架构基线做技术评审；产品经理对照 PRD 与需求验收标准做产品评审。两者都按 SKILL 的“PR 评审与合并本地门禁”在本地展示评审面板，并把记录写入 PR/MR 评审、评论或外部任务平台。评审不通过不得合并，`executor` 更新同一分支后重做受影响评审；技能不在 `state.json` 保存逐任务评审字段。
- 整合：两项评审通过后，`devIntegrator` 按 SKILL 的 PR 门禁展示结论并取得用户合并确认，再确认目标分支正确、范围检查 `PASS` 后合并到 `dev-<version>`、删除任务分支。发生 PR 冲突时按 Git 规范的“集成冲突与临时集成分支”处理；集成完成并清理临时分支后，询问用户是否删除原任务源分支。Gitee/Git 标记不能替代本地确认；整合人不能由提交人越权兼任。

#### S4 版本级最终验收

当本版本需要进入的全部功能/修复都已合并、没有待处理的开放开发或修复 PR/MR，且用户确认当前版本范围已经交付完整后，**仍在 S4 内完成版本级验收**：

1. **代码验收 — 技术官**：对 `dev-<version>` 当前内容核对构建、测试、代码质量、缺陷和技术基线；通过则设 `finalAcceptance.code = passed`，否则设 `changes-requested` 写明问题。
2. **产品验收 — 产品经理**：按 PRD 和需求验收标准对 `dev-<version>` 做整体验收；通过则设 `finalAcceptance.product = passed`，否则设 `changes-requested` 写明问题。
   - 如果用户明确确认代码验收和产品验收均已通过，并确认当前版本范围完整，可把 `finalAcceptance.code` 与 `finalAcceptance.product` 都设为 `passed`；仍然必须先满足没有待处理的开放 PR/MR 等硬条件。用户确认不能替代缺失的 `dev-<version>` 分支、已合并的修改或未处理的 PR。
3. 任一项为 `changes-requested`：不进入 S5。由用户或外部任务平台给出修复要求，`executor` 按 S4 规则创建 `fix-*` 分支并提交 PR（不写入任务清单）；把 `finalAcceptance.code` 与 `finalAcceptance.product` 都重置为 `pending`（因为修复会改变代码），保持 `currentStep = "S4"`。修复合入 `dev-<version>` 后，重新执行代码验收和产品验收。
4. 当没有待处理的开放 `fun-*` / `fix-*` PR/MR，且 `finalAcceptance.code = passed`、`finalAcceptance.product = passed` 时，S4 才完成：把 `S4` 追加到 `completedSteps`，设 `currentStep = S5.1`。

### S5 版本定版与发布

| 节点 | 名称 | 负责角色 | 要做什么 / 完成条件 | 下一步 |
| --- | --- | --- | --- | --- |
| S5.1 | 创建定版分支 | 组长 | 确认 S4 已完成且全部验收通过后，从 `dev-<version>` 创建 `v<version>`，合并最新 `doc` 后推送；**推送后立即将 `v<version>` 设为保护分支**（禁止强制推送和删除，只由组长定版维护）。S5 只做定版，不再执行验收，也不新增功能或缺陷修复。完成 = 定版分支存在且已保护，包含已验收的 `dev-<version>` 与最新 `doc`。 | S5.2 |
| S5.2 | 定版发布 | 组长 | 确认 `v<version>` 保护已生效；在已验收提交上创建并推送标签 `v<version>`，写发布说明，保留版本分支；确认 `dev-<version>` 不缺版本分支上的内容。**不要合入默认分支。** 完成 = `v<version>` 分支及标签、发布记录可查，默认分支未被发布改动。 | 本版本完成 |

S5 不再包含任何代码验收或产品验收；如果发现验收尚未完成或未通过，应保持/回到 S4 完成验收和必要修复，不得进入或继续发布。

发布完成后，把 `S5.2` 追加到 `completedSteps`，并在本地状态设 `status = completed`、`currentStep = null`、`blocked = null`。下一轮必须由组长显式开始：有新需求或产品范围变化时从 `S1` 开始；纯维护修复可从 `S3.1` 开始。技能不会自行开启下一轮。

## 3. 项目配置与进度状态

### 项目配置（已提交）

项目级稳定设定保存在 `.agents/project-workflow/config.json`，提交到 Git 默认分支；它不保存阶段、任务或进度。

```json
{
  "schemaVersion": 1,
  "project": "hello-gitee",
  "defaultBranch": "master",
  "projectsDir": "projects",
  "assignments": {
    "docIntegrator": "product-manager",
    "devIntegrator": "leader"
  }
}
```

- `project`、`defaultBranch`、`projectsDir`、`assignments` 以 config 为唯一来源；只有组长在默认分支按用户确认更新。S0.1 替换模板占位符并提交完整 config，完整 `config.json` 必须入库。
- `schemaVersion` 首版只接受 `1`；配置 JSON 解析失败、版本不符或字段非法时报告阻塞，由组长修正 config 后重新初始化/恢复，不能静默按默认值继续。
- 初始化或恢复时，把 config 的 `project`、`defaultBranch`、`projectsDir`、`assignments` 原样填入本地 `state.json` 的同名字段，不改变 state 结构；state 中这些字段只是本地快照，不是来源。
- 已有 state 与 config 不一致时运行 `python .agents/skills/project-development-workflow/scripts/sync-state-from-config.py` 只读检查；加 `--apply` 只同步四个共享字段，不改 state 结构和其他进度字段。
- 启动时核对 `config.defaultBranch` 与实际远端默认分支（本机 `origin/HEAD`；Gitee remote 还可用只读 API 的 `default_branch`）；不一致、config 缺失或无效时阻塞。取不到远端信息时按 config 继续，并在 `notes` 标明尚未远端核验。
- 默认分支必须是项目自述分支，不能是 `doc`、`arch`、`doc-*`、`arch-*`、`dev-*`、`fun-*`、`fix-*`、`int-*` 或 `v<version>` 工作流分支。

状态文件位置：仓库根目录下 `.agents/project-workflow/state.json`。它是本地看板，不提交 Git；技能只读取当前工作副本的事实并在本文件记录进度。更新前先重读，避免覆盖并发改动。

### 启动时自动恢复状态

`state.json` 不随 Git 提交，新 clone、新 worktree 或换机器后缺失是正常情况，不代表项目回到 `S0.1`。**每次技能启动**，state 缺失、损坏或与事实不一致时，按上节从 config 填入共享字段，再根据分支和标签恢复阶段等其余字段并写回本地 state。不要求先切换组长；自动恢复只写本地看板，不是 Git 提交，不触发提交流程。

可用 `python .agents/skills/project-development-workflow/scripts/recover-state.py --repo .` 只读校验本地 state；加 `--apply` 才写回。脚本只依据 config、实际分支和标签推断最小完成阶段，并保留 state 中前提仍成立、已经用户确认的后续进度；它不改 state 结构，也不自动提交。分支/标签证据不完整时输出 `WARN`，无法读取仓库或 config 时阻塞。

恢复时以本地及可访问远端实际存在的阶段分支、合并历史和标签为依据，按节点顺序判断最早尚未完成的节点。**不得用文档正文、代码注释、README、提交信息或模板里的“草稿 / 待评审 / TODO / 已完成”等文字推断流程阶段**：这些是内容描述，不是进度状态。

| 实际证据 | 推断结果 |
| --- | --- |
| 真正空仓库：没有提交、阶段分支或文档 | `completedSteps = []`，`currentStep = "S0.1"` |
| 默认分支有有效基线，但还没有 `doc` | `completedSteps = ["S0.1"]`，`currentStep = "S0.2"` |
| `doc` 已存在，但还没有 `arch`（不论文档正文是否写“草稿/待评审”） | 完成 `S0.1`、`S0.2`，`currentStep = "S1"` |
| `arch` 已存在且包含按模板叠加的 `<projects-dir>/README.md` | 完成到 `S2.1`，`currentStep = "S2.2"`；若只有空的 `arch` 或缺少该模板 README，则 `currentStep = "S2.1"` |
| `dev-<version>` 已存在且基线正确 | 完成到 `S3.1`，`currentStep = "S4"`，`version` 取对应的 `x.y.z` |
| `v<version>` 已存在 | 完成到 `S5.1`，`currentStep = "S5.2"` |
| 标签 `v<version>` 已存在 | `completedSteps` 含到 `S5.2`，`status = "completed"`，`currentStep = null` |

其余字段按以下规则处理：

- `version` 从最远的 `dev-*` / `v*` 分支名或标签中取最高语义版本；没有版本证据时用模板默认 `1.0.0`。
- `project`、`defaultBranch`、`projectsDir`、`assignments` 从 config 填入，不在恢复时从分支或 README 重新推断。若本地 state 的旧值与 config 不同，以 config 为准覆盖并在 `notes` 记录“已按 config 同步”；config 的值与 `arch` 实际目录或 README 不一致时报告阻塞，等待组长校正。
- `finalAcceptance` 两项仅在已有 `v<version>` 分支或对应标签证明 S4 已完成，或用户明确确认两项验收均通过且当前版本范围完整时推断为 `passed`；否则保持 `pending`。无法读取的具体 PR 评论或评审结论不编造，保留事实缺口说明。
- 用户或责任角色明确确认某阶段已完成并要求进入下一阶段时，把该确认记入 `notes`，直接补全对应的 `completedSteps` 并更新 `currentStep`。前提是该阶段必需的分支与产物已存在，用户确认不能替代缺失的 `doc`、`arch`、`dev-<version>` 分支或未处理的 PR/MR：
  - 文档完成 → 完成 `S1`，`currentStep = "S2.1"`；
  - 架构完成 → 完成 `S2.2`，`currentStep = "S3.1"`；
  - `dev-<version>` 已存在且用户确认开发分支构建完成 → 完成 `S3.1`，`currentStep = "S4"`；
  - `dev-<version>` 已存在、没有待处理 PR/MR 且用户确认两项验收通过 → `finalAcceptance.code = passed`、`finalAcceptance.product = passed`，完成 `S4`，`currentStep = "S5.1"`。
  不要因为文档/代码里写了“草稿”“待评审”“TODO”等文字而改判未完成，也不要要求为了确认阶段出口先切换责任角色。
- 多个版本分支同时存在时，以最高且相互一致的版本分支/标签为准；如果它们互相矛盾、架构模板或内容不完整或无法确认目标分支，选择证据更充分的节点并在 `notes` 记录冲突和待确认项，在角色面板提示用户可更正，但不能因此要求先切组长才能初始化。
- 恢复时在 `notes` 写明 `自动恢复：<采用的阶段分支/标签/内容证据>`；`updatedAt` 写恢复时间；未选角色时 `updatedByRole` 可以为 `null`，后续更新再写实际角色。
- 恢复完成后直接进入本次角色选择，不需要先选组长；每个新 clone/worktree 都按本流程自动恢复自己的本地看板。

```json
{
  "schemaVersion": 1,
  "project": "hello-gitee",
  "defaultBranch": "master",
  "version": "1.0.0",
  "projectsDir": "projects",
  "status": "active",
  "currentStep": "S0.1",
  "completedSteps": [],
  "assignments": {
    "docIntegrator": "product-manager",
    "devIntegrator": "leader"
  },
  "finalAcceptance": {
    "code": "pending",
    "product": "pending"
  },
  "blocked": null,
  "updatedAt": null,
  "updatedByRole": null,
  "notes": []
}
```

字段规则：

- `schemaVersion` 指 `state.json` 的版本，首版只接受 `1`。解析失败或版本不符时，按“启动时自动恢复状态”重建；无法判断时在角色面板说明待确认项。
- `project`、`defaultBranch` 从 config 填入，不独立改写；默认分支规则见上节。`version` 使用 `x.y.z`，在 S0.1/S3.1 由组长确认。`status` 为 `active` 或 `completed`。
- `projectsDir` 确定后 `<projects-dir>/` 一律取该值，且要与 `arch` 实际目录和根 README 的目录说明一致。S2.1 及后续阶段不得改名；确需变更必须另立迁移任务，并同步 config、相关分支、README 与 state。
- `currentStep` 取 `S0.1`、`S0.2`、`S1`、`S2.1`、`S2.2`、`S3.1`、`S4`、`S5.1`、`S5.2` 或 `null`。其中 `S1`、`S2.2`、`S4` 是迭代阶段，不依赖任务列表。发布完成后为 `null`。
- `completedSteps` 的合法顺序是 `S0.1 → S0.2 → S1 → S2.1 → S2.2 → S3.1 → S4 → S5.1 → S5.2`。`S1`、`S2.2`、`S4` 在出口条件满足后追加对应节点 ID；不检查任务数组，也不要求逐任务状态。
- `assignments.docIntegrator`、`assignments.devIntegrator` 在 config 中取值 `leader` / `tech-lead` / `product-manager`，不含 `executor`；默认分别是 `product-manager` 与 `leader`。
- `finalAcceptance` 只在 S4 版本级最终验收阶段使用：`code` 由技术官更新、`product` 由产品经理更新，取值 `pending` / `passed` / `changes-requested`。进入 S4 时初始为 `pending`；任一验收要求新增修复时，两项都重置为 `pending`；两项都为 `passed`，且当前版本范围内该合并的 PR/MR 已处理完、没有待处理的开放 `fun-*` / `fix-*` PR/MR 时 S4 才完成。旧状态缺少该字段时按“启动时自动恢复状态”补齐。
- `state.json` 不保存任务列表、任务 ID、认领人、排期或逐任务评审状态；任务来源与进度由用户、外部任务平台和仓库的 PR/MR/评审记录管理。不要为了恢复状态编造不存在的任务或评审数据。
- 旧版本 state 中如果还残留 `tasks` 字段，忽略它，不作为任务派发、阶段门禁或完成依据；可在状态自动恢复时删除该字段。
- `blocked` 为 `null`，或 `{ "step": "S1", "reason": "缺少 docs 评审结论", "needs": "product-manager" }`。解除后由组长清空并保留必要说明。
- `updatedAt` 用带时区的 ISO-8601 时间（例如 `2026-12-25T10:30:00+08:00`），`updatedByRole` 写实际更新者角色代码；`notes` 只追加简短说明，例如校准依据、退回原因。
- 读取时若 `currentStep` 不是 `completedSteps` 的合法后继，或字段自相矛盾，按“启动时自动恢复状态”从仓库事实重算并记录依据；仍无法判断时在角色面板列出不确定项请用户确认，不要求先切换组长。
