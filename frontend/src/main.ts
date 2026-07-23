import { api, apiBaseUrl, type Job, type Project } from "./api/client";
import type { components } from "./api/generated";
import { refreshStudio } from "./studio";

type Asset = components["schemas"]["AssetRead"];
type AssetVersion = components["schemas"]["AssetVersionRead"];
type Model = components["schemas"]["ModelRead"];
type CanvasDocument = { id:string; name:string; document: CanvasData; revision:number };
type CanvasNode = { id:string; type:string; label?:string; entity_id?:string; position?:{x:number;y:number} };
type CanvasData = { nodes:CanvasNode[]; edges:Array<{source:string;target:string;semantic_type:string}>; viewport?:{x:number;y:number;zoom:number} };

const app = document.querySelector<HTMLDivElement>("#app")!;
let projectId = "";
let activeCanvas: CanvasDocument | undefined;
let selectedNodeIds: string[] = [];
let saveTimer: number | undefined;
let undoStack: CanvasData[] = [];
let redoStack: CanvasData[] = [];

app.innerHTML = `
<style>
  :root { font-family: system-ui, sans-serif; color:#e5e7eb; background:#111827; }
  body { max-width:1100px; margin:auto; padding:24px; } section { background:#1f2937; padding:16px; margin:12px 0; border-radius:8px; }
  form { display:flex; flex-wrap:wrap; gap:8px; margin:8px 0; } input, select, button { padding:8px; border-radius:5px; border:1px solid #4b5563; }
  button { background:#38bdf8; color:#082f49; font-weight:700; cursor:pointer; } .warn { background:#fbbf24; } .muted { color:#9ca3af; }
  pre { overflow:auto; background:#0b1220; padding:10px; } .asset { border-top:1px solid #374151; padding:10px 0; } img, video { max-width:220px; max-height:140px; display:block; margin-top:6px; } #canvas-viewport{height:360px;overflow:hidden;position:relative;background:#0b1220 radial-gradient(#334155 1px,transparent 1px);background-size:18px 18px;border:1px solid #475569}#canvas-world{position:absolute;inset:0;transform-origin:0 0}.canvas-node{position:absolute;min-width:110px;padding:8px;border:1px solid #38bdf8;border-radius:6px;background:#172554;cursor:grab;user-select:none}.canvas-node.selected{outline:3px solid #fbbf24}
</style>
<h1>Moonveil Core internal verification UI</h1><p class="muted">All state is read from the API. Fake Provider never contacts a real model.</p>
<section><h2>Provider settings</h2><p class="muted">Credentials are submitted once to the server-side secret store and are never displayed or saved in this page.</p><form id="connection-form"><input name="provider_id" placeholder="Provider definition id" required><input name="name" placeholder="Connection name" required><input name="base_url" type="url" placeholder="https://provider.example" required><button>Create connection</button></form><div id="connections"></div></section>
<section><h2>Projects</h2><form id="project-form"><input name="name" placeholder="Project name" required><button>Create project</button></form><div id="projects"></div></section>
<section id="tools" hidden><h2>Project work</h2><p id="selected"></p>
  <form id="character-form"><input name="name" placeholder="Character" required><button>Create character + default look</button></form>
  <form id="scene-form"><input name="name" placeholder="Scene" required><button>Create scene</button></form>
  <form id="prop-form"><input name="name" placeholder="Prop" required><button>Create prop</button></form>
  <form id="shot-form"><input name="title" placeholder="Shot title" required><input name="sequence" type="number" min="1" value="1" required><button>Create shot</button></form>
  <form id="upload-form"><input name="file" type="file" accept="image/png,image/jpeg,image/webp" required><button>Upload image</button></form>
  <form id="image-form"><input name="prompt" placeholder="Image prompt" required><button>Create Fake text_to_image</button></form>
  <form id="video-form"><select id="start-frame" name="start_frame_asset_version_id" required><option value="">Choose start frame</option></select><select name="duration"><option value="1">1 sec</option><option value="5" selected>5 sec</option><option value="10">10 sec</option><option value="30">30 sec</option></select><input name="prompt" value="animate this frame"><button>Create Fake image_to_video</button></form>
  <form id="tts-form"><input name="prompt" placeholder="Narration text" required><button>Create Fake TTS</button></form>
  <p><button id="backup-download" type="button">Download project backup</button> <label>Restore backup <input id="backup-import" type="file" accept="application/zip,.zip"></label></p>
  <div id="assets"></div><div id="costs"></div>
</section>
<section id="canvas-tools" hidden><h2>Creative Canvas</h2><form id="canvas-form"><input name="name" value="Creative board" required><button>Create canvas</button></form><div id="canvas-list"></div><p><button id="add-note">Add note</button> <button id="connect-selected">Connect selected</button> <button id="undo-canvas">Undo</button> <button id="redo-canvas">Redo</button> <button id="export-canvas">Export</button> <label><input id="import-canvas" type="file" accept="application/json">Import</label> <button id="snapshot-canvas">Snapshot</button> <span id="canvas-status" class="muted"></span></p><div id="canvas-viewport"><div id="canvas-world"></div></div></section>
<section id="studio-tools" hidden></section>
<section><h2>Jobs</h2><button id="refresh">Refresh server state</button><div id="jobs"></div></section>
<section><h2>Details / lineage</h2><pre id="details"></pre></section>`;

