"""Capability-first model recommendations.

The router is deliberately read-only: it narrows and explains compatible
models, but never picks or mutates the model used by a generation request.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.models import ModelDefinition, ProviderConnection, ProviderDefinition


@dataclass(frozen=True)
class ModelRecommendation:
    model_id: str
    provider_id: str
    score: int
    reasons: list[str]
    estimated_cost: float | None
    currency: str | None

    def as_dict(self) -> dict:
        return asdict(self)


def _configured(model: ModelDefinition, connections: dict[str, ProviderConnection]) -> bool:
    if model.provider_id == "fake-provider":
        return True
    connection = connections.get(model.provider_connection_id or "")
    return bool(connection and connection.status == "configured" and connection.secret_ref)


def _quoted_price(model: ModelDefinition, capability: str, duration: float | None) -> tuple[float | None, str | None]:
    pricing = model.pricing_definition
    rate = pricing.get(capability) if isinstance(pricing, dict) else None
    if not isinstance(rate, (int, float)):
        return None, None
    multiplier = duration if duration is not None and capability != "text_to_image" else 1
    return float(rate) * multiplier, str(pricing.get("currency", "USD"))


def recommend_models(
    session: Session,
    *,
    capability: str,
    input_roles: list[str] | None = None,
    aspect_ratio: str | None = None,
    duration: float | None = None,
    configured_only: bool = False,
) -> list[ModelRecommendation]:
    """Return compatible candidates in deterministic preference order.

    Compatibility is based on catalog metadata only.  In particular this
    function does not instantiate a provider or retrieve a credential.
    """
    requested_roles = set(input_roles or [])
    providers = {item.id: item for item in session.scalars(select(ProviderDefinition)).all()}
    connections = {item.id: item for item in session.scalars(select(ProviderConnection)).all()}
    recommendations: list[ModelRecommendation] = []

    for model in session.scalars(select(ModelDefinition).where(ModelDefinition.enabled.is_(True))).all():
        provider = providers.get(model.provider_id)
        if not provider or not provider.enabled or capability not in model.capabilities:
            continue
        if not requested_roles.issubset(set(model.input_roles)):
            continue
        if aspect_ratio and aspect_ratio not in model.supported_ratios:
            continue
        if duration is not None and model.supported_durations and duration not in model.supported_durations:
            continue

        is_configured = _configured(model, connections)
        if configured_only and not is_configured:
            continue
        score = 100
        reasons = [f"supports {capability}"]
        if requested_roles:
            score += len(requested_roles) * 5
            reasons.append("supports all requested input roles")
        if aspect_ratio:
            score += 5
            reasons.append(f"supports {aspect_ratio}")
        if duration is not None:
            score += 5
            reasons.append(f"supports {duration:g}s")
        if is_configured:
            score += 10
            reasons.append("connection is configured")
        else:
            reasons.append("connection still requires configuration")
        cost, currency = _quoted_price(model, capability, duration)
        if cost is not None:
            reasons.append("catalog price is available")
        recommendations.append(ModelRecommendation(model.id, model.provider_id, score, reasons, cost, currency))

    return sorted(recommendations, key=lambda item: (-item.score, item.estimated_cost is None, item.estimated_cost or 0, item.model_id))
