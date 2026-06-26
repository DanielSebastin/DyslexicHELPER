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


// ---- STEP 6: Level Agent ----
let LEVEL_ID = null;

async function generateLevel() {
  document.getElementById("lessonsOut").innerHTML = "<div class='status'>Calling Level Agent (Bedrock)...</div>";
  try {
    const out = await apiCall("POST", "/api/v1/training/levels/generate", {});
    LEVEL_ID = out.level_id;
    document.getElementById("levelId").textContent = LEVEL_ID + (out.reused ? " (reused)" : "");
    let html = "<div class='status'>Focus: " +
      out.focus_parameters.map(f => `<span class="pill" style="background:#38bdf8;color:#0f172a">${f}</span>`).join("") +
      "</div><div class='status' style='margin-top:8px;'>Lessons:</div>";
    out.lessons.forEach((l, i) => {
      html += `<div class="sentence-box"><div class="diff">LESSON ${i}</div><div class="txt">${l}</div></div>`;
    });
    document.getElementById("lessonsOut").innerHTML = html;
  } catch (e) {
    document.getElementById("lessonsOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

// ---- STEP 7: Exercises ----
async function generateExercises() {
  if (!LEVEL_ID) { alert("Generate a level first (Step 6)"); return; }
  const idx = document.getElementById("lessonIndex").value;
  document.getElementById("exercisesOut").innerHTML = "<div class='status'>Generating exercises (Bedrock)...</div>";
  try {
    const out = await apiCall("POST", `/api/v1/training/exercises/generate/${LEVEL_ID}/${idx}`, {});
    renderExercises(out);
  } catch (e) {
    document.getElementById("exercisesOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

function renderExercises(out) {
  let html = `<div class='status'>Lesson: <b>${out.lesson_name}</b></div>`;
  out.exercises.forEach((ex, i) => {
    const word = ex.content.target_word || ex.content.expected_response || "";
    html += `
      <div class="sentence-box">
        <div class="diff">${ex.type} · ${ex.difficulty.toUpperCase()} · target: ${ex.target_parameter}</div>
        <div class="status" style="margin:4px 0;">${ex.content.instruction || ""}</div>
        <div class="txt">${word}</div>
        <div class="status" style="font-style:italic;margin-top:4px;">${ex.rationale || ""}</div>
        <div style="margin-top:8px;">
          <input type="file" id="exFile_${ex.exercise_id}" accept="audio/*" style="width:auto;display:inline;">
          <button onclick="evaluateExercise('${ex.exercise_id}')">Evaluate (upload)</button>
          <button class="rec" onclick="recordExercise('${ex.exercise_id}')" id="exRec_${ex.exercise_id}">🎤 Record</button>
        </div>
        <div id="exResult_${ex.exercise_id}" class="status"></div>
      </div>`;
  });
  document.getElementById("exercisesOut").innerHTML = html;
}

async function evaluateExercise(exId) {
  const fileInput = document.getElementById("exFile_" + exId);
  if (!fileInput.files.length) { alert("Choose an audio file for this exercise"); return; }
  document.getElementById("exResult_" + exId).textContent = "Transcribing + scoring...";
  try {
    const fd = new FormData();
    fd.append("file", fileInput.files[0]);
    const out = await apiCall("POST", `/api/v1/training/exercises/evaluate/${exId}`, fd, true);
    renderExResult(exId, out);
  } catch (e) {
    document.getElementById("exResult_" + exId).innerHTML = "<span class='err'>ERROR: " + e.message + "</span>";
  }
}

// Live record for an exercise
let exRecorders = {};
async function recordExercise(exId) {
  const btn = document.getElementById("exRec_" + exId);
  if (!exRecorders[exId] || !exRecorders[exId].recording) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = [];
    const mr = new MediaRecorder(stream, { mimeType: "audio/webm" });
    mr.ondataavailable = e => chunks.push(e.data);
    mr.onstop = async () => {
      const file = new File([new Blob(chunks, { type: "audio/webm" })], "ex.webm", { type: "audio/webm" });
      document.getElementById("exResult_" + exId).textContent = "Transcribing + scoring...";
      try {
        const fd = new FormData();
        fd.append("file", file);
        const out = await apiCall("POST", `/api/v1/training/exercises/evaluate/${exId}`, fd, true);
        renderExResult(exId, out);
      } catch (e) {
        document.getElementById("exResult_" + exId).innerHTML = "<span class='err'>ERROR: " + e.message + "</span>";
      }
    };
    mr.start();
    exRecorders[exId] = { mr, stream, recording: true };
    btn.textContent = "■ Stop";
  } else {
    const r = exRecorders[exId];
    r.mr.stop();
    r.stream.getTracks().forEach(t => t.stop());
    r.recording = false;
    btn.textContent = "🎤 Record";
  }
}

function renderExResult(exId, out) {
  let html = `<span class="ok">✓ scored</span> | you said: "<b>${out.transcript || "(empty)"}</b>" | expected: "${out.expected_text}"<br>`;
  Object.entries(out.focus_param_scores).forEach(([k, v]) => {
    const color = v < 0.4 ? "#f87171" : v < 0.6 ? "#fbbf24" : "#4ade80";
    html += `<span class="pill" style="background:${color};color:#0f172a">${k}: ${v.toFixed(2)}</span>`;
  });
  html += `<br><span class="status">next difficulty: ${JSON.stringify(out.suggested_next_difficulty)}</span>`;
  document.getElementById("exResult_" + exId).innerHTML = html;
}

// ---- STEP 8: Complete lesson / level ----
async function completeLesson() {
  if (!LEVEL_ID) { alert("Generate a level first"); return; }
  const idx = document.getElementById("lessonIndex").value;
  document.getElementById("completeOut").innerHTML = "<div class='status'>Averaging + updating master scores...</div>";
  try {
    const out = await apiCall("POST", `/api/v1/training/lessons/complete/${LEVEL_ID}/${idx}`, {});
    let html = `<div class='ok'>✓ Lesson ${idx} complete. Next lesson: ${out.next_lesson_index}. Level done: ${out.level_completed}</div>`;
    html += "<div class='status'>Lesson averages:</div>";
    Object.entries(out.lesson_averages).forEach(([k, v]) => {
      html += `<span class="pill">${k}: ${v.toFixed(2)}</span>`;
    });
    document.getElementById("completeOut").innerHTML = html;
    const grid = document.getElementById("masterScoresOut");
    grid.innerHTML = "<div class='status' style='grid-column:1/-1;'>Updated master 15 parameters:</div>";
    Object.entries(out.updated_master_scores).forEach(([k, v]) => grid.appendChild(scoreItem(k, v)));
  } catch (e) {
    document.getElementById("completeOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

async function completeLevel() {
  if (!LEVEL_ID) { alert("Generate a level first"); return; }
  try {
    const out = await apiCall("POST", `/api/v1/training/levels/complete/${LEVEL_ID}`, {});
    document.getElementById("completeOut").innerHTML =
      `<div class='ok'>✓ Level complete. Next level: ${out.next_level_id}. Next action: ${out.next_action}</div>`;
    LEVEL_ID = null;
    document.getElementById("levelId").textContent = "none (start new assessment)";
  } catch (e) {
    document.getElementById("completeOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}


// ---- STEP 7B: PDF Material (Textract) ----
let MATERIAL_ID = null;

async function uploadPdf() {
  const fileInput = document.getElementById("pdfFile");
  if (!fileInput.files.length) { alert("Choose a PDF file"); return; }
  document.getElementById("materialOut").innerHTML =
    "<div class='status'>Uploading + running Textract (can take 10-60s)...</div>";
  try {
    const fd = new FormData();
    fd.append("file", fileInput.files[0]);
    const out = await apiCall("POST", "/api/v1/training/materials/upload", fd, true);
    MATERIAL_ID = out.material_id;
    document.getElementById("materialId").textContent = MATERIAL_ID;
    document.getElementById("materialOut").innerHTML =
      `<div class='ok'>✓ ${out.filename} — status: ${out.status}, chunks: ${out.num_chunks}</div>
       <div class='sentence-box'><div class='diff'>EXTRACTED PREVIEW</div><div class='status'>${out.preview}...</div></div>`;
    loadChunks();
  } catch (e) {
    document.getElementById("materialOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

async function loadChunks() {
  if (!MATERIAL_ID) return;
  try {
    const out = await apiCall("GET", `/api/v1/training/materials/${MATERIAL_ID}`);
    let html = "<div class='status'>Chunks (click to generate grounded exercises — needs an active level from Step 6):</div>";
    out.chunks.forEach(c => {
      html += `<div class="sentence-box">
        <div class="diff">CHUNK ${c.index}</div>
        <div class="status">${c.preview}...</div>
        <button onclick="generateFromMaterial(${c.index})">Generate Exercises from this chunk</button>
      </div>`;
    });
    document.getElementById("chunksOut").innerHTML = html;
  } catch (e) {
    document.getElementById("chunksOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}

async function generateFromMaterial(chunkIndex) {
  if (!MATERIAL_ID) { alert("Upload a PDF first"); return; }
  document.getElementById("exercisesOut").innerHTML =
    "<div class='status'>Generating grounded exercises from chunk " + chunkIndex + " (Bedrock)...</div>";
  try {
    const out = await apiCall(
      "POST",
      `/api/v1/training/exercises/generate-from-material/${MATERIAL_ID}/${chunkIndex}`,
      {}
    );
    // Reuse the same exercise renderer from Step 7
    renderExercises(out);
    document.getElementById("exercisesOut").insertAdjacentHTML(
      "afterbegin",
      `<div class='ok'>✓ Exercises grounded in PDF chunk ${chunkIndex} (lesson: ${out.lesson_name})</div>`
    );
  } catch (e) {
    document.getElementById("exercisesOut").innerHTML = "<div class='err'>ERROR: " + e.message + "</div>";
  }
}
