"""数据模型：全部是纯 dataclass，可无损 to_dict / from_dict（package.json 往返）。

约定：
- 事实与产物只在这里定义一次；CLI / pipeline / tests 都用同一套对象。
- from_dict 只接受本工程自己写出来的结构（package.json），不做通用反序列化。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

# 草稿标记：draft_script 产出的占位文本都带它；出现在正文里 ⇒ 该段仍是草稿。
DRAFT_MARK = "【草稿·待扩写】"


def to_dict(obj: Any) -> Any:
    """dataclass → 可 JSON 序列化的 dict。"""
    return asdict(obj)


def _pick(cls: type, data: dict[str, Any]) -> dict[str, Any]:
    """只保留 cls 认识的字段，避免 package.json 里多出来的键炸掉。"""
    names = set(cls.__dataclass_fields__)  # type: ignore[attr-defined]
    return {k: v for k, v in data.items() if k in names}


# --------------------------------------------------------------------------- 选题 / 脚本


@dataclass
class Topic:
    title: str
    angle: str = ""
    key_points: list[str] = field(default_factory=list)
    format: str = "long"  # long | shorts
    target_seconds: int = 480
    audience: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Topic:
        return cls(**_pick(cls, data))


@dataclass
class Section:
    id: str
    heading: str
    text: str
    draft: bool = False


@dataclass
class Script:
    title: str
    sections: list[Section]
    source: str = "draft"  # draft | file

    @property
    def is_draft(self) -> bool:
        return any(s.draft for s in self.sections)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Script:
        return cls(
            title=data.get("title", ""),
            sections=[Section(**_pick(Section, s)) for s in data.get("sections", [])],
            source=data.get("source", "draft"),
        )


# --------------------------------------------------------------------------- 分镜


@dataclass
class Shot:
    index: int
    scene_id: str
    text: str
    start: float
    end: float

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)


@dataclass
class Scene:
    id: str
    heading: str
    text: str
    start: float
    end: float
    draft: bool
    shots: list[Shot] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return round(self.end - self.start, 3)


@dataclass
class Storyboard:
    scenes: list[Scene]
    total_seconds: float
    target_seconds: int
    warnings: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Storyboard:
        scenes = []
        for sc in data.get("scenes", []):
            scene = Scene(**_pick(Scene, sc))
            scene.shots = [Shot(**_pick(Shot, sh)) for sh in sc.get("shots", [])]
            scenes.append(scene)
        return cls(
            scenes=scenes,
            total_seconds=float(data.get("total_seconds", 0.0)),
            target_seconds=int(data.get("target_seconds", 0)),
            warnings=list(data.get("warnings", [])),
        )


# --------------------------------------------------------------------------- 元数据


@dataclass
class Chapter:
    title: str
    start: float


@dataclass
class DisclosureDecision:
    disclose: bool
    reason: str
    signals: dict[str, bool | None]
    unassessed: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DisclosureDecision:
        return cls(**_pick(cls, data))


@dataclass
class Metadata:
    title: str
    title_candidates: list[str]
    description: str
    tags: list[str]
    chapters: list[Chapter]
    disclosure: DisclosureDecision
    category_id: str
    limits: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Metadata:
        return cls(
            title=data.get("title", ""),
            title_candidates=list(data.get("title_candidates", [])),
            description=data.get("description", ""),
            tags=list(data.get("tags", [])),
            chapters=[Chapter(**_pick(Chapter, c)) for c in data.get("chapters", [])],
            disclosure=DisclosureDecision.from_dict(data.get("disclosure", {})),
            category_id=data.get("category_id", ""),
            limits=dict(data.get("limits", {})),
            notes=list(data.get("notes", [])),
        )


# --------------------------------------------------------------------------- 合规 / 成本 / 外部能力


@dataclass
class Asset:
    """素材（音乐 / 画面 / 字体 / 人物肖像…）。license / source 为空 ⇒ 合规闸门 blocker。"""

    kind: str
    name: str
    license: str = ""
    source: str = ""
    real_person: bool = False
    consent_evidence: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Asset:
        return cls(**_pick(cls, data))


@dataclass
class Finding:
    severity: str  # blocker | warning
    code: str
    message: str
    fix: str = ""


@dataclass
class CostLine:
    step: str
    provider: str
    price_key: str
    units: float
    unit_price: float | None  # None = 单价未设（不凭记忆写价）
    subtotal: float | None
    note: str = ""


@dataclass
class CostEstimate:
    lines: list[CostLine]
    paid_calls: int
    known_total: float
    unknown_steps: list[str]
    currency: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CostEstimate:
        return cls(
            lines=[CostLine(**_pick(CostLine, ln)) for ln in data.get("lines", [])],
            paid_calls=int(data.get("paid_calls", 0)),
            known_total=float(data.get("known_total", 0.0)),
            unknown_steps=list(data.get("unknown_steps", [])),
            currency=data.get("currency", ""),
        )


@dataclass
class ProviderPlan:
    """一条**计划中**的外部调用：只产出可复制命令文本，永不执行。"""

    step: str  # script | voiceover | visuals | assembly | thumbnail | analytics
    provider: str
    command: str
    paid: bool
    requires_authorization: bool
    price_key: str = ""
    units: float = 1.0
    executed: bool = False
    note: str = ""


@dataclass
class CheckContext:
    """合规闸门的全部输入；package.json 里原样保存，publish-check 据此重跑。"""

    script: Script
    storyboard: Storyboard
    metadata: Metadata
    assets: list[Asset]
    flags: dict[str, Any]
    budget: CostEstimate
    registry: list[dict[str, Any]]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CheckContext:
        return cls(
            script=Script.from_dict(data.get("script", {})),
            storyboard=Storyboard.from_dict(data.get("storyboard", {})),
            metadata=Metadata.from_dict(data.get("metadata", {})),
            assets=[Asset.from_dict(a) for a in data.get("assets", [])],
            flags=dict(data.get("flags", {})),
            budget=CostEstimate.from_dict(data.get("budget", {})),
            registry=list(data.get("registry", [])),
        )