const details = document.querySelector<HTMLPreElement>("#details")!;
const show = (value: unknown) => { details.textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2); };
const values = (form: HTMLFormElement) => Object.fromEntries(new FormData(form).entries());
const escapeHtml = (value: string) => value.replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]!));
const mediaUrl = (uri: string) => `${apiBaseUrl}/media/${uri.replace("local://", "")}`;

function bind(selector: string, submit: (form: HTMLFormElement) => Promise<void>) {
  document.querySelector<HTMLFormElement>(selector)!.addEventListener("submit", event => {
    event.preventDefault(); submit(event.currentTarget as HTMLFormElement).catch(error => show(String(error)));
  });
}

async function job(capability: "text_to_image" | "image_to_video" | "tts", payload: Record<string, unknown>) {
  const models = await api<Model[]>(`/models?capability=${capability}`);
  return api<Job>("/generation-jobs", { method: "POST", body: JSON.stringify({ project_id: projectId, model_id: models[0].id, capability, idempotency_key: crypto.randomUUID(), ...payload }) });
}

async function refresh() {
  const connections = await api<Array<{id:string; name:string; provider_definition_id:string; status:string; base_url:string}>>("/provider-connections");
  document.querySelector("#connections")!.innerHTML = connections.map(connection => `<div class="asset"><strong>${escapeHtml(connection.name)}</strong> · ${escapeHtml(connection.provider_definition_id)} · ${escapeHtml(connection.status)}<form data-credential="${connection.id}"><input name="secret" type="password" autocomplete="off" placeholder="API credential" required><button>Store credential</button></form></div>`).join("") || "<p class='muted'>No provider connections.</p>";
  document.querySelectorAll<HTMLFormElement>("[data-credential]").forEach(form => { form.onsubmit = async event => { event.preventDefault(); const secret = String(values(form).secret); await api(`/provider-connections/${form.dataset.credential}/credential`, {method:"POST",body:JSON.stringify({secret})}); form.reset(); await refresh(); }; });
  const projects = await api<Project[]>("/projects");
  document.querySelector("#projects")!.innerHTML = projects.map(project => `<button data-project="${project.id}">${escapeHtml(project.name)}</button>`).join(" ") || "<p class='muted'>No projects yet.</p>";
  document.querySelectorAll<HTMLButtonElement>("[data-project]").forEach(button => { button.onclick = () => selectProject(button.dataset.project!); });
  const jobs = await api<Job[]>(projectId ? `/generation-jobs?project_id=${projectId}` : "/generation-jobs");
  document.querySelector("#jobs")!.innerHTML = jobs.map(item => `<div class="asset"><strong>${item.capability}</strong> · ${item.status} · ${item.progress}%
    ${["draft", "queued", "submitting", "submitted", "running"].includes(item.status) ? `<button class="warn" data-cancel="${item.id}">Cancel</button>` : ""}
    ${item.status === "failed" ? `<button data-retry="${item.id}">Retry</button>` : ""}<pre>${escapeHtml(JSON.stringify(item, null, 2))}</pre></div>`).join("") || "<p class='muted'>No jobs.</p>";
  document.querySelectorAll<HTMLButtonElement>("[data-cancel]").forEach(button => { button.onclick = async () => { show(await api(`/generation-jobs/${button.dataset.cancel}/cancel`, { method:"POST" })); await refresh(); }; });
  document.querySelectorAll<HTMLButtonElement>("[data-retry]").forEach(button => { button.onclick = async () => { show(await api(`/generation-jobs/${button.dataset.retry}/retry`, { method:"POST" })); await refresh(); }; });
  if (!projectId) return;
  await refreshCanvases();
  const studio = document.querySelector<HTMLElement>("#studio-tools")!;
  studio.hidden = false;
  await refreshStudio(studio, projectId, show, refresh);
  const assets = await api<Asset[]>(`/projects/${projectId}/assets`);
  const groups = await Promise.all(assets.map(async asset => ({ asset, versions: await api<AssetVersion[]>(`/assets/${asset.id}/versions`) })));
  const images = groups.flatMap(group => group.versions.filter(version => version.mime_type.startsWith("image/")));
  document.querySelector<HTMLSelectElement>("#start-frame")!.innerHTML = `<option value="">Choose start frame</option>${images.map(version => `<option value="${version.id}">v${version.version_number}: ${version.id}</option>`).join("")}`;
  document.querySelector("#assets")!.innerHTML = `<h3>Assets / versions</h3>${groups.map(({asset, versions}) => `<div class="asset"><strong>${escapeHtml(asset.name)}</strong> · ${asset.asset_type}${versions.map(version => `<div>v${version.version_number} · ${version.mime_type} · <button data-lineage="${version.id}">Lineage</button> <button data-canvas-asset="${version.id}" data-canvas-type="${version.mime_type.startsWith("image/") ? "ImageNode" : version.mime_type.startsWith("video/") ? "VideoNode" : "AudioNode"}">Add to Canvas</button>${version.mime_type.startsWith("image/") ? `<img src="${mediaUrl(version.storage_uri)}" alt="Generated or uploaded asset">` : ""}${version.mime_type.startsWith("video/") ? `<video controls src="${mediaUrl(version.storage_uri)}"></video>` : ""}</div>`).join("")}</div>`).join("") || "<p class='muted'>No assets.</p>"}`;
  const audioPreviews = groups.flatMap(group => group.versions.filter(version => version.mime_type.startsWith("audio/")).map(version => `<div class="asset"><strong>Audio preview</strong><audio controls src="${mediaUrl(version.storage_uri)}"></audio></div>`));
  if (audioPreviews.length) document.querySelector("#assets")!.insertAdjacentHTML("beforeend", audioPreviews.join(""));
  document.querySelectorAll<HTMLButtonElement>("[data-lineage]").forEach(button => { button.onclick = async () => show(await api(`/asset-versions/${button.dataset.lineage}/relations`)); });
  document.querySelectorAll<HTMLButtonElement>("[data-canvas-asset]").forEach(button => { button.onclick = () => { if (!activeCanvas) return show("Create or select a Canvas first."); pushHistory(JSON.stringify(activeCanvas.document)); activeCanvas.document.nodes.push({id:crypto.randomUUID(),type:button.dataset.canvasType!,entity_id:button.dataset.canvasAsset,label:`Asset ${button.dataset.canvasAsset!.slice(0, 8)}`,position:{x:120,y:120}}); renderCanvas(); scheduleCanvasSave(); }; });
  const costs = await api(`/projects/${projectId}/costs`);
  document.querySelector("#costs")!.innerHTML = `<h3>Costs</h3><pre>${escapeHtml(JSON.stringify(costs, null, 2))}</pre>`;
}

