from __future__ import annotations

from sqlalchemy import select

from app.application.canvas import write_generation_result_to_canvases
from app.infrastructure.models import Asset, AssetVersion, CanvasDocument, Project


def test_generation_writeback_appends_result_node_and_lineage(session_factory):
    with session_factory() as session:
        project = Project(name="Canvas output"); session.add(project); session.flush()
        source_asset = Asset(project_id=project.id, asset_type="image", name="Source")
        output_asset = Asset(project_id=project.id, asset_type="image", name="Output")
        session.add_all([source_asset, output_asset]); session.flush()
        source = AssetVersion(asset_id=source_asset.id, version_number=1, storage_uri="local://source.png", mime_type="image/png", file_size=1, checksum="a" * 64, metadata_json={})
        output = AssetVersion(asset_id=output_asset.id, version_number=1, storage_uri="local://output.png", mime_type="image/png", file_size=1, checksum="b" * 64, metadata_json={})
        session.add_all([source, output]); session.flush()
        canvas = CanvasDocument(project_id=project.id, name="Board", document={"nodes": [{"id": "source", "type": "ImageNode", "entity_id": source.id, "position": {"x": 10, "y": 20}}], "edges": []})
        session.add(canvas); session.flush()
        write_generation_result_to_canvases(session, project.id, output, {"reference_asset_version_ids": [source.id]})
        session.commit()
        saved = session.scalar(select(CanvasDocument).where(CanvasDocument.id == canvas.id))
        assert saved.revision == 1
        assert any(node["entity_id"] == output.id for node in saved.document["nodes"])
        assert saved.document["edges"][-1]["semantic_type"] == "generated_from"
