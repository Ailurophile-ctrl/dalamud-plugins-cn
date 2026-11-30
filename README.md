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

## 上游源与分工

被整合的 8 个源，谁负责哪几个插件（`拉到` 是该源返回的总条数，`收录` 是真正进了 `pluginmaster.json` 的）：

| 源 | 地址 | 拉到 | 收录 |
|---|---|---|---|
| puni.sh / veyn | `https://puni.sh/api/repository/veyn` | 6 | BossMod、vnavmesh、visland、vfallguy |
| puni.sh / erdelf | `https://puni.sh/api/repository/erdelf` | 2 | AutoDuty |
| puni.sh / knightmore | `https://puni.sh/api/repository/knightmore` | 4 | MappingTheRealm |
| AtmoOmen 国服 | `raw.githubusercontent.com/AtmoOmen/DalamudPlugins/main/pluginmaster.json` | 12 | DailyRoutines、GatherBuddyReborn、Raphael.Dalamud、UntarnishedHeart |
| OLDBAI213 | `raw.githubusercontent.com/OLDBAI213/OLDBAI/Main-Branch/pluginmaster.json` | 5 | ICE |
| NightmareXIV | `github.com/NightmareXIV/MyDalamudPlugins/raw/main/pluginmaster.json` | 16 | Lifestream |
| OhKannaDuh | `raw.githubusercontent.com/OhKannaDuh/plugins/refs/heads/master/manifest.json` | 1 | BOCCHI |
| FFXIV-CombatReborn | `raw.githubusercontent.com/FFXIV-CombatReborn/CombatRebornRepo/main/pluginmaster.json` | 11 | **0** |

三条读法：

- `puni.sh` 那三条是**同一台服务器**（`love.puni.sh`）下的三个作者命名空间，不是三个独立站点。所以它挂的时候三个一起挂。
- 只收录了「本机装过」的，所以 6 条里只取 4 条、12 条里只取 4 条。没取的那些不是不能用，是没装过，按需在 `repos.txt` 加源后单独装更合适。
- **CombatReborn 那条贡献 0**。它旗下的主力 WrathCombo 在 `ment.json` 名下（见 `exclude.txt`），BossModReborn 则和你的 BossMod 冲突。留着是为了以后可能装它家别的插件，删掉也不影响产物。
- 表里 4 个 `raw.githubusercontent.com` 的地址，本机直连是断的（443 被 reset），`build.py` 会先试一次 15 秒、失败立刻切 `gh.atmoomen.top` 镜像。CI 上直连正常，走的是同一条路径。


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

## 日常维护

**常态下不用管。** Actions 每 6 小时自己跟上游，唯一会失败的情形是某个源临时挂掉，下一轮会自愈。

改动只碰三个文件，各管一件事：

| 想做的事 | 改哪个 | 做完还要做什么 |
|---|---|---|
| 不再收录某个插件 | `exclude.txt` 加一行 | 手动从 `pluginmaster.json` 删掉那一条，或删掉整个 json 让本地模式重生成 |
| 加一个新源 / 删一个旧源 | `repos.txt` | push 后会因 `paths` 触发 Actions 自动重跑 |
| 新插件要进清单 | 游戏里先装好 | 删掉 `pluginmaster.json` → 本地跑 `python build.py` → 提交 |

为什么「加插件」要删 json 再跑：`build.py` 见到已有 `pluginmaster.json` 就进刷新模式，只会更新现有 13 个的版本号，不会去发现新插件。删掉它才会重新扫本机 `installedPlugins`。

## 故障排查

| 现象 | 原因 | 处理 |
|---|---|---|
| Actions 日志里某个源 `[FAIL]` | `puni.sh` / `love.puni.sh` 偶发超时 | 重跑一次即可；连续几轮都失败再看该源官网 |
| Actions 成功但 Dalamud 不提示更新 | 上游换了版本号路径，或同一 `InternalName` 在多个源里重复 | 看 `report.txt` 的版本号；确认只剩四个源 |
| 装插件时报 404 | 上游删库或改名 | 改 `repos.txt` 对应那行 |
| 本地 `python build.py` 抓不动 GitHub | 本机 `github.com:443` 被阻断 | 脚本自带镜像兜底；不行就临时开代理，或直接靠 Actions 生成后再 `git pull` |

## 换机器 / 灾难恢复

```bash
git clone https://github.com/Ailurophile-ctrl/dalamud-plugins-cn.git
```

仓库里只有 6 个小文件（< 100 KB），DLL 全在上游，所以不用备份二进制。真要担心上游删库，得另做镜像型仓库，那是另一套方案。

**不要把 token 写进仓库。** Actions 用的是 GitHub 自动注入的 `GITHUB_TOKEN`（`permissions: contents: write`），不需要任何 PAT。PAT 只在你自己本机推送时用。

## 已知取舍

- **`Glamourer` / `Penumbra` / `SimpleHeels` 不在这里**。它们走的是刺猬库 `plogon.meowrs.com/cn`，下载地址是 `https://meowrs.com/https://github.com/MeowZWR/...` 代理形式，指向 MeowZWR 汉化分支。所以那个源必须保留订阅；哪天不想要汉化版，删掉刺猬库、改从官方源装原版即可，本仓库不受影响。
- **`vnavmesh` 两个流派**：awgil 原版（1.2.3.x）和 AtmoOmen 国服分支（0.9.5.x），`InternalName` 相同。本仓库锁的是 awgil 原版（`puni.sh/api/repository/veyn`）。
- `ApplicableVersion` / `LoadRequiredState` / `LoadSync` / `LoadPriority` 这些字段是从上游整条复制的，别手工精简——它们决定加载顺序。
- `DalamudApiLevel` 上游偶尔返回字符串 `"15"`，脚本会统一转 int，避免反序列化失败。
- **`DownloadCount` 被主动丢弃**。这个数字每几分钟就变（每次有人装插件都 +1），留着会让 Actions 每 6 小时提交一次纯噪音改动。代价是插件安装器里看不到下载量排序，对本仓库用途没有影响。同理，判断「有没有真更新」只看 `AssemblyVersion` 和 `DownloadLinkUpdate`。
