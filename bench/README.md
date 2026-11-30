# 对照运行：同一案例，有 Skill 和没有 Skill

这里的脚本把一个案例交给官方 DeepSeek Harness（`dsh`，headless 配置）各跑一遍：
一遍装上 `submission/` 里的 Skill，一遍不装。输入、提示词和预算相同，只有 Skill 不同。
运行目录写在 `.tmp/runs/`，不属于提交内容。

## 案例

三个案例都是自拟的，用来覆盖不同的合同形状和版面，不是比赛的正式案例。
论文不随仓库分发，用 `python bench/fetch_papers.py` 从 arXiv 下载，清单和校验值在 `papers.json`。

| 案例 | 论文 | 合同的形状 | 故意放进去的陷阱 |
| --- | --- | --- | --- |
| `cases/mace` | arXiv:2206.07697v2，英文，18 页 | 对象列表，每项有 `name`、`type`、`description` | 领域标签写成“有机合成与催化”；`clinical_trial_registration` 原文没有；摘要限 300 字 |
| `cases/zh-novelty` | arXiv:2512.18979v1，中文期刊模板，12 页 | `fields`：字段名到说明的映射，没有类型 | 领域标签写成“高分子材料”；`code_and_data_availability` 原文只给了在线工具；`sources` 要的是每条笔记的原文位置 |
| `cases/zh-review` | arXiv:2512.24678v1，繁体中文综述，37 页 | JSON Schema，`status` 带枚举 | `case_id` 写在 `id` 键下；章节用“一、二、三”加“1. 2.”编号；文字层缺句读；第 1 页是一封打印的邮件 |

## 运行

```bash
python bench/fetch_papers.py
python bench/run_case.py --case bench/cases/mace --condition skill --name mace-skill-1
python bench/run_case.py --case bench/cases/mace --condition base  --name mace-base-1
```

需要 `dsh` 在 PATH 上，以及它所用模型的凭据（环境变量，见 DeepSeek Harness 的文档）。

换用 OpenAI 兼容网关上的模型：

```bash
python bench/run_case.py --condition skill --gateway bohrium --check-config   # 只检查配置，不发请求
python bench/run_case.py --case bench/cases/mace --condition skill --gateway bohrium
python bench/run_case.py --case bench/cases/mace --condition skill \
    --base-url https://gateway.example/v1 --key-env GATEWAY_API_KEY --model my-model
```

密钥由 Harness 从 `--key-env` 指定的环境变量里读，脚本只传变量名，不读、不写、不打印密钥。
用网关时，脚本会把 DeepSeek 自己的凭据从这次运行的环境里拿掉，配置错了就失败，不会记到别的账户上。
每次运行的目录里有 `input/`、`work/`、`output/`、`events.jsonl`（Harness 的事件流）、`stderr.txt` 和
`run.json`（用时、模型请求数、工具调用数、是否加载了 Skill、`result.json` 是否存在及大小）。

## 读结果时要知道的

- 单次运行不是统计结论。模型输出有随机性，比较要看多次运行。
- 本机的 `dsh` 与评测容器里的版本、模型和工具不一定相同，这里的用时只能作参考。
- 两边的“状态”不是同一种东西，不能直接比：装了 Skill 时状态由程序的校验算出，不装时由模型自己声明。
  一次不装 Skill 的试跑见 `docs/reports/blind-runs.md`：代理自己写了解析和核对的代码，用时约 980 秒，超出预算。
