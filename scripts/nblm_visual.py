#!/usr/bin/env python3
"""一条命令用 NotebookLM 生成信息图 / 幻灯片。

流程：找到或创建笔记本 → 添加材料 → 生成（带风格）→ 下载成品。

示例：
    # 从一个 md 文档生成高级感信息图
    python3 nblm_visual.py 分享转录.md --style bank-annual

    # 指定内容焦点 + 竖版
    python3 nblm_visual.py 报告.pdf --prompt "只做第二章的杠铃策略" --orientation portrait

    # 生成幻灯片（下载为 pptx）
    python3 nblm_visual.py 材料.md --type slide-deck --style dark-gold --pptx

    # 复用已有笔记本继续出图（不重复传材料）
    python3 nblm_visual.py --notebook "馬凌畫廊分享" --prompt "只做第三章管钱" --style bank-annual

配额提示：免费账号每天可生成的图像类成品有限（实测 3-4 张左右），
撞到 RATE_LIMITED 就是当天配额用完，等次日刷新或升级 Google AI Pro。
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
VENV_CLI = Path.home() / ".venvs" / "notebooklm-py" / "bin" / "notebooklm"


def find_cli():
    if VENV_CLI.exists():
        return str(VENV_CLI)
    cli = shutil.which("notebooklm")
    if not cli:
        sys.exit("notebooklm CLI 未安装。先跑：python3 scripts/doctor.py --fix")
    return cli


def load_styles():
    p = SKILL_DIR / "styles.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def run(cmd, timeout=900, dry=False):
    if dry:
        print("[dry-run]", " ".join(str(c) for c in cmd))
        return subprocess.CompletedProcess(cmd, 0, "", "")
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def die_on_error(r, step):
    if r.returncode != 0:
        msg = (r.stdout + r.stderr).strip()
        if "RATE_LIMITED" in msg or "Rate limited" in msg:
            sys.exit(f"{step}失败：当天生成配额已用完（RATE_LIMITED）。等次日刷新，或给这个 Google 账号开 AI Pro 提额。")
        sys.exit(f"{step}失败：\n{msg[:800]}")


def find_or_create_notebook(cli, title, dry):
    if dry:
        print(f"[dry-run] 查找/创建笔记本：{title}")
        return "DRY-NOTEBOOK-ID"
    r = run([cli, "--quiet", "list", "--json"])
    die_on_error(r, "列出笔记本")
    for nb in json.loads(r.stdout).get("notebooks", []):
        if (nb.get("title") or "").strip() == title:
            print(f"复用已有笔记本：{title}（{nb['id'][:8]}…）")
            return nb["id"]
    r = run([cli, "--quiet", "create", title, "--json"])
    die_on_error(r, "创建笔记本")
    nb_id = json.loads(r.stdout)["notebook"]["id"]
    print(f"已创建笔记本：{title}（{nb_id[:8]}…）")
    return nb_id


def add_sources(cli, nb_id, sources, dry):
    for src in sources:
        r = run([cli, "--quiet", "source", "add", src, "-n", nb_id], timeout=300, dry=dry)
        die_on_error(r, f"添加材料 {src}")
        if not dry:
            print(f"已添加材料：{src}")


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("sources", nargs="*", help="材料：本地文件路径或 URL（可多个；复用笔记本时可不传）")
    ap.add_argument("-t", "--type", choices=["infographic", "slide-deck"], default="infographic")
    ap.add_argument("-s", "--style", default="bank-annual",
                    help="风格预设名（见 styles.json），或 none 不加风格（默认 bank-annual）")
    ap.add_argument("--style-text", default=None, help="自定义风格描述文本（覆盖预设）")
    ap.add_argument("-p", "--prompt", default="", help="内容要求，如 '只做第二章' '突出三个数字'")
    ap.add_argument("-n", "--notebook", default=None, help="笔记本标题（存在则复用，否则创建；默认取第一个材料的文件名）")
    ap.add_argument("-o", "--out", default=".", help="输出目录（默认当前目录）")
    ap.add_argument("--name", default=None, help="输出文件名（不含扩展名）")
    ap.add_argument("--orientation", choices=["landscape", "portrait", "square"], default="landscape")
    ap.add_argument("--detail", choices=["concise", "standard", "detailed"], default="standard")
    ap.add_argument("--slide-format", choices=["detailed", "presenter"], default="detailed")
    ap.add_argument("--length", choices=["default", "short"], default="default")
    ap.add_argument("--pptx", action="store_true", help="幻灯片下载为 pptx（默认 pdf；注意每页是整图，不可编辑）")
    ap.add_argument("--language", default="zh_Hans", help="输出语言（默认 zh_Hans 简体中文）")
    ap.add_argument("--timeout", type=int, default=600, help="生成等待秒数（默认 600）")
    ap.add_argument("--dry-run", action="store_true", help="只打印将执行的命令，不实际调用")
    args = ap.parse_args()

    cli = find_cli()
    styles = load_styles()

    # 风格文本
    style_text = args.style_text or ""
    nblm_style = "auto"
    if not style_text and args.style != "none":
        preset = styles.get(args.style)
        if not preset:
            sys.exit(f"未知风格预设 '{args.style}'。可用：{', '.join(styles)}，或用 --style-text 自定义")
        style_text = preset["text"]
        nblm_style = preset.get("nblm_style", "auto")

    # 笔记本
    if not args.notebook and not args.sources:
        sys.exit("至少提供材料文件，或用 --notebook 指定要复用的笔记本标题")
    title = args.notebook or Path(args.sources[0]).stem
    nb_id = find_or_create_notebook(cli, title, args.dry_run)

    # 材料
    add_sources(cli, nb_id, args.sources, args.dry_run)

    # 生成
    desc = "。".join(x for x in [args.prompt.strip("。 "), style_text] if x)
    gen = [cli, "--quiet", "generate", args.type, desc, "-n", nb_id,
           "--language", args.language, "--wait", "--timeout", str(args.timeout),
           "--retry", "2", "--json"]
    if args.type == "infographic":
        gen += ["--style", nblm_style, "--orientation", args.orientation, "--detail", args.detail]
    else:
        gen += ["--format", args.slide_format, "--length", args.length]
    print(f"正在生成 {args.type}（风格：{args.style if not args.style_text else '自定义'}，通常 1-2 分钟）...")
    r = run(gen, timeout=args.timeout + 120, dry=args.dry_run)
    die_on_error(r, "生成")
    if not args.dry_run:
        result = json.loads(r.stdout)
        if result.get("status") != "completed":
            sys.exit(f"生成未完成：{json.dumps(result, ensure_ascii=False)[:400]}")

    # 下载
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = args.name or f"{title}-{args.style if args.style != 'none' else args.type}"
    stem = re.sub(r'[/\\:*?"<>|]', "-", stem)
    ext = "png" if args.type == "infographic" else ("pptx" if args.pptx else "pdf")
    out_path = out_dir / f"{stem}.{ext}"
    dl = [cli, "--quiet", "download", args.type, str(out_path), "-n", nb_id, "--latest", "--force"]
    if args.type == "slide-deck" and args.pptx:
        dl += ["--format", "pptx"]
    r = run(dl, timeout=300, dry=args.dry_run)
    die_on_error(r, "下载")

    if not args.dry_run:
        if not out_path.exists():
            sys.exit(f"下载后未找到文件：{out_path}")
        print(f"\n✅ 完成：{out_path}（{out_path.stat().st_size // 1024} KB）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
