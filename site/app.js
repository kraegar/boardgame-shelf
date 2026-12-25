(() => {
  const state = {
    games: [],
    challenges: [],
    preordered: [],
    mechanicsFilter: [],
    publishersFilter: [],
    designersFilter: [],
    filteredGames: [],
    search: "",
    players: null,
    playerMode: "any",
    time: "",
    weight: "",
    publisher: "",
    designer: "",
    playedFilter: "",
    minRating: "",
    hasExpansions: false,
    coopOnly: false,
    favoritesOnly: false,
    groupByTier: false,
    mechanics: new Set(),
    sort: "rank",
    hideTitles: localStorage.getItem("hideTitles") === "1",
    activeGameId: null,
    activeCollectionId: null,
    activeChallengeId: null,
    preorderedOpen: false,
    parentCollection: null,
    openedViaRandom: false,
    favRankMap: new Map(),
    siteMeta: { bgg_username: "", home_url: "https://landing.kraegar.com/", generated_at: "" },
  };

  const els = {
    topbarInner: document.querySelector(".topbar-inner"),
    filterBar: document.getElementById("filterBar"),
    homeLink: document.getElementById("homeLink"),
    liveCount: document.getElementById("liveCount"),
    statsBtn: document.getElementById("statsBtn"),
    mobileStatsBtn: document.getElementById("mobileStatsBtn"),
    searchInput: document.getElementById("searchInput"),
    playerPills: Array.from(document.querySelectorAll(".pill[data-players]")),
    playerMode: document.getElementById("playerMode"),
    timeFilter: document.getElementById("timeFilter"),
    weightFilter: document.getElementById("weightFilter"),
    quickPickBtn: document.getElementById("quickPickBtn"),
    quickPickPopover: document.getElementById("quickPickPopover"),
    quickPickResetBtn: document.getElementById("quickPickResetBtn"),
    quickPickCount: document.getElementById("quickPickCount"),
    quickPickRandomBtn: document.getElementById("quickPickRandomBtn"),
    publisherFilter: document.getElementById("publisherFilter"),
    designerFilter: document.getElementById("designerFilter"),
    playedFilter: document.getElementById("playedFilter"),
    minRatingFilter: document.getElementById("minRatingFilter"),
    hasExpToggle: document.getElementById("hasExpToggle"),
    coopOnlyToggle: document.getElementById("coopOnlyToggle"),
    filtersDropdownBtn: document.getElementById("filtersDropdownBtn"),
    filtersCountBadge: document.getElementById("filtersCountBadge"),
    filtersPopover: document.getElementById("filtersPopover"),
    clearFiltersPopoverBtn: document.getElementById("clearFiltersPopoverBtn"),
    mechSection: document.getElementById("mechSection"),
    mechSearchInput: document.getElementById("mechSearchInput"),
    mechList: document.getElementById("mechList"),
    sortSelect: document.getElementById("sortSelect"),
    favToggleBtn: document.getElementById("favToggleBtn"),
    gridViewBtn: document.getElementById("gridViewBtn"),
    tierViewBtn: document.getElementById("tierViewBtn"),
    hideTitlesBtn: document.getElementById("hideTitlesBtn"),
    randomBtn: document.getElementById("randomBtn"),
    mobileRandomBtn: document.getElementById("mobileRandomBtn"),
    clearAllBtn: document.getElementById("clearAllBtn"),
    activeChips: document.getElementById("activeChips"),
    emptyResetBtn: document.getElementById("emptyResetBtn"),
    gameGrid: document.getElementById("gameGrid"),
    emptyState: document.getElementById("emptyState"),
    siteFooter: document.getElementById("siteFooter"),
    footerMeta: document.getElementById("footerMeta"),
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
    modalMosaic: document.getElementById("modalMosaic"),
    modalArtFallback: document.getElementById("modalArtFallback"),
    modalBackColBtn: document.getElementById("modalBackColBtn"),
    modalTier: document.getElementById("modalTier"),
    modalPlayed: document.getElementById("modalPlayed"),
    modalTitle: document.getElementById("modalTitle"),
    modalMetaLine: document.getElementById("modalMetaLine"),
    modalStats: document.getElementById("modalStats"),
    modalNotesWrap: document.getElementById("modalNotesWrap"),
    modalNotes: document.getElementById("modalNotes"),
    modalCollectionWrap: document.getElementById("modalCollectionWrap"),
    modalCollectionGames: document.getElementById("modalCollectionGames"),
    modalCreditsWrap: document.getElementById("modalCreditsWrap"),
    modalCredits: document.getElementById("modalCredits"),
    modalMechanicsWrap: document.getElementById("modalMechanicsWrap"),
    modalMechanics: document.getElementById("modalMechanics"),
    modalExpansionsWrap: document.getElementById("modalExpansionsWrap"),
    modalExpansions: document.getElementById("modalExpansions"),
    modalBggLink: document.getElementById("modalBggLink"),
    modalRollAgainBtn: document.getElementById("modalRollAgainBtn"),
    modalCopyLinkBtn: document.getElementById("modalCopyLinkBtn"),
    statsBackdrop: document.getElementById("statsBackdrop"),
    statsCloseBtn: document.getElementById("statsCloseBtn"),
    statsBody: document.getElementById("statsBody"),
    challengesBtn: document.getElementById("challengesBtn"),
    mobileChallengesBtn: document.getElementById("mobileChallengesBtn"),
    challengesBackdrop: document.getElementById("challengesBackdrop"),
    challengesCloseBtn: document.getElementById("challengesCloseBtn"),
    challengesTabs: document.getElementById("challengesTabs"),
    challengesBody: document.getElementById("challengesBody"),
    preorderedBtn: document.getElementById("preorderedBtn"),
    mobilePreorderedBtn: document.getElementById("mobilePreorderedBtn"),
    preorderedBackdrop: document.getElementById("preorderedBackdrop"),
    preorderedCloseBtn: document.getElementById("preorderedCloseBtn"),
    preorderedSubtitle: document.getElementById("preorderedSubtitle"),
    preorderedBody: document.getElementById("preorderedBody"),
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
    if (state.playerMode && state.playerMode !== "any") params.set("pmode", state.playerMode);
    if (state.time) params.set("time", state.time);
    if (state.weight) params.set("weight", state.weight);
    if (state.publisher) params.set("pub", state.publisher);
    if (state.designer) params.set("des", state.designer);
    if (state.playedFilter === "unplayed") params.set("unplayed", "1");
    else if (state.playedFilter === "played") params.set("played", "1");
    if (state.minRating) params.set("rating", state.minRating);
    if (state.hasExpansions) params.set("exp", "1");
    if (state.coopOnly) params.set("coop", "1");
    if (state.favoritesOnly) params.set("fav", "1");
    if (state.groupByTier) params.set("view", "tiers");
    if (state.mechanics.size > 0) params.set("mech", Array.from(state.mechanics).join(","));
    if (state.sort && state.sort !== "rank") params.set("sort", state.sort);
    if (state.activeCollectionId) params.set("collection", String(state.activeCollectionId));
    else if (state.activeGameId) params.set("game", String(state.activeGameId));
    if (state.activeChallengeId) params.set("challenge", String(state.activeChallengeId));
    if (state.preorderedOpen) params.set("ontheway", "1");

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
    state.playerMode = params.get("pmode") || (params.get("best") === "1" ? "best" : "any");
    const legacyTimeMap = { quick: "30", medium: "60", long: "120", epic: "120+" };
    const rawTime = params.get("time") || "";
    state.time = legacyTimeMap[rawTime] || rawTime;
    state.weight = params.get("weight") || "";
    state.publisher = params.get("pub") || "";
    state.designer = params.get("des") || "";
    if (params.get("unplayed") === "1") state.playedFilter = "unplayed";
    else if (params.get("played") === "1") state.playedFilter = "played";
    else state.playedFilter = "";
    state.minRating = params.get("rating") || "";
    state.hasExpansions = params.get("exp") === "1";
    state.coopOnly = params.get("coop") === "1";
    state.favoritesOnly = params.get("fav") === "1";
    state.groupByTier = params.get("view") === "tiers";
    state.sort = params.get("sort") || "rank";
    state.activeChallengeId = params.get("challenge") || null;
    state.preorderedOpen = params.get("ontheway") === "1";
    if (state.sort === "want_to_table" && !state.playedFilter) {
      state.playedFilter = "unplayed";
    }
    const mechRaw = params.get("mech") || "";
    state.mechanics = new Set(mechRaw ? mechRaw.split(",").filter(Boolean) : []);
    const gameParam = params.get("game");
    const colParam = params.get("collection");
    state.activeGameId = gameParam && /^\d+$/.test(gameParam) ? Number(gameParam) : null;
    state.activeCollectionId = colParam || null;
  }

  function ensureSelectOption(selectEl, value) {
    if (!value) return;
    const exists = Array.from(selectEl.options).some((opt) => opt.value === value);
    if (!exists) {
      const opt = document.createElement("option");
      opt.value = value;
      opt.textContent = value;
      selectEl.appendChild(opt);
    }
  }

  function syncControlsFromState() {
    els.searchInput.value = state.search;
    els.playerMode.value = state.playerMode;
    els.playerMode.hidden = !state.players;
    els.timeFilter.value = state.time;
    els.weightFilter.value = state.weight;
    ensureSelectOption(els.publisherFilter, state.publisher);
    els.publisherFilter.value = state.publisher;
    ensureSelectOption(els.designerFilter, state.designer);
    els.designerFilter.value = state.designer;
    els.playedFilter.value = state.playedFilter;
    els.minRatingFilter.value = state.minRating;
    els.hasExpToggle.checked = state.hasExpansions;
    els.coopOnlyToggle.checked = state.coopOnly;
    els.favToggleBtn.setAttribute("aria-pressed", String(state.favoritesOnly));
    els.gridViewBtn.classList.toggle("active", !state.groupByTier);
    els.gridViewBtn.setAttribute("aria-pressed", String(!state.groupByTier));
    els.tierViewBtn.classList.toggle("active", state.groupByTier);
    els.tierViewBtn.setAttribute("aria-pressed", String(state.groupByTier));
    els.sortSelect.value = state.sort;
    els.playerPills.forEach((pill) => {
      pill.classList.toggle("active", pill.dataset.players === state.players);
    });
    document.querySelectorAll("[data-qp-players]").forEach((btn) => {
      btn.classList.toggle("active", (btn.dataset.qpPlayers || "") === (state.players || ""));
    });
    document.querySelectorAll("[data-qp-weight]").forEach((btn) => {
      btn.classList.toggle("active", (btn.dataset.qpWeight || "") === state.weight);
    });
    document.querySelectorAll("[data-qp-time]").forEach((btn) => {
      btn.classList.toggle("active", (btn.dataset.qpTime || "") === state.time);
    });
    els.mechList.querySelectorAll("input[type='checkbox']").forEach((cb) => {
      cb.checked = state.mechanics.has(cb.value);
    });
    updateFilterBadges();
    renderActiveChips();
  }

  function renderActiveChips() {
    const chips = [];
    if (state.search) chips.push({ label: `Search: "${state.search}"`, clear: () => { state.search = ""; } });
    if (state.players || state.playerMode !== "any") {
      const modeNames = { any: "Supports", best: "Best at", rec: "Rec.", only: "Only at" };
      const pTxt = state.players ? `${state.players}p (${modeNames[state.playerMode]})` : modeNames[state.playerMode];
      chips.push({ label: `Players: ${pTxt}`, clear: () => { state.players = null; state.playerMode = "any"; } });
    }
    if (state.time) chips.push({ label: `Time: ${els.timeFilter.selectedOptions[0]?.textContent || state.time}`, clear: () => { state.time = ""; } });
    if (state.weight) chips.push({ label: `Weight: ${els.weightFilter.selectedOptions[0]?.textContent || state.weight}`, clear: () => { state.weight = ""; } });
    if (state.designer) chips.push({ label: `Designer: ${state.designer}`, clear: () => { state.designer = ""; } });
    if (state.publisher) chips.push({ label: `Publisher: ${state.publisher}`, clear: () => { state.publisher = ""; } });
    if (state.playedFilter) {
      chips.push({
        label: state.playedFilter === "unplayed" ? "Unplayed / Want to Table" : "Played",
        clear: () => {
          state.playedFilter = "";
          if (state.sort === "want_to_table") state.sort = "rank";
        },
      });
    }
    if (state.minRating) chips.push({ label: `Rating ${state.minRating}+`, clear: () => { state.minRating = ""; } });
    if (state.hasExpansions) chips.push({ label: "Has Expansions", clear: () => { state.hasExpansions = false; } });
    if (state.coopOnly) chips.push({ label: "Co-op", clear: () => { state.coopOnly = false; } });
    if (state.favoritesOnly) chips.push({ label: "★ Favorites", clear: () => { state.favoritesOnly = false; } });
    state.mechanics.forEach((m) => {
      chips.push({ label: m, clear: () => { state.mechanics.delete(m); } });
    });

    els.activeChips.innerHTML = "";
    els.activeChips.hidden = chips.length === 0;
    if (chips.length === 0) return;

    chips.forEach((c) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "active-chip";
      btn.textContent = `${c.label} ×`;
      btn.addEventListener("click", () => {
        c.clear();
        syncControlsFromState();
        onFiltersChanged();
      });
      els.activeChips.appendChild(btn);
    });

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "copy-link-chip";
    copyBtn.textContent = "Copy Link";
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        copyBtn.textContent = "Copied!";
        setTimeout(() => { copyBtn.textContent = "Copy Link"; }, 1800);
      } catch {
        copyBtn.textContent = "Copy URL from bar";
      }
    });
    els.activeChips.appendChild(copyBtn);
  }

  function updateFilterBadges() {
    const mechCount = state.mechanics.size;
    let filtersCount = mechCount;
    if (state.time) filtersCount++;
    if (state.weight) filtersCount++;
    if (state.designer) filtersCount++;
    if (state.publisher) filtersCount++;
    if (state.playedFilter) filtersCount++;
    if (state.minRating) filtersCount++;
    if (state.hasExpansions) filtersCount++;
    if (state.coopOnly) filtersCount++;
    els.filtersCountBadge.hidden = filtersCount === 0;
    els.filtersCountBadge.textContent = String(filtersCount);

    let activeCount = filtersCount;
    if (state.search) activeCount++;
    if (state.players) activeCount++;
    if (state.playerMode && state.playerMode !== "any") activeCount++;
    if (state.favoritesOnly) activeCount++;

    els.mobileFilterBadge.hidden = activeCount === 0;
    els.mobileFilterBadge.textContent = String(activeCount);
    els.clearAllBtn.hidden = activeCount === 0;
  }

  function isCoopGame(g) {
    const checkOne = (item) => {
      const mechs = item.mechanics || [];
      if (mechs.some((m) => /co-?op|cooperative/i.test(m))) return true;
      return /\bco-?op(?:erative)?\b/i.test(item.public_notes || "");
    };
    if (checkOne(g)) return true;
    return (g.collection_games || []).some(checkOne);
  }

  function filterAndSort() {
    const q = state.search.trim().toLowerCase();
    const list = state.games.filter((g) => {
      if (q) {
        const memberHay = (g.collection_games || [])
          .map((m) => `${m.title} ${m.public_notes || ""} ${(m.publishers || []).join(" ")} ${(m.designers || []).join(" ")}`)
          .join(" ");
        const hay = `${g.title} ${g.public_notes || ""} ${(g.publishers || []).join(" ")} ${(g.designers || []).join(" ")} ${memberHay}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }

      if (state.players) {
        const min = g.min_players || 0;
        const max = g.max_players || 0;
        const best = g.best_players || [];
        const rec = (g.recommended_players && g.recommended_players.length) ? g.recommended_players : best;
        if (state.players === "5+") {
          if (max < 5) return false;
          if (state.playerMode === "best" && !best.some((p) => p >= 5)) return false;
          if (state.playerMode === "rec" && !rec.some((p) => p >= 5)) return false;
          if (state.playerMode === "only" && min < 5) return false;
        } else {
          const pNum = Number(state.players);
          if (!(min <= pNum && max >= pNum)) return false;
          if (state.playerMode === "best" && !best.includes(pNum)) return false;
          if (state.playerMode === "rec" && !rec.includes(pNum)) return false;
          if (state.playerMode === "only" && !(min === pNum && max === pNum)) return false;
        }
      } else if (state.playerMode === "best") {
        if (!g.best_players || g.best_players.length === 0) return false;
      }

      if (state.time) {
        const pt = effectivePlaytime(g);
        if (state.time === "30" && !(pt > 0 && pt <= 30)) return false;
        if (state.time === "60" && !(pt > 0 && pt <= 60)) return false;
        if (state.time === "90" && !(pt > 0 && pt <= 90)) return false;
        if (state.time === "120" && !(pt > 0 && pt <= 120)) return false;
        if (state.time === "120+" && !(pt > 120)) return false;
      }

      if (state.weight) {
        const w = g.weight || 0;
        if (state.weight === "light" && !(w > 0 && w < 2.0)) return false;
        if (state.weight === "medium" && !(w >= 2.0 && w <= 3.2)) return false;
        if (state.weight === "heavy" && !(w > 3.2)) return false;
      }

      if (state.publisher && !(g.publishers || []).includes(state.publisher)) return false;
      if (state.designer && !(g.designers || []).includes(state.designer)) return false;
      if (state.playedFilter === "played" && !g.played) return false;
      if (state.playedFilter === "unplayed" && g.played) return false;
      if (state.minRating && (g.bgg_rating || 0) < Number(state.minRating)) return false;
      if (state.hasExpansions && !(g.expansions && g.expansions.length > 0)) return false;
      if (state.coopOnly && !isCoopGame(g)) return false;

      if (state.favoritesOnly && g.tier !== "Favorite") return false;

      if (state.mechanics.size > 0) {
        const gMechs = new Set(g.mechanics || []);
        for (const m of state.mechanics) {
          if (!gMechs.has(m)) return false;
        }
      }

      return true;
    });

    const TIER_ORDER = {
      "Favorite": 0,
      "Always Happy to Play": 1,
      "Situational": 2,
      "Unplayed / Unranked": 3,
    };

    list.sort((a, b) => {
      switch (state.sort) {
        case "want_to_table":
          return (Number(Boolean(a.played)) - Number(Boolean(b.played))) || (a.want_to_table_rank ?? 9999) - (b.want_to_table_rank ?? 9999) || a.title.localeCompare(b.title);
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
          return ((TIER_ORDER[a.tier] ?? 3) - (TIER_ORDER[b.tier] ?? 3)) || ((a.rank_order ?? 9999) - (b.rank_order ?? 9999)) || a.title.localeCompare(b.title);
      }
    });

    state.filteredGames = list;
  }

  function itemKey(item) {
    return item.is_collection ? `col:${item.collection_id}` : `game:${item.bgg_id}`;
  }

  function createGameCard(game) {
    const card = document.createElement("article");
    card.className = "game-card";
    card.tabIndex = 0;
    if (game.is_collection) card.dataset.collectionId = game.collection_id;
    else card.dataset.bggId = String(game.bgg_id);

    const frame = document.createElement("div");
    frame.className = "cover-frame";

    const fallback = document.createElement("div");
    fallback.className = "art-fallback";
    fallback.textContent = game.title;
    fallback.hidden = true;

    if (game.is_collection && game.cover_images && game.cover_images.length > 1) {
      const mosaic = document.createElement("div");
      mosaic.className = "cover-mosaic";
      const tiles = game.cover_images.slice(0, 4);
      let failedTiles = 0;
      tiles.forEach((src) => {
        const mImg = document.createElement("img");
        mImg.src = src;
        mImg.alt = game.title;
        mImg.loading = "lazy";
        mImg.addEventListener("error", () => {
          mImg.hidden = true;
          failedTiles++;
          if (failedTiles >= tiles.length) {
            mosaic.hidden = true;
            fallback.hidden = false;
          }
        });
        mosaic.appendChild(mImg);
      });
      frame.appendChild(mosaic);
    } else {
      const img = document.createElement("img");
      img.src = game.image;
      img.alt = game.title;
      img.loading = "lazy";
      img.addEventListener("error", () => {
        img.hidden = true;
        fallback.hidden = false;
      });
      frame.appendChild(img);
    }

    if (game.tier === "Favorite") {
      const favRank = state.favRankMap.get(itemKey(game));
      const favBadge = document.createElement("span");
      if (favRank) {
        favBadge.className = "fav-badge fav-rank-badge";
        favBadge.textContent = `★ #${favRank}`;
        favBadge.title = `Favorite #${favRank}`;
      } else {
        favBadge.className = "fav-badge";
        favBadge.textContent = "★";
        favBadge.title = "Favorite";
      }
      frame.appendChild(favBadge);
    }

    if (game.is_collection) {
      const badge = document.createElement("span");
      badge.className = "collection-badge";
      badge.textContent = `${(game.collection_games || []).length} games`;
      frame.appendChild(badge);
    }

    const peek = document.createElement("div");
    peek.className = "quick-peek";
    const peekBadges = [];
    if (game.tier === "Favorite") {
      const favRank = state.favRankMap.get(itemKey(game));
      peekBadges.push(`<span class="peek-pill">${favRank ? `★ Favorite #${favRank}` : "★ Favorite"}</span>`);
    }
    if (!game.played && game.want_to_table_rank && game.want_to_table_rank < 9999) {
      peekBadges.push(`<span class="peek-pill">Want #${game.want_to_table_rank}</span>`);
    }
    if (!game.is_collection && game.expansions && game.expansions.length > 0) {
      peekBadges.push(`<span class="peek-pill">+${game.expansions.length} exp</span>`);
    }
    const bestText = game.best_players && game.best_players.length ? ` (Best ${game.best_players.join(",")})` : "";
    const wVal = game.weight || 0;
    const wClass = wVal < 2.0 ? "weight-light" : wVal <= 3.2 ? "weight-med" : "weight-heavy";
    const wPct = wVal ? Math.min(100, Math.round((wVal / 5) * 100)) : 0;
    const mechs = game.mechanics || [];
    const mechHtml = mechs.length
      ? `<div class="peek-mechs">${mechs.slice(0, 2).map((m) => `<span class="peek-mech">${m}</span>`).join("")}${mechs.length > 2 ? `<span class="peek-mech">+${mechs.length - 2}</span>` : ""}</div>`
      : "";
    peek.innerHTML = `
      ${peekBadges.length ? `<div class="peek-tags">${peekBadges.join("")}</div>` : ""}
      <div class="peek-row"><span>Players</span><strong>${formatPlayers(game)}${bestText}</strong></div>
      <div class="peek-row"><span>Time</span><strong>${formatPlaytime(game)}</strong></div>
      <div class="peek-row"><span>Rating</span><strong>${game.bgg_rating ? game.bgg_rating.toFixed(1) : "—"}</strong></div>
      <div class="peek-row"><span>Weight</span><strong>${wVal ? wVal.toFixed(1) : "—"}</strong></div>
      ${wVal ? `<div class="weight-bar"><div class="weight-fill ${wClass}" style="width:${wPct}%"></div></div>` : ""}
      ${mechHtml}
    `;

    frame.append(fallback, peek);

    const titleEl = document.createElement("div");
    titleEl.className = "card-title";
    titleEl.textContent = game.title;

    const metaParts = [];
    const pStr = formatPlayers(game);
    if (pStr !== "—") metaParts.push(`${pStr}p`);
    const ptStr = formatPlaytime(game);
    if (ptStr !== "—") metaParts.push(ptStr.replace(" min", "m"));
    if (game.weight) metaParts.push(`⚖ ${game.weight.toFixed(1)}`);
    const metaEl = document.createElement("div");
    metaEl.className = "card-meta";
    metaEl.textContent = metaParts.join(" · ");

    card.append(frame, titleEl, metaEl);
    const openItem = () => {
      state.openedViaRandom = false;
      if (game.is_collection) openCollectionModal(game.collection_id);
      else openModal(game.bgg_id);
    };
    card.addEventListener("click", openItem);
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openItem();
      }
    });
    return card;
  }

  const TIER_SECTIONS = [
    { key: "Favorite", label: "★ Favorites" },
    { key: "Always Happy to Play", label: "Always Happy to Play" },
    { key: "Situational", label: "Situational" },
    { key: "Unplayed / Unranked", label: "Unplayed / Unranked" },
  ];

  function renderGrid() {
    els.liveCount.textContent = `Showing ${state.filteredGames.length} of ${state.games.length}`;
    if (els.quickPickCount) {
      els.quickPickCount.textContent = `${state.filteredGames.length} matching game${state.filteredGames.length === 1 ? "" : "s"}`;
    }
    els.gameGrid.innerHTML = "";
    els.emptyState.hidden = state.filteredGames.length > 0;

    if (!state.groupByTier) {
      els.gameGrid.className = "game-grid";
      const frag = document.createDocumentFragment();
      for (const game of state.filteredGames) {
        frag.appendChild(createGameCard(game));
      }
      els.gameGrid.appendChild(frag);
      return;
    }

    els.gameGrid.className = "tier-sections";
    const buckets = new Map(TIER_SECTIONS.map((t) => [t.key, []]));
    for (const game of state.filteredGames) {
      const tKey = buckets.has(game.tier) ? game.tier : "Unplayed / Unranked";
      buckets.get(tKey).push(game);
    }

    const frag = document.createDocumentFragment();
    for (const t of TIER_SECTIONS) {
      const items = buckets.get(t.key) || [];
      if (items.length === 0) continue;
      const section = document.createElement("section");
      section.className = "tier-section";
      const header = document.createElement("div");
      header.className = "tier-section-header";
      const h2 = document.createElement("h2");
      h2.className = "tier-section-title";
      h2.textContent = t.label;
      const cnt = document.createElement("span");
      cnt.className = "tier-section-count";
      cnt.textContent = String(items.length);
      header.append(h2, cnt);

      const grid = document.createElement("div");
      grid.className = "game-grid";
      items.forEach((g) => grid.appendChild(createGameCard(g)));
      section.append(header, grid);
      frag.appendChild(section);
    }
    els.gameGrid.appendChild(frag);
  }

  function renderMechanicsMenu() {
    els.mechSection.hidden = state.mechanicsFilter.length === 0;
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

  function renderModalArt(item) {
    els.modalArtFallback.hidden = true;
    els.modalArtFallback.textContent = item.title;
    if (item.is_collection && item.cover_images && item.cover_images.length > 1) {
      els.modalCover.hidden = true;
      els.modalMosaic.hidden = false;
      els.modalMosaic.innerHTML = "";
      item.cover_images.slice(0, 4).forEach((src) => {
        const mImg = document.createElement("img");
        mImg.src = src;
        mImg.alt = item.title;
        els.modalMosaic.appendChild(mImg);
      });
    } else {
      els.modalMosaic.hidden = true;
      els.modalCover.hidden = false;
      els.modalCover.src = item.image;
      els.modalCover.alt = item.title;
      els.modalCover.onerror = () => {
        els.modalCover.hidden = true;
        els.modalArtFallback.hidden = false;
      };
    }
  }

  function findGameById(bggId) {
    const direct = state.games.find((g) => !g.is_collection && g.bgg_id === bggId);
    if (direct) return { game: direct, parentCollection: null };
    for (const item of state.games) {
      if (item.is_collection && item.collection_games) {
        const member = item.collection_games.find((m) => m.bgg_id === bggId);
        if (member) return { game: member, parentCollection: item };
      }
    }
    return null;
  }

  function buildModalStatsHtml(item, isCol) {
    const minP = item.min_players || 0;
    const maxP = item.max_players || 0;
    const best = item.best_players || [];
    const rec = item.recommended_players || [];
    const notRec = item.not_recommended_players || [];
    let stripHtml = "";
    if (minP > 0 && maxP >= minP) {
      const chips = [];
      const cap = Math.min(maxP, 8);
      for (let p = minP; p <= cap; p++) {
        let cls = "p-chip";
        let label = String(p);
        if (best.includes(p)) { cls += " p-best"; label += "★"; }
        else if (rec.includes(p)) cls += " p-rec";
        else if (notRec.includes(p)) cls += " p-notrec";
        chips.push(`<span class="${cls}">${label}</span>`);
      }
      if (maxP > 8) chips.push(`<span class="p-chip">${cap + 1}–${maxP}</span>`);
      stripHtml = `<div class="player-strip">${chips.join("")}</div>`;
      if (best.length || rec.length || notRec.length) {
        stripHtml += '<div class="p-legend">★ Best · Green Rec · Struck Not Rec</div>';
      }
    }

    const wVal = item.weight || 0;
    const wLabel = wVal ? (wVal < 2.0 ? "Light" : wVal <= 3.2 ? "Medium" : "Heavy") : "";
    const wClass = wVal < 2.0 ? "weight-light" : wVal <= 3.2 ? "weight-med" : "weight-heavy";
    const wPct = wVal ? Math.min(100, Math.round((wVal / 5) * 100)) : 0;
    const weightBar = wVal ? `<div class="weight-bar"><div class="weight-fill ${wClass}" style="width:${wPct}%"></div></div>` : "";

    return `
      <div class="stat-box" style="grid-column: span 2;">
        <div class="stat-label">Players</div>
        <div class="stat-value">${formatPlayers(item)}</div>
        ${stripHtml}
      </div>
      <div class="stat-box"><div class="stat-label">Playtime</div><div class="stat-value">${formatPlaytime(item)}</div></div>
      <div class="stat-box"><div class="stat-label">${isCol ? "Avg Rating" : "BGG Rating"}</div><div class="stat-value">${item.bgg_rating ? item.bgg_rating.toFixed(1) : "—"}</div></div>
      <div class="stat-box">
        <div class="stat-label">${isCol ? "Avg Weight" : "Weight"}</div>
        <div class="stat-value">${wVal ? `${wVal.toFixed(1)} / 5 · ${wLabel}` : "—"}</div>
        ${weightBar}
      </div>
    `;
  }

  function renderModalMechanics(item) {
    const mechs = item.mechanics || [];
    els.modalMechanicsWrap.hidden = mechs.length === 0;
    els.modalMechanics.innerHTML = "";
    mechs.forEach((m) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "credit-pill";
      btn.textContent = m;
      btn.addEventListener("click", () => {
        state.mechanics.add(m);
        closeModal();
        syncControlsFromState();
        onFiltersChanged();
      });
      els.modalMechanics.appendChild(btn);
    });
  }

  function openCollectionModal(collectionId) {
    const col = state.games.find((g) => g.is_collection && g.collection_id === collectionId);
    if (!col) return;
    state.activeCollectionId = collectionId;
    state.activeGameId = null;
    state.parentCollection = null;

    els.modalBackColBtn.hidden = true;
    renderModalArt(col);

    els.modalTier.textContent = col.tier || "Unplayed / Unranked";
    els.modalTier.classList.toggle("tier-fav", col.tier === "Favorite");
    els.modalPlayed.textContent = `Collection · ${(col.collection_games || []).length} games`;
    els.modalTitle.textContent = col.title;
    els.modalMetaLine.textContent = col.year_published ? `Latest release ${col.year_published}` : "";

    els.modalStats.innerHTML = buildModalStatsHtml(col, true);

    const notes = (col.public_notes || "").trim();
    els.modalNotesWrap.hidden = !notes;
    els.modalNotes.textContent = notes;

    const members = col.collection_games || [];
    els.modalCollectionWrap.hidden = members.length === 0;
    els.modalCollectionGames.innerHTML = "";
    members.forEach((member) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "collection-member-card";
      const thumb = document.createElement("div");
      thumb.className = "exp-thumb";
      const img = document.createElement("img");
      img.src = member.image;
      img.alt = member.title;
      img.loading = "lazy";
      img.onerror = () => { img.hidden = true; };
      thumb.appendChild(img);
      const t = document.createElement("div");
      t.className = "exp-title";
      t.textContent = member.title;
      const meta = document.createElement("div");
      meta.className = "collection-member-meta";
      meta.textContent = `${formatPlayers(member)}p · ${member.bgg_rating ? member.bgg_rating.toFixed(1) : "—"}★`;
      btn.append(thumb, t, meta);
      btn.addEventListener("click", () => openModal(member.bgg_id, col));
      els.modalCollectionGames.appendChild(btn);
    });

    renderModalCredits(col);
    renderModalMechanics(col);

    els.modalExpansionsWrap.hidden = true;
    els.modalBggLink.hidden = true;
    updateModalFooterButtons();

    els.spotlightBackdrop.hidden = false;
    document.body.classList.add("modal-open");
    syncHash();
  }

  function updateModalFooterButtons() {
    const canRoll = state.filteredGames.length > 1;
    els.modalRollAgainBtn.hidden = !canRoll;
    els.modalRollAgainBtn.classList.toggle("btn-accent", state.openedViaRandom);
    els.modalRollAgainBtn.classList.toggle("btn-secondary", !state.openedViaRandom);
    els.modalCopyLinkBtn.textContent = "Copy Link";
  }

  function renderModalCredits(item) {
    const designers = item.designers || [];
    const publishers = item.publishers || [];
    els.modalCreditsWrap.hidden = designers.length === 0 && publishers.length === 0;
    els.modalCredits.innerHTML = "";
    designers.forEach((d) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "credit-pill";
      btn.textContent = `Designer: ${d}`;
      btn.addEventListener("click", () => {
        state.designer = d;
        closeModal();
        syncControlsFromState();
        onFiltersChanged();
      });
      els.modalCredits.appendChild(btn);
    });
    publishers.forEach((p) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "credit-pill";
      btn.textContent = `Publisher: ${p}`;
      btn.addEventListener("click", () => {
        state.publisher = p;
        closeModal();
        syncControlsFromState();
        onFiltersChanged();
      });
      els.modalCredits.appendChild(btn);
    });
  }

  function openModal(bggId, parentCol = null) {
    const found = findGameById(bggId);
    if (!found) return;
    const game = found.game;
    const backCol = parentCol || found.parentCollection;

    state.activeGameId = bggId;
    state.activeCollectionId = null;
    state.parentCollection = backCol;

    if (backCol) {
      els.modalBackColBtn.hidden = false;
      els.modalBackColBtn.textContent = `← Back to ${backCol.title}`;
      els.modalBackColBtn.onclick = () => openCollectionModal(backCol.collection_id);
    } else {
      els.modalBackColBtn.hidden = true;
    }

    renderModalArt(game);

    els.modalTier.textContent = game.tier || "Unplayed / Unranked";
    els.modalTier.classList.toggle("tier-fav", game.tier === "Favorite");
    if (game.played) {
      els.modalPlayed.textContent = "Played";
    } else if (game.want_to_table_rank && game.want_to_table_rank < 9999) {
      els.modalPlayed.textContent = `Want to Table #${game.want_to_table_rank}`;
    } else {
      els.modalPlayed.textContent = "Unplayed";
    }
    els.modalTitle.textContent = game.title;
    const pubText = game.publishers && game.publishers.length ? game.publishers.join(", ") : "";
    const metaParts = [];
    if (game.year_published) metaParts.push(`Published ${game.year_published}`);
    if (pubText) metaParts.push(pubText);
    els.modalMetaLine.textContent = metaParts.join(" · ");

    els.modalStats.innerHTML = buildModalStatsHtml(game, false);

    const notes = (game.public_notes || "").trim();
    els.modalNotesWrap.hidden = !notes;
    els.modalNotes.textContent = notes;

    els.modalCollectionWrap.hidden = true;
    renderModalCredits(game);
    renderModalMechanics(game);

    const exps = game.expansions || [];
    els.modalExpansionsWrap.hidden = exps.length === 0;
    els.modalExpansions.innerHTML = "";
    exps.forEach((exp) => {
      const card = document.createElement("a");
      card.className = "exp-card";
      card.href = `https://boardgamegeek.com/boardgame/${exp.bgg_id}`;
      card.target = "_blank";
      card.rel = "noopener noreferrer";
      card.title = `${exp.title} — View on BoardGameGeek`;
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
      t.textContent = `${exp.title} ↗`;
      card.append(thumb, t);
      els.modalExpansions.appendChild(card);
    });

    els.modalBggLink.hidden = false;
    els.modalBggLink.href = `https://boardgamegeek.com/boardgame/${game.bgg_id}`;
    updateModalFooterButtons();
    els.spotlightBackdrop.hidden = false;
    document.body.classList.add("modal-open");
    syncHash();
  }

  function closeModal() {
    if (els.spotlightBackdrop.hidden) return;
    els.spotlightBackdrop.hidden = true;
    document.body.classList.remove("modal-open");
    state.activeGameId = null;
    state.activeCollectionId = null;
    state.parentCollection = null;
    syncHash();
  }

  function navigateModal(delta) {
    if (state.filteredGames.length === 0) return;
    if (!state.activeGameId && !state.activeCollectionId) return;
    const idx = state.filteredGames.findIndex((g) =>
      state.activeCollectionId
        ? g.is_collection && g.collection_id === state.activeCollectionId
        : !g.is_collection && g.bgg_id === state.activeGameId
    );
    const nextIdx = idx === -1 ? 0 : (idx + delta + state.filteredGames.length) % state.filteredGames.length;
    const target = state.filteredGames[nextIdx];
    if (target.is_collection) openCollectionModal(target.collection_id);
    else openModal(target.bgg_id);
  }

  function pickRandomGame(excludeCurrent = false) {
    if (state.filteredGames.length === 0) return;
    let pool = state.filteredGames;
    if (excludeCurrent && pool.length > 1 && (state.activeGameId || state.activeCollectionId)) {
      const filteredPool = pool.filter((g) =>
        state.activeCollectionId
          ? !(g.is_collection && g.collection_id === state.activeCollectionId)
          : !(!g.is_collection && g.bgg_id === state.activeGameId)
      );
      if (filteredPool.length > 0) pool = filteredPool;
    }
    const idx = Math.floor(Math.random() * pool.length);
    const target = pool[idx];
    state.openedViaRandom = true;
    if (target.is_collection) openCollectionModal(target.collection_id);
    else openModal(target.bgg_id);
  }

  function clearAllFilters() {
    state.search = "";
    state.players = null;
    state.playerMode = "any";
    state.time = "";
    state.weight = "";
    state.publisher = "";
    state.designer = "";
    state.playedFilter = "";
    state.minRating = "";
    state.hasExpansions = false;
    state.coopOnly = false;
    state.favoritesOnly = false;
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
    renderActiveChips();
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

    els.playerMode.addEventListener("change", () => {
      state.playerMode = els.playerMode.value;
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

    els.publisherFilter.addEventListener("change", () => {
      state.publisher = els.publisherFilter.value;
      onFiltersChanged();
    });

    els.designerFilter.addEventListener("change", () => {
      state.designer = els.designerFilter.value;
      onFiltersChanged();
    });

    els.playedFilter.addEventListener("change", () => {
      state.playedFilter = els.playedFilter.value;
      if (state.playedFilter === "unplayed" && state.sort === "rank") {
        state.sort = "want_to_table";
        els.sortSelect.value = state.sort;
      } else if (state.playedFilter !== "unplayed" && state.sort === "want_to_table") {
        state.sort = "rank";
        els.sortSelect.value = state.sort;
      }
      onFiltersChanged();
    });

    els.minRatingFilter.addEventListener("change", () => {
      state.minRating = els.minRatingFilter.value;
      onFiltersChanged();
    });

    els.hasExpToggle.addEventListener("change", () => {
      state.hasExpansions = els.hasExpToggle.checked;
      onFiltersChanged();
    });

    els.coopOnlyToggle.addEventListener("change", () => {
      state.coopOnly = els.coopOnlyToggle.checked;
      onFiltersChanged();
    });

    function closeAllPopovers() {
      els.filtersPopover.hidden = true;
      els.filtersDropdownBtn.setAttribute("aria-expanded", "false");
      els.quickPickPopover.hidden = true;
      els.quickPickBtn.setAttribute("aria-expanded", "false");
    }

    els.quickPickBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = els.quickPickPopover.hidden;
      closeAllPopovers();
      els.quickPickPopover.hidden = !willOpen;
      els.quickPickBtn.setAttribute("aria-expanded", String(willOpen));
    });

    els.quickPickResetBtn.addEventListener("click", () => {
      state.players = null;
      state.playerMode = "any";
      state.weight = "";
      state.time = "";
      state.coopOnly = false;
      state.playedFilter = "";
      syncControlsFromState();
      onFiltersChanged();
    });

    document.querySelectorAll(".qp-preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const preset = btn.dataset.preset;
        state.players = null;
        state.playerMode = "any";
        state.weight = "";
        state.time = "";
        state.coopOnly = false;
        state.playedFilter = "";
        if (preset === "solo") {
          state.players = "1";
        } else if (preset === "2p_quick") {
          state.players = "2";
          state.playerMode = "rec";
          state.time = "60";
        } else if (preset === "light_filler") {
          state.weight = "light";
          state.time = "30";
        } else if (preset === "coop") {
          state.coopOnly = true;
        } else if (preset === "heavy_night") {
          state.weight = "heavy";
        } else if (preset === "want_to_table") {
          state.playedFilter = "unplayed";
          state.sort = "want_to_table";
        }
        syncControlsFromState();
        onFiltersChanged();
      });
    });

    document.querySelectorAll("[data-qp-players]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const val = btn.dataset.qpPlayers || null;
        state.players = state.players === val ? null : val;
        syncControlsFromState();
        onFiltersChanged();
      });
    });

    document.querySelectorAll("[data-qp-weight]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const val = btn.dataset.qpWeight || "";
        state.weight = state.weight === val ? "" : val;
        syncControlsFromState();
        onFiltersChanged();
      });
    });

    document.querySelectorAll("[data-qp-time]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const val = btn.dataset.qpTime || "";
        state.time = state.time === val ? "" : val;
        syncControlsFromState();
        onFiltersChanged();
      });
    });

    els.quickPickRandomBtn.addEventListener("click", () => {
      closeAllPopovers();
      if (els.mobileDrawer.classList.contains("open")) closeMobileDrawer();
      pickRandomGame(false);
    });

    els.filtersDropdownBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const willOpen = els.filtersPopover.hidden;
      closeAllPopovers();
      els.filtersPopover.hidden = !willOpen;
      els.filtersDropdownBtn.setAttribute("aria-expanded", String(willOpen));
    });

    els.clearFiltersPopoverBtn.addEventListener("click", () => {
      state.time = "";
      state.weight = "";
      state.designer = "";
      state.publisher = "";
      state.playedFilter = "";
      state.minRating = "";
      state.hasExpansions = false;
      state.coopOnly = false;
      state.mechanics.clear();
      syncControlsFromState();
      onFiltersChanged();
    });

    els.sortSelect.addEventListener("change", () => {
      const prevSort = state.sort;
      state.sort = els.sortSelect.value;
      if (state.sort === "want_to_table") {
        state.playedFilter = "unplayed";
        syncControlsFromState();
      } else if (prevSort === "want_to_table" && state.sort === "rank" && state.playedFilter === "unplayed") {
        state.playedFilter = "";
        syncControlsFromState();
      }
      onFiltersChanged();
    });

    els.favToggleBtn.addEventListener("click", () => {
      state.favoritesOnly = !state.favoritesOnly;
      syncControlsFromState();
      onFiltersChanged();
    });

    els.gridViewBtn.addEventListener("click", () => {
      if (!state.groupByTier) return;
      state.groupByTier = false;
      syncControlsFromState();
      renderGrid();
      syncHash();
    });

    els.tierViewBtn.addEventListener("click", () => {
      if (state.groupByTier) return;
      state.groupByTier = true;
      syncControlsFromState();
      renderGrid();
      syncHash();
    });

    els.mechSearchInput.addEventListener("input", () => {
      const q = els.mechSearchInput.value.trim().toLowerCase();
      els.mechList.querySelectorAll(".mech-option").forEach((lbl) => {
        const txt = lbl.textContent.toLowerCase();
        lbl.hidden = Boolean(q && !txt.includes(q));
      });
    });

    document.addEventListener("click", (e) => {
      if (!els.filtersPopover.hidden && !els.filtersPopover.contains(e.target) && e.target !== els.filtersDropdownBtn) {
        els.filtersPopover.hidden = true;
        els.filtersDropdownBtn.setAttribute("aria-expanded", "false");
      }
      if (!els.quickPickPopover.hidden && !els.quickPickPopover.contains(e.target) && e.target !== els.quickPickBtn) {
        els.quickPickPopover.hidden = true;
        els.quickPickBtn.setAttribute("aria-expanded", "false");
      }
    });

    els.hideTitlesBtn.addEventListener("click", () => {
      state.hideTitles = !state.hideTitles;
      localStorage.setItem("hideTitles", state.hideTitles ? "1" : "0");
      applyHideTitlesUI();
    });

    els.randomBtn.addEventListener("click", () => pickRandomGame(false));
    els.mobileRandomBtn.addEventListener("click", () => pickRandomGame(false));
    els.modalRollAgainBtn.addEventListener("click", () => pickRandomGame(true));
    els.modalCopyLinkBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        els.modalCopyLinkBtn.textContent = "Copied!";
        setTimeout(() => { els.modalCopyLinkBtn.textContent = "Copy Link"; }, 1800);
      } catch {
        els.modalCopyLinkBtn.textContent = "Copy URL from bar";
      }
    });
    els.statsBtn.addEventListener("click", openStatsModal);
    els.mobileStatsBtn.addEventListener("click", openStatsModal);
    els.statsCloseBtn.addEventListener("click", closeStatsModal);
    els.statsBackdrop.addEventListener("click", (e) => {
      if (e.target === els.statsBackdrop) closeStatsModal();
    });
    els.challengesBtn.addEventListener("click", () => openChallengesModal());
    els.mobileChallengesBtn.addEventListener("click", () => openChallengesModal());
    els.challengesCloseBtn.addEventListener("click", closeChallengesModal);
    els.challengesBackdrop.addEventListener("click", (e) => {
      if (e.target === els.challengesBackdrop) closeChallengesModal();
    });
    els.preorderedBtn.addEventListener("click", openPreorderedModal);
    els.mobilePreorderedBtn.addEventListener("click", openPreorderedModal);
    els.preorderedCloseBtn.addEventListener("click", closePreorderedModal);
    els.preorderedBackdrop.addEventListener("click", (e) => {
      if (e.target === els.preorderedBackdrop) closePreorderedModal();
    });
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
      if (!els.preorderedBackdrop.hidden && e.key === "Escape") {
        closePreorderedModal();
        return;
      }
      if (!els.challengesBackdrop.hidden && e.key === "Escape") {
        closeChallengesModal();
        return;
      }
      if (!els.statsBackdrop.hidden && e.key === "Escape") {
        closeStatsModal();
        return;
      }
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
      if (state.activeCollectionId) openCollectionModal(state.activeCollectionId);
      else if (state.activeGameId) openModal(state.activeGameId);
      else closeModal();
      if (state.activeChallengeId) openChallengesModal(state.activeChallengeId);
      else closeChallengesModal();
      if (state.preorderedOpen && state.preordered.length) openPreorderedModal();
      else closePreorderedModal();
    });
  }

  function openStatsModal() {
    const allBaseGames = [];
    let collectionCount = 0;
    for (const item of state.games) {
      if (item.is_collection) {
        collectionCount++;
        (item.collection_games || []).forEach((m) => allBaseGames.push(m));
      } else {
        allBaseGames.push(item);
      }
    }
    const totalGames = allBaseGames.length;
    const totalExps = allBaseGames.reduce((acc, g) => acc + (g.expansions ? g.expansions.length : 0), 0);
    const playedCount = allBaseGames.filter((g) => g.played).length;
    const playedPct = totalGames ? Math.round((playedCount / totalGames) * 100) : 0;

    const ratings = allBaseGames.map((g) => g.bgg_rating || 0).filter((v) => v > 0);
    const avgRating = ratings.length ? (ratings.reduce((a, b) => a + b, 0) / ratings.length).toFixed(1) : "—";
    const weights = allBaseGames.map((g) => g.weight || 0).filter((v) => v > 0);
    const avgWeight = weights.length ? (weights.reduce((a, b) => a + b, 0) / weights.length).toFixed(2) : "—";

    const tierCounts = new Map(TIER_SECTIONS.map((t) => [t.key, 0]));
    allBaseGames.forEach((g) => {
      const k = tierCounts.has(g.tier) ? g.tier : "Unplayed / Unranked";
      tierCounts.set(k, tierCounts.get(k) + 1);
    });

    let lightCount = 0;
    let medCount = 0;
    let heavyCount = 0;
    allBaseGames.forEach((g) => {
      const w = g.weight || 0;
      if (!w) return;
      if (w < 2.0) lightCount++;
      else if (w <= 3.2) medCount++;
      else heavyCount++;
    });
    const weightedTotal = lightCount + medCount + heavyCount;

    const desCounts = new Map();
    const pubCounts = new Map();
    allBaseGames.forEach((g) => {
      (g.designers || []).forEach((d) => desCounts.set(d, (desCounts.get(d) || 0) + 1));
      (g.publishers || []).forEach((p) => pubCounts.set(p, (pubCounts.get(p) || 0) + 1));
    });
    const topDes = Array.from(desCounts.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 6);
    const topPub = Array.from(pubCounts.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 6);

    const barRow = (label, count, denom, fillCls = "") => {
      const pct = denom ? Math.round((count / denom) * 100) : 0;
      return `
        <div class="stats-bar-row">
          <div class="stats-bar-head"><span>${label}</span><strong>${count} (${pct}%)</strong></div>
          <div class="stats-bar-track"><div class="stats-bar-fill ${fillCls}" style="width:${pct}%"></div></div>
        </div>
      `;
    };

    els.statsBody.innerHTML = `
      <div class="stats-kpis">
        <div class="stat-box"><div class="stat-label">Base Games</div><div class="stat-value">${totalGames}</div></div>
        <div class="stat-box"><div class="stat-label">Expansions</div><div class="stat-value">${totalExps}</div></div>
        <div class="stat-box"><div class="stat-label">Collections</div><div class="stat-value">${collectionCount}</div></div>
        <div class="stat-box"><div class="stat-label">Played</div><div class="stat-value">${playedCount} / ${totalGames} (${playedPct}%)</div></div>
        <div class="stat-box"><div class="stat-label">Avg Rating</div><div class="stat-value">${avgRating}</div></div>
        <div class="stat-box"><div class="stat-label">Avg Weight</div><div class="stat-value">${avgWeight} / 5</div></div>
      </div>
      <div class="stats-grid-2">
        <div class="stats-panel">
          <h3 class="section-label">By Tier</h3>
          ${TIER_SECTIONS.map((t) => barRow(t.label, tierCounts.get(t.key) || 0, totalGames)).join("")}
        </div>
        <div class="stats-panel">
          <h3 class="section-label">By Weight</h3>
          ${barRow("Light (< 2.0)", lightCount, weightedTotal, "weight-light")}
          ${barRow("Medium (2.0–3.2)", medCount, weightedTotal, "weight-med")}
          ${barRow("Heavy (> 3.2)", heavyCount, weightedTotal, "weight-heavy")}
        </div>
      </div>
      <div class="stats-grid-2">
        <div class="stats-panel">
          <h3 class="section-label">Top Designers (click to filter)</h3>
          <div id="statsTopDes" class="mechanic-pills"></div>
        </div>
        <div class="stats-panel">
          <h3 class="section-label">Top Publishers (click to filter)</h3>
          <div id="statsTopPub" class="mechanic-pills"></div>
        </div>
      </div>
    `;

    const desWrap = document.getElementById("statsTopDes");
    topDes.forEach(([name, count]) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "credit-pill";
      btn.textContent = `${name} (${count})`;
      btn.addEventListener("click", () => {
        state.designer = name;
        closeStatsModal();
        syncControlsFromState();
        onFiltersChanged();
      });
      desWrap.appendChild(btn);
    });

    const pubWrap = document.getElementById("statsTopPub");
    topPub.forEach(([name, count]) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "credit-pill";
      btn.textContent = `${name} (${count})`;
      btn.addEventListener("click", () => {
        state.publisher = name;
        closeStatsModal();
        syncControlsFromState();
        onFiltersChanged();
      });
      pubWrap.appendChild(btn);
    });

    els.statsBackdrop.hidden = false;
    document.body.classList.add("modal-open");
  }

  function closeStatsModal() {
    if (els.statsBackdrop.hidden) return;
    els.statsBackdrop.hidden = true;
    if (els.spotlightBackdrop.hidden && els.challengesBackdrop.hidden) {
      document.body.classList.remove("modal-open");
    }
  }

  const MEEPLE_SVG_PATH = "M12 2.2c1.55 0 2.8 1.25 2.8 2.8 0 1.05-.58 1.97-1.44 2.45l3.78 2.35c.72.45.95 1.38.52 2.11-.34.58-.99.86-1.62.72l-1.9-.42.9 7.39c.09.76-.5 1.43-1.26 1.43h-1.44c-.58 0-1.08-.4-1.21-.97L12 15.6l-1.13 4.46c-.13.57-.63.97-1.21.97H8.22c-.76 0-1.35-.67-1.26-1.43l.9-7.39-1.9.42c-.63.14-1.28-.14-1.62-.72-.43-.73-.2-1.66.52-2.11l3.78-2.35C7.78 6.97 7.2 6.05 7.2 5c0-1.55 1.25-2.8 2.8-2.8h2z";

  function openChallengesModal(challengeId = null) {
    if (!state.challenges.length) return;
    const target = state.challenges.find((c) => c.id === (challengeId || state.activeChallengeId)) || state.challenges[0];
    state.activeChallengeId = target.id;
    syncHash();

    if (state.challenges.length > 1) {
      els.challengesTabs.hidden = false;
      els.challengesTabs.innerHTML = "";
      state.challenges.forEach((ch) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `challenge-tab${ch.id === target.id ? " active" : ""}`;
        btn.textContent = ch.title;
        btn.addEventListener("click", () => openChallengesModal(ch.id));
        els.challengesTabs.appendChild(btn);
      });
    } else {
      els.challengesTabs.hidden = true;
      els.challengesTabs.innerHTML = "";
    }

    const rows = target.rows || 10;
    const cols = target.cols || 10;
    const entries = target.entries || [];
    const totalSlots = rows * cols;
    const totalPlays = entries.reduce((sum, e) => sum + Math.min(cols, Number(e.plays || 0)), 0);
    const completedGames = entries.filter((e) => Number(e.plays || 0) >= cols).length;
    const pct = totalSlots ? Math.round((totalPlays / totalSlots) * 100) : 0;

    const ownedGameIds = new Set();
    state.games.forEach((g) => {
      if (g.is_collection) (g.collection_games || []).forEach((m) => ownedGameIds.add(Number(m.bgg_id)));
      else ownedGameIds.add(Number(g.bgg_id));
    });

    els.challengesBody.innerHTML = `
      <div class="challenge-summary">
        <div class="challenge-summary-head">
          <h3 class="challenge-summary-title">${target.title}</h3>
          <span class="challenge-summary-meta">${rows}×${cols} · ${totalPlays} / ${totalSlots} plays (${pct}%) · ${completedGames}/${rows} games completed</span>
        </div>
        <div class="stats-bar-track"><div class="stats-bar-fill" style="width:${pct}%"></div></div>
      </div>
      <div class="challenge-grid" id="challengeGridRows"></div>
    `;

    const gridEl = document.getElementById("challengeGridRows");
    entries.forEach((entry, idx) => {
      const row = document.createElement("div");
      row.className = "challenge-row";

      const gameCol = document.createElement("div");
      gameCol.className = "challenge-game";
      const thumbHtml = entry.image ? `<img class="challenge-thumb" src="${entry.image}" alt="" loading="lazy" />` : "";
      const label = entry.title || `Slot ${idx + 1}`;
      if (entry.bgg_id && ownedGameIds.has(Number(entry.bgg_id))) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "challenge-game-btn";
        btn.innerHTML = `<div class="challenge-game">${thumbHtml}<span class="challenge-game-title">${label}</span></div>`;
        btn.addEventListener("click", () => {
          closeChallengesModal();
          openModal(Number(entry.bgg_id));
        });
        gameCol.appendChild(btn);
      } else {
        gameCol.innerHTML = `${thumbHtml}<span class="challenge-game-title">${label}</span>`;
      }

      const meeplesCol = document.createElement("div");
      meeplesCol.className = "challenge-meeples";
      const plays = Math.max(0, Math.min(cols, Number(entry.plays || 0)));
      const color = entry.color || "#6366f1";
      for (let m = 0; m < cols; m++) {
        const isPlayed = m < plays;
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("viewBox", "0 0 24 24");
        svg.setAttribute("class", `meeple-icon ${isPlayed ? "played" : "unplayed"}`);
        if (isPlayed) svg.style.setProperty("--meeple-color", color);
        svg.setAttribute("aria-hidden", "true");
        const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
        path.setAttribute("d", MEEPLE_SVG_PATH);
        svg.appendChild(path);
        meeplesCol.appendChild(svg);
      }

      const countCol = document.createElement("div");
      countCol.className = `challenge-row-count${plays >= cols ? " complete" : ""}`;
      countCol.textContent = `${plays}/${cols}`;

      row.append(gameCol, meeplesCol, countCol);
      gridEl.appendChild(row);
    });

    els.challengesBackdrop.hidden = false;
    document.body.classList.add("modal-open");
  }

  function closeChallengesModal() {
    if (els.challengesBackdrop.hidden) return;
    els.challengesBackdrop.hidden = true;
    state.activeChallengeId = null;
    syncHash();
    if (els.spotlightBackdrop.hidden && els.statsBackdrop.hidden && els.preorderedBackdrop.hidden) {
      document.body.classList.remove("modal-open");
    }
  }

  function openPreorderedModal() {
    if (!state.preordered.length) return;
    state.preorderedOpen = true;
    syncHash();
    els.preorderedSubtitle.textContent = `${state.preordered.length} pre-ordered / crowdfunded ${state.preordered.length === 1 ? "item" : "items"} synced from BGG`;
    els.preorderedBody.innerHTML = "";
    for (const p of state.preordered) {
      const card = document.createElement("article");
      card.className = "preordered-card";
      const metaParts = [];
      if (p.year_published) metaParts.push(String(p.year_published));
      if (p.min_players || p.max_players) {
        metaParts.push(p.min_players === p.max_players ? `${p.min_players}P` : `${p.min_players}–${p.max_players}P`);
      }
      const pt = p.playing_time || p.max_playtime || p.min_playtime;
      if (pt) metaParts.push(`${pt}m`);
      if (p.weight) metaParts.push(`${p.weight}/5`);

      card.innerHTML = `
        <div class="preordered-top">
          <img class="preordered-art" src="${p.image}" alt="${p.title}" loading="lazy" onerror="this.style.display='none'" />
          <div class="preordered-info">
            <h3 class="preordered-title">${p.title}</h3>
            <div class="preordered-badges">
              <span class="po-badge">${p.source || "Pre-order"}</span>
              ${p.expected_delivery ? `<span class="po-badge eta">ETA: ${p.expected_delivery}</span>` : ""}
              ${p.is_expansion ? `<span class="po-badge">Expansion</span>` : ""}
            </div>
            <div class="preordered-meta">${metaParts.join(" · ")}</div>
          </div>
        </div>
        ${p.public_notes ? `<p class="preordered-notes">${p.public_notes}</p>` : ""}
        <div style="margin-top:auto;">
          <a class="link-btn" href="https://boardgamegeek.com/boardgame/${p.bgg_id}" target="_blank" rel="noopener noreferrer" style="padding-left:0;">View on BGG ↗</a>
        </div>
      `;
      els.preorderedBody.appendChild(card);
    }
    els.preorderedBackdrop.hidden = false;
    document.body.classList.add("modal-open");
  }

  function closePreorderedModal() {
    if (els.preorderedBackdrop.hidden) return;
    els.preorderedBackdrop.hidden = true;
    state.preorderedOpen = false;
    syncHash();
    if (els.spotlightBackdrop.hidden && els.statsBackdrop.hidden && els.challengesBackdrop.hidden) {
      document.body.classList.remove("modal-open");
    }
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
      state.challenges = data.challenges || [];
      state.preordered = data.preordered || [];
      if (els.challengesBtn) els.challengesBtn.hidden = state.challenges.length === 0;
      if (els.mobileChallengesBtn) els.mobileChallengesBtn.hidden = state.challenges.length === 0;
      if (els.preorderedBtn) {
        els.preorderedBtn.hidden = state.preordered.length === 0;
        if (state.preordered.length > 0) els.preorderedBtn.textContent = `On the Way (${state.preordered.length})`;
      }
      if (els.mobilePreorderedBtn) {
        els.mobilePreorderedBtn.hidden = state.preordered.length === 0;
        if (state.preordered.length > 0) els.mobilePreorderedBtn.textContent = `On the Way (${state.preordered.length})`;
      }
      state.siteMeta = {
        bgg_username: data.bgg_username || "",
        home_url: data.home_url || "https://landing.kraegar.com/",
        generated_at: data.generated_at || "",
      };
      if (els.homeLink && state.siteMeta.home_url) {
        els.homeLink.href = state.siteMeta.home_url;
      }
      if (els.footerMeta) {
        const parts = [];
        if (state.siteMeta.generated_at) {
          const dt = new Date(state.siteMeta.generated_at);
          if (!Number.isNaN(dt.getTime())) {
            parts.push(`<span>Updated ${dt.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })}</span>`);
          }
        }
        if (state.siteMeta.bgg_username) {
          const u = encodeURIComponent(state.siteMeta.bgg_username);
          parts.push(`<a href="https://boardgamegeek.com/user/${u}" target="_blank" rel="noopener noreferrer">BGG Profile (${state.siteMeta.bgg_username}) ↗</a>`);
        }
        els.footerMeta.innerHTML = parts.join("");
      }
      const rankedFavs = state.games
        .filter((g) => g.tier === "Favorite" && (g.rank_order ?? 9999) < 1000)
        .sort((a, b) => (a.rank_order - b.rank_order) || a.title.localeCompare(b.title));
      state.favRankMap = new Map(rankedFavs.map((g, idx) => [itemKey(g), idx + 1]));
      state.mechanicsFilter = data.mechanics_filter || [];
      const rawPubFilter = data.publishers_filter || [];
      if (rawPubFilter.length > 0) {
        state.publishersFilter = rawPubFilter;
      } else {
        const pubSet = new Set();
        state.games.forEach((g) => (g.publishers || []).forEach((p) => pubSet.add(p)));
        state.publishersFilter = Array.from(pubSet).sort((a, b) => a.localeCompare(b));
      }
      const rawDesFilter = data.designers_filter || [];
      if (rawDesFilter.length > 0) {
        state.designersFilter = rawDesFilter;
      } else {
        const desSet = new Set();
        state.games.forEach((g) => (g.designers || []).forEach((d) => desSet.add(d)));
        state.designersFilter = Array.from(desSet).sort((a, b) => a.localeCompare(b));
      }
    } catch (err) {
      els.liveCount.textContent = "Failed to load games.json";
      console.error(err);
      return;
    }

    els.publisherFilter.innerHTML = '<option value="">Any Publisher</option>' +
      state.publishersFilter.map((p) => `<option value="${p.replace(/"/g, "&quot;")}">${p}</option>`).join("");
    els.designerFilter.innerHTML = '<option value="">Any Designer</option>' +
      state.designersFilter.map((d) => `<option value="${d.replace(/"/g, "&quot;")}">${d}</option>`).join("");
    renderMechanicsMenu();
    syncControlsFromState();
    filterAndSort();
    renderGrid();

    if (state.activeCollectionId) {
      openCollectionModal(state.activeCollectionId);
    } else if (state.activeGameId) {
      openModal(state.activeGameId);
    }
    if (state.activeChallengeId && state.challenges.length) {
      openChallengesModal(state.activeChallengeId);
    }
    if (state.preorderedOpen && state.preordered.length) {
      openPreorderedModal();
    }
  }

  init();
})();
