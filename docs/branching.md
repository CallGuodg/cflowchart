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

`.github/workflows/branch-policy.yml` 按 PR 的 base 分支判定：

| PR base | 允许的 head | 违反时 |
| --- | --- | --- |
| `develop` | `feature/*` `fix/*` `hotfix/*` `chore/*` `docs/*` `refactor/*` `test/*` | 报错并给出规范前缀 |
| `main` | 只允许 `develop` | 报错 |
| `release/*` | 一律拒绝 | 报错 |
| 其他 | 不限制 | — |

`release/*` 的起点另有一次独立校验：分支创建时（`create` 事件）回溯它最早那个
不在 `main` 里的提交，其父提交必须**正好等于** `main` 的最新提交，否则报错。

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

**前提**：仓库已转为 public，GitHub Free 计划对公开仓库开放分支保护
（Branch protection）与 Rulesets。私有时期那段 403

```
Upgrade to GitHub Pro or make this repository public to enable this feature.
```

不再适用——服务端硬拦现在只是"要不要去 Settings 里打开"的问题。

当前在流程层面实际生效的是：

| 手段 | 强度 | 说明 |
| --- | --- | --- |
| `branch-policy.yml` | 红叉，不拦 | PR 方向不合规会失败；未开 required status check 时作者仍点得动 Merge |
| `.githooks/pre-push` | 本机拦截 | 需每人执行一次 `git config core.hooksPath .githooks`，`--no-verify` 可绕 |
| 代码评审 | 真正有效 | 合并权限集中在少数人手里，这一条仍是主要防线 |

建议在 GitHub 仓库设置里补上服务端保护（公开仓库免费）：

- **Settings → Branches**：为 `main` 和 `develop` 各加一条 branch protection rule
  - Require a pull request before merging
  - Require status checks to pass，勾选 `branch-policy` 的 `允许的合并方向`
  - 禁止 force push 和删除分支
- 或者 **Settings → Rules → New ruleset**，按 `main` / `develop` 的分支模式批量套用同样的规则。

打开之后，`branch-policy` 与"必须走 PR"从红叉提示升级成真正的拦截。
规则本身比强制工具重要——工具只防手滑。

## 一次性准备（每人一次）

```bash
git config core.hooksPath .githooks
```

不装也能提交，只是少了本地那道防线。
