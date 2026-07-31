import { api, apiBaseUrl, type Job, type Project } from "./api/client";
import type { components } from "./api/generated";
import { refreshStudio } from "./studio";

type Asset = components["schemas"]["AssetRead"];
type AssetVersion = components["schemas"]["AssetVersionRead"];
type Model = components["schemas"]["ModelRead"];
type Provider = { id: string; display_name: string; provider_type: string };
type Connection = { id: string; name: string; provider_definition_id: string; status: string; base_url: string };

const app = document.querySelector<HTMLDivElement>("#app")!;
let projectId = "";

app.innerHTML = `
<style>
  :root { font-family: Inter, "Microsoft YaHei", system-ui, sans-serif; color:#172033; background:#f5f7fb; font-synthesis:none; }
  * { box-sizing:border-box; } body { margin:0; min-width:320px; background:#f5f7fb; }
  button, input, select, textarea { font:inherit; } button { border:0; cursor:pointer; border-radius:10px; padding:10px 14px; font-weight:650; transition:.15s; background:#eef1f7; color:#28344d; } button:hover { filter:brightness(.97); transform:translateY(-1px); } button:disabled { cursor:not-allowed; opacity:.5; transform:none; }
  .primary { background:#6257e7; color:white; } .danger { color:#bd3556; background:#fff0f3; } .quiet { background:transparent; } .small { padding:7px 10px; font-size:13px; }
  input, select, textarea { border:1px solid #dce1eb; border-radius:9px; padding:10px 11px; color:#1e293b; background:white; outline:none; } input:focus, textarea:focus, select:focus { border-color:#847cf0; box-shadow:0 0 0 3px #e9e7ff; }
  textarea { min-height:88px; resize:vertical; width:100%; } label { display:grid; gap:6px; color:#55627a; font-size:13px; font-weight:600; }
  .shell { display:grid; grid-template-columns:248px minmax(0,1fr); min-height:100vh; } .sidebar { background:#151a2c; color:#fff; padding:22px 14px; display:flex; flex-direction:column; gap:20px; }
  .brand { padding:4px 10px; font-size:22px; font-weight:800; letter-spacing:-.6px; } .brand span { color:#a9a4ff; } .nav-label { color:#8993ad; font-size:11px; padding:0 10px; letter-spacing:.09em; }
  .project-list { display:grid; gap:4px; } .project-item { text-align:left; color:#cbd3e4; background:transparent; width:100%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .project-item.active { color:white; background:#2a3150; }
  .sidebar-bottom { margin-top:auto; color:#8993ad; font-size:12px; padding:10px; } .workspace { padding:34px clamp(20px,4vw,62px); max-width:1440px; width:100%; margin:0 auto; }
  .topbar { display:flex; align-items:center; justify-content:space-between; gap:16px; margin-bottom:28px; } h1 { margin:0; font-size:28px; letter-spacing:-.7px; } h2 { font-size:18px; margin:0; } h3 { font-size:15px; margin:0; } .muted { color:#77829a; } .eyebrow { color:#756ee8; font-size:12px; font-weight:800; letter-spacing:.08em; text-transform:uppercase; margin:0 0 7px; }
  .hero { border-radius:20px; padding:28px; background:linear-gradient(115deg,#322b84,#6157dc 58%,#8c84ff); color:white; position:relative; overflow:hidden; margin-bottom:18px; } .hero:after { content:""; position:absolute; width:280px; height:280px; border-radius:50%; background:#ffffff18; right:-100px; top:-150px; } .hero .muted { color:#dddafe; } .hero-content { position:relative; z-index:1; max-width:670px; } .hero h1 { font-size:32px; } .hero-actions { margin-top:20px; display:flex; gap:9px; flex-wrap:wrap; } .hero .primary { background:#fff; color:#4d45c5; }
  .grid { display:grid; grid-template-columns:repeat(12,minmax(0,1fr)); gap:18px; } .card { background:white; border:1px solid #e6e9f0; border-radius:16px; padding:20px; box-shadow:0 7px 24px #28395c08; } .compose { grid-column:span 7; } .activity { grid-column:span 5; } .assets-card, .studio-card { grid-column:1/-1; }
  .tabs { display:flex; gap:5px; margin:16px 0 14px; border-bottom:1px solid #e7eaf1; } .tab { background:transparent; border-radius:7px 7px 0 0; color:#77829a; padding:9px 10px; } .tab.active { color:#534bc8; box-shadow:inset 0 -2px #6257e7; }
  .panel { display:none; } .panel.active { display:block; } .form-row { display:flex; align-items:end; gap:10px; flex-wrap:wrap; } .form-row > label { flex:1 1 170px; } .form-row textarea { flex:1 1 100%; } .form-row button { align-self:end; } .hint { background:#f6f6ff; border-left:3px solid #827bf0; padding:10px 12px; color:#616d86; font-size:13px; border-radius:6px; margin:13px 0 0; }
  .stats { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-bottom:18px; } .stat { padding:14px; border-radius:12px; background:#f7f8fc; } .stat b { display:block; font-size:23px; margin-top:4px; } .stat span { color:#7b879e; font-size:12px; }
  .job { padding:13px 0; border-bottom:1px solid #edf0f4; } .job:last-child { border:0; padding-bottom:0; } .job-top { display:flex; gap:10px; align-items:center; justify-content:space-between; } .job-meta { color:#7b879e; font-size:13px; margin-top:5px; } .badge { display:inline-flex; padding:4px 8px; border-radius:99px; font-size:12px; font-weight:700; background:#eef0f7; color:#5b667d; } .badge.done { background:#e8f8ef; color:#268754; } .badge.fail { background:#fff0f3; color:#bd3556; } .badge.work { background:#eeeefe; color:#5b52d4; } .progress { height:5px; background:#edf0f4; border-radius:9px; margin-top:10px; overflow:hidden; } .progress i { display:block; height:100%; background:#655ae4; border-radius:9px; }
  .asset-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(170px,1fr)); gap:12px; margin-top:16px; } .asset { overflow:hidden; border:1px solid #e8ebf1; border-radius:12px; background:#fff; } .asset-preview { height:120px; display:flex; align-items:center; justify-content:center; background:#f2f3f8; color:#818ba0; } .asset-preview img, .asset-preview video { width:100%; height:100%; object-fit:cover; } .asset-info { padding:10px; } .asset-name { font-size:13px; overflow:hidden; white-space:nowrap; text-overflow:ellipsis; } .asset-type { font-size:12px; color:#7c879c; margin-top:4px; }
  details { border:1px solid #e4e8f1; border-radius:12px; padding:0 15px; } summary { cursor:pointer; padding:14px 0; font-weight:700; color:#4d5870; } details[open] summary { border-bottom:1px solid #e8ebf1; margin-bottom:14px; }
  .empty { text-align:center; padding:76px 24px; background:white; border:1px dashed #cfd5e2; border-radius:20px; } .empty-icon { font-size:46px; } .empty h1 { margin:14px 0 8px; } .empty p { max-width:430px; margin:0 auto 20px; color:#718099; line-height:1.65; }
  .toast { position:fixed; z-index:20; right:26px; bottom:26px; max-width:390px; padding:13px 16px; background:#20273b; color:#fff; border-radius:12px; box-shadow:0 16px 35px #1e293b38; opacity:0; transform:translateY(15px); pointer-events:none; transition:.2s; } .toast.visible { opacity:1; transform:translateY(0); } .settings { margin-top:18px; } .settings .form-row { padding:0 0 16px; }
  @media (max-width:860px) { .shell { grid-template-columns:1fr; } .sidebar { min-height:auto; flex-direction:row; align-items:center; overflow:auto; padding:14px; } .sidebar-bottom,.nav-label { display:none; } .brand { min-width:max-content; } .project-list { display:flex; } .workspace { padding:22px 16px; } .compose,.activity { grid-column:1/-1; } .hero { padding:22px; } }
</style>
<div class="shell">
  <aside class="sidebar"><div class="brand">moon<span>veil</span></div><div class="nav-label">你的项目</div><div id="projects" class="project-list"></div><button id="new-project" class="primary">＋ 新建项目</button><div class="sidebar-bottom">AI 影像创作工作台<br>本地运行 · 数据由你掌控</div></aside>
  <main class="workspace"><div id="page"></div></main>
</div><div id="toast" class="toast"></div>`;