async function selectProject(id: string) { projectId = id; document.querySelector<HTMLElement>("#tools")!.hidden = false; document.querySelector("#selected")!.textContent = `Current project: ${id}`; await refresh(); }

async function refreshCanvases() {
  if (!projectId) return;
  document.querySelector<HTMLElement>("#canvas-tools")!.hidden = false;
  const canvases = await api<CanvasDocument[]>(`/projects/${projectId}/canvases`);
  document.querySelector("#canvas-list")!.innerHTML = canvases.map(canvas => `<button data-canvas="${canvas.id}">${escapeHtml(canvas.name)}</button>`).join("") || "<span class='muted'>No canvas yet.</span>";
  document.querySelectorAll<HTMLButtonElement>("[data-canvas]").forEach(button => { button.onclick = async () => { activeCanvas = await api<CanvasDocument>(`/canvases/${button.dataset.canvas}`); selectedNodeIds=[]; undoStack=[]; redoStack=[]; renderCanvas(); }; });
}
function renderCanvas() {
  const world = document.querySelector<HTMLElement>("#canvas-world")!;
  if (!activeCanvas) { world.innerHTML=""; return; }
  const viewport = activeCanvas.document.viewport ?? {x:0,y:0,zoom:1};
  world.style.transform=`translate(${viewport.x}px,${viewport.y}px) scale(${viewport.zoom})`;
  world.innerHTML=activeCanvas.document.nodes.map(node => `<div class="canvas-node ${selectedNodeIds.includes(node.id)?"selected":""}" data-node="${node.id}" style="left:${node.position?.x ?? 40}px;top:${node.position?.y ?? 40}px">${escapeHtml(node.label ?? node.type)}</div>`).join("");
  document.querySelectorAll<HTMLElement>("[data-node]").forEach(element => { element.onclick = event => { event.stopPropagation(); selectedNodeIds = event.shiftKey ? [...new Set([...selectedNodeIds, element.dataset.node!])] : [element.dataset.node!]; renderCanvas(); }; element.onpointerdown = event => { event.stopPropagation(); if (!activeCanvas) return; const node = activeCanvas.document.nodes.find(item => item.id === element.dataset.node)!; const before = JSON.stringify(activeCanvas.document); const start = { x:event.clientX, y:event.clientY, position:node.position ?? {x:40,y:40} }; element.setPointerCapture(event.pointerId); element.onpointermove = move => { node.position = {x:start.position.x + move.clientX-start.x, y:start.position.y + move.clientY-start.y}; renderCanvas(); }; element.onpointerup = () => { pushHistory(before); scheduleCanvasSave(); }; }; });
  document.querySelector("#canvas-status")!.textContent=`${activeCanvas.name} · rev ${activeCanvas.revision} · ${selectedNodeIds.length} selected`;
}
function scheduleCanvasSave() { window.clearTimeout(saveTimer); saveTimer=window.setTimeout(() => saveCanvas().catch(error => show(String(error))), 600); }
async function saveCanvas() { if (!activeCanvas) return; activeCanvas=await api<CanvasDocument>(`/canvases/${activeCanvas.id}`,{method:"PUT",body:JSON.stringify({document:activeCanvas.document,expected_revision:activeCanvas.revision})}); renderCanvas(); }
function copyDocument(document: CanvasData) { return JSON.parse(JSON.stringify(document)) as CanvasData; }
function pushHistory(before: string) { undoStack.push(JSON.parse(before) as CanvasData); redoStack=[]; }

