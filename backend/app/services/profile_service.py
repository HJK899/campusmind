"""学生画像 profile：薄弱点、优势点、能力雷达（concept/logic/compute/express）。"""
import json

from sqlalchemy.orm import Session

from ..models import Profile

DIMS = ("concept", "logic", "compute", "express")
DEFAULT_RADAR = {"concept": 60, "logic": 60, "compute": 60, "express": 60}


def _loads(text, default):
    try:
        value = json.loads(text) if text else default
        return value if isinstance(value, type(default)) else default
    except Exception:  # noqa: BLE001
        return default


def _dumps(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def get_or_create(db: Session, user_id: int) -> Profile:
    profile = db.query(Profile).filter(Profile.user_id == user_id).first()
    if profile is None:
        profile = Profile(
            user_id=user_id,
            weak_points="[]",
            strength_points="[]",
            radar=_dumps(DEFAULT_RADAR),
        )
        db.add(profile)
        db.flush()
    return profile


def radar_of(profile: Profile) -> dict:
    radar = _loads(profile.radar, dict(DEFAULT_RADAR))
    merged = dict(DEFAULT_RADAR)
    for dim in DIMS:
        try:
            merged[dim] = int(round(float(radar.get(dim, DEFAULT_RADAR[dim]))))
        except (TypeError, ValueError):
            merged[dim] = DEFAULT_RADAR[dim]
    return merged


def as_dict(profile: Profile) -> dict:
    return {
        "weak_points": _loads(profile.weak_points, []),
        "strength_points": _loads(profile.strength_points, []),
        "radar": radar_of(profile),
    }


def save_radar(profile: Profile, radar: dict) -> None:
    clean = {}
    for dim in DIMS:
        try:
            clean[dim] = max(0, min(100, int(round(float(radar.get(dim, 60))))))
        except (TypeError, ValueError):
            clean[dim] = 60
    profile.radar = _dumps(clean)


def blend_radar(profile: Profile, new_radar: dict, weight: float = 0.4) -> dict:
    """把新测评结果按权重融合进画像雷达。"""
    old = radar_of(profile)
    merged = {}
    for dim in DIMS:
        merged[dim] = max(0, min(100, int(round(old[dim] * (1 - weight) + float(new_radar.get(dim, old[dim])) * weight))))
    save_radar(profile, merged)
    return merged


def add_weak(db: Session, profile: Profile, point: str, strength: bool = False) -> None:
    point = (point or "").strip()
    if not point:
        return
    weak = _loads(profile.weak_points, [])
    strong = _loads(profile.strength_points, [])
    if strength:
        if point not in strong:
            strong.insert(0, point)
        strong = strong[:6]
        if point in weak:
            weak.remove(point)
        profile.strength_points = _dumps(strong)
        profile.weak_points = _dumps(weak)
    else:
        if point not in weak:
            weak.insert(0, point)
        weak = weak[:6]
        if point in strong:
            strong.remove(point)
        profile.weak_points = _dumps(weak)
        profile.strength_points = _dumps(strong)


def shrink_dim(profile: Profile, dim: str, delta: int) -> None:
    radar = radar_of(profile)
    radar[dim] = max(0, min(100, radar[dim] + delta))
    save_radar(profile, radar)