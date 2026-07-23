from __future__ import annotations

from sqlalchemy.orm import Session

from app.domain.rules import DomainRuleError, RELATION_TYPES
from app.infrastructure.models import Asset, AssetVersion, CanvasDocument, Character, CharacterLook, Prop, Scene, Shot


CANVAS_NODE_TYPES = {"ScriptNode", "WorldBibleNode", "CharacterNode", "CharacterLookNode", "SceneNode", "PropNode", "ShotNode", "PromptNode", "ImageNode", "VideoNode", "AudioNode", "NoteNode", "GroupNode"}
ENTITY_NODE_MODELS = {"CharacterNode": Character, "CharacterLookNode": CharacterLook, "SceneNode": Scene, "PropNode": Prop, "ShotNode": Shot, "ImageNode": AssetVersion, "VideoNode": AssetVersion, "AudioNode": AssetVersion}


def blank_canvas() -> dict:
    return {"nodes": [], "edges": [], "viewport": {"x": 0, "y": 0, "zoom": 1}, "ui_state": {}}


def validate_canvas_document(session: Session, project_id: str, document: dict) -> None:
    nodes, edges = document.get("nodes", []), document.get("edges", [])
    if not isinstance(nodes, list) or not isinstance(edges, list) or len(nodes) > 5000 or len(edges) > 10000:
        raise DomainRuleError("invalid Canvas document size")
    node_ids = set()
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("id"), str) or node["id"] in node_ids:
            raise DomainRuleError("Canvas nodes require unique string ids")
        node_ids.add(node["id"])
        node_type = node.get("type")
        if node_type not in CANVAS_NODE_TYPES:
            raise DomainRuleError("unsupported Canvas node type")
        entity_id, model = node.get("entity_id"), ENTITY_NODE_MODELS.get(node_type)
        if entity_id and model:
            record = session.get(model, entity_id)
            if not record:
                raise DomainRuleError("Canvas node references a missing entity")
            if isinstance(record, AssetVersion):
                asset = session.get(Asset, record.asset_id)
                owner_project_id = asset.project_id if asset else None
            elif isinstance(record, CharacterLook):
                character = session.get(Character, record.character_id)
                owner_project_id = character.project_id if character else None
            else:
                owner_project_id = record.project_id
            if owner_project_id != project_id:
                raise DomainRuleError("Canvas node cannot reference another project")
    for edge in edges:
        if not isinstance(edge, dict) or edge.get("source") not in node_ids or edge.get("target") not in node_ids:
            raise DomainRuleError("Canvas edge must connect existing nodes")
        if edge.get("source") == edge.get("target") or edge.get("semantic_type") not in RELATION_TYPES:
            raise DomainRuleError("invalid Canvas semantic edge")


def canvas_context(session: Session, canvas_id: str, selected_node_ids: list[str]) -> dict:
    canvas = session.get(CanvasDocument, canvas_id)
    if not canvas:
        raise DomainRuleError("Canvas not found")
    nodes = {node["id"]: node for node in canvas.document.get("nodes", []) if isinstance(node, dict) and isinstance(node.get("id"), str)}
    if any(node_id not in nodes for node_id in selected_node_ids):
        raise DomainRuleError("Canvas selection contains an unknown node")
    direct_edges = [edge for edge in canvas.document.get("edges", []) if edge.get("source") in selected_node_ids or edge.get("target") in selected_node_ids]
    linked_ids = {edge.get("source") for edge in direct_edges} | {edge.get("target") for edge in direct_edges}
    references = [{"node_id": node_id, "node_type": nodes[node_id].get("type"), "entity_id": nodes[node_id].get("entity_id")} for node_id in selected_node_ids]
    return {"project_id": canvas.project_id, "canvas_id": canvas.id, "revision": canvas.revision, "selection": references, "connected_nodes": [nodes[node_id] for node_id in linked_ids if node_id in nodes and node_id not in selected_node_ids], "relations": direct_edges, "snapshot": {"viewport": canvas.document.get("viewport", {}), "ui_state": canvas.document.get("ui_state", {})}}


def write_generation_result_to_canvases(session: Session, project_id: str, output: AssetVersion, inputs: dict) -> None:
    """Append a visual result node near its input nodes without changing domain data."""
    asset = session.get(Asset, output.asset_id)
    if not asset or asset.project_id != project_id:
        raise DomainRuleError("generated output does not belong to its project")
    node_type = "ImageNode" if output.mime_type.startswith("image/") else "VideoNode" if output.mime_type.startswith("video/") else "AudioNode"
    referenced_versions = set(inputs.get("reference_asset_version_ids", []))
    if inputs.get("start_frame_asset_version_id"):
        referenced_versions.add(inputs["start_frame_asset_version_id"])
    for canvas in session.scalars(session.query(CanvasDocument).filter(CanvasDocument.project_id == project_id).statement):
        nodes = canvas.document.get("nodes", [])
        source_nodes = [node for node in nodes if node.get("entity_id") in referenced_versions]
        if not source_nodes:
            continue
        if any(node.get("entity_id") == output.id for node in nodes):
            continue
        positions = [node.get("position", {}) for node in source_nodes]
        x = sum(position.get("x", 0) for position in positions) / len(positions) + 220
        y = sum(position.get("y", 0) for position in positions) / len(positions)
        result_node = {"id": f"result-{output.id}", "type": node_type, "entity_id": output.id, "label": f"Generated v{output.version_number}", "position": {"x": x, "y": y}}
        document = {**canvas.document, "nodes": [*nodes, result_node], "edges": [*canvas.document.get("edges", []), *[{"source": node["id"], "target": result_node["id"], "semantic_type": "generated_from"} for node in source_nodes]]}
        canvas.document, canvas.revision = document, canvas.revision + 1
