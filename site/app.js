(() => {
  const state = {
    games: [],
    mechanicsFilter: [],
    filteredGames: [],
    search: "",
    players: null,
    bestAt: false,
    time: "",
    weight: "",
    mechanics: new Set(),
    sort: "rank",
    hideTitles: localStorage.getItem("hideTitles") === "1",
    activeGameId: null,
  };

  const els = {
    topbarInner: document.querySelector(".topbar-inner"),
    filterBar: document.getElementById("filterBar"),
    liveCount: document.getElementById("liveCount"),
    searchInput: document.getElementById("searchInput"),
    playerPills: Array.from(document.querySelectorAll(".pill[data-players]")),
    bestAtToggle: document.getElementById("bestAtToggle"),
    timeFilter: document.getElementById("timeFilter"),
    weightFilter: document.getElementById("weightFilter"),
    mechDropdownBtn: document.getElementById("mechDropdownBtn"),
    mechCountBadge: document.getElementById("mechCountBadge"),
    mechPopover: document.getElementById("mechPopover"),
    mechList: document.getElementById("mechList"),
    clearMechBtn: document.getElementById("clearMechBtn"),
    sortSelect: document.getElementById("sortSelect"),
    hideTitlesBtn: document.getElementById("hideTitlesBtn"),
    randomBtn: document.getElementById("randomBtn"),
    mobileRandomBtn: document.getElementById("mobileRandomBtn"),
    clearAllBtn: document.getElementById("clearAllBtn"),
    emptyResetBtn: document.getElementById("emptyResetBtn"),
    gameGrid: document.getElementById("gameGrid"),
    emptyState: document.getElementById("emptyState"),
    mobileFilterBtn: document.getElementById("mobileFilterBtn"),
    mobileFilterBadge: document.getElementById("mobileFilterBadge"),
    mobileDrawer: document.getElementById("mobileDrawer"),
    mobileDrawerBackdrop: document.getElementById("mobileDrawerBackdrop"),
    mobileDrawerBody: document.getElementById("mobileDrawerBody"),
    closeMobileDrawerBtn: document.getElementById("closeMobileDrawerBtn"),
    mobileClearBtn: document.getElementById("mobileClearBtn"),
    mobileApplyBtn: document.getElementById("mobileApplyBtn"),
    spotlightBackdrop: document.getElementById("spotlightBackdrop"),
    spotlightModal: document.getElementById("spotlightModal"),
    modalCloseBtn: document.getElementById("modalCloseBtn"),
    modalPrevBtn: document.getElementById("modalPrevBtn"),
    modalNextBtn: document.getElementById("modalNextBtn"),
    modalCover: document.getElementById("modalCover"),
    modalArtFallback: document.getElementById("modalArtFallback"),
    modalTier: document.getElementById("modalTier"),
    modalPlayed: document.getElementById("modalPlayed"),
    modalTitle: document.getElementById("modalTitle"),
    modalMetaLine: document.getElementById("modalMetaLine"),
    modalStats: document.getElementById("modalStats"),
    modalNotesWrap: document.getElementById("modalNotesWrap"),
    modalNotes: document.getElementById("modalNotes"),
    modalMechanicsWrap: document.getElementById("modalMechanicsWrap"),
    modalMechanics: document.getElementById("modalMechanics"),
    modalExpansionsWrap: document.getElementById("modalExpansionsWrap"),
    modalExpansions: document.getElementById("modalExpansions"),
    modalBggLink: document.getElementById("modalBggLink"),
  };

  function effectivePlaytime(game) {
    return game.playing_time || game.max_playtime || game.min_playtime || 0;
  }

  function formatPlaytime(game) {
    const min = game.min_playtime || 0;
    const max = game.max_playtime || 0;
    const pt = game.playing_time || 0;
    if (min && max && min !== max) return `${min}–${max} min`;
    const single = pt || max || min;
    return single ? `${single} min` : "—";
  }

  function formatPlayers(game) {
    const min = game.min_players || 0;
    const max = game.max_players || 0;
    if (!min && !max) return "—";
    if (min === max) return `${min}`;
    return `${min}–${max}`;
  }

  function applyHideTitlesUI() {
    document.body.classList.toggle("hide-titles", state.hideTitles);
    els.hideTitlesBtn.setAttribute("aria-pressed", String(state.hideTitles));
    els.hideTitlesBtn.textContent = state.hideTitles ? "Show Titles" : "Hide Titles";
  }

  function syncHash() {
    const params = new URLSearchParams();
    if (state.search) params.set("q", state.search);
    if (state.players) params.set("players", state.players);
    if (state.bestAt) params.set("best", "1");
    if (state.time) params.set("time", state.time);
    if (state.weight) params.set("weight", state.weight);
    if (state.mechanics.size > 0) params.set("mech", Array.from(state.mechanics).join(","));
    if (state.sort && state.sort !== "rank") params.set("sort", state.sort);
    if (state.activeGameId) params.set("game", String(state.activeGameId));

    const hashStr = params.toString();
    const target = hashStr ? `#${hashStr}` : window.location.pathname + window.location.search;
    if ((hashStr ? `#${hashStr}` : "") !== window.location.hash) {
      history.replaceState(null, "", target);
    }
  }

  function readHash() {
    const raw = window.location.hash.replace(/^#/, "");
    const params = new URLSearchParams(raw);
    state.search = params.get("q") || "";
    state.players = params.get("players") || null;
    state.bestAt = params.get("best") === "1";
    state.time = params.get("time") || "";
    state.weight = params.get("weight") || "";
    state.sort = params.get("sort") || "rank";
    const mechRaw = params.get("mech") || "";
    state.mechanics = new Set(mechRaw ? mechRaw.split(",").filter(Boolean) : []);
    const gameParam = params.get("game");
    state.activeGameId = gameParam && /^\d+$/.test(gameParam) ? Number(gameParam) : null;
  }

  function syncControlsFromState() {
    els.searchInput.value = state.search;
    els.bestAtToggle.checked = state.bestAt;
    els.timeFilter.value = state.time;
    els.weightFilter.value = state.weight;
    els.sortSelect.value = state.sort;
    els.playerPills.forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.players === state.players);
    });
    els.mechList.querySelectorAll("input[type='checkbox']").forEach((cb) => {
      cb.checked = state.mechanics.has(cb.value);
    });
    updateFilterBadges();
  }

  function updateFilterBadges() {
    const mechCount = state.mechanics.size;
    els.mechCountBadge.hidden = mechCount === 0;
    els.mechCountBadge.textContent = String(mechCount);

    let activeCount = 0;
    if (state.search) activeCount++;
    if (state.players) activeCount++;
    if (state.bestAt) activeCount++;
    if (state.time) activeCount++;
    if (state.weight) activeCount++;
    if (mechCount > 0) activeCount++;

    els.mobileFilterBadge.hidden = activeCount === 0;
    els.mobileFilterBadge.textContent = String(activeCount);
    els.clearAllBtn.hidden = activeCount === 0;
  }

  function filterAndSort() {
    const q = state.search.trim().toLowerCase();
    const list = state.games.filter((g) => {
      if (q) {
        const hay = `${g.title} ${g.public_notes || ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }

      if (state.players) {
        const min = g.min_players || 0;
        const max = g.max_players || 0;
        const best = g.best_players || [];
        if (state.players === "5+") {
          if (max < 5) return false;
          if (state.bestAt && !best.some((p) => p >= 5)) return false;
        } else {
          const pNum = Number(state.players);
          if (!(min <= pNum && max >= pNum)) return false;
          if (state.bestAt && !best.includes(pNum)) return false;
        }
      } else if (state.bestAt) {
        if (!g.best_players || g.best_players.length === 0) return false;
      }

      if (state.time) {
        const pt = effectivePlaytime(g);
        if (state.time === "quick" && !(pt > 0 && pt <= 30)) return false;
        if (state.time === "medium" && !(pt > 30 && pt <= 60)) return false;
        if (state.time === "long" && !(pt > 60 && pt <= 120)) return false;
        if (state.time === "epic" && !(pt > 120)) return false;
      }

      if (state.weight) {
        const w = g.weight || 0;
        if (state.weight === "light" && !(w > 0 && w < 2.0)) return false;
        if (state.weight === "medium" && !(w >= 2.0 && w <= 3.2)) return false;
        if (state.weight === "heavy" && !(w > 3.2)) return false;
      }

      if (state.mechanics.size > 0) {
        const gMechs = new Set(g.mechanics || []);
        for (const m of state.mechanics) {
          if (!gMechs.has(m)) return false;
        }
      }

      return true;
    });

    list.sort((a, b) => {
      switch (state.sort) {
        case "rating":
          return (b.bgg_rating || 0) - (a.bgg_rating || 0) || a.title.localeCompare(b.title);
        case "title":
          return a.title.localeCompare(b.title);
        case "weight_asc":
          return (a.weight || 99) - (b.weight || 99) || a.title.localeCompare(b.title);
        case "weight_desc":
          return (b.weight || 0) - (a.weight || 0) || a.title.localeCompare(b.title);
        case "time_asc":
          return (effectivePlaytime(a) || 9999) - (effectivePlaytime(b) || 9999) || a.title.localeCompare(b.title);
        case "year_desc":
          return (b.year_published || 0) - (a.year_published || 0) || a.title.localeCompare(b.title);
        case "rank":
        default:
          return (a.rank_order ?? 9999) - (b.rank_order ?? 9999) || a.title.localeCompare(b.title);
      }
    });

    state.filteredGames = list;
  }

  function renderGrid() {
    els.liveCount.textContent = `Showing ${state.filteredGames.length} of ${state.games.length}`;
    els.gameGrid.innerHTML = "";
    els.emptyState.hidden = state.filteredGames.length > 0;

    const frag = document.createDocumentFragment();
    for (const game of state.filteredGames) {
      const card = document.createElement("article");
      card.className = "game-card";
      card.tabIndex = 0;
      card.dataset.bggId = String(game.bgg_id);

      const frame = document.createElement("div");
      frame.className = "cover-frame";

      const img = document.createElement("img");
      img.src = game.image;
      img.alt = game.title;
      img.loading = "lazy";

      const fallback = document.createElement("div");
      fallback.className = "art-fallback";
      fallback.textContent = game.title;
      fallback.hidden = true;

      img.addEventListener("error", () => {
        img.hidden = true;
        fallback.hidden = false;
      });

      const peek = document.createElement("div");
      peek.className = "quick-peek";
      const bestText = game.best_players && game.best_players.length ? ` (Best: ${game.best_players.join(",")})` : "";
      peek.innerHTML = `
        <div class="peek-row"><span>Players</span><strong>${formatPlayers(game)}${bestText}</strong></div>
        <div class="peek-row"><span>Time</span><strong>${formatPlaytime(game)}</strong></div>
        <div class="peek-row"><span>Rating</span><strong>${game.bgg_rating ? game.bgg_rating.toFixed(1) : "—"}</strong></div>
        <div class="peek-row"><span>Weight</span><strong>${game.weight ? game.weight.toFixed(1) : "—"}</strong></div>
      `;

      frame.append(img, fallback, peek);

      const titleEl = document.createElement("div");
      titleEl.className = "card-title";
      titleEl.textContent = game.title;

      card.append(frame, titleEl);
      card.addEventListener("click", () => openModal(game.bgg_id));
      card.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openModal(game.bgg_id);
        }
      });

      frag.appendChild(card);
    }

    els.gameGrid.appendChild(frag);
  }

  function renderMechanicsMenu() {
    els.mechList.innerHTML = "";
    for (const mech of state.mechanicsFilter) {
      const label = document.createElement("label");
      label.className = "mech-option";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = mech;
      cb.checked = state.mechanics.has(mech);
      cb.addEventListener("change", () => {
        if (cb.checked) state.mechanics.add(mech);
        else state.mechanics.delete(mech);
        onFiltersChanged();
      });
      const span = document.createElement("span");
      span.textContent = mech;
      label.append(cb, span);
      els.mechList.appendChild(label);
    }
  }

  function openModal(bggId) {
    const game = state.games.find((g) => g.bgg_id === bggId);
    if (!game) return;
    state.activeGameId = bggId;

    els.modalCover.hidden = false;
    els.modalArtFallback.hidden = true;
    els.modalCover.src = game.image;
    els.modalCover.alt = game.title;
    els.modalArtFallback.textContent = game.title;
    els.modalCover.onerror = () => {
      els.modalCover.hidden = true;
      els.modalArtFallback.hidden = false;
    };

    els.modalTier.textContent = game.tier || "Unplayed / Unranked";
    els.modalTier.classList.toggle("tier-fav", game.tier === "Favorite");
    els.modalPlayed.textContent = game.played ? "Played" : "Unplayed";
    els.modalTitle.textContent = game.title;
    els.modalMetaLine.textContent = game.year_published ? `Published ${game.year_published}` : "";

    const bestStr = game.best_players && game.best_players.length ? game.best_players.join(", ") : "—";
    els.modalStats.innerHTML = `
      <div class="stat-box"><div class="stat-label">Players</div><div class="stat-value">${formatPlayers(game)}</div></div>
      <div class="stat-box"><div class="stat-label">Best At</div><div class="stat-value">${bestStr}</div></div>
      <div class="stat-box"><div class="stat-label">Playtime</div><div class="stat-value">${formatPlaytime(game)}</div></div>
      <div class="stat-box"><div class="stat-label">BGG Rating</div><div class="stat-value">${game.bgg_rating ? game.bgg_rating.toFixed(1) : "—"}</div></div>
      <div class="stat-box"><div class="stat-label">Weight</div><div class="stat-value">${game.weight ? `${game.weight.toFixed(1)} / 5` : "—"}</div></div>
    `;

    const notes = (game.public_notes || "").trim();
    els.modalNotesWrap.hidden = !notes;
    els.modalNotes.textContent = notes;

    const mechs = game.mechanics || [];
    els.modalMechanicsWrap.hidden = mechs.length === 0;
    els.modalMechanics.innerHTML = "";
    mechs.forEach((m) => {
      const span = document.createElement("span");
      span.className = "mechanic-pill";
      span.textContent = m;
      els.modalMechanics.appendChild(span);
    });

    const exps = game.expansions || [];
    els.modalExpansionsWrap.hidden = exps.length === 0;
    els.modalExpansions.innerHTML = "";
    exps.forEach((exp) => {
      const card = document.createElement("div");
      card.className = "exp-card";
      const thumb = document.createElement("div");
      thumb.className = "exp-thumb";
      const img = document.createElement("img");
      img.src = exp.image;
      img.alt = exp.title;
      img.loading = "lazy";
      img.onerror = () => {
        img.hidden = true;
      };
      thumb.appendChild(img);
      const t = document.createElement("div");
      t.className = "exp-title";
      t.textContent = exp.title;
      card.append(thumb, t);
      els.modalExpansions.appendChild(card);
    });

    els.modalBggLink.href = `https://boardgamegeek.com/boardgame/${game.bgg_id}`;
    els.spotlightBackdrop.hidden = false;
    document.body.classList.add("modal-open");
    syncHash();
  }

  function closeModal() {
    if (els.spotlightBackdrop.hidden) return;
    els.spotlightBackdrop.hidden = true;
    document.body.classList.remove("modal-open");
    state.activeGameId = null;
    syncHash();
  }

  function navigateModal(delta) {
    if (!state.activeGameId || state.filteredGames.length === 0) return;
    const idx = state.filteredGames.findIndex((g) => g.bgg_id === state.activeGameId);
    const nextIdx = idx === -1 ? 0 : (idx + delta + state.filteredGames.length) % state.filteredGames.length;
    openModal(state.filteredGames[nextIdx].bgg_id);
  }

  function pickRandomGame() {
    if (state.filteredGames.length === 0) return;
    const idx = Math.floor(Math.random() * state.filteredGames.length);
    openModal(state.filteredGames[idx].bgg_id);
  }

  function clearAllFilters() {
    state.search = "";
    state.players = null;
    state.bestAt = false;
    state.time = "";
    state.weight = "";
    state.mechanics.clear();
    state.sort = "rank";
    syncControlsFromState();
    onFiltersChanged();
  }

  function onFiltersChanged() {
    updateFilterBadges();
    filterAndSort();
    renderGrid();
    syncHash();
  }

  function openMobileDrawer() {
    els.filterBar.classList.add("in-drawer");
    els.mobileDrawerBody.appendChild(els.filterBar);
    els.mobileDrawerBackdrop.hidden = false;
    els.mobileDrawer.classList.add("open");
    els.mobileDrawer.setAttribute("aria-hidden", "false");
  }

  function closeMobileDrawer() {
    els.filterBar.classList.remove("in-drawer");
    els.topbarInner.appendChild(els.filterBar);
    els.mobileDrawerBackdrop.hidden = true;
    els.mobileDrawer.classList.remove("open");
    els.mobileDrawer.setAttribute("aria-hidden", "true");
  }

  function wireEvents() {
    els.searchInput.addEventListener("input", () => {
      state.search = els.searchInput.value;
      onFiltersChanged();
    });

    els.playerPills.forEach((pill) => {
      pill.addEventListener("click", () => {
        const val = pill.dataset.players;
        state.players = state.players === val ? null : val;
        syncControlsFromState();
        onFiltersChanged();
      });
    });

    els.bestAtToggle.addEventListener("change", () => {
      state.bestAt = els.bestAtToggle.checked;
      onFiltersChanged();
    });

    els.timeFilter.addEventListener("change", () => {
      state.time = els.timeFilter.value;
      onFiltersChanged();
    });

    els.weightFilter.addEventListener("change", () => {
      state.weight = els.weightFilter.value;
      onFiltersChanged();
    });

    els.sortSelect.addEventListener("change", () => {
      state.sort = els.sortSelect.value;
      onFiltersChanged();
    });

    els.mechDropdownBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = els.mechPopover.hidden;
      els.mechPopover.hidden = !willOpen;
      els.mechDropdownBtn.setAttribute("aria-expanded", String(willOpen));
    });

    els.clearMechBtn.addEventListener("click", () => {
      state.mechanics.clear();
      syncControlsFromState();
      onFiltersChanged();
    });

    document.addEventListener("click", (e) => {
      if (!els.mechPopover.hidden && !els.mechPopover.contains(e.target) && e.target !== els.mechDropdownBtn) {
        els.mechPopover.hidden = true;
        els.mechDropdownBtn.setAttribute("aria-expanded", "false");
      }
    });

    els.hideTitlesBtn.addEventListener("click", () => {
      state.hideTitles = !state.hideTitles;
      localStorage.setItem("hideTitles", state.hideTitles ? "1" : "0");
      applyHideTitlesUI();
    });

    els.randomBtn.addEventListener("click", pickRandomGame);
    els.mobileRandomBtn.addEventListener("click", pickRandomGame);
    els.clearAllBtn.addEventListener("click", clearAllFilters);
    els.emptyResetBtn.addEventListener("click", clearAllFilters);

    els.mobileFilterBtn.addEventListener("click", openMobileDrawer);
    els.closeMobileDrawerBtn.addEventListener("click", closeMobileDrawer);
    els.mobileApplyBtn.addEventListener("click", closeMobileDrawer);
    els.mobileDrawerBackdrop.addEventListener("click", closeMobileDrawer);
    els.mobileClearBtn.addEventListener("click", clearAllFilters);

    window.addEventListener("resize", () => {
      if (window.innerWidth > 768 && els.mobileDrawer.classList.contains("open")) {
        closeMobileDrawer();
      }
    });

    els.modalCloseBtn.addEventListener("click", closeModal);
    els.modalPrevBtn.addEventListener("click", () => navigateModal(-1));
    els.modalNextBtn.addEventListener("click", () => navigateModal(1));
    els.spotlightBackdrop.addEventListener("click", (e) => {
      if (e.target === els.spotlightBackdrop) closeModal();
    });

    document.addEventListener("keydown", (e) => {
      if (els.spotlightBackdrop.hidden) return;
      if (e.key === "Escape") closeModal();
      else if (e.key === "ArrowLeft") navigateModal(-1);
      else if (e.key === "ArrowRight") navigateModal(1);
    });

    window.addEventListener("hashchange", () => {
      readHash();
      syncControlsFromState();
      filterAndSort();
      renderGrid();
      if (state.activeGameId) openModal(state.activeGameId);
      else closeModal();
    });
  }

  async function init() {
    applyHideTitlesUI();
    readHash();
    wireEvents();

    try {
      const resp = await fetch("games.json", { cache: "no-cache" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (data.site_title) {
        document.title = data.site_title;
        const brandTitle = document.querySelector(".brand-title");
        if (brandTitle) brandTitle.textContent = data.site_title;
      }
      state.games = data.games || [];
      state.mechanicsFilter = data.mechanics_filter || [];
    } catch (err) {
      els.liveCount.textContent = "Failed to load games.json";
      console.error(err);
      return;
    }

    renderMechanicsMenu();
    syncControlsFromState();
    filterAndSort();
    renderGrid();

    if (state.activeGameId) {
      openModal(state.activeGameId);
    }
  }

  init();
})();
