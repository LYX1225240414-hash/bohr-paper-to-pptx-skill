# 自造练习样例（E01）

`public-task/E01/` 是作者自编的演示样例（海藻糖预处理乳酸片球菌冻干存活率，数据为虚构），
用于说明输入格式与验证完整流程；**不是任何正式评测案例，也不含正式案例的输入或答案**。

- `case.json`：听众=课题组组会，场次=组会进展汇报，8 分钟，≤10 页，目标=讲清问题/方法/结果/局限并准备机制类追问。
- `materials/paper.md`：自编 5 节短文（摘要/引言/材料与方法/结果/讨论/结论）。

`outputs/E01/` 是该样例的真实运行产物（由 `scripts/run_case.py` 一次生成；`deck.pptx` 为二进制未随包，运行即生成）：

```bash
python3 scripts/run_case.py --case example/public-task/E01/case.json --work /tmp/w --out /tmp/o
python3 scripts/verify_outputs.py --case example/public-task/E01/case.json --out /tmp/o   # problems: 0
```

`deck.pptx` 在运行时生成；随包留存除二进制外的 12 件文本产物，供核对。

真跑计数：`status=ok`；正文 9 页 + 备用 1 页；证据 28 条；问答 5 问；总时长 440 秒（≤ 8×60）。
同一输入连跑两次，全部产物（含 `deck.pptx`）md5 逐字节一致。示例输出中出现的所有引句均可在
`materials/paper.md` 的标注行逐字回查（见 `outputs/E01/evidence_map.md`）。
