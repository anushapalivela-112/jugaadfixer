const photoInput = document.getElementById("photoInput");
const photoPreview = document.getElementById("photoPreview");
const uploadPlaceholder = document.getElementById("uploadPlaceholder");
const symptomInput = document.getElementById("symptomInput");
const diagnoseBtn = document.getElementById("diagnoseBtn");
const loadingCard = document.getElementById("loadingCard");
const resultContainer = document.getElementById("resultContainer");
const apiUrlInput = document.getElementById("apiUrlInput");
const modeBadge = document.getElementById("modeBadge");
const toast = document.getElementById("toast");

let imageBase64 = "";

photoInput.addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    imageBase64 = String(reader.result || "");
    photoPreview.src = imageBase64;
    photoPreview.classList.remove("hidden");
    uploadPlaceholder.classList.add("hidden");
  };
  reader.readAsDataURL(file);
});

document.querySelectorAll(".chip-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    symptomInput.value = btn.dataset.chip || "";
    symptomInput.focus();
  });
});

apiUrlInput.addEventListener("input", () => {
  const live = apiUrlInput.value.trim().length > 0;
  modeBadge.textContent = live ? "Live AWS API" : "Demo Mode";
  modeBadge.className = live
    ? "text-[11px] px-2.5 py-1 rounded-full bg-emerald-950 border border-emerald-700 text-emerald-300"
    : "text-[11px] px-2.5 py-1 rounded-full bg-slate-800 border border-slate-700 text-slate-300";
});

function showToast(msg) {
  toast.textContent = msg;
  toast.classList.remove("hidden");
  setTimeout(() => toast.classList.add("hidden"), 2200);
}

function runLocalGuardrail(symptom) {
  const lower = symptom.toLowerCase();
  const isHighRisk = /(spark|burnt|burning|smoke|mcb|breaker|exposed wire|gas leak|lpg|geyser|high[- ]pressure|shock)/.test(lower);
  const sessionId = "jf-" + Math.random().toString(36).slice(2, 10);

  if (isHighRisk) {
    const trade = /(pipe|geyser|water|leak)/.test(lower) ? "Plumber" : "Electrician";
    return {
      session_id: sessionId,
      logged_to_dynamodb: false,
      diagnosis: {
        hazard_level: "HIGH",
        root_cause: "Critical electrical/pressure hazard detected by safety tripwire. DIY repair steps have been strictly blocked to prevent injury or fire.",
        diy_steps: [],
        part_name: trade === "Plumber" ? "SS Braided Hot-Water Hose (24 in)" : "32A ISI-Marked MCB / 16A Modular Socket",
        estimated_inr: trade === "Plumber" ? 380 : 450,
        safety_warning: "Switch off the main MCB / power supply or gas valve from a safe distance immediately. Do NOT touch exposed wiring or leaking hot pipes.",
        technicians: [
          { name: `Sri Balaji ${trade} Services`, trade, distance_km: 1.1, eta: "15-25 mins", rating: 4.8, phone: "+91-98480-00101" },
          { name: `QuickFix Home ${trade}s`, trade, distance_km: 1.9, eta: "25-35 mins", rating: 4.6, phone: "+91-98480-00102" },
          { name: `Metro Repairwala (${trade})`, trade, distance_km: 2.4, eta: "30-45 mins", rating: 4.5, phone: "+91-98480-00103" }
        ]
      }
    };
  }

  if (lower.includes("router") || lower.includes("wi-fi") || lower.includes("wifi")) {
    return {
      session_id: sessionId,
      logged_to_dynamodb: false,
      diagnosis: {
        hazard_level: "LOW",
        root_cause: "Temporary ISP handshake drop or stale router cache causing the red blinking indicator.",
        diy_steps: [
          "Switch off the Wi-Fi router socket and unplug the DC power pin.",
          "Check that the fiber/Ethernet cable click-tab is seated firmly in the WAN port.",
          "Wait 30 seconds for capacitors to discharge.",
          "Plug back in and wait 2 minutes for the Internet LED to turn solid green."
        ],
        part_name: "12V 1.5A DC Power Adapter / Patch Cable",
        estimated_inr: 350,
        safety_warning: "Unplug from the wall socket before checking cables.",
        technicians: []
      }
    };
  }

  return {
    session_id: sessionId,
    logged_to_dynamodb: false,
    diagnosis: {
      hazard_level: "LOW",
      root_cause: "Lint, coins, or detergent buildup likely restricting the washing machine drain pump filter.",
      diy_steps: [
        "Turn off and unplug the washing machine from the wall socket.",
        "Place a shallow tray and old towel beneath the bottom-right service flap.",
        "Twist the drain filter cap counter-clockwise slowly to drain trapped water.",
        "Clear lint/coins, rinse the mesh, and tighten the cap back securely."
      ],
      part_name: "Universal Drain Pump Filter Cap",
      estimated_inr: 250,
      safety_warning: "Always unplug the appliance before opening the filter flap.",
      technicians: []
    }
  };
}

