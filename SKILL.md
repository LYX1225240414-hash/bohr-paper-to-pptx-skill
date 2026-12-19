---
name: paper-to-academic-pptx
description: Turn a research paper or research material into an evidence-mapped academic presentation - a slide-by-slide plan with per-slide claims, verbatim evidence quotes and line locators, speaker notes with timing, an editable .pptx deck and prepared Q&A, produced by one deterministic standard-library command (result.json, slides.md, deck.json, deck.pptx, evidence map, notes, QA, template/render logs, change record).
---

# 论文转学术 PPT（主线组织 + 页级证据映射 + 可编辑演示）

一条命令把论文/研究材料转成**可讲、可核验、可编辑**的学术演示：提取主线与页序，逐页给出主张、要点、
讲稿/备注与建议时长，每个数字挂到原文逐字引句与行号，写出可编辑 `deck.pptx`，并准备问答与取舍记录。
纯标准库，不联网、不读时钟、无随机数，同输入两次运行逐字节一致。

## 1. 何时使用 / 何时不用

适用：给定一份论文/研究报告（文本/PDF）+ 听众、场合、时长、页数等约束，需要交付
「页级结构 + 证据映射 + 讲稿 + 模板/渲染记录」的学术汇报任务（组会、答辩、评审汇报）。
不适用：论文精读笔记、数据重算、科研绘图、投稿排版。本 Skill 只做**组织、取舍与映射**：
不新增事实、不改数值、不编造引文；所有上页陈述都保留原文逐字片段。

## 2. 输入与路径契约

| 路径 | 必需 | 含义 |
|---|---|---|
| `/input/case.json` | 是 | 案例主文件：`case_id`、汇报约束（听众/场合/目标/时长/页数等）、可选的论文文本或文件路径、可选 `output_contract` |
| `/input/materials/` | 预期 | 论文与研究材料文本（`.md/.txt/.json/.csv/.tex` 等）；PDF 在系统有 `pdftotext` 时自动提取，否则如实降级 |
| `/app/work/` | 是 | 工作目录（只建目录，不作交付物） |
| `/app/output/` | 是 | 产物目录：13 件产物全部写在这里，`result.json` 必须存在 |
| `/skills/weekly-skill/` | 是 | 本 Skill 安装位置；脚本在 `scripts/` 下 |

### 2.1 提交包根文件

| 文件 | 内容 |
|---|---|
| `SKILL.md` | 本文件；YAML frontmatter 含 `name` 与 `description` |
| `SUBMISSION.md` | 提交说明，三段小标题：好任务 / 好作品 / 好效果 |
| `GITHUB_URL.txt` | 第一行作品公开仓库地址，第二行包内相对路径 `SKILL.md` |
| `scripts/` | 四个标准库脚本（第 3 节） |
| `example/` | 作者自造练习样例 E01（海藻糖预处理冻干存活率，自编数据，非任何评测案例）与其真跑产物（不含二进制 `.pptx`，运行即生成） |

包内只放文本文件（`.md/.py/.json/.txt`），不放 pdf/docx/pptx/png 等二进制，不写账号、密码或令牌。

## 3. 资源清单

| 文件 | 作用 | 依赖 |
|---|---|---|
| `scripts/deck_plan.py` | 读取 case 元信息、识别论文章节与句子、页级规划（主张/要点/讲稿/时长/强度）、证据映射、问答准备、模板 `.pptx` 检查 | 标准库 `json os re zipfile xml.etree` |
| `scripts/pptx_writer.py` | 用纯标准库写可编辑 `.pptx`（标题页 + 内容页 + 主题字体/配色；固定时间戳，逐字节确定） | 标准库 `zipfile re xml.sax.saxutils` |
| `scripts/run_case.py` | **唯一入口**：一次运行落盘全部产物；任何异常也写契约同形 `result.json`（`status=partial`） | 上述两个 |
| `scripts/verify_outputs.py` | 独立复核器（不 import 规划器）：核对产物齐全、计数一致、每条证据确在原文行、每条主张/要点/数值有据、时长与页数、pptx 压缩包与 XML 合法 | 标准库 |
| `example/` | 自造样例与真跑产物（E01） | — |

无第三方包、无需安装步骤；没有 pandas/numpy/python-pptx/LibreOffice 也能跑。

## 4. 调用方式

```bash
python3 /skills/weekly-skill/scripts/run_case.py \
  --case /input/case.json --work /app/work --out /app/output
```

