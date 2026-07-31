import { api } from "./api/client";
import type { components } from "./api/generated";

type Asset = components["schemas"]["AssetRead"];
type AssetVersion = components["schemas"]["AssetVersionRead"];
type Timeline = components["schemas"]["TimelineRead"];
type TimelineTrack = components["schemas"]["TimelineTrackRead"];
type TimelineClip = components["schemas"]["TimelineClipRead"];
type ExportJob = components["schemas"]["ExportJobRead"];
type DirectorRun = components["schemas"]["AgentRunRead"];
type ContinuityReport = components["schemas"]["ContinuityReportRead"];
type Shot = components["schemas"]["ShotRead"];
type Model = components["schemas"]["ModelRead"];

const escapeHtml = (value: string) => value.replace(/[&<>"']/g, char => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[char]!));
const formValues = (form: HTMLFormElement) => Object.fromEntries(new FormData(form).entries());
const running = (status: string) => !["succeeded", "failed", "cancelled", "completed"].includes(status);

export async function refreshStudio(root: HTMLElement, projectId: string, show: (value: unknown) => void, onChanged: () => Promise<void>) {
  const [assets, shots, exports, reports, runs] = await Promise.all([
    api<Asset[]>(`/projects/${projectId}/assets`), api<Shot[]>(`/projects/${projectId}/shots`), api<ExportJob[]>(`/projects/${projectId}/exports`),
    api<ContinuityReport[]>(`/projects/${projectId}/continuity-reports`), api<DirectorRun[]>(`/director/runs?project_id=${projectId}`),
  ]);
  const versions = (await Promise.all(assets.map(asset => api<AssetVersion[]>(`/assets/${asset.id}/versions`)))).flat();
  const usable = versions.filter(version => version.mime_type.startsWith("image/") || version.mime_type.startsWith("video/") || version.mime_type.startsWith("audio/"));
  let timeline: Timeline | undefined;
  try { timeline = await api<Timeline>(`/projects/${projectId}/timeline`); } catch { /* A timeline is optional until editing begins. */ }
  const tracks = timeline ? await api<TimelineTrack[]>(`/timelines/${timeline.id}/tracks`) : [];
  const clipGroups = await Promise.all(tracks.map(async track => ({ track, clips: await api<TimelineClip[]>(`/timeline-tracks/${track.id}/clips`) })));
  root.innerHTML = `<div class="job-top"><div><h2>剪辑与导演</h2><p class="muted">把素材排成时间线，或让导演助手帮你规划下一步。</p></div></div>
  <div class="studio-grid">
    <section class="studio-panel"><h3>时间线</h3>${timeline ? timelineMarkup(timeline, tracks, clipGroups, usable, exports) : `<p class="muted">尚未建立时间线。创建后可非破坏性地安排视频、图片和音频。</p><form id="timeline-create" class="form-row"><label>时间线名称<input name="name" value="主时间线" required></label><button class="small primary">创建时间线</button></form>`}</section>
    <section class="studio-panel" id="director"><h3>导演助手</h3><p class="muted">用自然语言描述目标；涉及生成时，Moonveil 会在执行前等待你的确认。</p><form id="director-create" class="form-row"><label>你想完成什么？<input name="message" required placeholder="例如：生成一张雨夜街头的电影感关键帧"></label><button class="small primary">开始规划</button></form><div class="studio-list">${directorMarkup(runs)}</div></section>
    <section class="studio-panel"><h3>连续性检查</h3><p class="muted">检查镜头之间的人物、场景和道具是否保持一致。</p><form id="continuity-create" class="form-row"><label>选择镜头<select name="shot_id">${shots.map(shot => `<option value="${shot.id}">${shot.sequence_number}. ${escapeHtml(shot.title)}</option>`).join("") || `<option value="">请先建立镜头</option>`}</select></label><button class="small" ${shots.length ? "" : "disabled"}>开始检查</button></form><div class="studio-list">${reports.map(report => `<div class="simple-row"><span>${report.review_status === "open" ? "发现待确认的问题" : "检查已确认"}</span><span class="muted">${Array.isArray((report.report as {issues?:unknown[]}).issues) ? (report.report as {issues:unknown[]}).issues.length : 0} 项建议</span>${report.review_status === "open" ? `<button class="small" data-ack="${report.id}">我已查看</button>` : ""}</div>`).join("") || `<p class="muted">尚无检查记录。</p>`}</div></section>
  </div><style>.studio-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:16px}.studio-panel{border:1px solid #e7eaf1;border-radius:12px;padding:15px;background:#fafbfe}.studio-panel h3{margin-bottom:6px}.studio-panel .form-row{margin-top:12px}.studio-list{margin-top:12px}.simple-row{padding:10px 0;border-top:1px solid #e7eaf1;display:flex;align-items:center;gap:8px;flex-wrap:wrap}.simple-row .muted{font-size:12px}@media(max-width:960px){.studio-grid{grid-template-columns:1fr}}</style>`;
  bindTimeline(root, timeline, tracks, onChanged, show);
  bindDirector(root, projectId, onChanged, show);
  root.querySelector<HTMLFormElement>("#continuity-create")?.addEventListener("submit", async event => {
    event.preventDefault(); const shotId = String(formValues(event.currentTarget as HTMLFormElement).shot_id); if (!shotId) return;
    await api(`/shots/${shotId}/continuity-reports`, {method:"POST"}); show("已创建连续性检查。"); await onChanged();
  });
  root.querySelectorAll<HTMLButtonElement>("[data-ack]").forEach(button => button.onclick = async () => { await api(`/continuity-reports/${button.dataset.ack}/acknowledge`, {method:"POST"}); show("已标记为已查看。"); await onChanged(); });
}

function timelineMarkup(timeline: Timeline, tracks: TimelineTrack[], groups: Array<{track:TimelineTrack;clips:TimelineClip[]}>, versions: AssetVersion[], exports: ExportJob[]) {
  return `<p class="muted">${escapeHtml(timeline.name)} · ${tracks.length} 条轨道</p><form id="track-create" class="form-row"><label>轨道类型<select name="kind"><option value="video">视频</option><option value="audio">音频</option><option value="subtitle">字幕</option></select></label><label>名称<input name="name" placeholder="例如：旁白"></label><button class="small">添加轨道</button></form>
  ${tracks.length ? `<form id="clip-create" class="form-row"><label>放入轨道<select name="track_id">${tracks.map(track => `<option value="${track.id}">${escapeHtml(track.name || `${track.kind} 轨道`)}</option>`).join("")}</select></label><label>选择素材<select name="asset_version_id">${versions.map(version => `<option value="${version.id}">${version.mime_type.startsWith("image/") ? "图片" : version.mime_type.startsWith("video/") ? "视频" : "音频"}素材</option>`).join("") || `<option value="">没有可用素材</option>`}</select></label><label>从第几秒开始<input name="position_seconds" type="number" min="0" value="0" step="0.1"></label><label>时长（秒）<input name="out_seconds" type="number" min="0.1" value="5" step="0.1"></label><button class="small">加入时间线</button></form>` : ""}
  <div class="studio-list">${groups.map(({track,clips}) => `<div class="simple-row"><strong>${escapeHtml(track.name || `${track.kind} 轨道`)}</strong><span class="muted">${clips.length ? `${clips.length} 段素材` : "暂未放入素材"}</span></div>`).join("")}</div>
  <button id="export-create" class="small primary" style="margin-top:12px" ${tracks.length ? "" : "disabled"}>导出 MP4 成片</button><div class="studio-list">${exports.slice(0,3).map(job => `<div class="simple-row"><span>导出${job.status === "succeeded" ? "已完成" : running(job.status) ? "进行中" : "未完成"}</span><span class="muted">${job.progress}%${job.error_message ? ` · ${escapeHtml(job.error_message)}` : ""}</span></div>`).join("")}</div>`;
}

function directorMarkup(runs: DirectorRun[]) {
  return runs.slice(0,4).map(run => `<div class="simple-row"><strong>${escapeHtml(run.user_message)}</strong><span class="muted">${directorStatus(run.status)}${run.result_summary ? ` · ${escapeHtml(run.result_summary)}` : ""}</span>${run.status === "awaiting_confirmation" ? `<button class="small primary" data-confirm="${run.id}">确认生成</button>` : ""}${["executing","reviewing"].includes(run.status) ? `<button class="small" data-review="${run.id}">检查结果</button>` : ""}${["planning","awaiting_confirmation","executing","reviewing"].includes(run.status) ? `<button class="small danger" data-director-cancel="${run.id}">取消</button>` : ""}${["failed","cancelled"].includes(run.status) ? `<button class="small" data-director-retry="${run.id}">重新规划</button>` : ""}</div>`).join("") || `<p class="muted">暂时没有导演规划。</p>`;
}
function directorStatus(status: string) { return ({awaiting_confirmation:"等待你的确认",executing:"正在执行",reviewing:"等待检查",succeeded:"已完成",failed:"未完成",cancelled:"已取消"} as Record<string,string>)[status] ?? "正在规划"; }

function bindTimeline(root: HTMLElement, timeline: Timeline | undefined, tracks: TimelineTrack[], onChanged: () => Promise<void>, show: (value:unknown) => void) {
  root.querySelector<HTMLFormElement>("#timeline-create")?.addEventListener("submit", async event => { event.preventDefault(); await api(`/projects/${(document.querySelector(".project-item.active") as HTMLElement)?.dataset.project}/timelines`, {method:"POST",body:JSON.stringify(formValues(event.currentTarget as HTMLFormElement))}); show("时间线已创建。"); await onChanged(); });
  root.querySelector<HTMLFormElement>("#track-create")?.addEventListener("submit", async event => { event.preventDefault(); if (!timeline) return; const data=formValues(event.currentTarget as HTMLFormElement); await api(`/timelines/${timeline.id}/tracks`,{method:"POST",body:JSON.stringify({...data,position:tracks.length})}); show("轨道已添加。"); await onChanged(); });
  root.querySelector<HTMLFormElement>("#clip-create")?.addEventListener("submit", async event => { event.preventDefault(); const data=formValues(event.currentTarget as HTMLFormElement); if (!data.asset_version_id) throw new Error("请先生成或导入素材。"); await api(`/timeline-tracks/${data.track_id}/clips`,{method:"POST",body:JSON.stringify({asset_version_id:data.asset_version_id,position_seconds:Number(data.position_seconds),in_seconds:0,out_seconds:Number(data.out_seconds)})}); show("素材已加入时间线。"); await onChanged(); });
  root.querySelector<HTMLButtonElement>("#export-create")?.addEventListener("click", async () => { if (!timeline) return; const created=await api<ExportJob>(`/timelines/${timeline.id}/exports`,{method:"POST",body:JSON.stringify({output_format:"mp4"})}); await api(`/exports/${created.id}/run`,{method:"POST"}); show("已开始导出 MP4 成片。"); await onChanged(); });
}

function bindDirector(root: HTMLElement, projectId: string, onChanged: () => Promise<void>, show: (value:unknown) => void) {
  root.querySelector<HTMLFormElement>("#director-create")?.addEventListener("submit", async event => { event.preventDefault(); const data=formValues(event.currentTarget as HTMLFormElement); await api("/director/runs",{method:"POST",body:JSON.stringify({project_id:projectId,message:data.message,selected_node_ids:[]})}); show("导演助手已完成规划，请确认下一步。"); await onChanged(); });
  root.querySelectorAll<HTMLButtonElement>("[data-confirm]").forEach(button => button.onclick = async () => { const models=await api<Model[]>("/models?capability=text_to_image"); if (!models.length) throw new Error("没有可用于图片生成的模型，请先完成模型设置。"); const message=(button.parentElement?.querySelector("strong")?.textContent ?? "生成关键帧"); await api(`/director/runs/${button.dataset.confirm}/confirm-generation`,{method:"POST",body:JSON.stringify({job:{project_id:projectId,model_id:models[0].id,capability:"text_to_image",idempotency_key:crypto.randomUUID(),prompt:message}})}); show("已确认，正在生成关键帧。"); await onChanged(); });
  root.querySelectorAll<HTMLButtonElement>("[data-review]").forEach(button => button.onclick = async () => { await api(`/director/runs/${button.dataset.review}/review`,{method:"POST"}); show("已检查导演任务结果。"); await onChanged(); });
  root.querySelectorAll<HTMLButtonElement>("[data-director-cancel]").forEach(button => button.onclick = async () => { await api(`/director/runs/${button.dataset.directorCancel}/cancel`,{method:"POST"}); show("导演任务已取消。"); await onChanged(); });
  root.querySelectorAll<HTMLButtonElement>("[data-director-retry]").forEach(button => button.onclick = async () => { await api(`/director/runs/${button.dataset.directorRetry}/retry`,{method:"POST"}); show("已重新开始规划。"); await onChanged(); });
}
