import { api } from "./api/client";
import type { components } from "./api/generated";

type Asset = components["schemas"]["AssetRead"];
type AssetVersion = components["schemas"]["AssetVersionRead"];
type ContinuityReport = components["schemas"]["ContinuityReportRead"];
type ExportJob = components["schemas"]["ExportJobRead"];
type Shot = components["schemas"]["ShotRead"];
type Timeline = components["schemas"]["TimelineRead"];
type TimelineTrack = components["schemas"]["TimelineTrackRead"];
type TimelineClip = components["schemas"]["TimelineClipRead"];

const escapeHtml = (value: string) => value.replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]!));
const formValues = (form: HTMLFormElement) => Object.fromEntries(new FormData(form).entries());

export async function refreshStudio(root: HTMLElement, projectId: string, show: (value: unknown) => void, onChanged: () => Promise<void>) {
  const [assets, shots, exports, reports] = await Promise.all([
    api<Asset[]>(`/projects/${projectId}/assets`),
    api<Shot[]>(`/projects/${projectId}/shots`),
    api<ExportJob[]>(`/projects/${projectId}/exports`),
    api<ContinuityReport[]>(`/projects/${projectId}/continuity-reports`),
  ]);
  const versionGroups = await Promise.all(assets.map(async asset => ({ asset, versions: await api<AssetVersion[]>(`/assets/${asset.id}/versions`) })));
  const sourceVersions = versionGroups.flatMap(group => group.versions).filter(version => version.mime_type === "video/mp4" || version.mime_type.startsWith("image/"));
  let timeline: Timeline | undefined;
  try { timeline = await api<Timeline>(`/projects/${projectId}/timeline`); } catch { /* An empty project has no timeline yet. */ }
  if (!timeline) {
    root.innerHTML = `<h2>Timeline & continuity</h2><p class="muted">Create a non-destructive timeline when this project is ready for an edit.</p><form id="timeline-create"><input name="name" value="Main timeline" required><button>Create timeline</button></form>${continuityMarkup(shots, reports)}`;
    bindContinuity(root, show, onChanged);
    root.querySelector<HTMLFormElement>("#timeline-create")!.onsubmit = async event => {
      event.preventDefault();
      const form = event.currentTarget as HTMLFormElement;
      await api(`/projects/${projectId}/timelines`, { method: "POST", body: JSON.stringify(formValues(form)) });
      await onChanged();
    };
    return;
  }
  const tracks = await api<TimelineTrack[]>(`/timelines/${timeline.id}/tracks`);
  const clips = await Promise.all(tracks.map(async track => ({ track, clips: await api<TimelineClip[]>(`/timeline-tracks/${track.id}/clips`) })));
  root.innerHTML = `<h2>Timeline & continuity</h2>
    <p class="muted">${escapeHtml(timeline.name)}. Export creates a new video AssetVersion; it never replaces a selected source version.</p>
    <form id="track-create"><select name="kind"><option value="video">Video</option><option value="audio">Audio</option><option value="subtitle">Subtitle</option></select><input name="position" type="number" min="0" value="${tracks.length}"><input name="name" placeholder="Track name"><button>Add track</button></form>
    ${tracks.length ? `<form id="clip-create"><select name="track_id">${tracks.map(track => `<option value="${track.id}">${escapeHtml(track.kind)} ${track.position}</option>`).join("")}</select><select name="asset_version_id">${sourceVersions.map(version => `<option value="${version.id}">${escapeHtml(version.mime_type)} · ${version.id.slice(0, 8)}</option>`).join("") || "<option value=\"\">No image/video asset</option>"}</select><input name="position_seconds" type="number" min="0" value="0" step="0.1"><input name="out_seconds" type="number" min="0.1" value="5" step="0.1" title="Required for still images"><button>Add clip</button></form>` : "<p class=\"muted\">Add a video track before adding clips.</p>"}
    <div>${clips.map(({ track, clips: trackClips }) => `<div class="asset"><strong>${escapeHtml(track.kind)} ${track.position}</strong>${trackClips.map(clip => `<div>at ${clip.position_seconds}s · source ${clip.asset_version_id.slice(0, 8)} · ${clip.in_seconds}s–${clip.out_seconds ?? "source end"}</div>`).join("") || "<div class='muted'>No clips</div>"}</div>`).join("")}</div>
    <p><button id="export-create" ${tracks.length ? "" : "disabled"}>Create and queue MP4 export</button></p>
    <div id="export-status">${exports.map(exportJob => `<div class="asset"><strong>${escapeHtml(exportJob.status)}</strong> · ${exportJob.progress}% ${exportJob.error_message ? `· ${escapeHtml(exportJob.error_message)}` : ""} ${exportJob.output_asset_version_id ? `· output ${exportJob.output_asset_version_id.slice(0, 8)}` : ""}<button data-preflight="${exportJob.id}">Preflight</button></div>`).join("") || "<p class='muted'>No export jobs.</p>"}</div>
    ${continuityMarkup(shots, reports)}`;
  root.querySelector<HTMLFormElement>("#track-create")!.onsubmit = async event => {
    event.preventDefault(); const data = formValues(event.currentTarget as HTMLFormElement);
    await api(`/timelines/${timeline.id}/tracks`, { method: "POST", body: JSON.stringify({ ...data, position: Number(data.position) }) }); await onChanged();
  };
  root.querySelector<HTMLFormElement>("#clip-create")?.addEventListener("submit", async event => {
    event.preventDefault(); const data = formValues(event.currentTarget as HTMLFormElement);
    if (!data.asset_version_id) throw new Error("Create an image or video asset before adding a clip.");
    await api(`/timeline-tracks/${data.track_id}/clips`, { method: "POST", body: JSON.stringify({ asset_version_id: data.asset_version_id, position_seconds: Number(data.position_seconds), in_seconds: 0, out_seconds: Number(data.out_seconds) }) }); await onChanged();
  });
  root.querySelector<HTMLButtonElement>("#export-create")!.onclick = async () => {
    const created = await api<ExportJob>(`/timelines/${timeline.id}/exports`, { method: "POST", body: JSON.stringify({ output_format: "mp4" }) });
    show(await api(`/exports/${created.id}/run`, { method: "POST" })); await onChanged();
  };
  root.querySelectorAll<HTMLButtonElement>("[data-preflight]").forEach(button => { button.onclick = async () => show(await api(`/exports/${button.dataset.preflight}/preflight`)); });
  bindContinuity(root, show, onChanged);
}

