"""花费台账：append-only JSONL，落在 outputs/ledger/spend.jsonl（已被 .gitignore）。

只**记录**已经发生的花费，不发起任何调用。写入前校验：金额 > 0、备注非空。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class LedgerError(ValueError):
    """台账输入不可用。"""


def ledger_path(out_dir: str | Path) -> Path:
    return Path(out_dir) / "ledger" / "spend.jsonl"


def make_entry(
    run_id: str,
    step: str,
    provider: str,
    amount: float,
    currency: str,
    note: str,
) -> dict[str, Any]:
    if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0:
        raise LedgerError(f"金额必须 > 0，当前 {amount!r}")
    if not note.strip():
        raise LedgerError("备注不能为空（记下来源 / 用途）")
    if not currency.strip():
        raise LedgerError("币种不能为空（由用户确认结算币种）")
    return {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "run_id": run_id,
        "step": step,
        "provider": provider,
        "amount": float(amount),
        "currency": currency,
        "note": note.strip(),
    }


def append_entry(path: str | Path, entry: dict[str, Any]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:  # append-only：永不重写历史
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return p


def read_entries(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.is_file():
        return []
    entries: list[dict[str, Any]] = []
    for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise LedgerError(f"台账第 {lineno} 行不是合法 JSON：{p}（{exc}）") from exc
    return entries


def summarize(entries: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, float] = {}
    for e in entries:
        cur = str(e.get("currency", "?"))
        totals[cur] = round(totals.get(cur, 0.0) + float(e.get("amount", 0.0)), 4)
    return {"count": len(entries), "total_by_currency": totals}
