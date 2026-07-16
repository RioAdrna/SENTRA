const root = document.documentElement;
const liveStream = document.querySelector("#liveStream");
const togglePlayback = document.querySelector("#togglePlayback");
const themeToggle = document.querySelector("#themeToggle");
const feedTimestamp = document.querySelector("#feedTimestamp");
const eventList = document.querySelector("#eventList");
const statusRing = document.querySelector("#statusRing");
const statusIcon = document.querySelector("#statusIcon");
const statusText = document.querySelector("#statusText");
const statusDetail = document.querySelector("#statusDetail");

const counters = {
  person: document.querySelector("#personCount"),
  compliance: document.querySelector("#complianceRate"),
  violation: document.querySelector("#violationCount"),
  confidence: document.querySelector("#confidenceScore"),
  hardhat: document.querySelector("#hardhatCount"),
  vest: document.querySelector("#vestCount"),
  mask: document.querySelector("#maskCount"),
  noHardhat: document.querySelector("#noHardhatCount"),
  noVest: document.querySelector("#noVestCount"),
  noMask: document.querySelector("#noMaskCount")
};

let streamActive = true;

function setTheme(theme) {
  root.dataset.theme = theme;
  localStorage.setItem("sentra-theme", theme);
  themeToggle.innerHTML =
    theme === "dark"
      ? '<i class="fa-solid fa-sun" aria-hidden="true"></i>'
      : '<i class="fa-solid fa-moon" aria-hidden="true"></i>';
  themeToggle.setAttribute("aria-label", theme === "dark" ? "Gunakan tema terang" : "Gunakan tema gelap");
}

function setCounters(metrics) {
  counters.person.textContent = metrics.person ?? 0;
  counters.compliance.textContent = `${metrics.compliance ?? 0}%`;
  counters.violation.textContent = metrics.violation ?? 0;
  counters.confidence.textContent = Number(metrics.confidence ?? 0).toFixed(2);
  counters.hardhat.textContent = metrics.hardhat ?? 0;
  counters.vest.textContent = metrics.vest ?? 0;
  counters.mask.textContent = metrics.mask ?? 0;
  counters.noHardhat.textContent = metrics.noHardhat ?? 0;
  counters.noVest.textContent = metrics.noVest ?? 0;
  counters.noMask.textContent = metrics.noMask ?? 0;
}

function isViolation(detection) {
  return detection.label?.startsWith("NO-");
}

function renderStatus(metrics) {
  const violations = metrics.violation ?? 0;
  const compliance = metrics.compliance ?? 0;

  statusRing.classList.toggle("danger", violations > 0);
  statusRing.classList.toggle("warning", violations === 0 && compliance > 0 && compliance < 80);

  if (violations > 0) {
    statusIcon.className = "fa-solid fa-triangle-exclamation";
    statusText.textContent = "Peringatan";
    statusDetail.textContent = `${violations} pelanggaran APD terdeteksi pada frame aktif.`;
  } else if (compliance >= 80) {
    statusIcon.className = "fa-solid fa-shield-halved";
    statusText.textContent = "Lancar";
    statusDetail.textContent = "APD utama terdeteksi dan siaran berjalan normal.";
  } else {
    statusIcon.className = "fa-solid fa-spinner";
    statusText.textContent = "Menunggu";
    statusDetail.textContent = "Model sedang membaca frame CCTV berikutnya.";
  }
}

function renderEvents(detections) {
  const sorted = [...detections]
    .sort((a, b) => Number(isViolation(b)) - Number(isViolation(a)) || b.confidence - a.confidence)
    .slice(0, 7);

  if (!sorted.length) {
    eventList.innerHTML = `
      <li>
        <time>${feedTimestamp.textContent}</time>
        <p>Belum ada objek<span>TUNGGU</span></p>
      </li>
    `;
    return;
  }

  eventList.innerHTML = sorted
    .map((detection) => {
      const danger = isViolation(detection);
      const tag = danger ? "WASPADA" : "AMAN";
      const label = detection.display_label || detection.label;
      return `
        <li>
          <time>${feedTimestamp.textContent}</time>
          <p>${label} ${Number(detection.confidence).toFixed(2)}<span class="${danger ? "danger" : ""}">${tag}</span></p>
        </li>
      `;
    })
    .join("");
}

async function pollLiveState() {
  try {
    const response = await fetch("/api/live/state", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const state = await response.json();
    const metrics = state.metrics || {};
    feedTimestamp.textContent = state.time || "00:00:00";
    setCounters(metrics);
    renderStatus(metrics);
    renderEvents(state.detections || []);
  } catch (error) {
    statusIcon.className = "fa-solid fa-plug-circle-xmark";
    statusText.textContent = "Offline";
    statusDetail.textContent = "Backend langsung tidak tersambung. Jalankan run-sentra.bat.";
    eventList.innerHTML = `
      <li>
        <time>OFFLINE</time>
        <p>Server berhenti<span class="danger">GALAT</span></p>
      </li>
    `;
  }
}

themeToggle.addEventListener("click", () => {
  setTheme(root.dataset.theme === "dark" ? "light" : "dark");
});

togglePlayback.addEventListener("click", () => {
  streamActive = !streamActive;
  if (streamActive) {
    liveStream.src = `/api/live.mjpeg?t=${Date.now()}`;
    togglePlayback.innerHTML = '<i class="fa-solid fa-stop" aria-hidden="true"></i><span>Hentikan</span>';
  } else {
    liveStream.removeAttribute("src");
    togglePlayback.innerHTML = '<i class="fa-solid fa-play" aria-hidden="true"></i><span>Mulai</span>';
  }
});

setTheme(localStorage.getItem("sentra-theme") || "dark");
pollLiveState();
setInterval(pollLiveState, 900);