| 参数 | 默认 | 作用 |
|---|---|---|
| `--case` | 自动查找 | 省略时依次尝试 `/input/case.json` → `/app/work/case.json` → `./case.json` → `./input/case.json` |
| `--work` | `/app/work` | 工作目录 |
| `--out` | `/app/output` | 产物目录（全部产物写在这里） |

退出码：`0` = 产物集合已写齐（正常 `status=ok`，降级 `status=partial`，看 `status`/`uncertainties` 而非退出码）。

## 5. 产物与规则

产物（`/app/output/`）：

| 文件 | 内容 |
|---|---|
| `result.json` | 主结果：`case_id`、`status`、`title`、`audience`、`occasion`、`goal`、`duration_minutes`、`slide_limit`、`slides[]`（id/role/title/claim/bullets/evidence/strength/seconds/notes）、`backup_slides[]`、`evidence[]`、`qa[]`、`template`、`render`、`outputs`、`counts`、`uncertainties[]`、`sources` |
| `deck.json` | 可编辑页级结构（与 result.json 的 slides/evidence/qa 一致），供脚本或 Agent 二次修改 |
| `deck.pptx` | 可编辑演示文件（标题页 + 内容页；16:9；主题字体/主色继承模板或内置；标题、论点、要点为独立文本框）；生成失败时 `outputs.deck_pptx=null` 并写入 `uncertainties` |
| `slides.md` | 人读大纲：每页主张、要点、强度、秒数、讲稿、证据编号 |
| `speaker_notes.md` | 逐页讲稿与过渡句（含建议秒数） |
| `evidence_map.md` / `evidence_map.json` | 页级证据映射：证据 ID、所属页、文件:行、章节、原文引句 |
| `qa_prep.md` | 预判追问（局限/方法/数据/机制/定位）与口径、引用原文 |
| `template_check.md` | 模板检查：模板文件/画幅/母版·版式/主题字体/主色、逐页版面核对、问题清单 |
| `render_log.json` | 渲染与版本记录：源文件、导出件、字体、模板、预览状态（如实写 `not_rendered` 或说明原因） |
| `changes.md` | 取舍记录：哪些原文句未上正文页及理由；仅组织压缩、不新增事实 |
| `summary.md` | 一页摘要与逐页一览 |
| `run-log.json` | 各步骤计数与状态（无时间戳，可复现） |

### 5.1 页级规划规则

- **页数**：`slide_limit`（case 显式给出）或 `round(时长分钟 × 1.2)`，夹在 5–20；结果页 = `min(4, max(1, 页数上限 − 5))`，固定页 = 封面 + 背景与问题 + 数据与方法 + 局限与边界 + 结论与要点。
- **每页一个主张**：`claim` 是原文关键句的逐字前缀（≤46 字，超出加 `…`，不改写）。
- **要点**：≤3 条（备用页 ≤4 条），为同节其他原句/首从句的逐字片段（≤38 字），去重（与主张 Jaccard ≤0.72）。
- **证据强度**：含限定词（可能/或许/尚需/有待/提示/…）→「限定」；含数值且含结果提示 →「较强」；仅结果提示 →「中等」；否则「弱」。
- **时长**：非封面页按权重（背景 1.0 / 方法 1.2 / 结果 1.25 / 局限 1.0 / 结论 0.8）分得 `92% × 时长` 的时间，按 5 秒取整、单向不超总时长。
- **讲稿/备注**：格式「本页要讲清：…… 依据见原文「文件」第 N 行（章节）。可补充：……。 过渡：下一页「标题」。」；封面讲稿说明听众、目标与第一页；过渡句按实际下一页标题填写。
- **备用页**：`backup_slides` 汇总含数值的高分原句，供答问引用，不计时。

### 5.2 证据映射规则（不可编造）

- 每条 `evidence[]`：`{id, slide, file, line, section_heading, quote, kind}`；`quote` 必须是对应文件第 `line` 行（允许跨行 ±1）的**连续逐字子串**；`file` 是相对案例目录的路径（如 `materials/paper.md`）。
- 幻灯片主张、要点、问答要点中的**每个数字**都必须出现在其证据引句里；找不到就不写。
- 无法找到原文依据时：`qa` 对应条目留空引句并写明「原文未明确」，同时记入 `uncertainties`，不虚构。
- 独立复核：`python3 scripts/verify_outputs.py --case /input/case.json --out /app/output` 逐条验证以上约束，`problems: 0` 表示产物自洽。

### 5.3 问答准备

