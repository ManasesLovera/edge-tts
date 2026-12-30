(() => {
  const PLAY_ICON =
    '<svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M4 2.5v11l9-5.5-9-5.5z"/></svg>';
  const PAUSE_ICON =
    '<svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M3.5 2.5h3v11h-3v-11zm6 0h3v11h-3v-11z"/></svg>';

  const els = {
    search: document.getElementById("search-input"),
    language: document.getElementById("language-select"),
    locale: document.getElementById("locale-select"),
    gender: document.getElementById("gender-select"),
    personality: document.getElementById("personality-select"),
    multilingual: document.getElementById("multilingual-only"),
    reset: document.getElementById("reset-filters"),
    emptyReset: document.getElementById("empty-reset"),
    autoAdvance: document.getElementById("auto-advance"),
    playFirst: document.getElementById("play-first"),
    resultsCount: document.getElementById("results-count"),
    errorBanner: document.getElementById("error-banner"),
    errorMessage: document.getElementById("error-message"),
    dismissError: document.getElementById("dismiss-error"),
    tableWrap: document.getElementById("table-wrap"),
    tbody: document.getElementById("voice-tbody"),
    emptyState: document.getElementById("empty-state"),
    playerBar: document.getElementById("player-bar"),
    playerName: document.getElementById("player-name"),
    playerShortName: document.getElementById("player-short-name"),
    playerLocale: document.getElementById("player-locale"),
    playerPhrase: document.getElementById("player-phrase"),
    audio: document.getElementById("audio-el"),
    prevBtn: document.getElementById("prev-btn"),
    nextBtn: document.getElementById("next-btn"),
  };

  let allVoices = [];
  let filteredVoices = [];
  let activeShortName = null;

  function showError(msg) {
    els.errorMessage.textContent = msg;
    els.errorBanner.hidden = false;
  }

  function clearError() {
    els.errorBanner.hidden = true;
    els.errorMessage.textContent = "";
  }

  async function loadVoices() {
    if (Array.isArray(window.VOICES_DATA)) {
      return window.VOICES_DATA;
    }
    const res = await fetch("voices.json");
    if (!res.ok) {
      throw new Error(`Could not load voices.json (HTTP ${res.status}).`);
    }
    return res.json();
  }

  function populateSelect(selectEl, items, allLabel) {
    const current = selectEl.value;
    selectEl.innerHTML = "";
    const defaultOpt = document.createElement("option");
    defaultOpt.value = "";
    defaultOpt.textContent = allLabel;
    selectEl.appendChild(defaultOpt);

    for (const item of items) {
      const opt = document.createElement("option");
      opt.value = item.value;
      opt.textContent = `${item.label} (${item.count})`;
      selectEl.appendChild(opt);
    }

    if ([...selectEl.options].some((o) => o.value === current)) {
      selectEl.value = current;
    }
  }

  function buildFilterOptions() {
    const langCounts = new Map();
    const styleCounts = new Map();

    for (const v of allVoices) {
      langCounts.set(v.language, (langCounts.get(v.language) || 0) + 1);
      for (const p of v.personalities || []) {
        styleCounts.set(p, (styleCounts.get(p) || 0) + 1);
      }
    }

    const languages = [...langCounts.entries()]
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([value, count]) => ({ value, label: value, count }));

    const styles = [...styleCounts.entries()]
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([value, count]) => ({ value, label: value, count }));

    populateSelect(els.language, languages, "All languages");
    populateSelect(els.personality, styles, "All styles");
    rebuildLocaleOptions();
  }

  function rebuildLocaleOptions() {
    const selectedLang = els.language.value;
    const localeCounts = new Map();

    for (const v of allVoices) {
      if (selectedLang && v.language !== selectedLang) continue;
      const entry = localeCounts.get(v.locale) || { label: `${v.locale} — ${v.localeName}`, count: 0 };
      entry.count += 1;
      localeCounts.set(v.locale, entry);
    }

    const locales = [...localeCounts.entries()]
      .sort((a, b) => a[0].localeCompare(b[0]))
      .map(([value, info]) => ({ value, label: info.label, count: info.count }));

    populateSelect(els.locale, locales, "All locales");
  }

  function matchesFilters(v) {
    const q = els.search.value.trim().toLowerCase();
    if (els.language.value && v.language !== els.language.value) return false;
    if (els.locale.value && v.locale !== els.locale.value) return false;
    if (els.gender.value && v.gender !== els.gender.value) return false;
    if (els.personality.value && !(v.personalities || []).includes(els.personality.value)) return false;
    if (els.multilingual.checked && !v.multilingual) return false;

    if (q) {
      const haystack = [
        v.displayName,
        v.shortName,
        v.locale,
        v.localeName,
        v.language,
        v.region,
        v.gender,
        v.text,
        ...(v.personalities || []),
      ]
        .join(" ")
        .toLowerCase();
      if (!haystack.includes(q)) return false;
    }
    return true;
  }

  function updateCount() {
    const total = allVoices.length;
    const shown = filteredVoices.length;
    const localeSet = new Set(filteredVoices.map((v) => v.locale));
    els.resultsCount.textContent = `Showing ${shown} of ${total} voices across ${localeSet.size} locales`;
    els.playFirst.disabled = shown === 0;
  }

  function renderRows() {
    els.tbody.innerHTML = "";
    const hasResults = filteredVoices.length > 0;
    els.tableWrap.hidden = !hasResults;
    els.emptyState.hidden = hasResults;

    if (!hasResults) {
      updateCount();
      return;
    }

    const frag = document.createDocumentFragment();

    for (const v of filteredVoices) {
      const tr = document.createElement("tr");
      tr.dataset.voice = v.shortName;
      const isActive = v.shortName === activeShortName;
      const isPlaying = isActive && !els.audio.paused;
      if (isActive) tr.classList.add("is-playing");

      // Play column
      const tdPlay = document.createElement("td");
      tdPlay.className = "col-play";
      const playBtn = document.createElement("button");
      playBtn.type = "button";
      playBtn.className = "play-btn";
      playBtn.dataset.action = "play";
      playBtn.dataset.voice = v.shortName;
      playBtn.setAttribute("aria-pressed", String(isPlaying));
      playBtn.setAttribute("aria-label", `${isPlaying ? "Pause" : "Play"} ${v.displayName} (${v.locale})`);
      playBtn.disabled = v.status !== "ok";
      playBtn.innerHTML = isPlaying ? PAUSE_ICON : PLAY_ICON;
      tdPlay.appendChild(playBtn);

      // Voice column
      const tdVoice = document.createElement("td");
      tdVoice.className = "col-voice";
      const nameRow = document.createElement("div");
      nameRow.className = "voice-name-row";
      const displaySpan = document.createElement("span");
      displaySpan.className = "voice-display";
      displaySpan.textContent = v.displayName;
      nameRow.appendChild(displaySpan);
      if (v.multilingual) {
        const badge = document.createElement("span");
        badge.className = "tag-multi";
        badge.textContent = "Multilingual";
        nameRow.appendChild(badge);
      }
      const idRow = document.createElement("div");
      idRow.className = "voice-id-row";
      const shortCode = document.createElement("code");
      shortCode.className = "voice-short";
      shortCode.textContent = v.shortName;
      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "copy-btn";
      copyBtn.dataset.action = "copy";
      copyBtn.dataset.voice = v.shortName;
      copyBtn.textContent = "Copy ID";
      idRow.appendChild(shortCode);
      idRow.appendChild(copyBtn);
      tdVoice.appendChild(nameRow);
      tdVoice.appendChild(idRow);

      // Locale column
      const tdLocale = document.createElement("td");
      tdLocale.className = "col-locale";
      const localeName = document.createElement("span");
      localeName.className = "locale-name";
      localeName.textContent = v.localeName;
      const localeCode = document.createElement("code");
      localeCode.className = "locale-code";
      localeCode.textContent = v.locale;
      tdLocale.appendChild(localeName);
      tdLocale.appendChild(localeCode);

      // Profile column
      const tdMeta = document.createElement("td");
      tdMeta.className = "col-meta";
      const genderSpan = document.createElement("span");
      genderSpan.className = "meta-primary";
      genderSpan.textContent = v.gender;
      tdMeta.appendChild(genderSpan);
      if (v.personalities && v.personalities.length > 0) {
        const tags = document.createElement("div");
        tags.className = "meta-tags";
        tags.textContent = v.personalities.join(", ");
        tdMeta.appendChild(tags);
      }

      // Text column
      const tdText = document.createElement("td");
      tdText.className = "col-text";
      const phrase = document.createElement("p");
      phrase.className = "spoken-text";
      phrase.lang = v.locale;
      phrase.dir = "auto";
      phrase.textContent = v.text;
      tdText.appendChild(phrase);
      if (v.status !== "ok") {
        const errP = document.createElement("p");
        errP.className = "sample-error";
        errP.textContent = "Audio sample unavailable.";
        tdText.appendChild(errP);
      }

      tr.append(tdPlay, tdVoice, tdLocale, tdMeta, tdText);
      frag.appendChild(tr);
    }

    els.tbody.appendChild(frag);
    updateCount();
    syncPlayerNavButtons();
  }

  function applyFilters() {
    filteredVoices = allVoices.filter(matchesFilters);
    renderRows();
  }

  function syncRowButtons() {
    const rows = els.tbody.querySelectorAll("tr[data-voice]");
    for (const row of rows) {
      const isActive = row.dataset.voice === activeShortName;
      const isPlaying = isActive && !els.audio.paused;
      row.classList.toggle("is-playing", isActive);
      const btn = row.querySelector(".play-btn");
      if (btn) {
        btn.setAttribute("aria-pressed", String(isPlaying));
        btn.innerHTML = isPlaying ? PAUSE_ICON : PLAY_ICON;
        const v = allVoices.find((item) => item.shortName === row.dataset.voice);
        if (v) {
          btn.setAttribute("aria-label", `${isPlaying ? "Pause" : "Play"} ${v.displayName} (${v.locale})`);
        }
      }
    }
  }

  function syncPlayerNavButtons() {
    if (!activeShortName) {
      els.prevBtn.disabled = true;
      els.nextBtn.disabled = true;
      return;
    }
    const idx = filteredVoices.findIndex((v) => v.shortName === activeShortName);
    els.prevBtn.disabled = idx <= 0;
    els.nextBtn.disabled = idx === -1 || idx >= filteredVoices.length - 1;
  }

  function playVoice(shortName) {
    const voice = allVoices.find((v) => v.shortName === shortName);
    if (!voice || voice.status !== "ok") return;

    clearError();

    if (activeShortName === shortName) {
      if (els.audio.paused) {
        els.audio.play().catch((err) => showError(`Playback failed: ${err.message}`));
      } else {
        els.audio.pause();
      }
      return;
    }

    activeShortName = shortName;
    els.playerName.textContent = voice.displayName;
    els.playerShortName.textContent = voice.shortName;
    els.playerLocale.textContent = voice.localeName;
    els.playerPhrase.textContent = voice.text;
    els.playerPhrase.lang = voice.locale;
    els.playerBar.hidden = false;
    document.body.classList.add("has-player");

    els.audio.src = voice.audio;
    els.audio.play().catch((err) => showError(`Could not play ${voice.shortName}: ${err.message}`));
    syncRowButtons();
    syncPlayerNavButtons();
  }

  function stepVoice(delta) {
    const idx = filteredVoices.findIndex((v) => v.shortName === activeShortName);
    if (idx === -1) return;
    let nextIdx = idx + delta;
    while (nextIdx >= 0 && nextIdx < filteredVoices.length) {
      if (filteredVoices[nextIdx].status === "ok") {
        const target = filteredVoices[nextIdx];
        playVoice(target.shortName);
        const row = els.tbody.querySelector(`tr[data-voice="${CSS.escape(target.shortName)}"]`);
        if (row) row.scrollIntoView({ block: "nearest" });
        return;
      }
      nextIdx += delta;
    }
  }

  function resetFilters() {
    els.search.value = "";
    els.language.value = "";
    rebuildLocaleOptions();
    els.locale.value = "";
    els.gender.value = "";
    els.personality.value = "";
    els.multilingual.checked = false;
    applyFilters();
  }

  els.tbody.addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-action]");
    if (!btn) return;
    const action = btn.dataset.action;
    const shortName = btn.dataset.voice;

    if (action === "play") {
      playVoice(shortName);
    } else if (action === "copy") {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(shortName).then(() => {
          btn.textContent = "Copied";
          window.setTimeout(() => {
            btn.textContent = "Copy ID";
          }, 1200);
        });
      }
    }
  });

  els.search.addEventListener("input", applyFilters);
  els.language.addEventListener("change", () => {
    rebuildLocaleOptions();
    applyFilters();
  });
  els.locale.addEventListener("change", applyFilters);
  els.gender.addEventListener("change", applyFilters);
  els.personality.addEventListener("change", applyFilters);
  els.multilingual.addEventListener("change", applyFilters);
  els.reset.addEventListener("click", resetFilters);
  els.emptyReset.addEventListener("click", resetFilters);
  els.dismissError.addEventListener("click", clearError);

  els.playFirst.addEventListener("click", () => {
    const first = filteredVoices.find((v) => v.status === "ok");
    if (first) playVoice(first.shortName);
  });

  els.prevBtn.addEventListener("click", () => stepVoice(-1));
  els.nextBtn.addEventListener("click", () => stepVoice(1));

  els.audio.addEventListener("play", syncRowButtons);
  els.audio.addEventListener("pause", syncRowButtons);
  els.audio.addEventListener("ended", () => {
    syncRowButtons();
    if (els.autoAdvance.checked) {
      stepVoice(1);
    }
  });
  els.audio.addEventListener("error", () => {
    if (activeShortName) {
      showError(`Failed to load audio file for ${activeShortName}.`);
    }
  });

  loadVoices()
    .then((data) => {
      allVoices = data;
      buildFilterOptions();
      applyFilters();
    })
    .catch((err) => {
      els.resultsCount.textContent = "Could not load voice catalog.";
      showError(err.message);
    });
})();
