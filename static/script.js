const msgInput     = document.getElementById("msgInput");
const analyseBtn   = document.getElementById("analyseBtn");
const clearBtn     = document.getElementById("clearBtn");
const btnText      = analyseBtn.querySelector(".btn-text");
const btnLoader    = analyseBtn.querySelector(".btn-loader");
const resultCard   = document.getElementById("resultCard");
const verdictBadge = document.getElementById("verdictBadge");
const confValue    = document.getElementById("confValue");
const confBar      = document.getElementById("confBar");
const kwBlock      = document.getElementById("keywordsBlock");
const kwTags       = document.getElementById("kwTags");
const historyBody  = document.getElementById("historyBody");
const themeToggle  = document.getElementById("themeToggle");
const toggleIcon   = document.getElementById("toggleIcon");
const toggleLabel  = document.getElementById("toggleLabel");
const notice = document.getElementById("notice");
function warn(text) {
  notice.textContent = text;
  notice.hidden = !text;
}
let savedTheme = "dark";
try { savedTheme = localStorage.getItem("theme") || "dark"; } catch {}
if (savedTheme === "light") applyLight();
themeToggle.addEventListener("click", () => {
  if (document.body.classList.contains("light")) {
    applyDark();
    try { localStorage.setItem("theme", "dark"); } catch {}
  } else {
    applyLight();
    try { localStorage.setItem("theme", "light"); } catch {}
  }
});
function applyLight() {
  document.body.classList.add("light");
  toggleIcon.textContent  = "☀️";
  toggleLabel.textContent = "Light Mode";
}
function applyDark() {
  document.body.classList.remove("light");
  toggleIcon.textContent  = "🌙";
  toggleLabel.textContent = "Dark Mode";
}
analyseBtn.addEventListener("click", runPredict);
msgInput.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") runPredict();
});
async function runPredict() {
  if (analyseBtn.disabled) return;
  warn("");
  resultCard.hidden = true;
  const msg = msgInput.value.trim();
  if (!msg) { shake(msgInput); return; }
  setLoading(true);
  try {
    const res = await fetch("/predict", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ message: msg }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      warn(err.error || "Please try again later.");
      return;
    }
    const data = await res.json();
    showResult(data);
    remember(msg,data);
  } catch (err) {
    warn("Unable to reach SpamShield. Please try again.");
    console.error(err);
  } finally {
    setLoading(false);
  }
}
function showResult({ label, confidence, keywords }) {
  resultCard.hidden = false;
  resultCard.style.animation = "none";
  void resultCard.offsetWidth;
  resultCard.style.animation = "";
  const isSpam = label === "Spam";
  verdictBadge.textContent = isSpam ? "🚫 SPAM" : "✅ HAM";
  verdictBadge.className   = "verdict-badge " + (isSpam ? "spam" : "ham");
  confValue.textContent = confidence + "%";
  confValue.style.color = isSpam ? "var(--spam-red)" : "var(--ham-green)";
  confBar.className   = "conf-bar " + (isSpam ? "spam" : "ham");
  confBar.style.width = "0%";
  requestAnimationFrame(() => {
    requestAnimationFrame(() => { confBar.style.width = confidence + "%"; });
  });
  kwBlock.hidden = !keywords.length;
  kwTags.replaceChildren(...keywords.map(kw => {
    const tag = document.createElement("span");
    tag.className = "kw-tag";
    tag.textContent = kw;
    return tag;
  }));
  resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
}
const historyKey = "spamshield.recent.v1";
const clearHistory = document.getElementById("clearHistory");
const note = document.getElementById("sessionNote");
let recent = [];
try {
  const saved = JSON.parse(sessionStorage.getItem(historyKey) || "[]");
  if (Array.isArray(saved)) recent = saved.filter(row => Array.isArray(row) && row.length === 5 && row.every(value => typeof value === "string")).slice(0,20);
} catch {
  note.textContent = "History is available only until you refresh this page.";
}
function updateHistory() {
  try {
    if (recent.length) sessionStorage.setItem(historyKey, JSON.stringify(recent));
    else sessionStorage.removeItem(historyKey);
  } catch {
    note.textContent = "Browser storage is unavailable. Changes may be lost on refresh.";
  }
  renderHistory();
}
function renderHistory() {
  historyBody.replaceChildren();
  clearHistory.disabled = !recent.length;
  if (!recent.length) {
    const cell = historyBody.insertRow().insertCell();
    cell.colSpan = 5;
    cell.className = "empty-row";
    cell.textContent = "No predictions yet — try one above!";
  }
  for (const row of recent) {
    const tr = historyBody.insertRow();
    row.forEach((value,i) => {
      const cell = tr.insertCell();
      cell.className = ["td-time","td-msg","","td-conf","td-kw"][i];
      if (i === 2) {
        const pill = document.createElement("span");
        pill.className = value === "Spam" ? "pill pill-spam" : "pill pill-ham";
        pill.textContent = value;
        cell.append(pill);
      } else cell.textContent = value;
    });
  }
}
function remember(msg,data) {
  const preview = Array.from(msg);
  recent.unshift([new Date().toLocaleString(),preview.slice(0,60).join("")+(preview.length>60?"…":""),data.label,data.confidence+"%",data.keywords.join(", ") || "—"]);
  recent = recent.slice(0,20);
  updateHistory();
}
clearHistory.addEventListener("click", () => {
  recent = [];
  updateHistory();
});
renderHistory();
document.querySelectorAll(".qt-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    msgInput.value = btn.dataset.msg;
    msgInput.focus();
    runPredict();
  });
});
clearBtn.addEventListener("click", () => {
  warn("");
  msgInput.value    = "";
  resultCard.hidden = true;
  msgInput.focus();
});
function setLoading(on) {
  analyseBtn.disabled = on;
  msgInput.readOnly = on;
  clearBtn.disabled = on;
  document.querySelectorAll(".qt-btn").forEach(btn => btn.disabled = on);
  btnText.hidden      = on;
  btnLoader.hidden    = !on;
}
function shake(el) {
  el.style.animation = "none";
  void el.offsetWidth;
  el.style.animation = "shake 0.4s ease";
  el.addEventListener("animationend", () => { el.style.animation = ""; }, { once: true });
}
