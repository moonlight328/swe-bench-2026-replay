# 同样的六道编程题，年初和年末各修好了几道？

**这是为了B站视频演示，而制作的一起对比视频，不能全方位的展示模型能力，但也足以说明年初模型和年末模型巨大的差异。**  

我从 2026 年 2 月的 SWE-bench Verified 公开记录中选了六个真实问题，用当时的代码快照和问题描述，在 12 月做了一次对照实验。


**Claude Opus 4.5 High 解决了 3 题，GPT-6.3 Astra High 解决了 5 题。** 两组都通过了其中三题，都没通过 Django 14011。差异出现在 SymPy 17630 和 Matplotlib 25311。

[看逐题实验报告](REPORT.md) · [跟着教程重新评分](docs/REPRODUCE.md) · [下载或查看明细 CSV](evidence/comparison.csv) · [核查数据来源](docs/SOURCES.md)

## 六题的结果

| SWE-bench 任务 | Opus 4.5 | Astra | 关键测试结果 |
|---|:---:|:---:|---|
| [Django 14011](evidence/django__django-14011/) | 未通过 | 未通过 | 两组均通过 0/17 项目标测试 |
| [SymPy 17630](evidence/sympy__sympy-17630/) | 未通过 | **通过** | 目标测试从 1/2 到 2/2 |
| [Matplotlib 25311](evidence/matplotlib__matplotlib-25311/) | 未通过 | **通过** | 回归测试从 179/181 到 181/181 |
| [scikit-learn 10297](evidence/scikit-learn__scikit-learn-10297/) | 通过 | 通过 | 两组均通过全部 29 项指定测试 |
| [SymPy 20590](evidence/sympy__sympy-20590/) | 通过 | 通过 | 两组均通过全部 22 项指定测试 |
| [Django 11099](evidence/django__django-11099/) | 通过 | 通过 | 两组均通过全部 22 项指定测试 |

Matplotlib 这题最能说明评分规则。两个补丁都修复了目标问题，但 Opus 的补丁还有两项原有测试未通过。点开 [Opus 评分](evidence/matplotlib__matplotlib-25311/opus.json) 和 [Astra 评分](evidence/matplotlib__matplotlib-25311/astra.json)，在 `tests_status` 下就能看到具体差异。

## 怎么自己验证？

**只想核对数字**，在 GitHub 选择 **Code → Download ZIP**，解压后在含有 `replay.py` 的目录运行下面的命令。只需 Python 3.10 或更高版本，无需联网、安装依赖或登录模型账号。

```bash
python replay.py
```

程序会检查 33 份证据文件的 SHA-256，读取 18 份评分报告，交叉检查逐题分数和用量。末尾应出现以下两行汇总。

```text
Opus 4.5: 3/6 solved | 4,238,256 tokens
Astra: 5/6 solved | 1,643,451 tokens
```

**想亲眼看测试运行**，请按 [复现教程](docs/REPRODUCE.md) 准备 Linux 或 WSL 2、Docker 和 Python 环境，再执行 `python replay.py --grade`。这会重新运行官方 SWE-bench 评分脚本，不需要购买模型额度。只看一题也可以。

## 这次实验能说明什么？

- **比较对象**　年初组使用 [Opus 4.5 与 mini-SWE-agent 2.0.0 的公开提交](https://github.com/SWE-bench-submissions/verified_20260217_mini-v2.0.0_claude-4-5-opus-high/tree/91d698864ff763cf59ec0176bf49fceb00f67940)，本次重测其补丁。年末组使用 Codex CLI 0.180.0 请求 GPT-6.3 Astra High，每题一个独立会话、一次尝试、最多 30 分钟。
- **选择方式**　我有意选了三道 Opus 当年通过的题和三道未通过的题。3/6 是选题条件，不能用它估计 Opus 在完整榜单上的表现。两组工具链也不同。
- **复现边界**　这里提供固定补丁的评分重放。重新让模型解题，可能得到不同补丁、耗时和 Token 数。两组 Token 统计包含缓存，不能直接换算为费用。

如果你准备自行测模型，请把本仓库留在评分端。里面有现成补丁与测试结果，不能提供给新的解题会话。

[实验方法与限制](REPORT.md#实验方法与限制) · [机器可读的版本和哈希](evidence/experiment.json) · [提问模板](evidence/task-template.md)
