# 全新多模型 AI 影视创作平台：开源项目审计与整合任务

这是一个独立的 clean-room 项目。第一阶段完成了开源项目审计与目标架构设计；第二阶段交付了可持久化的领域核心和最小可运行闭环。未复制候选项目的产品代码。

当前闭环：创建项目与角色/造型、场景、镜头；上传图片；提交 `Fake Provider` 的 `text_to_image` 或 `image_to_video` 任务；生成不可变 `AssetVersion`、来源关系与成本记录；重启后恢复未完成任务。

从 `backend/` 启动本地开发环境：

```powershell
$env:PYTHONPATH='.'
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

随后可打开 API 文档 `http://127.0.0.1:8000/docs`。前端类型和使用方式见 `docs/api/getting-started.md`，实现说明见 `docs/implementation/`，架构与审计资料分别位于 `docs/architecture/` 和 `docs/research/`。

审计用浅克隆只保存在本地 `.audit-sources/`，并被 Git 忽略；它们仅供许可证和代码核验，不构成运行时依赖。
