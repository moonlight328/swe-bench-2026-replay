# 复现教程

[返回首页](../README.md) · [查看预期结果](../REPORT.md) · [版本与来源](SOURCES.md)

你可以先做离线核对，再决定是否下载 Docker 镜像。两条路径都不需要 OpenAI 或 Anthropic 的账号，也不会向模型发送请求。

| 你想验证的内容 | 命令 | 需要什么 |
|---|---|---|
| 文件、评分数字、用量明细能否相互印证 | `python replay.py` | Python 3.10+ |
| 一道题的三个补丁实际跑出来是什么结果 | `python replay.py --grade --case sympy__sympy-17630` | Linux x86-64、Docker、联网和固定依赖 |
| 六题的全部评分能否重现 | `python replay.py --grade` | 同上，18 次官方评分 |

## 第一步，拿到项目

在仓库首页选择 **Code → Download ZIP**，解压并进入含 `README.md`、`replay.py` 和 `evidence` 的目录。已安装 Git 的读者也可以克隆。

```bash
git clone https://github.com/moonlight328/swe-bench-2026-replay.git
cd swe-bench-2026-replay
```

## 第二步，离线核对

在项目根目录运行。Windows 也可以使用 `py -3 replay.py`，Linux 可以使用 `python3 replay.py`。

```bash
python replay.py
```

脚本先核对 [校验清单](../evidence/SHA256SUMS)，再检查实验清单、CSV、Astra 用量和评分报告是否一致。每题会输出两组结果，依次是是否解决、目标测试通过数、回归测试通过数。

以 SymPy 17630 为例，预期输出中有这一行。

```text
sympy__sympy-17630 Opus [False, '1/2', '19/19'] Astra [True, '2/2', '19/19']
```

这里的 `False` 是模型在该题的成绩。脚本正常结束且退出码为 0，说明记录相符。离线核对不执行项目代码，也不能仅凭仓库内的哈希证明文件来自某位作者。

## 第三步，准备官方评分环境

要实际运行测试，请使用 Linux x86-64 或 Windows 的 WSL 2 Ubuntu，确保 Docker 能运行 Linux 容器。建议用独立实验环境运行第三方项目代码，并为镜像和日志预留几十 GB 磁盘空间。首次安装和评分要访问 GitHub、PyPI、Hugging Face 和 Docker Hub。

原实验使用 Python 3.12.16、Docker 29.10.2 和 SWE-bench 5.0.2。下面的命令在 Linux 终端中运行。Windows 用户请在 WSL 内安装 Python 和 Git，并在同一个 WSL 终端完成后续步骤。

```bash
uname -m
git --version
python3.12 --version
docker version
docker info --format '{{.OSType}} {{.Architecture}}'
```

检查 `docker version` 是否同时列出 Client 与 Server。确认系统为 Linux、架构为 x86_64，然后在项目根目录创建虚拟环境。依赖文件锁定了实验时的 Python 包和官方评测代码提交。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

下次打开终端只需回到项目目录，执行 `source .venv/bin/activate`。

## 第四步，先重放一题

建议从两组结果不同的 SymPy 17630 开始。

```bash
python replay.py --grade --case sympy__sympy-17630
```

脚本下载固定修订版的 SWE-bench Verified 数据集，核对所选数据行及镜像摘要，再按固定 Git 提交下载 Opus 的历史补丁并校验 SHA-256。Astra 的补丁已包含在仓库中。随后脚本会三次调用 `python -m swebench.harness.run_evaluation`，依次重测参考补丁、Opus 补丁与 Astra 补丁。

预期的三行结果如下。官方脚本还会穿插输出容器和测试日志。

```text
REPLAY sympy__sympy-17630 gold [True, '2/2', '19/19']
REPLAY sympy__sympy-17630 opus [False, '1/2', '19/19']
REPLAY sympy__sympy-17630 astra [True, '2/2', '19/19']
```

如果最后显示 `All selected official scores matched.`，表示三份新报告的解决状态和两组测试通过数、总数都与归档一致。脚本没有要求两组模型全部解题成功。

## 第五步，重放六题

```bash
python replay.py --grade
```

多次指定 `--case` 可以只选部分任务。下面的例子只跑两题，并另存日志。

```bash
python replay.py --grade --case sympy__sympy-17630 --case matplotlib__matplotlib-25311 --output replay-output/two-cases
```

每次评分都会生成新编号。默认输出在 `replay-output/logs/evaluation/`，按运行编号、提交名称和题号分层保存，查找 `report.json` 即可。每个官方评分进程的测试超时设置为 1,800 秒，下载耗时另计。

## 遇到问题时

| 现象 | 处理方法 |
|---|---|
| `Unexpected file contents` | 重新解压或克隆，检查编辑器是否自动修改换行符或给 CSV 重新编码。不要为让检查通过而重算归档哈希。 |
| `Unknown case` | 从 [任务清单](../evidence/experiment.json) 复制完整的 `id`，注意仓库名之间的双下划线。 |
| 找不到 `swebench` 或代码版本不符 | 激活虚拟环境，确认 `python -m pip --version` 指向该环境，再按固定依赖安装。 |
| Docker 无法连接 | 启动 Docker，在当前 Linux 或 WSL 终端运行 `docker info` 检查服务是否可用。 |
| 下载超时 | 确认可以访问上述四个服务，恢复网络后按题重试。保留已下载的镜像层。 |
| `image mismatch` | 上游标签可能变化。请核对清单的 `image_digest`，在独立 Docker 环境寻找同一摘要的官方镜像。如果拿不到该版本，应记录为无法复现。 |
| `Different result` 或缺少报告 | 保留该次输出，先看 `report.json`、`run_instance.log` 和 `test_output.txt`。报告问题时只提供题号、版本、错误摘要和必要的脱敏日志。 |

## 想重新让模型解题？

那会产生另一组实验数据。请在独立环境中检出 [清单](../evidence/experiment.json) 指定的 `base_commit`，用跟踪文件创建只有一次提交、没有远端的快照，核对 `snapshot_tree`。将数据集的 `problem_statement` 填入 [提问模板](../evidence/task-template.md)，仅向全新会话提供快照和填好的提示词。

不要挂载本仓库、历史轨迹、参考补丁、隐藏测试或 Docker 套接字。关闭工具联网和网页搜索，每题独立计时。导出补丁后，在评分端另行调用官方脚本。模型权限、工具版本和采样变化都可能改变结果。本仓库的 `--grade` 专门重放已有提交，不会生成新补丁。
