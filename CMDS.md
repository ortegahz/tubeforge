# CMDS.md — tubeforge 全部可跑命令

> **所有命令都在 `tubeforge/` 根目录下执行**（配置默认 `configs/`，产物默认 `outputs/`）。
> 🔴 **每条 python 命令都带** `OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4`。
> 🔴 本工程**不联网、不花钱、不生成媒体、不上传**；**不要 `pip install`**（核心零第三方依赖）。

---

## 0. 前置自检

```
cd tubeforge
python3 -V                          # 需 ≥ 3.11（tomllib）
ls configs                          # channel.toml  pipeline.toml  youtube.toml
free -m | head -2; uptime; nproc    # 资源闸门（本工程默认零重活，仍要先量）
```

## 1. dry-run 端到端（选题 → 脚本 → 分镜 → 元数据 → 封面 brief → 待审发布清单）

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge plan \
  --topic '给独立开发者的 5 个 AI 编程习惯' \
  --angle '用自己三个项目的踩坑经历讲，不做工具横评' \
  --key-point '先写测试再让 AI 改' \
  --key-point '把需求拆成 30 分钟的小任务' \
  --format long --target-seconds 480 --audience '独立开发者' \
  --script examples/sample_script.md \
  --score-json examples/sample_scores.json \
  --media-mode manual \
  --assets-json examples/sample_assets.json \
  --made-for-kids no --paid-placement no --sensitive-topic no \
  --signal realistic_person=no --signal altered_real_event=no \
  --signal realistic_scene=no --signal ai_music_focus=no \
  --confirm-ai-disclosure \
  --originality-statement '脚本与画面均为本人原创；未使用第三方成片；音乐为自录或已授权曲目。' \
  --category-id 28
```

- 产物：`outputs/<run_id>/`（`prompts/` · `storyboard.md` · `metadata.md` · `thumbnail_brief.md` ·
  `publish_checklist.md` · `generation_plan.json` · `topic_score.json` · `package.json`）。
- 示例脚本很短（估算约 50 秒）⇒ 与 `--target-seconds 480` 偏差大，会出 `storyboard_warning`，**属预期**；
  真实脚本按实际字数定目标时长（分镜按 4.5 字/秒估算，**该值未实测**）。
- 退出码：0 成功；1 `publish-check` 有 blocker；2 用法 / 配置 / 输入错；3 run 目录已存在（拒绝覆盖）。
- `--category-id 28` 是**示例值**，须用 `videoCategories.list` 核实后才能用于正式请求。

## 2. 草稿态（不给 `--script` ⇒ 必然 blocked，用来看闸门怎么报）

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge plan --topic '草稿态示例' --format long --target-seconds 120
```

## 3. 选题打分（单独跑）

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge score --score-json examples/sample_scores.json

# 落盘（写 outputs/<dir>/topic_score.json 与 topic_score.md）
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge score --score-json examples/sample_scores.json --write outputs/score-demo
```

## 4. 改完配置后重跑发布闸门（不改产物）

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge publish-check --package outputs/<run_id>/package.json
```

## 5. 人工上传后登记（`video_id` 由用户在 Studio 取）

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge register --package outputs/<run_id>/package.json --video-id <VIDEO_ID> --note '私享自查后公开'
```

## 6. 花费台账（append-only，落 `outputs/ledger/spend.jsonl`）

```
# 记一笔（金额 / 币种由人填；note 必须写单价来源 URL + 核实日期）
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge ledger add --run-id <run_id> --step tts --provider <服务名> \
  --amount <实际金额> --currency <币种> --note '单价来源：<URL>，核实日期 <YYYY-MM-DD>'

# 看台账
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
python3 -m tubeforge ledger show --limit 20
```

## 7. 单测（纯标准库，本机零安装）

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 -m unittest discover -s tests
```

## 8. skill 部署与校验（改源之后必须跑）

```
bash manu/skills/install_project_skills.sh            # 部署到 tubeforge/.codex/skills + ~/.codex/skills（覆盖前 .bak_<ts>）
bash manu/skills/install_project_skills.sh --check    # 只比对；双侧 md5 全绿 ⇒ 退出码 0
```

## 9. memory / skill / 零数据闸门

```
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 python3 manu/tools/check_memory.py
```

## 10. 收工自检

```
git status --porcelain | head -20        # 工作区干净；无 outputs/ data/ media/ 媒体与 key 入库
git -C ../ultralytics status --porcelain | wc -l   # 只读工程状态行数（与开工时一致）
git -C ../qlib status --porcelain | wc -l
```

## 11. 常用参数速查

| 参数 | 含义 |
|:--|:--|
| `--script` | 已有脚本（`.md` / `.json`）；不给则出草稿骨架 |
| `--score-json` | 选题打分输入；给了才产出 `topic_score.json` |
| `--media-mode` | `manual`（素材人工提供）/ `ai`（计划付费调用） |
| `--with-video` | 额外计划 H3 视频片段（付费） |
| `--signal 名称=yes|no|unknown` | 四个披露信号：`realistic_person` / `altered_real_event` / `realistic_scene` / `ai_music_focus` |
| `--made-for-kids` / `--paid-placement` / `--sensitive-topic` | 人工判定项（`yes` / `no`） |
| `--confirm-ai-disclosure` | 人工已核对披露判定 |
| `--originality-statement` | 原创声明（人写，工具不编） |
| `--assets-json` | 素材清单：`kind` / `name` / `license` / `source` / `real_person` / `consent_evidence` |
| `--category-id` | 视频分类（须核实） |
| `--run-id` / `--out` / `--config-dir` | run 名 / 产物根 / 配置目录 |
