// Testing UI logic — talks to the FastAPI backend in dev mode (no auth).

const api = () => document.getElementById("apiBase").value.replace(/\/$/, "");
let SESSION_ID = null;
let SENTENCES = {};

// Dev mode: backend bypasses auth, but HTTPBearer still needs a token present-ish.
// In development mode get_current_user returns a dev user regardless, so any header works.
const authHeaders = { "Authorization": "Bearer dev-token" };

function show(id, data) {
  document.getElementById(id).textContent =
    typeof data === "string" ? data : JSON.stringify(data, null, 2);
}

async function apiCall(method, path, body, isForm = false) {
  const opts = { method, headers: { ...authHeaders } };
  if (body && !isForm) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  } else if (body && isForm) {
    opts.body = body; // FormData
  }
  const res = await fetch(api() + path, opts);
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = text; }
  if (!res.ok) throw new Error(typeof json === "object" ? JSON.stringify(json) : json);
  return json;
}

// ---- STEP 1 ----
async function createProfile() {
  try {
    const body = {
      domain: document.getElementById("domain").value,
      user_detail: document.getElementById("userDetail").value,
      language: document.getElementById("language").value,
      age_range: document.getElementById("ageRange").value,
    };
    const out = await apiCall("POST", "/api/v1/profile", body);
    show("profileOut", out);
  } catch (e) { show("profileOut", "ERROR: " + e.message); }
}

// ---- STEP 2 ----
async function generateSentences() {
  try {
    document.getElementById("sentencesOut").innerHTML = "<div class='status'>Calling Bedrock...</div>";
    const out = await apiCall("POST", "/api/v1/assess/sentences", {});
    SESSION_ID = out.session_id;
    document.getElementById("sessionId").textContent = SESSION_ID;
    let html = "";
    out.sentences.forEach(s => {
      SENTENCES[s.difficulty] = s.text;
      html += `<div class="sentence-box"><div class="diff">${s.difficulty}</div><div class="txt">${s.text}</div></div>`;
    });
    document.getElementById("sentencesOut").innerHTML = html;
  } catch (e) {
    document.getElementById("sentencesOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

// ---- TAB SWITCH ----
function switchTab(mode) {
  document.getElementById("tabUpload").classList.toggle("active", mode === "upload");
  document.getElementById("tabLive").classList.toggle("active", mode === "live");
  document.getElementById("uploadMode").style.display = mode === "upload" ? "block" : "none";
  document.getElementById("liveMode").style.display = mode === "live" ? "block" : "none";
}

// ---- STEP 3a: Upload + score ----
async function uploadAndScore() {
  if (!SESSION_ID) { alert("Generate sentences first (Step 2)"); return; }
  const fileInput = document.getElementById("audioFile");
  if (!fileInput.files.length) { alert("Choose an audio file"); return; }
  const diff = document.getElementById("difficulty").value;
  document.getElementById("scoreStatus").textContent = "Uploading + transcribing (this can take 10-30s)...";

  try {
    const fd = new FormData();
    fd.append("file", fileInput.files[0]);
    const out = await apiCall("POST", `/api/v1/assess/transcribe-file/${SESSION_ID}/${diff}`, fd, true);
    renderScores(out, diff);
  } catch (e) {
    document.getElementById("scoreStatus").innerHTML = "<span class='err'>ERROR: " + e.message + "</span>";
  }
}

// ---- STEP 3b: Live recording ----
let mediaRecorder = null, recording = false, audioChunks = [];

async function toggleRecord() {
  if (!SESSION_ID) { alert("Generate sentences first (Step 2)"); return; }
  if (!recording) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks = [];
    mediaRecorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
    mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
    mediaRecorder.onstop = onRecordStop;
    mediaRecorder.start();
    recording = true;
    document.getElementById("recBtn").textContent = "■ Stop Recording";
    document.getElementById("recStatus").textContent = "● recording...";
  } else {
    mediaRecorder.stop();
    mediaRecorder.stream.getTracks().forEach(t => t.stop());
    recording = false;
    document.getElementById("recBtn").textContent = "● Start Recording";
    document.getElementById("recStatus").textContent = "processing...";
  }
}

async function onRecordStop() {
  const diff = document.getElementById("difficulty").value;
  const blob = new Blob(audioChunks, { type: "audio/webm" });
  const file = new File([blob], "recording.webm", { type: "audio/webm" });
  document.getElementById("scoreStatus").textContent = "Uploading recording + transcribing...";
  try {
    const fd = new FormData();
    fd.append("file", file);
    const out = await apiCall("POST", `/api/v1/assess/transcribe-file/${SESSION_ID}/${diff}`, fd, true);
    document.getElementById("recStatus").textContent = "done";
    renderScores(out, diff);
  } catch (e) {
    document.getElementById("scoreStatus").innerHTML = "<span class='err'>ERROR: " + e.message + "</span>";
  }
}

// ---- Render scores ----
function renderScores(out, diff) {
  document.getElementById("scoreStatus").innerHTML =
    `<span class="ok">✓ Scored ${diff}</span> | flags: ${out.session_flags.join(", ") || "none"} | valid: ${out.is_valid}`;

  let tHtml = "";
  if (out.transcript !== undefined && out.transcript !== null) {
    tHtml = `<div class="sentence-box"><div class="diff">EXPECTED</div><div class="txt">${SENTENCES[diff] || ""}</div>
             <div class="diff" style="margin-top:8px;">YOU SAID (transcript)</div><div class="txt">${out.transcript || "(empty)"}</div></div>`;
  }
  document.getElementById("transcriptOut").innerHTML = tHtml;

  const grid = document.getElementById("scoresOut");
  grid.innerHTML = "";
  Object.entries(out.param_scores).forEach(([k, v]) => {
    grid.appendChild(scoreItem(k, v));
  });
}

function scoreItem(name, value) {
  const div = document.createElement("div");
  div.className = "score-item";
  const color = value < 0.4 ? "#f87171" : value < 0.6 ? "#fbbf24" : "#4ade80";
  div.innerHTML = `<div>${name}<div class="bar"><div class="bar-fill" style="width:${value*100}%;background:${color}"></div></div></div>
                   <span class="score-val" style="color:${color}">${value.toFixed(2)}</span>`;
  return div;
}

// ---- STEP 4 ----
async function aggregate() {
  if (!SESSION_ID) { alert("Generate sentences first"); return; }
  document.getElementById("focusOut").innerHTML = "<div class='status'>Aggregating + calling Bedrock...</div>";
  try {
    const out = await apiCall("POST", `/api/v1/assess/aggregate/${SESSION_ID}`, {});
    let fHtml = "<div class='status'>Focus parameters selected:</div>";
    out.focus_parameters.forEach(f => fHtml += `<span class="pill" style="background:#38bdf8;color:#0f172a">${f}</span>`);
    document.getElementById("focusOut").innerHTML = fHtml;
    const grid = document.getElementById("aggScoresOut");
    grid.innerHTML = "";
    Object.entries(out.aggregated_scores).forEach(([k, v]) => grid.appendChild(scoreItem(k, v)));
  } catch (e) {
    document.getElementById("focusOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

// ---- STEP 5 ----
async function getProgression() {
  try { show("progressionOut", await apiCall("GET", "/api/v1/progression")); }
  catch (e) { show("progressionOut", "ERROR: " + e.message); }
}

async function getNextPlan() {
  try { show("progressionOut", await apiCall("GET", "/api/v1/next-plan")); }
  catch (e) { show("progressionOut", "ERROR (agent may not have processed yet): " + e.message); }
}