const page = document.querySelector<HTMLElement>("#page")!;
const toast = document.querySelector<HTMLElement>("#toast")!;
const escapeHtml = (value: string) => value.replace(/[&<>"']/g, char => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[char]!));
const values = (form: HTMLFormElement) => Object.fromEntries(new FormData(form).entries());
const mediaUrl = (uri: string) => `${apiBaseUrl}/media/${uri.replace("local://", "")}`;
let toastTimer: number | undefined;
function show(value: unknown) { const message = typeof value === "string" ? value : "操作已完成"; toast.textContent = message.length > 180 ? `${message.slice(0, 177)}…` : message; toast.classList.add("visible"); window.clearTimeout(toastTimer); toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 3600); }
function friendlyError(error: unknown) { show(error instanceof Error ? error.message.replace(/^\d+: /, "") : "操作未完成，请稍后再试。"); }
function bind(selector: string, submit: (form: HTMLFormElement) => Promise<void>) { document.querySelector<HTMLFormElement>(selector)?.addEventListener("submit", event => { event.preventDefault(); submit(event.currentTarget as HTMLFormElement).catch(friendlyError); }); }

async function createJob(capability: "text_to_image" | "image_to_video" | "tts", payload: Record<string, unknown>) {
  const models = await api<Model[]>(`/models?capability=${capability}`);
  if (!models.length) throw new Error("还没有可用模型。请在「模型设置」中完成连接。");
  return api<Job>("/generation-jobs", { method:"POST", body:JSON.stringify({ project_id:projectId, model_id:models[0].id, capability, idempotency_key:crypto.randomUUID(), ...payload }) });
}
function jobName(job: Job) { return ({ text_to_image:"图片生成", image_to_video:"视频生成", tts:"旁白配音" } as Record<string,string>)[job.capability] ?? "生成任务"; }
function status(job: Job) { const done = ["succeeded", "completed"].includes(job.status); const failed = ["failed", "cancelled"].includes(job.status); return `<span class="badge ${done ? "done" : failed ? "fail" : "work"}">${done ? "已完成" : failed ? (job.status === "cancelled" ? "已取消" : "需要处理") : "进行中"}</span>`; }

async function refresh() {
  const allProjects = await api<Project[]>("/projects");
  // E2E verification creates a project named Smoke. Keep it in the local database
  // for diagnostics, but do not show it as if it were a creator's work.
  const projects = allProjects.filter(project => project.name !== "Smoke");
  if (!projects.some(project => project.id === projectId)) projectId = projects[0]?.id ?? "";
  document.querySelector("#projects")!.innerHTML = projects.map(project => `<button class="project-item ${project.id === projectId ? "active" : ""}" data-project="${project.id}">${escapeHtml(project.name)}</button>`).join("") || `<span class="muted" style="padding:0 10px">还没有项目</span>`;
  document.querySelectorAll<HTMLButtonElement>("[data-project]").forEach(button => button.onclick = () => { projectId = button.dataset.project!; refresh().catch(friendlyError); });
  if (!projectId) { renderEmpty(allProjects.length > projects.length); return; }
  const project = projects.find(item => item.id === projectId)!;
  const [assets, jobs, connections] = await Promise.all([api<Asset[]>(`/projects/${projectId}/assets`), api<Job[]>(`/generation-jobs?project_id=${projectId}`), api<Connection[]>("/provider-connections")]);
  const groups = await Promise.all(assets.map(async asset => ({ asset, versions:await api<AssetVersion[]>(`/assets/${asset.id}/versions`) })));
  renderWorkspace(project, jobs, groups, connections);
  await refreshStudio(document.querySelector<HTMLElement>("#studio")!, projectId, show, refresh);
}

function renderEmpty(hasHiddenSample = false) {
  page.innerHTML = `<div class="topbar"><div><p class="eyebrow">Moonveil</p><h1>开始你的下一支影片</h1></div></div><section class="empty"><div class="empty-icon">✦</div><h1>把灵感变成镜头</h1><p>建立一个项目，写下画面描述，再逐步生成图片、视频与旁白。所有内容都保存在你的本地电脑上。</p>${hasHiddenSample ? `<p class="muted" style="font-size:13px">已隐藏本地自检示例，不会影响你的新项目。</p>` : ""}<button id="empty-new" class="primary">新建第一个项目</button></section>`;
  document.querySelector<HTMLButtonElement>("#empty-new")!.onclick = () => openProjectDialog();
}

function renderWorkspace(project: Project, jobs: Job[], groups: Array<{asset:Asset; versions:AssetVersion[]}>, connections: Connection[]) {
  const visualVersions = groups.flatMap(group => group.versions.filter(version => version.mime_type.startsWith("image/") || version.mime_type.startsWith("video/")));
  const audioVersions = groups.flatMap(group => group.versions.filter(version => version.mime_type.startsWith("audio/")));
  const active = jobs.filter(job => !["succeeded", "failed", "cancelled", "completed"].includes(job.status));
  page.innerHTML = `<div class="topbar"><div><p class="eyebrow">项目工作台</p><h1>${escapeHtml(project.name)}</h1></div><div><button id="refresh" class="quiet small">↻ 刷新</button><button id="backup" class="small">备份项目</button></div></div>
  <section class="hero"><div class="hero-content"><p class="eyebrow" style="color:#d8d5ff">从灵感到成片</p><h1>今天想创作什么画面？</h1><p class="muted">输入画面描述，先生成关键帧；满意后再让它动起来，并配上旁白。</p><div class="hero-actions"><button class="primary" data-jump="image">生成一张图</button><button data-jump="director">让导演助手规划</button></div></div></section>
  <div class="stats"><div class="stat"><span>素材</span><b>${groups.length}</b></div><div class="stat"><span>已完成生成</span><b>${jobs.filter(job => job.status === "succeeded").length}</b></div><div class="stat"><span>进行中</span><b>${active.length}</b></div></div>
  <div class="grid"><section class="card compose" id="create"><h2>开始创作</h2><p class="muted">选择一种方式，为项目添加新的内容。</p><div class="tabs"><button class="tab active" data-tab="image">生成图片</button><button class="tab" data-tab="video">生成视频</button><button class="tab" data-tab="audio">旁白配音</button><button class="tab" data-tab="upload">导入素材</button></div>
    <div class="panel active" data-panel="image"><form id="image-form"><label>画面描述<textarea name="prompt" required placeholder="例如：雨后的上海弄堂，电影感逆光，35mm 胶片质感"></textarea></label><button class="primary">生成关键帧</button></form><p class="hint">先用一张图片确定构图和风格，再将它转成视频。</p></div>
    <div class="panel" data-panel="video"><form id="video-form"><label>选择起始画面<select name="start_frame_asset_version_id" required><option value="">${visualVersions.length ? "选择项目中的图片或视频" : "先生成或导入图片"}</option>${visualVersions.map(version => `<option value="${version.id}">素材 ${version.version_number} · ${version.mime_type.startsWith("image/") ? "图片" : "视频"}</option>`).join("")}</select></label><label>动态描述<input name="prompt" required value="镜头缓慢推进，人物自然呼吸"></label><label>时长<select name="duration"><option value="1">1 秒</option><option value="5" selected>5 秒</option><option value="10">10 秒</option><option value="30">30 秒</option></select></label><button class="primary">生成视频</button></form><p class="hint">请先选择一张关键帧。视频生成会作为新的版本保存，不会覆盖原图。</p></div>
    <div class="panel" data-panel="audio"><form id="tts-form"><label>旁白文字<textarea name="prompt" required placeholder="在这里写下要配音的台词……"></textarea></label><button class="primary">生成旁白</button></form></div>
    <div class="panel" data-panel="upload"><form id="upload-form"><label>选择图片文件<input name="file" type="file" accept="image/png,image/jpeg,image/webp" required></label><button class="primary">导入到素材库</button></form></div>
  </section><section class="card activity"><div class="job-top"><h2>项目动态</h2><span class="muted">${jobs.length} 个任务</span></div><div id="jobs">${jobs.slice(0,6).map(job => `<div class="job"><div class="job-top"><strong>${jobName(job)}</strong>${status(job)}</div><div class="job-meta">${job.progress}% 完成${job.error_message ? ` · ${escapeHtml(job.error_message)}` : ""}</div><div class="progress"><i style="width:${job.progress}%"></i></div><div style="margin-top:9px">${active.includes(job) ? `<button class="small danger" data-cancel="${job.id}">取消</button>` : ""}${job.status === "failed" ? `<button class="small" data-retry="${job.id}">重新尝试</button>` : ""}</div></div>`).join("") || `<p class="muted" style="padding:25px 0">还没有生成任务。可以从左边的创作面板开始。</p>`}</div></section>
  <section class="card assets-card"><div class="job-top"><div><h2>素材库</h2><p class="muted">图片、视频和音频都集中保存在这里。</p></div><span class="muted">${groups.length} 项</span></div><div class="asset-grid">${groups.map(({asset,versions}) => { const version=versions.at(-1); const preview = version?.mime_type.startsWith("image/") ? `<img src="${mediaUrl(version.storage_uri)}" alt="${escapeHtml(asset.name)}">` : version?.mime_type.startsWith("video/") ? `<video muted src="${mediaUrl(version.storage_uri)}"></video>` : version?.mime_type.startsWith("audio/") ? "♫" : "素材"; return `<article class="asset"><div class="asset-preview">${preview}</div><div class="asset-info"><div class="asset-name">${escapeHtml(asset.name)}</div><div class="asset-type">${version?.mime_type.startsWith("image/") ? "图片" : version?.mime_type.startsWith("video/") ? "视频" : version?.mime_type.startsWith("audio/") ? "音频" : "素材"}${versions.length > 1 ? ` · ${versions.length} 个版本` : ""}</div>${version?.mime_type.startsWith("audio/") ? `<audio controls style="width:100%;margin-top:7px" src="${mediaUrl(version.storage_uri)}"></audio>` : ""}</div></article>`; }).join("") || `<div class="muted">素材会在生成或导入后出现在这里。</div>`}</div></section>
  <section class="card studio-card"><div id="studio"></div></section>
  <section class="settings"><details><summary>模型设置（高级）</summary><p class="muted">连接密钥只会提交到本地服务端保存，页面不会再次显示它。未连接时可继续使用内置测试模型。</p><div id="connections">${connections.map(connection => `<div class="job"><strong>${escapeHtml(connection.name)}</strong><span class="muted"> · ${escapeHtml(connection.status)}</span><form data-credential="${connection.id}" class="form-row" style="margin-top:10px"><label>API 密钥<input name="secret" type="password" autocomplete="off" required placeholder="粘贴你的密钥"></label><button class="small">保存密钥</button></form></div>`).join("") || `<p class="muted">尚未添加模型提供方。</p>`}</div><form id="connection-form" class="form-row"><label>服务商<select name="provider_id" id="provider-select"><option value="">加载中…</option></select></label><label>连接名称<input name="name" required placeholder="例如：我的 Ark"></label><label>服务地址<input name="base_url" type="url" required placeholder="https://ark.cn-beijing.volces.com/api/v3"></label><button class="small">添加连接</button></form></details></section></div>`;
  document.querySelectorAll<HTMLButtonElement>("[data-jump]").forEach(button => button.onclick = () => document.querySelector(`[data-tab="${button.dataset.jump}"]`)?.dispatchEvent(new Event("click")));
  document.querySelectorAll<HTMLButtonElement>("[data-tab]").forEach(button => button.onclick = () => { document.querySelectorAll(".tab").forEach(item => item.classList.remove("active")); document.querySelectorAll(".panel").forEach(item => item.classList.remove("active")); button.classList.add("active"); document.querySelector(`[data-panel="${button.dataset.tab}"]`)?.classList.add("active"); });
  bind("#image-form", async form => { await createJob("text_to_image", { prompt:values(form).prompt }); form.reset(); show("已提交图片生成任务。"); await refresh(); });
  bind("#video-form", async form => { const data=values(form); await createJob("image_to_video", { prompt:data.prompt, start_frame_asset_version_id:data.start_frame_asset_version_id, duration:Number(data.duration) }); show("已提交视频生成任务。"); await refresh(); });
  bind("#tts-form", async form => { await createJob("tts", { prompt:values(form).prompt }); form.reset(); show("已提交旁白生成任务。"); await refresh(); });
  bind("#upload-form", async form => { const file = new FormData(form).get("file"); if (!(file instanceof File)) throw new Error("请选择一张图片。"); const body=new FormData(); body.set("file",file); await api(`/projects/${projectId}/assets/upload`,{method:"POST",body}); form.reset(); show("素材已导入。"); await refresh(); });
  document.querySelectorAll<HTMLButtonElement>("[data-cancel]").forEach(button => button.onclick = async () => { await api(`/generation-jobs/${button.dataset.cancel}/cancel`, {method:"POST"}); show("任务已取消。"); await refresh(); });
  document.querySelectorAll<HTMLButtonElement>("[data-retry]").forEach(button => button.onclick = async () => { await api(`/generation-jobs/${button.dataset.retry}/retry`, {method:"POST"}); show("已重新提交任务。"); await refresh(); });
  document.querySelector<HTMLButtonElement>("#refresh")!.onclick = () => refresh().then(() => show("已刷新项目状态。")).catch(friendlyError);
  document.querySelector<HTMLButtonElement>("#backup")!.onclick = () => downloadBackup().catch(friendlyError);
  bind("#connection-form", async form => { const data=values(form); await api("/provider-connections", {method:"POST",body:JSON.stringify({provider_definition_id:data.provider_id,name:data.name,base_url:data.base_url,configuration:{}})}); form.reset(); show("连接已创建，请保存 API 密钥。"); await refresh(); });
  document.querySelectorAll<HTMLFormElement>("[data-credential]").forEach(form => form.onsubmit = async event => { event.preventDefault(); await api(`/provider-connections/${form.dataset.credential}/credential`,{method:"POST",body:JSON.stringify({secret:values(form).secret})}); form.reset(); show("API 密钥已保存。"); await refresh(); });
  loadProviders().catch(friendlyError);
}

async function loadProviders() { const select=document.querySelector<HTMLSelectElement>("#provider-select"); if (!select) return; const providers=await api<Provider[]>("/providers"); select.innerHTML=providers.map(provider => `<option value="${provider.id}">${escapeHtml(provider.display_name)}</option>`).join(""); }
async function openProjectDialog() { const name = window.prompt("给这个项目起个名字", "我的新影片"); if (!name?.trim()) return; const project=await api<Project>("/projects",{method:"POST",body:JSON.stringify({name:name.trim(),description:""})}); projectId=project.id; show("项目已创建。现在可以开始创作了。"); await refresh(); }
async function downloadBackup() { const response=await fetch(`${apiBaseUrl}/projects/${projectId}/backup`); if (!response.ok) throw new Error("备份未能生成。"); const link=document.createElement("a"); link.href=URL.createObjectURL(await response.blob()); link.download="moonveil-project-backup.zip"; link.click(); URL.revokeObjectURL(link.href); show("备份文件已开始下载。"); }
document.querySelector<HTMLButtonElement>("#new-project")!.onclick = () => openProjectDialog().catch(friendlyError);
refresh().catch(friendlyError);
