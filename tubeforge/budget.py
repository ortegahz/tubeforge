"""成本护栏：估算 + 闸门。

单价**只从 configs/pipeline.toml [budget.prices] 读**；缺单价 ⇒ 该步标 unknown（warning），
绝不凭记忆写价、绝不按 0 计价。
"""

from __future__ import annotations

from .config import BudgetConfig
from .models import CostEstimate, CostLine, Finding, ProviderPlan


def estimate_cost(plans: list[ProviderPlan], cfg: BudgetConfig) -> CostEstimate:
    lines: list[CostLine] = []
    paid_calls = 0
    known_total = 0.0
    unknown_steps: list[str] = []
    for plan in plans:
        if not plan.paid:
            continue
        paid_calls += 1
        price = cfg.prices.get(plan.price_key) if plan.price_key else None
        if price is None:
            lines.append(
                CostLine(
                    step=plan.step,
                    provider=plan.provider,
                    price_key=plan.price_key,
                    units=plan.units,
                    unit_price=None,
                    subtotal=None,
                    note="单价未设（configs/pipeline.toml [budget.prices]）⇒ 估算 unknown",
                )
            )
            unknown_steps.append(plan.step)
        else:
            subtotal = round(price * plan.units, 4)
            known_total += subtotal
            lines.append(
                CostLine(
                    step=plan.step,
                    provider=plan.provider,
                    price_key=plan.price_key,
                    units=plan.units,
                    unit_price=price,
                    subtotal=subtotal,
                )
            )
    unknown_steps = list(dict.fromkeys(unknown_steps))  # 去重保序
    return CostEstimate(
        lines=lines,
        paid_calls=paid_calls,
        known_total=round(known_total, 4),
        unknown_steps=unknown_steps,
        currency=cfg.currency,
    )


def check_budget(estimate: CostEstimate, cfg: BudgetConfig) -> list[Finding]:
    findings: list[Finding] = []
    if estimate.paid_calls == 0:
        return findings
    if estimate.paid_calls > cfg.max_paid_calls_per_run:
        findings.append(
            Finding(
                severity="blocker",
                code="too_many_paid_calls",
                message=(
                    f"计划的付费调用 {estimate.paid_calls} 条 > 上限 {cfg.max_paid_calls_per_run}"
                ),
                fix="拆批、减少镜头数，或提高 max_paid_calls_per_run（需用户确认）",
            )
        )
    if cfg.per_video_cap <= 0:
        findings.append(
            Finding(
                severity="blocker",
                code="budget_cap_unset",
                message="单条视频预算上限未设（per_video_cap <= 0），但计划里有付费调用",
                fix="由用户确认预算后写进 configs/pipeline.toml [budget].per_video_cap",
            )
        )
    elif estimate.known_total > cfg.per_video_cap:
        findings.append(
            Finding(
                severity="blocker",
                code="budget_cap_exceeded",
                message=(
                    f"已知花费估算 {estimate.known_total} {cfg.currency or '(币种未设)'} "
                    f"> 预算上限 {cfg.per_video_cap}"
                ),
                fix="砍镜头 / 降规格 / 提高预算（需用户确认）",
            )
        )
    if estimate.unknown_steps:
        findings.append(
            Finding(
                severity="warning",
                code="price_unknown",
                message="以下步骤单价未设，花费估算为 unknown：" + "、".join(estimate.unknown_steps),
                fix="核实官方定价页后填 [budget.prices]，并把来源写进 manu/memory/platform_rules.md",
            )
        )
        if cfg.per_video_cap > 0:
            findings.append(
                Finding(
                    severity="warning",
                    code="budget_unverifiable",
                    message="有 unknown 单价 ⇒ 无法确认是否超预算上限",
                    fix="补齐单价后重跑 plan",
                )
            )
    if not cfg.currency:
        findings.append(
            Finding(
                severity="warning",
                code="currency_unset",
                message="币种未设（[budget].currency 为空），花费数字没有单位",
                fix="由用户确认结算币种",
            )
        )
    return findings
