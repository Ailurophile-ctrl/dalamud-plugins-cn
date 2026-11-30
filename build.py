# -*- coding: utf-8 -*-
"""
把本机 Dalamud 已装插件聚合成本地 pluginmaster.json（转发型：DownloadLink 指向上游原始资产）。

用法:
    python build.py            # 抓上游 -> 生成 pluginmaster.json + report.txt

设计要点:
  1. 整条复制上游条目，不手抄字段。LoadRequiredState / CanUnloadAsync / LoadSync
     这些字段决定加载行为，漏掉会让插件表现异常。
  2. DownloadLink 全部保留上游 URL。上游改用新版本号路径后本文件会过期，
     所以必须定期重跑（见 .github/workflows/update.yml）。
  3. 同一个 InternalName 在多个源出现时，以「本机已装版本号」匹配到的为准，
     匹配不到再取第一个。vnavmesh 就属于这种（awgil 原版 vs 国服分支）。
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

ROAMING = Path(os.environ["APPDATA"]) / "XIVLauncherCN" if os.environ.get("APPDATA") else None
INSTALLED = ROAMING / "installedPlugins" if ROAMING else None
CONFIG = ROAMING / "dalamudConfig.json" if ROAMING else None
OUT = Path(__file__).resolve().parent / "pluginmaster.json"
REPORT = Path(__file__).resolve().parent / "report.txt"

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# raw.githubusercontent.com / github.com 直连在国内容易被断，失败后走镜像重试
MIRRORS = [
    "https://gh.atmoomen.top/",
    "https://gh-proxy.com/",
]


def _get(url, timeout):
    req = urllib.request.Request(url, headers=UA)
    raw = urllib.request.urlopen(req, timeout=timeout).read()
    if raw[:2] == b"\xef\xbb\xbf":
        raw = raw[2:]
    return json.loads(raw.decode("utf-8", "replace"))


def fetch(url, timeout=60, tries=3):
    """
    github 系地址：直连只试一次、超时压到 15s（国内 443 常年被 reset，
    等 3×60s 毫无意义），失败立刻转镜像；非 github（puni.sh 等）保持多次重试。
    """
    last = None
    if "github" in url:
        try:
            return _get(url, 15)
        except Exception as e:
            last = e
        for m in MIRRORS:
            for _ in range(2):
                try:
                    return _get(m + url, timeout)
                except Exception as e:
                    last = e
        raise last
    for _ in range(tries):
        try:
            return _get(url, timeout)
        except Exception as e:
            last = e
    raise last


def read_repo_list():
    """优先读同目录 repos.txt（CI 用），否则读本机 Dalamud 配置。"""
    local = Path(__file__).resolve().parent / "repos.txt"
    if local.exists():
        urls = [
            line.strip()
            for line in local.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        if urls:
            return urls
    if CONFIG is None or not CONFIG.exists():
        return []
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    return [i["Url"] for i in cfg["ThirdRepoList"]["$values"] if i.get("IsEnabled")]


def installed_map():
    """InternalName -> (本机已装 AssemblyVersion, 来源)。来源 OFFICIAL 的插件不收进聚合源。"""
    res = {}
    if INSTALLED is None or not INSTALLED.is_dir():
        return res
    for name in os.listdir(INSTALLED):
        d = INSTALLED / name
        if not d.is_dir():
            continue
        found = None
        for sub in d.iterdir():
            if sub.is_dir() and (sub / f"{name}.json").is_file():
                found = sub / f"{name}.json"
                break
        if not found:
            continue
        try:
            m = json.loads(found.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        internal = m.get("InternalName") or name
        res[internal] = (m.get("AssemblyVersion") or "", m.get("InstalledFromUrl") or "")
    return res


def as_list(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("plugins", "Plugins", "items"):
            if isinstance(data.get(key), list):
                return data[key]
    return []


def normalize(item):
    """
    1) 把上游偶尔写成字符串的数字字段统一成 int，避免 Dalamud 反序列化失败。
    2) 丢掉 DownloadCount：这个值每几分钟就变，会让 6 小时一次的 Actions
       每次都"看起来有变化"并提交一堆纯噪音提交。版本号/下载地址才是真变化。
    """
    item.pop("DownloadCount", None)
    for key in ("DalamudApiLevel", "TestingDalamudApiLevel"):
        v = item.get(key)
        if isinstance(v, str):
            try:
                item[key] = int(v.strip())
            except ValueError:
                item.pop(key, None)
    return item


def load_exclude():
    """exclude.txt：永不收录的 InternalName。本地与 CI 都生效。"""
    p = Path(__file__).resolve().parent / "exclude.txt"
    if not p.exists():
        return set()
    return {
        line.strip()
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }


def ver_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except Exception:
        return (0,)


def load_targets():
    """
    返回 (名字->期望版本|None, 模式)
      仓库已有 pluginmaster.json -> 按它里面的 InternalName 刷新，取上游最新（CI 模式）
      否则 -> 按本机已装列表取，优先匹配本机版本（本地模式）
    exclude.txt 里的名字一律剔除。
    """
    skip = load_exclude()
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
            if isinstance(old, list) and old:
                names = [e["InternalName"] for e in old if e.get("InternalName")]
                names = [n for n in names if n not in skip]
                if names:
                    return {n: None for n in names}, "ci"
        except Exception:
            pass
    inst = installed_map()
    third = {k: v[0] for k, v in inst.items() if v[1] != "OFFICIAL" and k not in skip}
    official = sorted(k for k, v in inst.items() if v[1] == "OFFICIAL")
    return third, ("local", official)


def main():
    repos = read_repo_list()
    targets, mode = load_targets()
    if isinstance(mode, tuple):
        mode_name, official = mode
        print(f"本地模式：已装第三方 {len(targets)} 个，官方源跳过 {len(official)} 个")
    else:
        mode_name, official = mode, []
        print(f"刷新模式：按仓库现有 {len(targets)} 条重新抓最新版")
    print(f"源 {len(repos)} 个")

    if not targets:
        print("目标 0 个：没有 pluginmaster.json，本机也没有已装第三方插件。", file=sys.stderr)
        print("  这个 json 同时是「目标清单」，重建时必须先恢复一份，"
              "或在装了插件的机器上跑本地模式。", file=sys.stderr)
        print("  拒绝写出空清单。", file=sys.stderr)
        return 2

    pool = {}      # InternalName -> [条目...]
    errors = []
    for url in repos:
        try:
            data = fetch(url)
        except Exception as e:
            errors.append(f"{url}  ->  {e}")
            print(f"[FAIL] {url} {e}")
            continue
        entries = as_list(data)
        print(f"[OK]   {len(entries):4d} 条  {url}")
        for e in entries:
            key = e.get("InternalName") or e.get("Name")
            if not key:
                continue
            e["_src"] = url
            pool.setdefault(key, []).append(e)

    out = []
    picked_from = {}
    for internal, want_ver in sorted(targets.items()):
        cands = pool.get(internal)
        if not cands:
            picked_from[internal] = None
            continue
        if want_ver is not None:
            best = next((c for c in cands if str(c.get("AssemblyVersion")) == str(want_ver)), None)
            if best is None:
                best = max(cands, key=lambda c: ver_tuple(c.get("AssemblyVersion")))
        else:
            best = max(cands, key=lambda c: ver_tuple(c.get("AssemblyVersion")))
        item = normalize({k: v for k, v in best.items() if not k.startswith("_")})
        out.append(item)
        picked_from[internal] = (best["_src"], best.get("AssemblyVersion"))

    # 一条都没抓到就绝不落盘：否则上游集体抽风时会把现有清单覆盖成 []，
    # 下一次运行又会因为「json 为空」退回本地模式，从此再也好不了。
    if not out:
        print("抓取结果 0 条，拒绝写入 pluginmaster.json（保留原文件）。", file=sys.stderr)
        for line in errors:
            print(f"  {line}", file=sys.stderr)
        return 1

    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"生成 {len(out)} 条（模式: {mode_name}）/ 目标 {len(targets)} 个", ""]
    lines.append("=== 已收录")
    for internal in sorted(picked_from):
        v = picked_from[internal]
        lines.append(f"{internal:26s} {'缺失' if v is None else f'{v[1]}  <-  {v[0]}'}")
    missing = [k for k, v in picked_from.items() if v is None]
    if missing:
        lines += ["", "=== 上游没找到（缺源或已下线）"] + missing
    skipped = sorted(load_exclude())
    if skipped:
        lines += ["", "=== 按 exclude.txt 跳过（官方源 / ment.json / 刺猬库名下，不重复收）"] + skipped
    if official:
        lines += ["", "=== 官方仓库插件，不收进本清单（避免与官方源重复）"] + official
    if errors:
        lines += ["", "=== 抓取失败"] + errors
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print()
    print(f"写入 {OUT}")
    print(f"缺失 {len(missing)} 个: {', '.join(missing) if missing else '-'}")
    if errors:
        print(f"失败源 {len(errors)} 个，见 report.txt")


if __name__ == "__main__":
    sys.exit(main())
