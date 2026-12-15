# 分支模型

四条分支，单向流动。规则只有三条，其余都是推论。

```
feature/*  ──PR──▶  develop  ──PR──▶  main  ──拉出──▶  release/*
（干活）           （集成）          （主干）          （冻结发版）
```

## 分支职责

| 分支 | 是什么 | 谁往里合 | 生命周期 |
| --- | --- | --- | --- |
| `feature/<主题>` | 一个功能、一个修复 | 开发者自己 | 合并后删除 |
| `develop` | 集成分支，永远可构建 | 只接收短分支的 PR | 常驻 |
| `main` | 主干，每次提交都是一个可交付版本 | 只接收 `develop` 的 PR | 常驻 |
| `release/<版本>` | 发布冻结分支，只修阻塞问题 | 从 `main` 拉出，不合入 | 发版后删除 |

`fix/` `hotfix/` `chore/` `docs/` `refactor/` `test/` 与 `feature/` 同级同权，
按改动性质挑前缀即可。

## 三条规则

1. **`feature/*` 只能合并到 `develop`**
2. **`main` 只能从 `develop` 拉取／合并**
3. **`release/*` 只能从 `main` 拉取**

推论：`feature/*` 永远不直接进 `main`；`release/*` 不接受任何合并请求；
`develop` 不接收 `release/*` 的合并（新版本从 `main` 出来后，`develop`
自然已包含这些提交，不需要回灌）。

### 校验矩阵

`.github/workflows/branch-policy.yml` 既在 PR 时校验合并方向，也在分支创建时校验 `release/*` 的起点：

| 触发 | 对象 | 允许 | 违反时 |
| --- | --- | --- | --- |
| PR | base `develop` | head 为 `feature/*` `fix/*` `hotfix/*` `chore/*` `docs/*` `refactor/*` `test/*` | 报错并给出规范前缀 |
| PR | base `main` | head 只允许 `develop` | 报错 |
| PR | base `release/*` | 一律拒绝 | 报错 |
| PR | 其他 base | 不限制 | — |
| 分支创建（`create` 事件） | 新建的 `release/*` | 起点必须正好是 `main` 的最新提交 | 报错 |

#### `release/*` 起点校验（分支创建时）

`release-origin` job 在**创建分支**时触发（`create` 事件、`ref_type == "branch"`、
分支名以 `release/` 开头），不依赖 PR；分支一推上远端就检查：

1. 找出 `release/*` 上第一个不在 `origin/main` 里的提交，它的**父提交**必须
   **正好等于** `origin/main` 的最新提交。
2. 分支上还没有新提交时，tip 本身必须正好等于 `origin/main` 的最新提交。
3. 不满足则 job 失败：`release 起点不对`（`$REF 必须从 main 的最新提交拉出`）。
4. 远端还查不到该分支时跳过本次检查；若 `main` 在分支创建后、检查前又前进，
   也会按最新 `main` 校验并报错。

这条校验有一个修不掉的局限：git 不记录"分支是从哪个分支拉出来的"，所以
"从 `feature/x` 拉出的 release"和"从 `main` 拉出后又提交了同样内容"在提交图上
完全一致，程序无法区分。它能抓住的是 **"main 已前进、却从旧分叉点拉"** 这类
手滑；故意从 feature 拉的情况只能靠 review。

## 日常操作

### 开工

```bash
git switch develop && git pull --ff-only
git switch -c feature/charge-derating
# 干活、提交
git push -u origin feature/charge-derating
```

### 合入 develop

```bash
gh pr create --base develop --head feature/charge-derating
gh pr merge --merge          # 保留合并记录，不用 --squash 也行，看你喜好
git switch develop && git pull --ff-only
git branch -d feature/charge-derating
```

### 提升到 main

只有 `develop` 能进 `main`：

```bash
gh pr create --base main --head develop
gh pr merge --merge
```

### 发版

```bash
git switch main && git pull --ff-only
git switch -c release/0.6
# 只修阻塞问题；版本号、变更日志在这里定稿
git push -u origin release/0.6
```

发版动作（打 tag、传产物、写 release notes）在 `main` 的合并提交上做：

```bash
git switch main && git pull --ff-only
git tag -a v0.6.0 -m "v0.6.0"
git push origin v0.6.0
```

`release/*` 用完删掉，不要长期保留。

## 强制手段与它的边界

仓库已 public，GitHub Free 计划对公开仓库开放分支保护与 Rulesets，服务端硬拦已经打开：

| 手段 | 强度 | 说明 |
| --- | --- | --- |
| Branch protection（`main`） | 服务端硬拦 | 必须走 PR（required approving reviews = 0，单人仓库不能自审）；required status check：GitHub Actions 的 `允许的合并方向`；`enforce_admins = true`；禁止 force push、禁止删除分支；不要求 head 必须最新（strict 关闭） |
| Branch protection（`develop`） | 服务端硬拦 | 同上；`允许的合并方向` 同时限制 head 只能是短分支 |
| `branch-policy.yml` | 检查 | PR 方向校验 + `release/*` 创建时的起点校验；在 `main` / `develop` 上作为 required check 生效 |
| `.githooks/pre-push` | 本机拦截 | 需每人执行一次 `git config core.hooksPath .githooks`，`--no-verify` 可绕 |
| 代码评审 | 组织手段 | 合并权限集中在少数人手里 |

由此得到的实际效果：

- `main` / `develop` 不能直接 push，管理员也不例外（`enforce_admins = true`）：必须开 PR，
  且 `允许的合并方向` 通过才能 Merge；方向或分支名不合规会变红并阻塞 Merge。
- required approve 为 0，单人维护不需要别人点 Approve；有协作者后可把
  `required_approving_review_count` 调成 1。
- **`release/*` 没有走 branch protection**：REST API 只支持已存在分支名，不支持
  `release/*` 通配符；而 Rulesets 的 required status check 会连带拦截直接向
  `release/*` 的修复提交（发版流程需要直接 push 修复）。所以"`release/*` 不接受合并"
  目前由 `branch-policy.yml` 的红叉 + 创建时的 `release-origin` 校验承担，不是硬拦。

如果以后要把 `release/*` 的合并也变成服务端硬拦，可以在 Settings → Rules 建一条覆盖
`refs/heads/release/*` 的 ruleset，并接受"向 release 分支也只能走 PR"的代价。
规则本身比强制工具重要——工具只防手滑。

## 一次性准备（每人一次）

```bash
git config core.hooksPath .githooks
```

不装也能提交，只是少了本地那道防线。
