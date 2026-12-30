# 数据来源与记录

[实验报告](../REPORT.md) · [复现教程](REPRODUCE.md) · [版本清单](../evidence/experiment.json)

## 固定的上游版本

| 材料 | 版本和链接 | 用途 |
|---|---|---|
| [Opus 4.5 High 历史提交](https://github.com/SWE-bench-submissions/verified_20260217_mini-v2.0.0_claude-4-5-opus-high/tree/91d698864ff763cf59ec0176bf49fceb00f67940) | 2026-02-17，`91d69886` | 旧组提交、原始轨迹与历史评分 |
| [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified/tree/78f471bf655a3137b2e8a75af1501690ec009ec3) | test，`78f471bf` | 任务、基准代码版本、官方镜像与测试定义 |
| [SWE-bench 官方评测代码](https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e) | 5.0.2，`02e7a74f` | 运行和评分 |
| [本地依赖版本](../requirements.txt) | Python 3.12.16，Linux x86-64 | 安装重放环境 |

完整 Git 提交、每个任务的镜像摘要以及对应的数据行哈希都写在 [experiment.json](../evidence/experiment.json) 中。历史补丁和完整轨迹保留上游地址与 SHA-256。重放脚本只下载历史补丁，不下载历史模型对话。数据集含参考答案和隐藏测试，仅在评分端加载。

## 怎么查一题

以 [SymPy 17630](../evidence/sympy__sympy-17630/) 为例，每个任务目录有相同的五个文件。

| 文件 | 内容 |
|---|---|
| [gold.json](../evidence/sympy__sympy-17630/gold.json) | 官方参考补丁的评分结果，不含参考补丁 |
| [opus.json](../evidence/sympy__sympy-17630/opus.json) | 在本次环境中重新执行历史提交所得的官方评分 |
| [astra.json](../evidence/sympy__sympy-17630/astra.json) | 本次独立解题补丁的官方评分 |
| [astra.diff](../evidence/sympy__sympy-17630/astra.diff) | 交给评分脚本的新组补丁，属于解题产物，不是上游维护者的正式修复 |
| [usage.json](../evidence/sympy__sympy-17630/usage.json) | 本次 Codex CLI 完成事件的用量字段，未附对话正文 |

在 `experiment.json` 查找任务 ID，`base_commit` 指向修复前版本，`snapshot_tree` 记录快照的 Git 树。`opus_patch_url`、`opus_trajectory_url` 指向同一历史提交下的原始资料。记录中还列出全长哈希，方便独立核对。[逐题表格](../evidence/comparison.csv) 使用 UTF-8 编码，包含输入、缓存、输出、总量、计时口径和命令执行次数。

[SHA256SUMS](../evidence/SHA256SUMS) 覆盖 30 份逐题文件，以及实验清单、明细表和[提问模板](../evidence/task-template.md)。文档和重放程序可独立维护。校验清单没有数字签名。完整 CLI 会话、私人配置、认证文件和本地日志不在公开版内，读者可以验证归档数据是否一致，但不能从这些文件独立还原模型内部过程。

## 上游项目和许可文本

补丁包含各项目的源码上下文。下面列出对应基准提交与随附的上游许可文本。各项目的贡献者和权利人信息见原仓库。

| 项目 | 基准源码 | 许可文本 |
|---|---|---|
| Django | [14011](https://github.com/django/django/tree/e4430f22c8e3d29ce5d9d0263fba57121938d06d) · [11099](https://github.com/django/django/tree/d26b2424437dabeeca94d7900b37d2df4410da0c) | [Django](../licenses/Django.txt) |
| SymPy | [17630](https://github.com/sympy/sympy/tree/58e78209c8577b9890e957b624466e5beed7eb08) · [20590](https://github.com/sympy/sympy/tree/cffd4e0f86fefd4802349a9f9b19ed70934ea354) | [2019](../licenses/SymPy-2019.txt) · [2020](../licenses/SymPy-2020.txt) |
| Matplotlib | [25311](https://github.com/matplotlib/matplotlib/tree/430fb1db88843300fb4baae3edc499bbfe073b0c) | [Matplotlib](../licenses/Matplotlib.txt) |
| scikit-learn | [10297](https://github.com/scikit-learn/scikit-learn/tree/b90661d6a46aa3619d3eec94d5281f5888add501) | [scikit-learn](../licenses/scikit-learn.txt) |

本项目是独立的案例复核。上游链接用于标明来源，以上许可文本对应各自项目。
