---
name: notebooklm-visuals
description: 用 NotebookLM 从文档/链接生成高级感信息图或幻灯片（命令行直调，不开网页）。当用户要求"用 NotebookLM 做信息图/PPT/幻灯片"、要"高级感/私人银行年刊质感"的图、或给出材料要求做成 NotebookLM 风格视觉成品时触发。需要 Google 账号登录一次。
arguments: [source_file]
argument-hint: [材料文件或 URL]
allowed-tools: Bash Read Write Glob
metadata:
  short-description: NotebookLM 生成信息图/幻灯片
---

# notebooklm-visuals

把文档丢给 NotebookLM，命令行直接生成信息图（PNG）或幻灯片（PDF/PPTX），风格可控。底层是非官方库 [notebooklm-py](https://github.com/teng-lin/notebooklm-py)。

> `<skill_dir>` = 本 skill 所在目录（Claude Code 下通常 `~/.claude/skills/notebooklm-visuals`）。

## 第 0 步：体检（首次必做）

```bash
python3 <skill_dir>/scripts/doctor.py --fix
```

- 自动装的：venv + notebooklm-py CLI（**必须装 GitHub main**，PyPI 0.7.x 因 Google 域名迁移登录必失败——这是最大的坑，别装错）
- 只能人工做的：登录。跑 `~/.venvs/notebooklm-py/bin/notebooklm login --browser chrome`，弹出 Chrome 窗口后**用户自己**登录 Google。建议用小号（非官方接口，走账号 cookie，配额和风控都算在该账号头上）

## 第 1 步：一条命令生成

```bash
# 默认：高级感信息图（bank-annual 风格，横版，简体中文）
python3 <skill_dir>/scripts/nblm_visual.py 材料.md

# 指定内容焦点（做章节图时必用，一图一个主题效果最好）
python3 <skill_dir>/scripts/nblm_visual.py --notebook "已有笔记本标题" \
  --prompt "只做第二章'杠铃策略'：一头长期持仓无视波动，一头小仓位高倍数项目" \
  --style bank-annual -o ~/Desktop/输出目录

# 幻灯片
python3 <skill_dir>/scripts/nblm_visual.py 材料.md -t slide-deck --style dark-gold --pptx
```

关键参数：`-t` 类型（infographic/slide-deck）· `-s` 风格预设 · `--style-text` 自定义风格 · `-p` 内容要求 · `--orientation` 横竖方形 · `-n` 笔记本标题（同名复用，批量出图时传材料一次即可）· `-o` 输出目录 · `--dry-run` 只看命令

## 风格预设（styles.json，可自行增改）

| 预设 | 效果 |
|------|------|
| `bank-annual`（默认） | 私人银行年刊质感：羊皮纸底、藏蓝主色、古铜金 3D 纸雕图标（实测还原度最高的"高级感"） |
| `sketchnote` | 手账笔记：米色纸、深蓝橙手绘 |
| `dark-gold` | 深色金简报：黑底金字大数字（适合 slide-deck） |
| `bento` | Bento 网格卡片 |
| `scientific` | 科研论文图 |

风格控制两层叠加：预设的 `nblm_style`（NotebookLM 官方 11 种）+ 风格描述文本（配色/材质/排版要求），实测描述文本执行得很精确。

## 必须知道的坑（实测记录，2026-08）

1. **配额**：免费账号每天图像类成品约 3-4 张，撞 `RATE_LIMITED` 就是当天没了（脚本会明确报出来）。批量做图集要么分天，要么账号开 Google AI Pro。**不要**在配额报错后重复 download——会把旧成品存成新文件名（脚本已防）
2. **PPTX 不可编辑**：每页是一张整图。要可编辑 PPT 用 magazine-web-ppt 或 pptx skill
3. 语言代码是 `zh_Hans` 不是 `zh`
4. 登录态过期：重跑 login 命令即可；升级/重装 CLI 必须走 git main（doctor 会查）
5. 一图一主题效果远好于大而全；批量时串行生成，不要并发
6. **中文偶发错别字**：出图的大标题/大字偶尔写错字（实测出现过"管理"→"管领"）。交付前必须 Read 成品逐张检查文字；重生成时在 prompt 里把标题原文写死并要求"用字准确无错别字"

## 给 Claude 的执行建议

- 生成要 1-2 分钟，用后台运行，完成后 Read 成品图检查风格是否执行到位，再交付
- 批量章节图：先用材料建好笔记本，之后每张都用 `--notebook 标题 --prompt "只做第X章…"` 复用，材料只传一次
- 用户说"高级感/神鱼那种"= `bank-annual`
