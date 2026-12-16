# references/pitfalls.md —— 失败模式与排查

> 按「症状 → 原因 → 处置」写。**方法层**：处置是做法；事实与口径在 `manu/memory/`。

---

## 1. 工具坑

| 症状 | 原因 | 处置 |
|:--|:--|:--|
| 退出码 3、报「run 目录已存在」 | 同一 `run_id` 已有产物 | 换 `--run-id` 或 `--out`；**删旧产物前先确认**（产物是当时判断的快照） |
| 一上来就 `script_is_draft` | 没给 `--script`，只出草稿骨架 | 给 `--script`，或人工扩写定稿后再跑 |
| `disclosure_unassessed` | 四个披露信号有未给 / 给了 `unknown` | 四个 `--signal` 全给 `yes` / `no`；真不确定就按保守披露走 |
| `ai_disclosure_unconfirmed` | 披露判定没有人工确认 | 人工核对后加 `--confirm-ai-disclosure` |
| 预算 blocker | 单价留空 / 上限未设 / 计划里有付费调用 | 确认币种与上限、核实单价来源后改 `configs/pipeline.toml`；或改用 `--media-mode manual` |
| `title_too_long` 等超限 blocker | 元数据超保守限额 | 改脚本 / 标签；**工具不静默截断**（限额口径未核实，见 memory §8） |
| 估算时长与目标差很多 | 分镜按 4.5 字/秒估算（**未实测**） | 改脚本字数或 `--target-seconds`；真实配音时长出来后回写配置与 memory |
| `template_similarity` warning | 与已登记视频骨架太像 | 换角度 / 换结构；模板化批量生产会被判 spam |
| 找不到产物 | 产物在 `outputs/`（gitignored） | 用 `publish_checklist.md` / `package.json` 里的相对路径找；不要把产物贴进 memory |
| 想装依赖 | 以为要 pytest / PyYAML | **不要 `pip install`**：核心零第三方依赖，测试用 `unittest` |
| 忘了线程数 | 直接 `python3 -m tubeforge …` | 每条 python 命令都带 `OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4` |

## 2. 合规坑

| 坑 | 后果 | 处置 |
|:--|:--|:--|
| 模板化批量生产 | 变现政策里的「不实内容」风险 | 每条视频有实质原创角度；别只换标题 / 封面 / 时长 |
| 二次利用第三方成片 | 需显著原创评论或实质修改才可变现 | 加自己的评论 / 实质修改；否则不用 |
| AI 生成内容不披露 | 可能被手动加标签 / 移除 / 暂停变现 | 四个信号逐条判；不确定就保守披露；Studio 与 API 字段保持一致 |
| 儿童内容判定错 | 影响合规与功能 | `--made-for-kids` 必须人工判，工具不猜 |
| 付费推广不声明 | 字段不再默认 false | `--paid-placement` 人工判；预览请求体里恒显式写出 |
| 素材授权 / 肖像同意缺失 | 版权与肖像风险 | 每件素材写 `license` / `source`；真实人物写 `consent_evidence` |
| 敏感话题 ＋ AI 人格 | 组合直接 blocker | 换选题或去掉 AI 人格；**不靠改标签绕过** |

## 3. 平台口径坑

| 坑 | 说明 | 处置 |
|:--|:--|:--|
| 复盘数字跨期不可比 | 观看数口径变过（公开观看 / engaged / qualified / co-views） | 每个复盘读数写**取数日 ＋ 口径**；见 `manu/memory/platform_rules.md` §4 |
| 拿旧门槛做规划 | YPP 门槛 2027-02-01 起变更 | 用前复核 `platform_rules.md` §2；未核实项按未核实处理 |
| 配额估算按旧成本 | 上传成本与配额桶都变过 | 用前复核 §7；实际以自己项目的配额页为准 |
| 依赖服务端默认隐私 | 未指定 `privacyStatus` 的默认值变过 | 本工程恒显式写（默认 `private`）；上传前人工确认 |

## 4. 流程坑

| 坑 | 处置 |
|:--|:--|
| 改了 skill 源忘了部署 | `bash manu/skills/install_project_skills.sh` → `--check` 双侧 md5 全绿才算改完 |
| 改了 memory 忘了同步四层 | 主档 → 速览卡 → 精简档 → 铁律同轮更新；`python3 manu/tools/check_memory.py` 退出码 0 才算完 |
| 把操作步骤写进 memory | memory 只写事实与口径；步骤进 skill；memory 里不得出现代码围栏 |
| 替用户编赛道 / 收益 / 单价 | 一律写「未确定，待用户确认」；收益预测**不写** |
| 以为 `ready_for_review` 就能发 | 它只表示 blocker 清零；仍须人工逐条过清单，且上传未实现 |
| 新会话看不到新 skill | `AGENTS.md` / `SKILL.md` 只在**新会话启动**时载入 |
