"""命令行入口（纯 argparse）。

子命令：plan / score / publish-check / register / ledger
退出码：0 成功；1 publish-check 发现 blocker；2 用法 / 配置 / 输入错；3 run 目录已存在（拒绝覆盖）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .config import ConfigError, load_config
from .ledger import LedgerError, append_entry, ledger_path, make_entry, read_entries, summarize
from .metadata import DISCLOSURE_SIGNALS, MetadataInputError, parse_signal
from .models import Asset, Finding, Topic
from .niche import ScoreInputError, load_score_file, render_scores_md, score_topics
from .pipeline import (
    PlanRequest,
    RunDirExists,
    load_package,
    recheck_package,
    register_from_package,
    run_plan,
)
from .script import ScriptInputError

EXIT_OK = 0
EXIT_BLOCKED = 1
EXIT_USAGE = 2
EXIT_RUN_EXISTS = 3


def _yes_no(value: str | None) -> bool | None:
    if value is None:
        return None
    return value.strip().lower() == "yes"


def _load_assets(path: str | None) -> list[Asset]:
    if not path:
        return []
    p = Path(path)
    if not p.is_file():
        raise MetadataInputError(f"素材清单不存在：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MetadataInputError(f"素材清单不是合法 JSON：{p}（{exc}）") from exc
    if not isinstance(data, list):
        raise MetadataInputError(f"素材清单顶层必须是数组：{p}")
    return [Asset.from_dict(item) for item in data]


def _print_findings(findings: list[Finding]) -> None:
    for f in findings:
        print(f"  [{f.severity}] {f.code}: {f.message}")


def cmd_plan(args: argparse.Namespace) -> int:
    cfg = load_config(args.config_dir)
    signals: dict[str, bool | None] = {k: None for k in DISCLOSURE_SIGNALS}
    for item in args.signal or []:
        if "=" not in item:
            raise MetadataInputError(f"--signal 须为 名称=yes|no|unknown，当前 {item!r}")
        name, value = item.split("=", 1)
        signals[name.strip()] = parse_signal(name.strip(), value)

    flags: dict[str, Any] = {
        "made_for_kids": _yes_no(args.made_for_kids),
        "paid_placement": _yes_no(args.paid_placement),
        "ai_disclosure_confirmed": bool(args.confirm_ai_disclosure),
        "originality_statement": args.originality_statement or "",
        "ai_persona": bool(args.ai_persona),
        "sensitive_topic": _yes_no(args.sensitive_topic),
    }
    topic = Topic(
        title=args.topic,
        angle=args.angle or "",
        key_points=list(args.key_point or []),
        format=args.format,
        target_seconds=args.target_seconds,
        audience=args.audience or "",
    )
    req = PlanRequest(
        topic=topic,
        script_path=args.script,
        score_entries=load_score_file(args.score_json) if args.score_json else None,
        media_mode=args.media_mode,
        with_video=bool(args.with_video),
        signals=signals,
        tags=list(args.tag or []),
        assets=_load_assets(args.assets_json),
        flags=flags,
        category_id=args.category_id,
        out_dir=args.out,
        run_id=args.run_id,
    )
    result = run_plan(req, cfg)
    blockers = [f for f in result.findings if f.severity == "blocker"]
    warnings = [f for f in result.findings if f.severity == "warning"]
    print(f"run_id        : {result.run_id}")
    print(f"run_dir       : {result.run_dir}")
    print(f"发布闸门状态  : {result.publish.status}（dry-run，未联网 / 未花钱 / 未上传）")
    print(f"blocker {len(blockers)} / warning {len(warnings)}")
    print(f"付费调用计划  : {result.budget.paid_calls} 条；已知花费 {result.budget.known_total}"
          f" {cfg.budget.currency or '(币种未设)'}；unknown 步骤 {len(result.budget.unknown_steps)}")
    print(f"估算时长      : {result.storyboard.total_seconds:.1f}s（目标 {result.storyboard.target_seconds}s）")
    print(f"AI 披露判定   : {'需要披露' if result.metadata.disclosure.disclose else '不需要披露'}")
    print("findings:")
    _print_findings(result.findings)
    print("artifacts:")
    for path in result.artifacts:
        print(f"  - {path}")
    return EXIT_OK


def cmd_score(args: argparse.Namespace) -> int:
    cfg = load_config(args.config_dir)
    entries = load_score_file(args.score_json)
    scores = score_topics(entries, cfg.scoring)
    print(render_scores_md(scores))
    if args.write:
        out = Path(args.write)
        out.mkdir(parents=True, exist_ok=True)
        (out / "topic_score.json").write_text(
            json.dumps([s.__dict__ for s in scores], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (out / "topic_score.md").write_text(render_scores_md(scores), encoding="utf-8")
        print(f"已写：{out / 'topic_score.json'} / {out / 'topic_score.md'}")
    return EXIT_OK


def cmd_publish_check(args: argparse.Namespace) -> int:
    cfg = load_config(args.config_dir)
    findings, plan = recheck_package(args.package, cfg)
    print(f"package   : {args.package}")
    print(f"状态      : {plan.status}（用当前配置重跑；真实上传未实现）")
    print("findings:")
    _print_findings(findings)
    return EXIT_BLOCKED if plan.status == "blocked" else EXIT_OK


def cmd_register(args: argparse.Namespace) -> int:
    path = register_from_package(args.package, args.out, args.video_id, args.note or "")
    print(f"已登记：{path}（video_id={args.video_id}）")
    return EXIT_OK


def cmd_ledger(args: argparse.Namespace) -> int:
    cfg = load_config(args.config_dir)
    path = ledger_path(args.out)
    if args.ledger_cmd == "show":
        entries = read_entries(path)
        summary = summarize(entries)
        print(f"台账：{path}")
        print(f"条数：{summary['count']}")
        for cur, total in summary["total_by_currency"].items():
            print(f"合计 {cur}: {total}")
        for entry in entries[-int(args.limit):]:
            print(f"  {entry.get('ts')} {entry.get('run_id')} {entry.get('step')} "
                  f"{entry.get('amount')} {entry.get('currency')} {entry.get('note')}")
        return EXIT_OK
    entry = make_entry(
        run_id=args.run_id,
        step=args.step,
        provider=args.provider,
        amount=args.amount,
        currency=args.currency or cfg.budget.currency,
        note=args.note,
    )
    append_entry(path, entry)
    print(f"已记一笔：{path} -> {entry['amount']} {entry['currency']}（{entry['note']}）")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tubeforge", description="AI YouTube 视频创作流水线（默认 dry-run）")
    parser.add_argument("--version", action="version", version=f"tubeforge {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("plan", help="选题 → 脚本 → 分镜 → 元数据 → 发布闸门（dry-run）")
    p.add_argument("--topic", required=True)
    p.add_argument("--angle", default="")
    p.add_argument("--key-point", action="append")
    p.add_argument("--format", choices=("long", "shorts"), default="long")
    p.add_argument("--target-seconds", type=int, default=480)
    p.add_argument("--audience", default="")
    p.add_argument("--script", help="已有脚本（.json / .md）；不给则出草稿骨架")
    p.add_argument("--score-json", help="选题打分输入 JSON")
    p.add_argument("--media-mode", choices=("ai", "manual"), default="ai")
    p.add_argument("--with-video", action="store_true", help="额外计划 H3 视频片段（付费）")
    p.add_argument("--signal", action="append", help="披露触发项：名称=yes|no|unknown（可重复）")
    p.add_argument("--tag", action="append")
    p.add_argument("--assets-json", help="素材清单 JSON（kind/name/license/source/real_person/consent_evidence）")
    p.add_argument("--made-for-kids", choices=("yes", "no"))
    p.add_argument("--paid-placement", choices=("yes", "no"))
    p.add_argument("--confirm-ai-disclosure", action="store_true", help="人工已核对披露判定")
    p.add_argument("--originality-statement", default="")
    p.add_argument("--ai-persona", action="store_true")
    p.add_argument("--sensitive-topic", choices=("yes", "no"))
    p.add_argument("--category-id", default=None)
    p.add_argument("--run-id", default=None)
    p.add_argument("--out", default="outputs")
    p.add_argument("--config-dir", default="configs")
    p.set_defaults(func=cmd_plan)

    s = sub.add_parser("score", help="选题打分（红线否决 → 帕累托前沿 → 前沿内加权排序）")
    s.add_argument("--score-json", required=True)
    s.add_argument("--write", default=None, help="把结果写到这个目录")
    s.add_argument("--config-dir", default="configs")
    s.set_defaults(func=cmd_score)

    c = sub.add_parser("publish-check", help="用当前配置重跑某个 package.json 的发布闸门")
    c.add_argument("--package", required=True)
    c.add_argument("--config-dir", default="configs")
    c.set_defaults(func=cmd_publish_check)

    r = sub.add_parser("register", help="把已发布视频登记进 outputs/registry/videos.jsonl")
    r.add_argument("--package", required=True)
    r.add_argument("--video-id", required=True)
    r.add_argument("--note", default="")
    r.add_argument("--out", default="outputs")
    r.set_defaults(func=cmd_register)

    lg = sub.add_parser("ledger", help="花费台账（append-only）")
    lgsub = lg.add_subparsers(dest="ledger_cmd", required=True)
    show = lgsub.add_parser("show")
    show.add_argument("--limit", type=int, default=20)
    show.add_argument("--out", default="outputs")
    show.add_argument("--config-dir", default="configs")
    show.set_defaults(func=cmd_ledger)
    add = lgsub.add_parser("add")
    add.add_argument("--run-id", required=True)
    add.add_argument("--step", required=True)
    add.add_argument("--provider", default="")
    add.add_argument("--amount", type=float, required=True)
    add.add_argument("--currency", default="")
    add.add_argument("--note", required=True)
    add.add_argument("--out", default="outputs")
    add.add_argument("--config-dir", default="configs")
    add.set_defaults(func=cmd_ledger)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except RunDirExists as exc:
        print(f"拒绝执行：{exc}", file=sys.stderr)
        return EXIT_RUN_EXISTS
    except (
        ConfigError,
        ScriptInputError,
        MetadataInputError,
        ScoreInputError,
        LedgerError,
        FileNotFoundError,
    ) as exc:
        print(f"输入 / 配置错误：{exc}", file=sys.stderr)
        return EXIT_USAGE