预判 1–6 问，按标签生成：`局限`（范围/边界）、`方法`（样本/对照/设计）、`数据`（数值/来源核对）、`机制`（解释与假说）、`定位`（相对已有工作的增量）。每问给出 1 条可直接说出口径要点 + 引用证据 ID；`qa_prep.md` 末尾列出对应原文引句。

### 5.4 模板、导出与渲染记录

- 若输入提供 `.pptx/.potx` 模板（case 字段或 `materials/`、`templates/` 下）：读取其画幅、母版/版式数量、主题中西文字体与主色，写入 `template_check.md` 与 `render_log.json`，并用于生成 `deck.pptx` 的主题；模板损坏/缺母版写入 `template_check.md` 问题清单与 `uncertainties`。
- 无模板时使用内置 16:9 空白版式（主题继承），字体 Calibri / 等线、主色 2E6DA4。
- `deck.pptx` 用确定性 OOXML 写出（[Content_Types].xml、presentation、slideMaster、slideLayout、theme、每页 slide）；本版**不生成位图/PDF 预览**，`render_log.json` 如实记 `preview_status: not_rendered` 并说明原因，不谎称已渲染。

### 5.5 降级与异常

| 情形 | 行为 |
|---|---|
| 找不到 `case.json` | `issue_code=missing_case`，写契约同形 `result.json`（`status=partial`）+ `slides.md`/`summary.md`/`run-log.json` |
| `case.json` 非法 JSON / 非对象 | `issue_code=invalid_json` / `invalid_case`，同上，退出码仍为 0（产物不空） |
| 无材料文本/PDF 提取失败 | 先尝试 case 内嵌长文本；仍无 → `no_material_text`（`partial`）；PDF 失败写 `uncertainties` 并继续其余材料 |
| 文本无章节标题 | 按位置比例分配：前 22% 背景 / 22–48% 方法 / 48–86% 结果 / 其余讨论 |
| 模板不可解析 | 不影响内容产物，写入 `template_check.md` 问题清单与 `uncertainties`，使用内置版式 |
| `deck.pptx` 写出异常 | `outputs.deck_pptx=null` + `uncertainties`，其余产物照常 |
| 可选 `output_contract` | 声明的字段名若不同，按别名映射在 `result.json` 顶层暴露（如 `pages→slides`、`citations→evidence`），并记 `contract_fields` |

## 6. 最小示例（作者自造 E01，非正式评测案例）

输入：`example/public-task/E01/case.json`（听众=课题组组会，8 分钟，≤10 页，目标=讲清问题/方法/结果/局限并准备机制类追问）
+ `materials/paper.md`（自编 5 节短文：海藻糖预处理乳酸片球菌冻干存活率）。

```bash
python3 scripts/run_case.py --case example/public-task/E01/case.json --work /tmp/w --out /tmp/o
python3 scripts/verify_outputs.py --case example/public-task/E01/case.json --out /tmp/o   # problems: 0
```

真跑结果（`example/outputs/E01/` 全文随包）：`status=ok`；正文 **9 页** + 备用 1 页；证据 **28** 条全部回查原文行号；
问答 5 问；总时长 440 秒 ≤ 8 分钟。节选：

- S02 背景与问题：主张「乳酸片球菌作为发酵剂在冷冻干燥过程中容易失活，是发酵工业中长期存在的问题。」（原文第 7 行）
- S04 结果 1：主张「海藻糖预处理 2 h 组的冻干存活率为 78.6%，显著高于蔗糖对照组的 58.1%…」（原文第 17 行）
- S08 局限与边界：主张「我们推测海藻糖通过维持膜完整性发挥保护作用，但本研究未测量膜流动性和膜电位，因…」（原文第 24 行）
- 同一输入连跑两次全部产物（含 `deck.pptx`）md5 逐字节一致。

## 7. 适用边界与已知局限

- 组织方式是**抽取式**的：主张、要点、引句均为原文逐字片段；文档无章节标题/无标点时，页序按比例估计，可能弱于人工结构判断。
- `deck.pptx` 为无母版占位符的简洁文本版式；若提供企业/会议模板，本版提取其画幅/字体/主色并用于主题，但不逐占位符套用复杂母版（写入 `template_check.md`，属已知边界）。
- 未渲染 PDF/PNG 预览（纯标准库，不调用 Office）；预览由平台/人工打开 `deck.pptx` 复核。
- 不覆盖论文精读、数据重算、科研绘图与正式排版；不替作者下新结论。