function renderResult(payload, symptom) {
  const { session_id, diagnosis } = payload;
  const isHigh = diagnosis.hazard_level === "HIGH";

  if (isHigh) {
    const techHtml = (diagnosis.technicians || []).map((t) => `
      <div class="bg-slate-950/70 border border-rose-900/60 rounded-xl p-3 flex items-center justify-between gap-3">
        <div>
          <p class="text-sm font-semibold text-white">${t.name}</p>
          <p class="text-xs text-slate-400">${t.trade} · ${t.distance_km} km · ETA ${t.eta} · ★ ${t.rating}</p>
        </div>
        <span class="text-xs font-medium text-rose-300 whitespace-nowrap">${t.phone}</span>
      </div>
    `).join("");

    const waText = [
      `JugaadFixer Safety Alert (${session_id})`,
      `Issue: ${symptom}`,
      `Hazard Level: HIGH (DIY Blocked)`,
      `Likely Part: ${diagnosis.part_name} (~₹${diagnosis.estimated_inr})`,
      `Action Needed: Urgent verified ${diagnosis.technicians?.[0]?.trade || "technician"} inspection.`
    ].join("\n");

    resultContainer.innerHTML = `
      <div class="bg-rose-950/50 border border-rose-700 rounded-2xl p-4 space-y-3 shadow-xl">
        <div class="flex items-center justify-between">
          <span class="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-rose-300">
            <span>⚠</span> High-Risk Hazard — DIY Blocked
          </span>
          <span class="text-[11px] font-mono text-rose-200/80">${session_id}</span>
        </div>
        <p class="text-sm text-rose-100 leading-relaxed">${diagnosis.safety_warning}</p>
        <p class="text-xs text-rose-200/90"><strong>Diagnosis:</strong> ${diagnosis.root_cause}</p>
        <div class="text-xs bg-slate-950/60 rounded-lg px-3 py-2 text-slate-200">
          Est. Part: <strong>${diagnosis.part_name}</strong> · Indicative <strong>₹${diagnosis.estimated_inr}</strong>
        </div>
        <div class="space-y-2 pt-1">
          <p class="text-xs font-semibold uppercase tracking-wider text-rose-200">Nearby Verified Technicians</p>
          ${techHtml}
        </div>
        <button id="copyWaBtn" type="button" class="w-full py-2.5 rounded-xl bg-rose-500 hover:bg-rose-400 text-white font-semibold text-sm transition">
          Copy WhatsApp Summary for Repairwala
        </button>
      </div>
    `;
    document.getElementById("copyWaBtn").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(waText);
        showToast("WhatsApp summary copied!");
      } catch {
        showToast("Select & copy manually if blocked.");
      }
    });
  } else {
    const stepsHtml = (diagnosis.diy_steps || []).map((step, i) => `
      <label class="flex items-start gap-2.5 bg-slate-950/60 border border-emerald-900/50 rounded-xl p-2.5 cursor-pointer">
        <input type="checkbox" class="mt-0.5 accent-emerald-500 h-4 w-4 rounded" />
        <span class="text-xs text-slate-100 leading-relaxed"><strong>Step ${i + 1}:</strong> ${step}</span>
      </label>
    `).join("");

    resultContainer.innerHTML = `
      <div class="bg-emerald-950/40 border border-emerald-700 rounded-2xl p-4 space-y-3 shadow-xl">
        <div class="flex items-center justify-between">
          <span class="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-300">
            <span>✓</span> Safe DIY Triage (${diagnosis.hazard_level})
          </span>
          <span class="text-[11px] font-mono text-emerald-200/80">${session_id}</span>
        </div>
        <div class="text-xs bg-amber-950/60 border border-amber-700/70 rounded-lg px-3 py-2 text-amber-200">
          <strong>Safety First:</strong> ${diagnosis.safety_warning}
        </div>
        <p class="text-xs text-emerald-100/90"><strong>Likely Root Cause:</strong> ${diagnosis.root_cause}</p>
        <div class="space-y-2">
          ${stepsHtml}
        </div>
        <div class="text-xs bg-slate-950/60 rounded-lg px-3 py-2 text-slate-200 flex items-center justify-between">
          <span><strong>Part:</strong> ${diagnosis.part_name}</span>
          <span class="font-semibold text-emerald-300">~₹${diagnosis.estimated_inr}</span>
        </div>
      </div>
    `;
  }
  resultContainer.classList.remove("hidden");
}

diagnoseBtn.addEventListener("click", async () => {
  const symptom = symptomInput.value.trim();
  if (!symptom) {
    showToast("Enter a symptom or tap a quick chip.");
    symptomInput.focus();
    return;
  }

  resultContainer.classList.add("hidden");
  loadingCard.classList.remove("hidden");
  diagnoseBtn.disabled = true;

  const endpoint = apiUrlInput.value.trim();
  try {
    let payload;
    if (endpoint) {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          symptom,
          image_base64: imageBase64,
          lat: 17.0005,
          lng: 81.8040
        })
      });
      if (!res.ok) throw new Error(`API HTTP ${res.status}`);
      payload = await res.json();
    } else {
      await new Promise((r) => setTimeout(r, 650));
      payload = runLocalGuardrail(symptom);
    }
    renderResult(payload, symptom);
  } catch (err) {
    const fallback = runLocalGuardrail(symptom);
    renderResult(fallback, symptom);
    showToast("Live API unreachable — showing local triage.");
  } finally {
    loadingCard.classList.add("hidden");
    diagnoseBtn.disabled = false;
  }
});
