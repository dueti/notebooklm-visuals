# notebooklm-visuals

把文档丢给 Google NotebookLM，**一条命令**生成信息图（PNG）或幻灯片（PDF/PPTX），不用打开网页。内置"私人银行年刊"等风格预设，也支持完全自定义风格描述。

适合：把会议转录、文章、研究报告变成可以直接发群里的高级感信息图。

> 这是一个 AI 助手 skill（Claude Code / Codex 均可用），也可以当普通命令行工具使用。
> 底层是非官方库 [notebooklm-py](https://github.com/teng-lin/notebooklm-py)，感谢原作者。

---

## 效果

同一份材料，不同风格预设：

- `bank-annual`：米白羊皮纸底 + 藏蓝主色 + 古铜金 3D 纸雕图标，私人银行年刊质感
- `sketchnote`：米色纸手绘手账风
- `dark-gold`：黑底金字大数字简报

风格描述文本的执行精度很高——指定"米色底、深蓝橙强调、突出三个数字"，成品会精确照做。

---

## 安装（一次性）

### 1. 放好 skill 文件夹

- Claude Code：`~/.claude/skills/notebooklm-visuals`
- Codex：`~/.codex/skills/notebooklm-visuals`

### 2. 体检 + 自动安装

```bash
python3 scripts/doctor.py --fix
```

会自动创建 venv 并安装 notebooklm-py。

> ⚠️ 必须装 **GitHub main 分支**（doctor 已处理）。PyPI 稳定版 0.7.x 因 Google 把域名从
> notebooklm.google.com 迁到 notebook.google.com，登录永远失败。

### 3. 登录 Google（人工，一次）

```bash
~/.venvs/notebooklm-py/bin/notebooklm login --browser chrome
```

弹出 Chrome 窗口，自己登录 Google 账号即可，登录态自动保存。
**强烈建议用小号**：这是逆向的非官方接口，走你的账号 cookie，配额、风控都算在这个账号头上。

---

## 使用

```bash
# 默认：高级感信息图（bank-annual，横版，简体中文），输出到当前目录
python3 scripts/nblm_visual.py 分享转录.md

# 竖版手账风，指定输出目录
python3 scripts/nblm_visual.py 文章.md -s sketchnote --orientation portrait -o ~/Desktop

# 内容焦点：只做某一章（批量出章节图集的正确姿势）
python3 scripts/nblm_visual.py 转录.md -p "只做第一章：比特币叙事让位于AI"
python3 scripts/nblm_visual.py -n "转录" -p "只做第二章：升级版杠铃策略"   # 复用笔记本，材料不用重传

# 幻灯片（PDF；加 --pptx 下载 PPTX）
python3 scripts/nblm_visual.py 材料.md -t slide-deck -s dark-gold --pptx

# 完全自定义风格
python3 scripts/nblm_visual.py 材料.md --style-text "赛博朋克霓虹，深紫底色，荧光青粉强调"
```

常用参数：

| 参数 | 说明 |
|------|------|
| `-t` | `infographic`（默认）/ `slide-deck` |
| `-s` | 风格预设名，见 `styles.json`，可自行增改 |
| `--style-text` | 自定义风格描述（覆盖预设） |
| `-p` | 内容要求："只做第二章" "突出三个数字" |
| `-n` | 笔记本标题：同名自动复用（批量出图材料只传一次） |
| `--orientation` | `landscape` / `portrait` / `square` |
| `--pptx` | 幻灯片下载为 PPTX |
| `--dry-run` | 只打印将执行的命令 |

---

## 限制与风险（务必读）

1. **非官方**。逆向 Google 内部接口，Google 一更新就可能失效；与 Google 无关联，仅供个人研究使用
2. **配额**：免费账号每天图像类生成约 3-4 张，超了报 `RATE_LIMITED`，次日刷新；重度使用建议该账号开 Google AI Pro
3. **PPTX 每页是一张整图**，不可编辑文字；信息图是扁平 PNG。适合直接分享，不适合当底稿继续改
4. 账号安全：登录态（cookie）保存在本机 `~/.notebooklm/`，不要把它放进服务器/CI

## License

MIT
