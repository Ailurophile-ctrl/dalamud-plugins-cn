# Dalamud 插件聚合源（转发型）

把散落在多个小源里的插件合成一个 `pluginmaster.json`，Dalamud 里只订阅这一个地址。

**它不是镜像仓库。** `DownloadLink` 全部指向上游原始发布地址，本仓库只托管 JSON，不复制任何 DLL。

## 收哪些、不收哪些

收录 **13 条**，全部是「单个散落在小源里」的插件。

**故意不收的三类**（见 `exclude.txt`）：

| 类别 | 插件 | 原因 |
|---|---|---|
| 官方仓库 | SimpleTweaksPlugin、FPSPlugin、CharacterPanelRefined、DeepDungeonDex | 官方源本来就有，重复条目会和官方源打架 |
| `love.puni.sh/ment.json` 名下 | Artisan、AutoHook、AutoRetainer、Palantir、Saucy、Splatoon、WrathCombo、YesAlready | 那是 PunishXIV 大合集，单独订阅即可；重复收录会让版本判断失真 |
| `plogon.meowrs.com/cn`（刺猬库） | Glamourer、Penumbra、SimpleHeels | 汉化版有自己家，单独订阅；转发它的 `meowrs.com` 代理链接反而更脆 |

**所以最终要保留四个源**：官方 + `love.puni.sh/ment.json` + `plogon.meowrs.com/cn` + 本仓库。

## 用法

1. 复制仓库里 `pluginmaster.json` 的 raw 地址：

   ```
   https://raw.githubusercontent.com/Ailurophile-ctrl/dalamud-plugins-cn/main/pluginmaster.json
   ```

   国内直连不通时用镜像前缀：

   ```
   https://gh.atmoomen.top/raw.githubusercontent.com/Ailurophile-ctrl/dalamud-plugins-cn/main/pluginmaster.json
   ```

2. Dalamud → 设置 → 实验性功能 → 第三方插件仓库 → 加号 → 粘贴 → 保存
3. **把其他第三方源删掉**，只留四个：官方、`https://love.puni.sh/ment.json`、`https://plogon.meowrs.com/cn`、本仓库。

   同一个 `InternalName` 出现在多个源里，版本比较以谁为准不明确，最容易出现的症状是「上游明明发版了但不提示更新」。

## 首次部署

仓库必须是 **public**——Dalamud 拉 raw 地址不带凭证，私有库会 404。

先在 GitHub 建一个空仓库 `dalamud-plugins-cn`（**不要**勾 README / .gitignore / license，否则首推会冲突），然后：

```bash
cd my-plugins
git push -u origin main     # origin 已指向 github.com/Ailurophile-ctrl/dalamud-plugins-cn.git
```

推上去之后 Actions 会自动跑第一次；也可以进 Actions → refresh pluginmaster → Run workflow 手动触一次。

## 更新机制

`.github/workflows/update.yml` 每 6 小时跑一次：

```
抓 repos.txt 里全部上游 → 取每个插件的最新版 → 重写 pluginmaster.json → 有变化就提交
```

上游发版后最迟 6 小时跟上。想立刻刷新：Actions → refresh pluginmaster → Run workflow。

## 这个方案解决什么 / 不解决什么

| | |
|---|---|
| 解决 | 零散插件从 5 个源收敛到 1 个；换机器少填 5 个地址 |
| 解决 | 上游换仓库 / 换 tag 命名，只改 `repos.txt` 一行 |
| **不解决** | **上游删库**。`DownloadLink` 指上游，上游删了这里一起失效 |
| **不解决** | **国服禁用名单**。DalamudCN 按 `InternalName` 拦，换源绕不过去 |

## 本地维护

```bash
python build.py
```

两种模式自动切换：

- 仓库里已有 `pluginmaster.json` → **刷新模式**：按现有 `InternalName` 抓上游最新版（CI 用这个）
- 删掉 `pluginmaster.json` 再跑 → **本地模式**：读本机 `installedPlugins`，按 `InstalledFromUrl` 排除官方，优先匹配本机版本

结果看 `report.txt`：收录了什么、缺了什么、哪个源抓失败、按 `exclude.txt` 跳过了什么。

## 加新插件

1. 游戏里正常装好
2. 确认它的来源源在 `repos.txt` 里（不在就加一行）
3. 删掉 `pluginmaster.json`，跑 `python build.py`
4. 看 `report.txt` 没有「上游没找到」，提交

## 已知取舍

- **`Glamourer` / `Penumbra` / `SimpleHeels` 不在这里**。它们走的是刺猬库 `plogon.meowrs.com/cn`，下载地址是 `https://meowrs.com/https://github.com/MeowZWR/...` 代理形式，指向 MeowZWR 汉化分支。所以那个源必须保留订阅；哪天不想要汉化版，删掉刺猬库、改从官方源装原版即可，本仓库不受影响。
- **`vnavmesh` 两个流派**：awgil 原版（1.2.3.x）和 AtmoOmen 国服分支（0.9.5.x），`InternalName` 相同。本仓库锁的是 awgil 原版（`puni.sh/api/repository/veyn`）。
- `ApplicableVersion` / `LoadRequiredState` / `LoadSync` / `LoadPriority` 这些字段是从上游整条复制的，别手工精简——它们决定加载顺序。
- `DalamudApiLevel` 上游偶尔返回字符串 `"15"`，脚本会统一转 int，避免反序列化失败。
