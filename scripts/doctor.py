#!/usr/bin/env python3
"""notebooklm-visuals 环境体检。

检查（--fix 时自动修复能修的）：
1. Python 版本
2. notebooklm-py CLI 是否安装、版本是否为 GitHub main（>=0.8）
   —— PyPI 稳定版 0.7.x 因 Google 域名迁移（notebooklm.google.com → notebook.google.com）
      登录必失败，必须装 git main。
3. NotebookLM 登录态是否有效（实际调 API 验证）

用法：
    python3 doctor.py          # 只检查
    python3 doctor.py --fix    # 检查 + 自动装 venv/CLI（登录仍需人工在浏览器完成）
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

VENV = Path.home() / ".venvs" / "notebooklm-py"
VENV_CLI = VENV / "bin" / "notebooklm"
GIT_SPEC = "notebooklm-py[browser] @ git+https://github.com/teng-lin/notebooklm-py"
MIN_VERSION = (0, 8)

OK = "  ✅"
BAD = "  ❌"
WARN = "  ⚠️ "


def run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def find_cli():
    if VENV_CLI.exists():
        return str(VENV_CLI)
    return shutil.which("notebooklm")


def cli_version(cli):
    try:
        r = run([cli, "--version"], timeout=30)
    except Exception:
        return None, ""
    out = (r.stdout + r.stderr).strip()
    m = re.search(r"version (\d+)\.(\d+)", out)
    return ((int(m.group(1)), int(m.group(2))) if m else None), out


def install_cli():
    print("  正在创建 venv 并从 GitHub main 安装 notebooklm-py（1-3 分钟）...")
    r = run([sys.executable, "-m", "venv", str(VENV)], timeout=120)
    if r.returncode != 0:
        print(BAD, "venv 创建失败：", r.stderr.strip()[:300])
        return False
    r = run([str(VENV / "bin" / "pip"), "install", "--upgrade", GIT_SPEC], timeout=600)
    if r.returncode != 0:
        print(BAD, "pip 安装失败：", r.stderr.strip()[:300])
        return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fix", action="store_true", help="自动修复能修的项")
    args = ap.parse_args()
    problems = 0

    print("== notebooklm-visuals 体检 ==\n")

    # 1. Python
    if sys.version_info >= (3, 10):
        print(OK, f"Python {sys.version.split()[0]}")
    else:
        print(BAD, f"Python {sys.version.split()[0]}（需要 3.10+，去 https://python.org 升级）")
        problems += 1

    # 2. CLI 安装与版本
    cli = find_cli()
    if not cli and args.fix:
        if install_cli():
            cli = find_cli()
    if not cli:
        print(BAD, "notebooklm CLI 未安装。加 --fix 自动安装，或手动执行：")
        print(f'       python3 -m venv {VENV} && {VENV}/bin/pip install --upgrade "{GIT_SPEC}"')
        problems += 1
    else:
        ver, raw = cli_version(cli)
        if ver is None:
            print(BAD, f"CLI 无法运行：{raw[:200]}")
            problems += 1
        elif ver < MIN_VERSION:
            print(BAD, f"CLI 版本过旧（{raw}）。PyPI 0.7.x 登录必失败（域名迁移 bug），需装 git main：")
            if args.fix and install_cli():
                ver2, raw2 = cli_version(str(VENV_CLI))
                if ver2 and ver2 >= MIN_VERSION:
                    print(OK, f"已升级：{raw2}")
                    cli = str(VENV_CLI)
                else:
                    problems += 1
            else:
                print(f'       {VENV}/bin/pip install --upgrade "{GIT_SPEC}"')
                problems += 1
        else:
            print(OK, f"notebooklm CLI：{raw}（{cli}）")

    # 3. 登录态（实际调 API）
    if cli:
        profiles = Path.home() / ".notebooklm" / "profiles"
        has_state = any(profiles.glob("*/storage_state.json")) if profiles.exists() else False
        if not has_state:
            print(BAD, "尚未登录。手动执行下面命令，在弹出的 Chrome 窗口里登录 Google：")
            print(f"       {cli} login --browser chrome")
            print("       （建议用小号/非主力 Google 账号；这是非官方接口，走你的账号 cookie）")
            problems += 1
        else:
            try:
                r = run([cli, "--quiet", "list", "--json"], timeout=90)
                if r.returncode == 0:
                    print(OK, "登录态有效（API 连通）")
                else:
                    print(WARN, "登录态可能已过期，重新登录：")
                    print(f"       {cli} login --browser chrome")
                    problems += 1
            except subprocess.TimeoutExpired:
                print(WARN, "API 请求超时（网络问题？），稍后重试")
                problems += 1

    print()
    if problems == 0:
        print("体检通过 ✅  可以直接用 nblm_visual.py 生成了。")
    else:
        print(f"发现 {problems} 个问题，按上面提示处理后重跑体检。")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