function continuityMarkup(shots: Shot[], reports: ContinuityReport[]) {
  return `<h3>Continuity review</h3><form id="continuity-create"><select name="shot_id">${shots.map(shot => `<option value="${shot.id}">${shot.sequence_number}. ${escapeHtml(shot.title)}</option>`).join("") || "<option value=\"\">No shots</option>"}</select><button ${shots.length ? "" : "disabled"}>Create advisory report</button></form>${reports.map(report => `<div class="asset"><strong>${escapeHtml(report.review_status)}</strong> · shot ${report.shot_id.slice(0, 8)} · ${(report.report as { issues?: unknown[] }).issues?.length ?? 0} issue(s) ${report.review_status === "open" ? `<button data-acknowledge="${report.id}">Acknowledge</button>` : ""}<pre>${escapeHtml(JSON.stringify(report.report, null, 2))}</pre></div>`).join("") || "<p class='muted'>No saved continuity reports.</p>"}`;
}

function bindContinuity(root: HTMLElement, show: (value: unknown) => void, onChanged: () => Promise<void>) {
  root.querySelector<HTMLFormElement>("#continuity-create")?.addEventListener("submit", async event => {
    event.preventDefault(); const data = formValues(event.currentTarget as HTMLFormElement);
    if (!data.shot_id) return;
    show(await api(`/shots/${data.shot_id}/continuity-reports`, { method: "POST" })); await onChanged();
  });
  root.querySelectorAll<HTMLButtonElement>("[data-acknowledge]").forEach(button => { button.onclick = async () => { show(await api(`/continuity-reports/${button.dataset.acknowledge}/acknowledge`, { method: "POST" })); await onChanged(); }; });
}
