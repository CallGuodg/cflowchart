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

**必须知道的前提**：本仓库是私有仓库 + GitHub Free 计划，分支保护
（Branch protection）和 Rulesets 的 API 都返回

```
Upgrade to GitHub Pro or make this repository public to enable this feature.
```

所以服务端做不到"禁止直接 push"和"required status check"。当前实际生效的是：

| 手段 | 强度 | 说明 |
| --- | --- | --- |
| `branch-policy.yml` | 红叉，不拦 | PR 方向不合规会失败，但作者仍点得动 Merge |
| `.githooks/pre-push` | 本机拦截 | 需每人执行一次 `git config core.hooksPath .githooks`，`--no-verify` 可绕 |
| 代码评审 | 真正有效 | 合并权限集中在少数人手里，这一条才是当下的主要防线 |

想把前两条升级成硬拦，三个选项：

1. **升级 GitHub Pro / Team**（约 $4/人/月起）。私有仓库会解锁分支保护，
   可以做到：禁止直接 push、必须走 PR、必须某个状态检查通过。
2. **仓库转为 public**。免费获得全部保护能力，但内部工具代码会公开，
   通常不可接受。
3. **换到自建 Git 服务**（GitLab CE / Gitea）。服务端 pre-receive hook
   能做任何事情，包括精确的 base/head 限制，成本是维护一台服务器。

推荐顺序：先靠 Actions + 评审跑一段时间，确认这套流程真的被用起来，
再决定是否为它付 Pro 的钱。规则本身比强制工具重要——工具只防手滑。

## 一次性准备（每人一次）

```bash
git config core.hooksPath .githooks
```

不装也能提交，只是少了本地那道防线。