bind("#project-form", async form => { const project = await api<Project>("/projects", {method:"POST", body:JSON.stringify({name:values(form).name, description:""})}); form.reset(); await selectProject(project.id); });
bind("#canvas-form", async form => { activeCanvas=await api<CanvasDocument>(`/projects/${projectId}/canvases`,{method:"POST",body:JSON.stringify({name:values(form).name})}); await refreshCanvases(); renderCanvas(); });
bind("#connection-form", async form => { const data = values(form); show(await api("/provider-connections", {method:"POST", body:JSON.stringify({provider_definition_id:data.provider_id,name:data.name,base_url:data.base_url,configuration:{}})})); form.reset(); await refresh(); });
bind("#character-form", async form => { const character = await api<components["schemas"]["CharacterRead"]>(`/projects/${projectId}/characters`, {method:"POST",body:JSON.stringify({name:values(form).name})}); show(await api(`/characters/${character.id}/looks`, {method:"POST",body:JSON.stringify({name:"Default",is_default:true})})); });
bind("#scene-form", async form => { show(await api(`/projects/${projectId}/scenes`, {method:"POST",body:JSON.stringify({name:values(form).name})})); });
bind("#prop-form", async form => { show(await api(`/projects/${projectId}/props`, {method:"POST",body:JSON.stringify({name:values(form).name})})); });
bind("#shot-form", async form => { const data=values(form); show(await api(`/projects/${projectId}/shots`, {method:"POST",body:JSON.stringify({title:data.title,sequence_number:Number(data.sequence)})})); });
bind("#upload-form", async form => { const file = new FormData(form).get("file"); if (!(file instanceof File)) throw new Error("Choose an image file."); const body=new FormData(); body.set("file",file); show(await api(`/projects/${projectId}/assets/upload`, {method:"POST",body})); form.reset(); await refresh(); });
bind("#image-form", async form => { show(await job("text_to_image", {prompt:values(form).prompt})); await refresh(); });
bind("#video-form", async form => { const data=values(form); show(await job("image_to_video", {prompt:data.prompt,start_frame_asset_version_id:data.start_frame_asset_version_id,duration:Number(data.duration)})); await refresh(); });
bind("#tts-form", async form => { show(await job("tts", {prompt:values(form).prompt})); await refresh(); });
document.querySelector<HTMLButtonElement>("#backup-download")!.onclick = async () => { if (!projectId) return; const response = await fetch(`${apiBaseUrl}/projects/${projectId}/backup`); if (!response.ok) throw new Error(`${response.status}: ${await response.text()}`); const link = document.createElement("a"); link.href = URL.createObjectURL(await response.blob()); link.download = `moonveil-${projectId.slice(0, 8)}.zip`; link.click(); URL.revokeObjectURL(link.href); };
document.querySelector<HTMLInputElement>("#backup-import")!.onchange = async event => { const file = (event.target as HTMLInputElement).files?.[0]; if (!file) return; const body = new FormData(); body.set("file", file); const response = await fetch(`${apiBaseUrl}/backups/import`, { method: "POST", body }); if (!response.ok) throw new Error(`${response.status}: ${await response.text()}`); await selectProject((await response.json() as Project).id); };
document.querySelector<HTMLButtonElement>("#refresh")!.onclick = () => refresh().catch(error => show(String(error)));
document.querySelector<HTMLButtonElement>("#add-note")!.onclick=()=>{if(!activeCanvas)return;pushHistory(JSON.stringify(activeCanvas.document));activeCanvas.document.nodes.push({id:crypto.randomUUID(),type:"NoteNode",label:"Note",position:{x:80+activeCanvas.document.nodes.length*18,y:80+activeCanvas.document.nodes.length*18}});renderCanvas();scheduleCanvasSave();};
document.querySelector<HTMLButtonElement>("#connect-selected")!.onclick=()=>{if(!activeCanvas||selectedNodeIds.length!==2)return show("Select two nodes first.");pushHistory(JSON.stringify(activeCanvas.document));activeCanvas.document.edges.push({source:selectedNodeIds[0],target:selectedNodeIds[1],semantic_type:"derived_from"});selectedNodeIds=[];renderCanvas();scheduleCanvasSave();};
document.querySelector<HTMLButtonElement>("#undo-canvas")!.onclick=()=>{if(!activeCanvas||!undoStack.length)return;redoStack.push(copyDocument(activeCanvas.document));activeCanvas.document=undoStack.pop()!;renderCanvas();scheduleCanvasSave();};
document.querySelector<HTMLButtonElement>("#redo-canvas")!.onclick=()=>{if(!activeCanvas||!redoStack.length)return;undoStack.push(copyDocument(activeCanvas.document));activeCanvas.document=redoStack.pop()!;renderCanvas();scheduleCanvasSave();};
document.querySelector<HTMLButtonElement>("#export-canvas")!.onclick=()=>{if(!activeCanvas)return;const blob=new Blob([JSON.stringify(activeCanvas.document,null,2)],{type:"application/json"});const link=document.createElement("a");link.href=URL.createObjectURL(blob);link.download=`${activeCanvas.name}.moonveil-canvas.json`;link.click();URL.revokeObjectURL(link.href);};
document.querySelector<HTMLInputElement>("#import-canvas")!.onchange=async event=>{const file=(event.target as HTMLInputElement).files?.[0];if(!activeCanvas||!file)return;try{const imported=JSON.parse(await file.text()) as CanvasData;pushHistory(JSON.stringify(activeCanvas.document));activeCanvas.document=imported;renderCanvas();scheduleCanvasSave();}catch{show("Invalid Canvas JSON.");}};
document.querySelector<HTMLButtonElement>("#snapshot-canvas")!.onclick=async()=>{if(activeCanvas)show(await api(`/canvases/${activeCanvas.id}/snapshots`,{method:"POST",body:JSON.stringify({label:"Manual snapshot"})}));};
document.querySelector<HTMLElement>("#canvas-viewport")!.onwheel=event=>{if(!activeCanvas)return;event.preventDefault();const view=activeCanvas.document.viewport??{x:0,y:0,zoom:1};view.zoom=Math.max(.25,Math.min(2,view.zoom+(event.deltaY>0?-.1:.1)));activeCanvas.document.viewport=view;renderCanvas();scheduleCanvasSave();};
document.querySelector<HTMLElement>("#canvas-viewport")!.onpointerdown=event=>{if(!activeCanvas || (event.target as HTMLElement).dataset.node) return;const before=JSON.stringify(activeCanvas.document);const view=activeCanvas.document.viewport??{x:0,y:0,zoom:1};const start={x:event.clientX,y:event.clientY,view:{...view}};const viewport=event.currentTarget as HTMLElement;viewport.setPointerCapture(event.pointerId);viewport.onpointermove=move=>{view.x=start.view.x+move.clientX-start.x;view.y=start.view.y+move.clientY-start.y;activeCanvas!.document.viewport=view;renderCanvas();};viewport.onpointerup=()=>{viewport.onpointermove=null;pushHistory(before);scheduleCanvasSave();};};
refresh().catch(error => show(String(error)));
