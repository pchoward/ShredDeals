(function (root, factory) {
    const api = factory();
    if (typeof module === "object" && module.exports) module.exports = api;
    root.ShredNavigation = api;
    if (root.document) {
        const start = () => { root.shredApp = api.mount(root, JSON.parse(root.document.getElementById("sportConfig").textContent)); };
        if (root.document.readyState === "loading") root.document.addEventListener("DOMContentLoaded", start);
        else start();
    }
})(typeof window !== "undefined" ? window : globalThis, function () {
    "use strict";
    const NAV_KEYS = ["sport", "discipline", "view", "scope"];
    function state(url, config) {
        const parsed = new URL(url);
        const sport = config.sports.find(item => item.id === parsed.searchParams.get("sport")) || config.sports.find(item => item.id === config.defaultSport);
        const view = parsed.searchParams.get("view");
        const scope = (config.exploreScopes || []).find(item => item.sport === sport.id && item.id === parsed.searchParams.get("scope"));
        const globalSearch = view === "search" && Boolean((parsed.searchParams.get("q") || "").trim());
        return { sport, scope: view === "explore" ? scope : null, globalSearch };
    }
    function clearCatalogQuery(params, config) {
        const keys = new Set(config.skateQueryKeys || []);
        // Technical URL parameters use each configured sport's namespace.
        // Do not serialize field names into index.html: another sport can add
        // a facet without making the checked-in shell stale after a merge.
        const prefixes = config.sports.map(sport => sport.id + "_");
        if (config.sports.some(sport => sport.id === "snowboard")) prefixes.push("snow_");
        Array.from(params.keys()).forEach(key => {
            if (key.startsWith("ex_") || key.startsWith("gs_") || keys.has(key) || prefixes.some(prefix => key.startsWith(prefix))) params.delete(key);
        });
    }
    function navigate(url, config, sportId) {
        const next = new URL(url);
        const sport = config.sports.find(item => item.id === sportId) || config.sports.find(item => item.id === config.defaultSport);
        // Filters belong to one catalog: moving to another sport's catalog
        // starts fresh. A sport without a catalog keeps them for the way back.
        const currentState = state(url, config);
        const current = currentState.sport;
        if ((current.id !== sport.id || currentState.scope || currentState.globalSearch) && hasCatalog(current) && hasCatalog(sport)) clearCatalogQuery(next.searchParams, config);
        if (currentState.globalSearch) next.searchParams.delete("q");
        next.searchParams.set("sport", sport.id);
        next.searchParams.delete("discipline");
        next.searchParams.delete("view");
        next.searchParams.delete("scope");
        return next;
    }
    // Global category navigation starts fresh; sidebar category facets do not.
    function categoryURL(url, config, sportId, slug) {
        const next = navigate(url, config, sportId);
        clearCatalogQuery(next.searchParams, config);
        next.searchParams.set('type', slug);
        return next;
    }
    function baseCategoryCounts(rows) {
        const counts = {all: 0};
        for (const row of rows) {
            const data = row.dataset || row;
            if (data.removed === '1') continue;
            const part = data.part;
            if (!part || part === 'all') continue;
            counts.all += 1;
            counts[part] = (counts[part] || 0) + 1;
        }
        return counts;
    }
    // A sport with a catalog page shows it in the frame; the rest show an unavailable message.
    function catalogURL(url, config, sportId) {
        const parent = new URL(url);
        const sport = config.sports.find(item => item.id === sportId);
        const selected = state(url, config);
        const next = new URL(selected.scope && selected.sport.id === sportId ? selected.scope.catalog : sport.catalog, parent);
        next.search = parent.search;
        NAV_KEYS.forEach(key => next.searchParams.delete(key));
        next.hash = parent.hash;
        return next;
    }
    function skateURL(url, config) { return catalogURL(url, config, "skate"); }
    function hasCatalog(sport) { return !!(sport && sport.catalog); }
    function mergeSkateURL(parentURL, childURL, config, sportId) {
        const parent = new URL(parentURL);
        const child = new URL(childURL);
        const expected = catalogURL(parentURL, config, sportId || "skate");
        if (child.origin !== parent.origin || child.pathname !== expected.pathname) throw new Error("Unexpected child URL");
        // Remove only production-owned keys. Unknown legacy/analytics parameters
        // survive even when the embedded app's normalizer does not know them.
        clearCatalogQuery(parent.searchParams, config);
        const incomingKeys = new Set(child.searchParams.keys());
        incomingKeys.forEach(key => { if (!NAV_KEYS.includes(key)) parent.searchParams.delete(key); });
        child.searchParams.forEach((value, key) => { if (!NAV_KEYS.includes(key)) parent.searchParams.append(key, value); });
        parent.searchParams.delete("discipline");
        parent.hash = child.hash;
        return parent;
    }
    function nextIndex(index, key, length) {
        if (key === "Home") return 0;
        if (key === "End") return length - 1;
        if (key === "ArrowRight") return (index + 1) % length;
        if (key === "ArrowLeft") return (index - 1 + length) % length;
        return null;
    }
    function mountTopDeals(win, config) {
        const doc = win.document;
        const panel = doc.getElementById("topDeals");
        const grid = doc.getElementById("topDealGrid");
        const status = doc.getElementById("topDealStatus");
        const modes = doc.getElementById("topDealModes");
        const budgets = doc.getElementById("topDealBudget");
        const sportsField = doc.getElementById("topDealSports");
        const resetButton = doc.getElementById("topDealReset");
        const sports = new Map(config.sports.filter(sport => sport.id !== "top")
            .map(sport => [sport.id, sport.label]));
        const selected = new Set(sports.keys());
        const sportControls = [];
        const money = new Intl.NumberFormat("en-US", { style:"currency", currency:"USD" });
        const normKey = (name, store) => String(name || "").trim().toLowerCase() + "\0" + String(store || "").trim().toLowerCase();
        let mode = "all", budget = "all", feed, loading;
        let searchQuery = "", searchKeys = null, searchTotal = 0, searchPending = false;
        function element(tag, className, content) {
            const node = doc.createElement(tag);
            node.className = className;
            if (content != null) node.textContent = content;
            return node;
        }
        function webURL(value) {
            try {
                const url = new URL(value);
                return ["https:", "http:"].includes(url.protocol) ? url.href : null;
            } catch (_) { return null; }
        }
        function isNewToday(deal) {
            const day = feed && typeof feed.date === "string" ? feed.date : "";
            return Boolean(day) && (deal.found === day || deal.dropped === day);
        }
        function matchesBudget(deal) {
            if (budget === "all") return true;
            const max = Number(budget);
            const price = Number(deal.price);
            return Number.isFinite(max) && Number.isFinite(price) && price <= max;
        }
        function card(deal) {
            const link = element("a", "top-deal-card");
            link.href = webURL(deal.url);
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            const photo = element("div", "top-deal-photo", "No photo");
            photo.setAttribute("aria-hidden", "true");
            const image = webURL(deal.image);
            if (image) {
                const img = element("img", "");
                img.alt = "";
                img.loading = "lazy";
                img.addEventListener("load", () => { photo.replaceChildren(img); }, { once:true });
                img.addEventListener("error", () => img.remove(), { once:true });
                img.src = image;
                photo.append(img);
            }
            const tag = element("span", "top-deal-tag", sports.get(deal.sport) + " · " + deal.heading);
            tag.dataset.sport = deal.sport;
            const details = element("div", "top-deal-details");
            details.append(tag, element("div", "top-deal-store", deal.store),
                element("h3", "top-deal-name", deal.name));
            const price = element("div", "top-deal-pricing");
            price.append(element("strong", "top-deal-percent", "↓ " + deal.percent + "%"),
                element("span", "top-deal-price",
                    "Was " + money.format(deal.was) + " · Now " + money.format(deal.price)));
            details.append(price);
            if (deal.all_time_low) details.append(element("span", "top-deal-badge top-deal-badge-low", "All-time low"));
            if (deal.price_drop) details.append(element("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
            if (feed && feed.date && deal.found === feed.date) {
                details.append(element("span", "top-deal-badge top-deal-badge-new", "New today"));
            } else if (feed && feed.date && deal.dropped === feed.date && !deal.price_drop) {
                details.append(element("span", "top-deal-badge top-deal-badge-drop", "Dropped today"));
            }
            link.append(photo, details);
            return link;
        }
        const allSportsButton = element("button", "top-deal-all-sports", "All sports");
        allSportsButton.id = "topDealAllSports";
        allSportsButton.type = "button";
        allSportsButton.setAttribute("aria-pressed", "true");
        function mountTopPromos() {
            const strip = doc.getElementById("topPromoStrip");
            if (!strip) return { paint() {}, closePopups() {} };
            const title = doc.getElementById("topPromoTitle");
            const toggle = doc.getElementById("topPromoToggle");
            const row = doc.getElementById("topPromoRow");
            const rail = doc.getElementById("topPromoOffers");
            const advance = doc.getElementById("topPromoAdvance");
            const statusNode = doc.getElementById("topPromoStatus");
            const details = doc.getElementById("topPromoDetails");
            const copied = doc.getElementById("topPromoCopied");
            const dismissKey = "shreddeals.promo-dismissed";
            const collapseKey = "shreddeals.promo-strip-collapsed";
            const sitewideWords = new Set(["sitewide", "storewide", "site-wide", "store-wide"]);
            const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
            const hover = win.matchMedia ? win.matchMedia("(hover: hover)") : { matches: false };

            function readStore(key, fallback) {
                try {
                    const raw = win.localStorage && win.localStorage.getItem(key);
                    return raw == null ? fallback : JSON.parse(raw);
                } catch (_) { return fallback; }
            }
            function writeStore(key, value) {
                try { if (win.localStorage) win.localStorage.setItem(key, JSON.stringify(value)); } catch (_) {}
            }
            function promoIdentity(store, code) {
                return "[" + JSON.stringify(store) + ", " + JSON.stringify(code) + "]";
            }
            function loadDismissed() {
                const stored = readStore(dismissKey, []);
                const set = new Set();
                if (!Array.isArray(stored)) return set;
                for (const item of stored) {
                    if (typeof item !== "string") continue;
                    set.add(item);
                    try {
                        const parsed = JSON.parse(item);
                        if (Array.isArray(parsed) && parsed.length === 2) {
                            set.add(promoIdentity(String(parsed[0] || ""), String(parsed[1] || "")));
                        }
                    } catch (_) {}
                }
                return set;
            }
            let collapsed = readStore(collapseKey, false) === true;
            let lastPromos = [];
            let lastSelected = selected;
            let activeNodes = [];
            let detailButton = null;
            let copyTimer = null;
            let closeTimer = null;

            function parseIsoDate(raw) {
                if (!raw || !/^\d{4}-\d{2}-\d{2}$/.test(raw)) return null;
                const [y, m, d] = raw.split("-").map(Number);
                const dt = new Date(y, m - 1, d);
                if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return null;
                return dt;
            }
            function isSitewidePromo(promo) {
                const kind = String(promo.kind || "").trim().toLowerCase();
                if (kind === "sitewide_auto" || kind === "sitewide_code") return true;
                for (const key of ["reach", "applies_to"]) {
                    if (sitewideWords.has(String(promo[key] || "").trim().toLowerCase())) return true;
                }
                const tiers = Array.isArray(promo.tiers) ? promo.tiers : [];
                return tiers.length === 1 && sitewideWords.has(String(tiers[0]?.on || "").trim().toLowerCase());
            }
            function isExtraPromo(promo) {
                if (promo.extra) return true;
                if (String(promo.kind || "").trim().toLowerCase() === "extra_on_sale") return true;
                const tiers = Array.isArray(promo.tiers) ? promo.tiers : [];
                return tiers.length === 1 && Boolean(tiers[0]?.extra);
            }
            function formatHeadline(promo, sitewide, extra) {
                if (typeof promo.headline === "string" && promo.headline.trim()) return promo.headline.trim();
                const tiers = Array.isArray(promo.tiers) ? promo.tiers : [];
                const upTo = Boolean(promo.up_to || tiers.length > 1);
                let base = "Discount";
                if (promo.percent) base = promo.percent + "% off";
                else if (promo.amount) base = "$" + promo.amount + " off";
                if (upTo && base !== "Discount") base = "Up to " + base;
                if (extra && !upTo && base !== "Discount" && !base.toLowerCase().startsWith("extra ")) {
                    base = "Extra " + base;
                }
                if (sitewide && base !== "Discount") return base + " sitewide";
                const reach = String(promo.reach || "").trim().toLowerCase();
                if (reach === "sale items" && base !== "Discount") return base + " sale";
                if (promo.minimum && !promo.applies_to && !promo.reach && base !== "Discount") {
                    return base + " $" + promo.minimum + "+";
                }
                return base;
            }
            function formatDescription(promo) {
                if (typeof promo.description === "string" && promo.description.trim()) return promo.description.trim();
                const tiers = Array.isArray(promo.tiers) ? promo.tiers : [];
                let text = "";
                if (promo.auto && tiers.length) {
                    text = tiers.map(tier =>
                        ((tier.extra ? "extra " : "") + tier.percent + "% off " + (tier.on || "")).trim()
                    ).join(", ");
                    if (text) text = text[0].toUpperCase() + text.slice(1);
                } else {
                    if (promo.percent) text = promo.percent + "% off";
                    else if (promo.amount) text = "$" + promo.amount + " off";
                    else text = "Discount";
                    if (promo.up_to && text !== "Discount") text = "Up to " + text;
                    if (promo.applies_to) text += " " + promo.applies_to;
                    else if (promo.reach) text += " " + promo.reach;
                    if (promo.minimum) text += ", orders $" + promo.minimum + "+";
                }
                const endDate = parseIsoDate(String(promo.ends || ""));
                if (endDate) text += ", until " + months[endDate.getMonth()] + " " + endDate.getDate();
                return text;
            }
            function hidePopup(popup) {
                popup.hidePopover?.();
                popup.hidden = true;
            }
            function positionPopup(popup, anchor) {
                popup.hidden = false;
                popup.showPopover?.();
                const rect = anchor.getBoundingClientRect();
                const left = Math.max(8, Math.min(rect.left, doc.documentElement.clientWidth - popup.offsetWidth - 8));
                const below = rect.bottom + 4;
                popup.style.left = left + "px";
                popup.style.top = (below + popup.offsetHeight <= win.innerHeight
                    ? below : Math.max(8, rect.top - popup.offsetHeight - 4)) + "px";
            }
            function closeDetails() {
                clearTimeout(closeTimer);
                detailButton?.setAttribute("aria-expanded", "false");
                detailButton = null;
                hidePopup(details);
            }
            function closePopups() {
                closeDetails();
                clearTimeout(copyTimer);
                hidePopup(copied);
            }
            function openDetails(button) {
                closeDetails();
                hidePopup(copied);
                detailButton = button;
                button.setAttribute("aria-expanded", "true");
                details.textContent = button.dataset.promoDetails || "";
                positionPopup(details, button);
            }
            function overflow() {
                const edge = rail.getBoundingClientRect().right + 1;
                const remaining = row.hidden ? 0 : activeNodes.filter(node => node.getBoundingClientRect().right > edge).length;
                if (!remaining && doc.activeElement === advance) rail.focus({ preventScroll: true });
                advance.hidden = remaining === 0;
                advance.textContent = "→ " + remaining + " more";
                advance.setAttribute("aria-label", "Scroll to " + remaining + " more offers");
            }
            function sortPromos(list) {
                return list.slice().sort((a, b) => {
                    const aAuto = Boolean(a.auto && !a.code);
                    const bAuto = Boolean(b.auto && !b.code);
                    const aSite = isSitewidePromo(a);
                    const bSite = isSitewidePromo(b);
                    const rank = (site, auto) => (site && auto ? 0 : (site ? 1 : (auto ? 2 : 3)));
                    return (rank(aSite, aAuto) - rank(bSite, bAuto))
                        || ((Number(b.percent) || 0) - (Number(a.percent) || 0))
                        || ((Number(b.amount) || 0) - (Number(a.amount) || 0))
                        || String(a.store || "").localeCompare(String(b.store || ""), undefined, { sensitivity: "base" });
                });
            }
            function buildOffer(promo, todayDate) {
                const store = String(promo.store || "").trim();
                const code = String(promo.code || "").trim();
                const automatic = Boolean(!code && promo.auto);
                const href = webURL(promo.url);
                if (!store || !(code || automatic) || !href) return null;
                const ends = String(promo.ends || "").trim();
                const sitewide = isSitewidePromo(promo);
                const extra = isExtraPromo(promo);
                const req = String(promo.requirement || "").trim().toLowerCase();
                const isMember = req === "free_account" || String(promo.kind || "").trim().toLowerCase() === "member_full_price";
                const identity = promoIdentity(store, code);
                const headline = formatHeadline(promo, sitewide, extra);
                const description = formatDescription(promo);

                const offer = element("div", "promo-offer " + (automatic ? "promo-automatic" : "promo-code") + (isMember ? " promo-member" : ""));
                offer.dataset.promoId = identity;
                offer.dataset.store = store;
                offer.dataset.ends = ends;

                const link = element("a", "", store);
                link.href = href;
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                offer.append(link, element("span", "promo-headline", headline));

                if (automatic) {
                    offer.append(element("span", "promo-no-code", "No code"));
                } else {
                    const copyBtn = element("button", "");
                    copyBtn.type = "button";
                    copyBtn.setAttribute("data-copy-promo", "");
                    copyBtn.setAttribute("aria-label", "Copy code " + code);
                    copyBtn.append(element("code", "", code));
                    offer.append(copyBtn);
                }
                if (isMember) {
                    offer.append(element("span", "promo-tag promo-tag-member", "Free account"));
                }
                const endDate = parseIsoDate(ends);
                if (endDate) {
                    const daysLeft = Math.round((endDate.getTime() - todayDate.getTime()) / 86400000);
                    if (daysLeft === 0 || daysLeft === 1) {
                        offer.append(element("span", "promo-tag promo-tag-urgent", daysLeft === 0 ? "Ends today" : "Ends tomorrow"));
                    }
                }
                const sportNames = Array.isArray(promo.sports)
                    ? promo.sports.map(id => sports.get(id)).filter(Boolean)
                    : [];
                const needsDetails = description.toLowerCase() !== headline.toLowerCase() || isMember || sportNames.length > 0;
                if (needsDetails) {
                    const parts = [description];
                    if (isMember && !description.toLowerCase().includes("free account")) {
                        parts.push("Free store account required");
                    }
                    if (sportNames.length) parts.push(sportNames.join(" · "));
                    parts.push("Applied at checkout");
                    const infoBtn = element("button", "", "ⓘ");
                    infoBtn.type = "button";
                    infoBtn.dataset.promoDetails = parts.join(" · ");
                    infoBtn.setAttribute("aria-label", store + " offer details");
                    infoBtn.setAttribute("aria-expanded", "false");
                    infoBtn.setAttribute("aria-controls", "topPromoDetails");
                    offer.append(infoBtn);
                }
                const dismissBtn = element("button", "", "×");
                dismissBtn.type = "button";
                dismissBtn.setAttribute("data-dismiss-promo", "");
                dismissBtn.setAttribute("aria-label", "Hide " + store + " offer");
                offer.append(dismissBtn);
                return offer;
            }
            function paintPromos(promos, selectedSports) {
                lastPromos = Array.isArray(promos) ? promos : [];
                lastSelected = selectedSports || selected;
                closePopups();
                const now = new Date();
                const todayDate = new Date(now.getFullYear(), now.getMonth(), now.getDate());
                const today = [now.getFullYear(), now.getMonth() + 1, now.getDate()]
                    .map(v => String(v).padStart(2, "0")).join("-");
                const dismissed = loadDismissed();
                const visible = sortPromos(lastPromos).filter(promo => {
                    if (!promo || typeof promo !== "object") return false;
                    const store = String(promo.store || "").trim();
                    const code = String(promo.code || "").trim();
                    if (dismissed.has(promoIdentity(store, code))) return false;
                    const ends = String(promo.ends || "").trim();
                    if (ends && ends < today) return false;
                    const list = Array.isArray(promo.sports) ? promo.sports : [];
                    if (list.length && !list.some(id => lastSelected.has(id))) return false;
                    return true;
                });
                activeNodes = visible.map(promo => buildOffer(promo, todayDate)).filter(Boolean);
                rail.replaceChildren(...activeNodes);
                rail.scrollLeft = 0;
                strip.hidden = !activeNodes.length;
                title.textContent = "Sales & promos (" + activeNodes.length + ")";
                row.hidden = collapsed;
                toggle.textContent = collapsed ? "Show ▾" : "Hide ▴";
                toggle.setAttribute("aria-expanded", String(!collapsed));
                overflow();
            }

            toggle.addEventListener("click", () => {
                collapsed = !collapsed;
                writeStore(collapseKey, collapsed);
                closePopups();
                row.hidden = collapsed;
                toggle.textContent = collapsed ? "Show ▾" : "Hide ▴";
                toggle.setAttribute("aria-expanded", String(!collapsed));
                overflow();
            });
            advance.addEventListener("click", () => {
                const edge = rail.getBoundingClientRect();
                const next = activeNodes.find(offer => offer.getBoundingClientRect().right > edge.right + 1);
                if (!next) return;
                const offset = next.getBoundingClientRect().left - edge.left;
                rail.scrollBy({ left: offset > 1 ? offset : edge.width, behavior: "smooth" });
            });
            rail.addEventListener("scroll", () => { closePopups(); overflow(); }, { passive: true });
            if (typeof win.ResizeObserver === "function") new win.ResizeObserver(overflow).observe(rail);

            rail.addEventListener("pointerover", event => {
                const btn = event.target.closest("[data-promo-details]");
                if (btn && hover.matches && event.pointerType === "mouse") openDetails(btn);
            });
            rail.addEventListener("pointerout", event => {
                const btn = event.target.closest("[data-promo-details]");
                if (btn && hover.matches && detailButton === btn && doc.activeElement !== btn) {
                    closeTimer = setTimeout(closeDetails, 120);
                }
            });
            rail.addEventListener("focusin", event => {
                const btn = event.target.closest("[data-promo-details]");
                if (btn && btn.matches(":focus-visible")) openDetails(btn);
            });
            rail.addEventListener("focusout", event => {
                if (detailButton && (!event.relatedTarget || (!details.contains(event.relatedTarget) && event.relatedTarget !== detailButton))) {
                    closeDetails();
                }
            });
            details.addEventListener("pointerenter", () => clearTimeout(closeTimer));
            details.addEventListener("pointerleave", () => {
                if (doc.activeElement !== detailButton) closeDetails();
            });
            doc.addEventListener("pointerdown", event => {
                if (detailButton && !details.contains(event.target) && !detailButton.contains(event.target)) closeDetails();
            });
            doc.addEventListener("keydown", event => {
                if (event.key === "Escape" && detailButton) {
                    event.preventDefault();
                    event.stopPropagation();
                    closeDetails();
                }
            }, true);
            strip.addEventListener("click", async event => {
                const btn = event.target.closest("button");
                const offer = btn?.closest(".promo-offer");
                if (!btn || !offer) return;
                if (btn.hasAttribute("data-promo-details")) {
                    if (detailButton !== btn) openDetails(btn);
                    else if (!hover.matches || event.detail === 0) closeDetails();
                } else if (btn.hasAttribute("data-dismiss-promo")) {
                    const stored = readStore(dismissKey, []);
                    const nextList = Array.isArray(stored) ? stored.slice() : [];
                    if (!nextList.includes(offer.dataset.promoId)) nextList.push(offer.dataset.promoId);
                    writeStore(dismissKey, nextList);
                    paintPromos(lastPromos, lastSelected);
                } else if (btn.hasAttribute("data-copy-promo")) {
                    const code = btn.querySelector("code")?.textContent || "";
                    statusNode.textContent = "";
                    try {
                        await win.navigator.clipboard.writeText(code);
                        statusNode.textContent = code + " copied";
                        closeDetails();
                        clearTimeout(copyTimer);
                        positionPopup(copied, btn);
                        copyTimer = setTimeout(() => hidePopup(copied), 1500);
                    } catch (_) {
                        statusNode.textContent = "Could not copy code " + code;
                    }
                }
            });
            doc.addEventListener("visibilitychange", () => {
                if (!doc.hidden && !panel.hidden && lastPromos.length) paintPromos(lastPromos, lastSelected);
            });
            return { paint: paintPromos, closePopups };
        }
        const topPromos = mountTopPromos();
        function syncControlState() {
            const allChecked = selected.size === sports.size;
            allSportsButton.setAttribute("aria-pressed", String(allChecked));
            for (const item of sportControls) {
                const checked = selected.has(item.id);
                item.input.checked = checked;
                item.label.classList.toggle("is-selected", checked);
            }
            if (modes) {
                for (const chip of modes.querySelectorAll("button[data-mode]")) {
                    chip.setAttribute("aria-pressed", String(chip.dataset.mode === mode));
                }
            }
            if (budgets) {
                for (const chip of budgets.querySelectorAll("button[data-budget]")) {
                    chip.setAttribute("aria-pressed", String(chip.dataset.budget === budget));
                }
            }
            if (resetButton) {
                resetButton.hidden = mode === "all" && budget === "all" && allChecked;
            }
        }
        function paint() {
            syncControlState();
            if (!feed) return;
            topPromos.paint(feed.promos, selected);
            if (searchQuery && searchPending) {
                grid.replaceChildren();
                status.textContent = "Searching top deals…";
                return;
            }
            const matching = feed.deals.filter(deal => selected.has(deal.sport) && webURL(deal.url) &&
                matchesBudget(deal) &&
                (mode === "all" || (mode === "hot" && (deal.all_time_low || deal.price_drop)) ||
                 (mode === "low" && deal.all_time_low) || (mode === "drop" && deal.price_drop) ||
                 (mode === "new" && isNewToday(deal))) &&
                (!searchQuery || Boolean(searchKeys?.get(deal.sport)?.has(normKey(deal.name, deal.store)))));
            const deals = matching.slice(0, feed.shown);
            grid.replaceChildren(...deals.map(card));
            if (searchQuery) {
                if (deals.length) status.textContent = deals.length + (deals.length === 1 ? " top deal" : " top deals") + ' matching "' + searchQuery + '"';
                else if (searchTotal > 0) status.textContent = 'No top deals match "' + searchQuery + '". Open a sport above for all ' + searchTotal + (searchTotal === 1 ? " result." : " results.");
                else status.textContent = '0 deals match "' + searchQuery + '".';
            } else if (!deals.length) {
                status.textContent = "0 deals match these filters.";
            } else if (matching.length > deals.length) {
                status.textContent = deals.length + " deals (top " + deals.length + " of " + matching.length + " matching)";
            } else {
                status.textContent = deals.length + (deals.length === 1 ? " deal" : " deals");
            }
        }
        allSportsButton.addEventListener("click", () => {
            for (const id of sports.keys()) selected.add(id);
            paint();
        });
        sportsField.append(allSportsButton);
        for (const [id, name] of sports) {
            const label = element("label", "top-deal-sport-pill is-selected");
            label.dataset.sport = id;
            const input = element("input", "");
            input.type = "checkbox";
            input.checked = true;
            input.addEventListener("change", () => {
                if (input.checked) selected.add(id);
                else selected.delete(id);
                paint();
            });
            label.append(input, name);
            sportControls.push({ id, label, input });
            sportsField.append(label);
        }
        modes.addEventListener("click", event => {
            const button = event.target.closest("button[data-mode]");
            if (!button) return;
            mode = button.dataset.mode;
            paint();
        });
        if (budgets) {
            budgets.addEventListener("click", event => {
                const button = event.target.closest("button[data-budget]");
                if (!button) return;
                budget = button.dataset.budget;
                paint();
            });
        }
        if (resetButton) {
            resetButton.addEventListener("click", () => {
                mode = "all";
                budget = "all";
                for (const id of sports.keys()) selected.add(id);
                paint();
            });
        }
        function setActive(active) {
            panel.hidden = !active;
            if (!active) {
                topPromos.closePopups();
                return;
            }
            if (feed) {
                topPromos.paint(feed.promos, selected);
                return;
            }
            if (loading) return;
            if (!config.topDealsURL) {
                status.textContent = "Top deals are unavailable.";
                return;
            }
            status.textContent = "Loading top deals…";
            loading = win.fetch(config.topDealsURL).then(response => {
                if (!response.ok) throw new Error("Top deals feed unavailable");
                return response.json();
            }).then(data => {
                if (!Number.isSafeInteger(data.shown) || data.shown < 0 || !Array.isArray(data.deals))
                    throw new Error("Invalid top deals feed");
                feed = data;
                paint();
            }).catch(() => {
                status.textContent = "Top deals couldn’t load. Open this tab again to retry.";
            }).finally(() => { loading = null; });
        }
        function setSearch(query, matchedKeys, totalMatches = 0, pending = false) {
            searchQuery = query || "";
            searchKeys = matchedKeys || null;
            searchTotal = totalMatches || 0;
            searchPending = Boolean(pending);
            paint();
        }
        return { setActive, setSearch, normKey };
    }

    function mountGlobalSearch(win, config, { crossSport, loadCards, searchLabels, onClear }) {
        const doc = win.document;
        const panel = doc.getElementById("globalSearch");
        const title = doc.getElementById("globalSearchTitle");
        const status = doc.getElementById("globalSearchStatus");
        const warningBox = doc.getElementById("globalSearchWarning");
        const warningText = doc.getElementById("globalSearchWarningText");
        const retryBtn = doc.getElementById("globalSearchRetry");
        const sportsBar = doc.getElementById("globalSearchSports");
        const filterToggle = doc.getElementById("globalSearchFilterToggle");
        const filterBadge = doc.getElementById("globalSearchFilterBadge");
        const groupBtn = doc.getElementById("globalSearchGroup");
        const viewCardsBtn = doc.getElementById("globalSearchViewCards");
        const viewTableBtn = doc.getElementById("globalSearchViewTable");
        const sortSelect = doc.getElementById("globalSearchSort");
        const chipsBar = doc.getElementById("globalSearchChips");
        const backdrop = doc.getElementById("globalSearchBackdrop");
        const sidebar = doc.getElementById("globalSearchSidebar");
        const facetsRoot = doc.getElementById("globalSearchFacets");
        const drawerDone = doc.getElementById("globalSearchDrawerDone");
        const drawerReset = doc.getElementById("globalSearchResetDrawer");
        const grid = doc.getElementById("globalSearchGrid");
        const tableWrap = doc.getElementById("globalSearchTableWrap");
        const moreWrap = doc.getElementById("globalSearchMoreWrap");
        const moreBtn = doc.getElementById("globalSearchMore");
        const clearBtn = doc.getElementById("globalSearchClear");
        const sportLink = doc.getElementById("globalSearchSportLink");
        const qvModal = doc.getElementById("globalSearchQuickView");
        const qvBackdrop = doc.getElementById("globalSearchQVBackdrop");
        const qvTag = doc.getElementById("gsQvTag");
        const qvTitle = doc.getElementById("gsQvTitle");
        const qvBody = doc.getElementById("gsQvBody");
        const qvClose = doc.getElementById("gsQvClose");
        if (!panel || !grid) return { setActive() {}, show() {} };

        const PAGE_SIZE = 48;
        const STAR_KEY = "salesscraper2.stars";
        const LAYOUT_KEY = "salesscraper2.layout";
        const DISCOUNT_STEPS = [
            { value: null, label: "Any" },
            { value: 20, label: "20%+" },
            { value: 30, label: "30%+" },
            { value: 40, label: "40%+" },
            { value: 50, label: "50%+" },
        ];
        const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
        const gf = () => win.ShredGlobalFilters || null;

        function readSavedLayout() {
            try {
                const raw = win.localStorage && win.localStorage.getItem(LAYOUT_KEY);
                return raw === "table" ? "table" : "cards";
            } catch (_) { return "cards"; }
        }
        function saveLayout(mode) {
            try {
                if (win.localStorage) win.localStorage.setItem(LAYOUT_KEY, mode);
            } catch (_) { /* ignore private mode */ }
        }
        function readStars() {
            try {
                const raw = win.localStorage && win.localStorage.getItem(STAR_KEY);
                const parsed = raw ? JSON.parse(raw) : [];
                return new Set(Array.isArray(parsed) ? parsed : []);
            } catch (_) { return new Set(); }
        }
        function writeStars(set) {
            try {
                if (win.localStorage) win.localStorage.setItem(STAR_KEY, JSON.stringify(Array.from(set)));
            } catch (_) { /* ignore private mode */ }
        }
        function syncStarButtons(url, starred) {
            for (const btn of doc.querySelectorAll('.gs-star-btn[data-star-url]')) {
                if (btn.dataset.starUrl !== url) continue;
                btn.setAttribute("aria-pressed", String(starred));
                btn.setAttribute("aria-label", starred ? "Remove from watching" : "Watch this deal");
                btn.textContent = starred ? "★" : "☆";
                btn.classList.toggle("is-starred", starred);
            }
            if (qvBody) {
                const qvBtn = qvBody.querySelector('.gs-qv-star-btn[data-star-url]');
                if (qvBtn && qvBtn.dataset.starUrl === url) {
                    qvBtn.setAttribute("aria-pressed", String(starred));
                    qvBtn.textContent = starred ? "★ Watching" : "☆ Watch deal";
                    qvBtn.classList.toggle("is-starred", starred);
                }
            }
        }
        function toggleStarUrl(url) {
            if (!url) return false;
            const stars = readStars();
            const next = !stars.has(url);
            if (next) stars.add(url);
            else stars.delete(url);
            writeStars(stars);
            syncStarButtons(url, next);
            return next;
        }

        let active = false;
        let currentQuery = "";
        let allItems = [];
        let sportMeta = {};
        let unavailableSports = [];
        let filterState = gf() ? gf().emptyState() : {
            sport: "all", categories: [], brands: [], stores: [],
            priceMin: null, priceMax: null, discountMin: null,
            signals: [], specs: {}, sort: "relevance", group: false,
        };
        let viewMode = readSavedLayout();
        let shownCount = PAGE_SIZE;
        let runSeq = 0;
        let qvSeq = 0;
        let qvOpen = false;
        let qvTrigger = null;
        let drawerOpen = false;
        let priceTimer = null;
        const facetSearchQuery = { brands: "", stores: "" };
        const collapsedSections = new Set();
        const sportDataCache = new Map();
        let promosPromise = null;

        function sportBaseURL(sportId) {
            const entry = (config.sports || []).find(s => s.id === sportId);
            if (!entry || !entry.catalog) return "";
            try {
                return new URL(entry.catalog, win.location.href).href;
            } catch (_) { return ""; }
        }
        function fetchJsonSafe(url) {
            if (!url) return Promise.resolve(null);
            return win.fetch(url).then(res => (res.ok ? res.json() : null)).catch(() => null);
        }
        function loadSportDetailData(sportId) {
            if (!sportDataCache.has(sportId)) {
                const base = sportBaseURL(sportId);
                if (!base) {
                    sportDataCache.set(sportId, Promise.resolve({ catalog: null, history: null, technical: null }));
                } else {
                    const catUrl = new URL("catalog.json", base).href;
                    const histUrl = new URL("history.json", base).href;
                    const techUrl = new URL("technical.json", base).href;
                    sportDataCache.set(sportId, Promise.all([
                        fetchJsonSafe(catUrl),
                        fetchJsonSafe(histUrl),
                        fetchJsonSafe(techUrl),
                    ]).then(([catalog, history, technical]) => ({ catalog, history, technical })));
                }
            }
            return sportDataCache.get(sportId);
        }
        function loadPromos() {
            if (!promosPromise) {
                promosPromise = config.topDealsURL
                    ? fetchJsonSafe(config.topDealsURL).then(data => (data && Array.isArray(data.promos) ? data.promos : []))
                    : Promise.resolve([]);
            }
            return promosPromise;
        }

        function webURL(value) {
            try {
                const url = new URL(value);
                return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password ? url.href : "";
            } catch (_) { return ""; }
        }
        function el(tag, className, text) {
            const node = doc.createElement(tag);
            if (className) node.className = className;
            if (text != null) node.textContent = text;
            return node;
        }
        function setDrawer(open) {
            drawerOpen = Boolean(open);
            if (sidebar) sidebar.classList.toggle("is-open", drawerOpen);
            if (backdrop) backdrop.hidden = !drawerOpen;
            if (filterToggle) filterToggle.setAttribute("aria-expanded", String(drawerOpen));
            if (!drawerOpen && filterToggle && doc.activeElement && sidebar && sidebar.contains(doc.activeElement)) {
                filterToggle.focus({ preventScroll: true });
            }
        }
        function syncURL() {
            const api = gf();
            if (!api || !active) return;
            const url = new URL(win.location.href);
            api.encodeURL(url.searchParams, filterState);
            if (url.href !== win.location.href) {
                win.history.replaceState(win.history.state || {}, "", url);
            }
        }
        function toggleArray(list, val) {
            const idx = list.indexOf(val);
            if (idx >= 0) list.splice(idx, 1);
            else list.push(val);
        }
        function resetFiltersOnly() {
            const api = gf();
            const keepSort = filterState.sort;
            const keepGroup = filterState.group;
            filterState = api ? api.emptyState() : {
                sport: "all", categories: [], brands: [], stores: [],
                priceMin: null, priceMax: null, discountMin: null,
                signals: [], specs: {}, sort: "relevance", group: false,
            };
            filterState.sort = keepSort;
            filterState.group = keepGroup;
            facetSearchQuery.brands = "";
            facetSearchQuery.stores = "";
            shownCount = PAGE_SIZE;
            syncURL();
            paintAll();
        }
        function applyFilterChange({ keepScroll = false } = {}) {
            const api = gf();
            if (api) api.pruneStaleSpecs(allItems, filterState, sportMeta);
            shownCount = PAGE_SIZE;
            syncURL();
            paintAll({ keepScroll });
        }
        function paintWarning() {
            if (!warningBox || !warningText) return;
            if (!unavailableSports.length) {
                warningBox.hidden = true;
                return;
            }
            const names = unavailableSports.map(id => searchLabels[id] || id).join(", ");
            warningText.textContent = "Results may be incomplete — couldn't load " + names + ".";
            warningBox.hidden = false;
        }
        function paintSportLink() {
            if (!sportLink) return;
            const api = gf();
            const targetSport = filterState.sport !== "all"
                ? filterState.sport
                : (filterState.categories.length === 1 && api ? (api.parseCategoryKey(filterState.categories[0]) || {}).sport : "");
            if (!targetSport || !currentQuery) {
                sportLink.hidden = true;
                return;
            }
            const url = new URL(win.location.href);
            const params = new URLSearchParams({ sport: targetSport, q: currentQuery });
            if (filterState.categories.length === 1 && api) {
                const parsed = api.parseCategoryKey(filterState.categories[0]);
                if (parsed && parsed.sport === targetSport && parsed.part) {
                    params.set("part", parsed.part);
                }
            }
            for (const [param, vals] of Object.entries(filterState.specs || {})) {
                if (vals && vals.length) params.set(param, vals.join(","));
            }
            url.search = params.toString();
            url.hash = "";
            sportLink.href = url.href;
            sportLink.textContent = "Open in " + (searchLabels[targetSport] || targetSport) + " filters →";
            sportLink.hidden = false;
        }
        function paintPills(facets) {
            sportsBar.replaceChildren();
            if (!allItems.length) {
                sportsBar.hidden = true;
                return;
            }
            const total = facets.sports.reduce((sum, g) => sum + g.count, 0);
            sportsBar.hidden = false;
            const makePill = (id, label, count) => {
                const btn = el("button", "global-search-pill", label + " (" + count + ")");
                btn.type = "button";
                btn.dataset.sport = id;
                btn.setAttribute("aria-pressed", String(filterState.sport === id));
                btn.addEventListener("click", () => {
                    const nextSport = id === "all" ? "all" : (filterState.sport === id ? "all" : id);
                    filterState.sport = nextSport;
                    if (nextSport !== "all") {
                        filterState.categories = filterState.categories.filter(k => k.startsWith(nextSport + ":"));
                    }
                    applyFilterChange();
                });
                return btn;
            };
            sportsBar.append(makePill("all", "All sports", total));
            for (const g of facets.sports) {
                sportsBar.append(makePill(g.id, g.label, g.count));
            }
        }
        function paintToolbarMeta() {
            const api = gf();
            const count = api ? api.activeFilterCount(filterState) : 0;
            if (filterBadge) {
                filterBadge.textContent = String(count);
                filterBadge.hidden = count === 0;
            }
            if (drawerReset) drawerReset.hidden = count === 0;
            if (groupBtn) groupBtn.setAttribute("aria-pressed", String(Boolean(filterState.group)));
            if (viewCardsBtn) viewCardsBtn.setAttribute("aria-pressed", String(viewMode === "cards"));
            if (viewTableBtn) viewTableBtn.setAttribute("aria-pressed", String(viewMode === "table"));
            if (sortSelect && sortSelect.value !== filterState.sort) {
                sortSelect.value = filterState.sort;
            }
        }
        function paintChips() {
            if (!chipsBar) return;
            const api = gf();
            const chips = api ? api.activeChips(filterState, searchLabels, sportMeta) : [];
            chipsBar.replaceChildren();
            if (!chips.length) {
                chipsBar.hidden = true;
                return;
            }
            chipsBar.hidden = false;
            for (const chip of chips) {
                const btn = el("button", "global-search-chip");
                btn.type = "button";
                btn.dataset.chipKind = chip.kind;
                btn.dataset.chipValue = chip.value;
                btn.setAttribute("aria-label", "Remove filter " + chip.label);
                btn.append(el("span", "", chip.label), el("span", "global-search-chip-x", "×"));
                btn.addEventListener("click", () => {
                    if (chip.kind === "sport") {
                        filterState.sport = "all";
                    } else if (chip.kind === "category") {
                        filterState.categories = filterState.categories.filter(v => v !== chip.value);
                    } else if (chip.kind === "brand") {
                        filterState.brands = filterState.brands.filter(v => v !== chip.value);
                    } else if (chip.kind === "store") {
                        filterState.stores = filterState.stores.filter(v => v !== chip.value);
                    } else if (chip.kind === "price") {
                        filterState.priceMin = null;
                        filterState.priceMax = null;
                    } else if (chip.kind === "discount") {
                        filterState.discountMin = null;
                    } else if (chip.kind === "signal") {
                        filterState.signals = filterState.signals.filter(v => v !== chip.value);
                    } else if (chip.kind === "spec" && chip.param && filterState.specs[chip.param]) {
                        filterState.specs[chip.param] = filterState.specs[chip.param].filter(v => v !== chip.value);
                        if (!filterState.specs[chip.param].length) delete filterState.specs[chip.param];
                    }
                    applyFilterChange();
                });
                chipsBar.append(btn);
            }
            const clearAll = el("button", "global-search-link-btn", "Clear filters");
            clearAll.type = "button";
            clearAll.id = "globalSearchClearFilters";
            clearAll.addEventListener("click", resetFiltersOnly);
            chipsBar.append(clearAll);
        }
        function makeSection(id, headingText, buildBody) {
            const sec = el("section", "gs-section");
            sec.dataset.section = id;
            const collapsed = collapsedSections.has(id);
            const btn = el("button", "gs-section-title");
            btn.type = "button";
            btn.setAttribute("aria-expanded", String(!collapsed));
            btn.append(el("span", "", headingText), el("span", "", collapsed ? "▸" : "▾"));
            const body = el("div", "gs-section-body");
            body.hidden = collapsed;
            btn.addEventListener("click", () => {
                const nowCollapsed = !body.hidden;
                body.hidden = nowCollapsed;
                btn.setAttribute("aria-expanded", String(!nowCollapsed));
                btn.lastChild.textContent = nowCollapsed ? "▸" : "▾";
                if (nowCollapsed) collapsedSections.add(id);
                else collapsedSections.delete(id);
            });
            buildBody(body);
            sec.append(btn, body);
            return sec;
        }
        function renderOptionList(body, options, selectedList, { searchKey = null, placeholder = "", onToggle, dataAttr }) {
            let input = null;
            const listWrap = el("div", "gs-options");
            const paintOptions = () => {
                const q = searchKey ? (facetSearchQuery[searchKey] || "").trim().toLowerCase() : "";
                listWrap.replaceChildren();
                for (const opt of options) {
                    const text = opt.label || opt.value;
                    if (q && !text.toLowerCase().includes(q) && !selectedList.includes(opt.key || opt.value)) continue;
                    const val = opt.key || opt.value;
                    const pressed = selectedList.includes(val);
                    const btn = el("button", "gs-option");
                    btn.type = "button";
                    btn.setAttribute("aria-pressed", String(pressed));
                    if (dataAttr) btn.dataset[dataAttr] = val;
                    btn.append(
                        el("span", "gs-option-label", text),
                        el("span", "gs-option-count", String(opt.count))
                    );
                    btn.addEventListener("click", () => onToggle(val));
                    listWrap.append(btn);
                }
            };
            if (searchKey && options.length > 10) {
                input = doc.createElement("input");
                input.type = "search";
                input.className = "gs-facet-search";
                input.placeholder = placeholder;
                input.setAttribute("aria-label", placeholder);
                input.value = facetSearchQuery[searchKey] || "";
                input.addEventListener("input", () => {
                    facetSearchQuery[searchKey] = input.value;
                    paintOptions();
                });
                body.append(input);
            }
            paintOptions();
            body.append(listWrap);
        }
        function paintSidebar(facets) {
            if (!facetsRoot) return;
            const prevFocus = doc.activeElement;
            const focusSearchKey = prevFocus && prevFocus.classList && prevFocus.classList.contains("gs-facet-search")
                ? prevFocus.getAttribute("aria-label") : null;
            const focusPriceRole = prevFocus && prevFocus.dataset ? prevFocus.dataset.priceRole : null;
            const selStart = prevFocus && typeof prevFocus.selectionStart === "number" ? prevFocus.selectionStart : null;

            facetsRoot.replaceChildren();
            if (!allItems.length) {
                if (sidebar) sidebar.hidden = true;
                if (filterToggle) filterToggle.hidden = true;
                return;
            }
            if (sidebar) sidebar.hidden = false;
            if (filterToggle) filterToggle.hidden = false;

            // 1. Category (sport-disambiguated when multiple sports match)
            if (facets.categories.length) {
                facetsRoot.append(makeSection("categories", "Category", body => {
                    renderOptionList(body, facets.categories, filterState.categories, {
                        dataAttr: "gsCat",
                        onToggle: key => {
                            toggleArray(filterState.categories, key);
                            applyFilterChange();
                        },
                    });
                    if (!facets.technical.length && facets.categories.length > 1) {
                        body.append(el("p", "gs-spec-hint", "Pick a category to show size & gear specs."));
                    }
                }));
            }

            // 1b. Contextual Technical Filters (shown automatically once narrowed to 1 sport + category)
            const PILL_PARAMS = new Set([
                "shoesize", "bmx_shoesize", "mtb_shoesize", "protsize", "diameter", "duro", "width", "length", "wheelbase",
                "trucksize", "mtb_psize", "bmx_psize", "ski_psize", "snow_psize",
                "mtb_wheel", "bmx_wheel", "mtb_fsize", "mtb_travel", "bmx_twidth", "bmx_crank",
                "bmx_rise", "bmx_tt", "bmx_driver", "ski_length", "ski_waist", "ski_mondo",
                "snow_size", "snow_bsize", "snow_bindsize", "apparel_size",
            ]);
            const visibleTechnical = (facets.technical || []).filter(field => {
                const sel = (filterState.specs && filterState.specs[field.param]) || [];
                if (sel.length) return true;
                return field.values.length > 1 || (field.values.length === 1 && field.values[0].count < (facets.scopedCount || Infinity));
            });
            if (visibleTechnical.length && facets.contextualScope) {
                const scope = facets.contextualScope;
                const api = gf();
                const sportName = searchLabels[scope.sport] || scope.sport;
                const catNames = scope.parts.map(p => api ? api.partLabel(scope.sport, p) : p).join(", ");
                const banner = el("div", "gs-spec-banner", sportName + " · " + catNames + " specs");
                banner.id = "globalSearchSpecBanner";
                facetsRoot.append(banner);
                for (const field of visibleTechnical) {
                    const selected = (filterState.specs && filterState.specs[field.param]) || [];
                    const usePills = PILL_PARAMS.has(field.param) && field.values.every(v => String(v.value).length <= 16);
                    facetsRoot.append(makeSection("spec:" + field.param, field.label, body => {
                        const toggleSpec = (val) => {
                            if (!filterState.specs[field.param]) filterState.specs[field.param] = [];
                            toggleArray(filterState.specs[field.param], val);
                            if (!filterState.specs[field.param].length) delete filterState.specs[field.param];
                            applyFilterChange();
                        };
                        if (usePills) {
                            const gridWrap = el("div", "gs-pill-grid");
                            gridWrap.setAttribute("role", "group");
                            gridWrap.setAttribute("aria-label", field.label);
                            for (const opt of field.values) {
                                const btn = el("button", "gs-spec-pill");
                                btn.type = "button";
                                btn.dataset.gsSpecParam = field.param;
                                btn.dataset.gsSpecVal = opt.value;
                                btn.setAttribute("aria-pressed", String(selected.includes(opt.value)));
                                btn.append(
                                    el("span", "", opt.value),
                                    el("span", "gs-spec-pill-count", String(opt.count))
                                );
                                btn.addEventListener("click", () => toggleSpec(opt.value));
                                gridWrap.append(btn);
                            }
                            body.append(gridWrap);
                        } else {
                            const skey = "spec:" + field.param;
                            if (!(skey in facetSearchQuery)) facetSearchQuery[skey] = "";
                            const listWrap = el("div", "gs-options");
                            const paintSpecOpts = () => {
                                const q = (facetSearchQuery[skey] || "").trim().toLowerCase();
                                listWrap.replaceChildren();
                                for (const opt of field.values) {
                                    if (q && !String(opt.value).toLowerCase().includes(q) && !selected.includes(opt.value)) continue;
                                    const btn = el("button", "gs-option");
                                    btn.type = "button";
                                    btn.dataset.gsSpecParam = field.param;
                                    btn.dataset.gsSpecVal = opt.value;
                                    btn.setAttribute("aria-pressed", String(selected.includes(opt.value)));
                                    btn.append(
                                        el("span", "gs-option-label", opt.value),
                                        el("span", "gs-option-count", String(opt.count))
                                    );
                                    btn.addEventListener("click", () => toggleSpec(opt.value));
                                    listWrap.append(btn);
                                }
                            };
                            if (field.values.length > 10) {
                                const inp = doc.createElement("input");
                                inp.type = "search";
                                inp.className = "gs-facet-search";
                                inp.placeholder = "Filter " + field.label.toLowerCase() + "…";
                                inp.setAttribute("aria-label", inp.placeholder);
                                inp.value = facetSearchQuery[skey] || "";
                                inp.addEventListener("input", () => {
                                    facetSearchQuery[skey] = inp.value;
                                    paintSpecOpts();
                                });
                                body.append(inp);
                            }
                            paintSpecOpts();
                            body.append(listWrap);
                        }
                    }));
                }
            }

            // 2. Price range
            facetsRoot.append(makeSection("price", "Price", body => {
                const row = el("div", "gs-price-row");
                const minIn = doc.createElement("input");
                minIn.type = "number";
                minIn.min = "0";
                minIn.step = "1";
                minIn.inputMode = "numeric";
                minIn.className = "gs-price-input";
                minIn.placeholder = "Min $";
                minIn.setAttribute("aria-label", "Minimum price");
                minIn.dataset.priceRole = "min";
                if (filterState.priceMin != null) minIn.value = String(filterState.priceMin);

                const maxIn = doc.createElement("input");
                maxIn.type = "number";
                maxIn.min = "0";
                maxIn.step = "1";
                maxIn.inputMode = "numeric";
                maxIn.className = "gs-price-input";
                maxIn.placeholder = "Max $";
                maxIn.setAttribute("aria-label", "Maximum price");
                maxIn.dataset.priceRole = "max";
                if (filterState.priceMax != null) maxIn.value = String(filterState.priceMax);

                const onPriceInput = () => {
                    win.clearTimeout(priceTimer);
                    priceTimer = win.setTimeout(() => {
                        const parseVal = (inp) => {
                            const raw = inp.value.trim();
                            if (!raw) return null;
                            const n = Number(raw);
                            return Number.isFinite(n) && n >= 0 ? n : null;
                        };
                        filterState.priceMin = parseVal(minIn);
                        filterState.priceMax = parseVal(maxIn);
                        applyFilterChange({ keepScroll: true });
                    }, 220);
                };
                minIn.addEventListener("input", onPriceInput);
                maxIn.addEventListener("input", onPriceInput);
                row.append(minIn, el("span", "", "–"), maxIn);
                body.append(row);
            }));

            // 3. Minimum discount
            facetsRoot.append(makeSection("discount", "Min discount", body => {
                const wrap = el("div", "gs-discount-pills");
                wrap.setAttribute("role", "group");
                wrap.setAttribute("aria-label", "Minimum discount");
                for (const step of DISCOUNT_STEPS) {
                    const btn = el("button", "gs-mini-pill", step.label);
                    btn.type = "button";
                    btn.dataset.gsDisc = step.value == null ? "any" : String(step.value);
                    btn.setAttribute("aria-pressed", String(filterState.discountMin === step.value));
                    btn.addEventListener("click", () => {
                        filterState.discountMin = filterState.discountMin === step.value ? null : step.value;
                        applyFilterChange();
                    });
                    wrap.append(btn);
                }
                body.append(wrap);
            }));

            // 4. Deal signals
            if (facets.signals.length) {
                facetsRoot.append(makeSection("signals", "Deal signals", body => {
                    renderOptionList(body, facets.signals.map(s => ({ key: s.id, label: s.label, count: s.count })), filterState.signals, {
                        dataAttr: "gsSignal",
                        onToggle: sig => {
                            toggleArray(filterState.signals, sig);
                            applyFilterChange();
                        },
                    });
                }));
            }

            // 5. Brand
            if (facets.brands.length) {
                facetsRoot.append(makeSection("brands", "Brand", body => {
                    renderOptionList(body, facets.brands, filterState.brands, {
                        searchKey: "brands",
                        placeholder: "Filter brands…",
                        dataAttr: "gsBrand",
                        onToggle: brand => {
                            toggleArray(filterState.brands, brand);
                            applyFilterChange();
                        },
                    });
                }));
            }

            // 6. Retailer
            if (facets.stores.length) {
                facetsRoot.append(makeSection("stores", "Retailer", body => {
                    renderOptionList(body, facets.stores, filterState.stores, {
                        searchKey: "stores",
                        placeholder: "Filter retailers…",
                        dataAttr: "gsStore",
                        onToggle: store => {
                            toggleArray(filterState.stores, store);
                            applyFilterChange();
                        },
                    });
                }));
            }

            // Restore input focus if user was typing in price or inline facet search.
            if (focusPriceRole) {
                const target = facetsRoot.querySelector('[data-price-role="' + focusPriceRole + '"]');
                if (target) {
                    target.focus({ preventScroll: true });
                    if (selStart != null && typeof target.setSelectionRange === "function") {
                        try { target.setSelectionRange(selStart, selStart); } catch (_) { /* number input */ }
                    }
                }
            } else if (focusSearchKey) {
                const target = facetsRoot.querySelector('input.gs-facet-search[aria-label=' + JSON.stringify(focusSearchKey) + ']');
                if (target) {
                    target.focus({ preventScroll: true });
                    if (selStart != null) target.setSelectionRange(selStart, selStart);
                }
            }
        }
        function shoeOfferMap(raw) {
            const map = Object.create(null);
            String(raw || "").split(",").forEach(part => {
                const bits = part.split(":");
                if (bits.length < 2) return;
                const price = parseFloat(bits[1]);
                if (!bits[0] || !Number.isFinite(price)) return;
                map[bits[0].trim()] = price;
            });
            return map;
        }
        function offerVariantUrl(baseUrl, offer) {
            const base = String(baseUrl || "");
            const vid = offer && offer.vid ? String(offer.vid).trim() : "";
            if (!vid || !/^\d+$/.test(vid) || !base.includes("/products/") || base.includes("?")) return webURL(base);
            return webURL(base + "?variant=" + vid) || webURL(base);
        }
        function normalizeStoreKey(name) {
            return String(name || "").toLowerCase().replace(/[^a-z0-9]+/g, "");
        }
        function buildSparklineSvg(dailyPoints) {
            const pts = (Array.isArray(dailyPoints) ? dailyPoints : [])
                .map(p => (Array.isArray(p) && p.length >= 2 ? [String(p[0] || ""), Number(p[1])] : null))
                .filter(p => p && Number.isFinite(p[1]) && p[1] > 0);
            if (!pts.length) return null;
            const prices = pts.map(p => p[1]);
            const low = Math.min(...prices);
            const high = Math.max(...prices);
            const avg = prices.reduce((s, n) => s + n, 0) / prices.length;
            const firstDate = pts[0][0].slice(0, 10);
            const lastDate = pts[pts.length - 1][0].slice(0, 10);
            const wrap = el("div", "gs-qv-history");

            if (pts.length >= 2) {
                const ns = "http://www.w3.org/2000/svg";
                const W = 600, H = 80, padX = 10, padY = 10;
                const svg = doc.createElementNS(ns, "svg");
                svg.setAttribute("class", "gs-qv-spark");
                svg.setAttribute("viewBox", "0 0 " + W + " " + H);
                svg.setAttribute("role", "img");
                svg.setAttribute("aria-label", "Price history from " + firstDate + " to " + lastDate + ": low " + money.format(low) + ", high " + money.format(high));

                const span = high - low;
                const xFor = i => padX + (i / (pts.length - 1)) * (W - padX * 2);
                const yFor = val => span < 0.01 ? H / 2 : (H - padY) - ((val - low) / span) * (H - padY * 2);

                const avgY = yFor(avg).toFixed(1);
                const avgLine = doc.createElementNS(ns, "line");
                avgLine.setAttribute("x1", String(padX));
                avgLine.setAttribute("x2", String(W - padX));
                avgLine.setAttribute("y1", avgY);
                avgLine.setAttribute("y2", avgY);
                avgLine.setAttribute("class", "gs-qv-spark-avg");
                svg.append(avgLine);

                const coords = pts.map((p, i) => [xFor(i), yFor(p[1])]);
                const lineD = coords.map((c, i) => (i === 0 ? "M" : "L") + c[0].toFixed(1) + "," + c[1].toFixed(1)).join(" ");
                const areaD = lineD + " L" + coords[coords.length - 1][0].toFixed(1) + "," + (H - padY) +
                    " L" + coords[0][0].toFixed(1) + "," + (H - padY) + " Z";
                const area = doc.createElementNS(ns, "path");
                area.setAttribute("d", areaD);
                area.setAttribute("class", "gs-qv-spark-area");
                const path = doc.createElementNS(ns, "path");
                path.setAttribute("d", lineD);
                path.setAttribute("class", "gs-qv-spark-line");
                const dot = doc.createElementNS(ns, "circle");
                dot.setAttribute("cx", coords[coords.length - 1][0].toFixed(1));
                dot.setAttribute("cy", coords[coords.length - 1][1].toFixed(1));
                dot.setAttribute("r", "3.2");
                dot.setAttribute("class", "gs-qv-spark-dot");
                svg.append(area, path, dot);
                wrap.append(svg);
            }

            const stats = el("div", "gs-qv-stats");
            const addStat = (label, value) => {
                const cell = el("div", "gs-qv-stat");
                cell.append(el("span", "gs-qv-stat-label", label), el("strong", "gs-qv-stat-val", value));
                stats.append(cell);
            };
            addStat("Tracked low", money.format(low));
            addStat("Tracked avg", money.format(avg));
            addStat("Tracked high", money.format(high));
            if (firstDate) addStat("First seen", firstDate);
            wrap.append(stats);
            return wrap;
        }
        function closeQuickView() {
            if (!qvOpen) return;
            qvOpen = false;
            qvSeq++;
            if (qvModal) qvModal.hidden = true;
            if (qvBackdrop) qvBackdrop.hidden = true;
            if (qvTrigger && typeof qvTrigger.focus === "function" && doc.contains(qvTrigger)) {
                qvTrigger.focus({ preventScroll: true });
            }
            qvTrigger = null;
        }
        async function openQuickView(item, detail, triggerEl) {
            if (!qvModal || !qvBody) return;
            const href = webURL(detail?.[0]);
            if (!href) return;
            const { row, sport } = item;
            const api = gf();
            const seq = ++qvSeq;
            qvTrigger = triggerEl || doc.activeElement;
            qvOpen = true;
            if (qvBackdrop) qvBackdrop.hidden = false;
            qvModal.hidden = false;

            const catText = api ? api.partLabel(sport, row.part) : (row.part || "");
            if (qvTag) {
                qvTag.textContent = (searchLabels[sport] || sport) + (catText ? " · " + catText : "");
                qvTag.dataset.sport = sport;
            }
            if (qvTitle) qvTitle.textContent = row.name || "Deal details";

            const renderQuickViewContent = ({ catItem, histEntry, techItem, promos, loading }) => {
                qvBody.replaceChildren();
                const hero = el("div", "gs-qv-hero");
                const imgSrc = webURL(detail?.[1]) || (histEntry && Array.isArray(histEntry.images) && webURL(histEntry.images[0])) || "";
                if (imgSrc) {
                    const imgBox = el("div", "gs-qv-photo");
                    const img = doc.createElement("img");
                    img.alt = "";
                    img.src = imgSrc;
                    img.addEventListener("error", () => imgBox.remove(), { once: true });
                    imgBox.append(img);
                    hero.append(imgBox);
                }
                const summary = el("div", "gs-qv-summary");
                const storeLine = el("div", "gs-qv-store-line");
                storeLine.append(el("span", "gs-qv-store", row.store || ""));
                if (row.brand) storeLine.append(el("span", "gs-qv-brand", "· " + row.brand));
                summary.append(storeLine);

                const priceRow = el("div", "gs-qv-pricing");
                const priceNum = Number(row.price);
                const origNum = Number(row.original);
                const discNum = Number(row.discount);
                if (Number.isFinite(priceNum) && priceNum > 0) {
                    priceRow.append(el("strong", "gs-qv-now", money.format(priceNum)));
                }
                if (Number.isFinite(origNum) && origNum > priceNum) {
                    priceRow.append(el("span", "gs-qv-was", "was " + money.format(origNum)));
                }
                if (Number.isFinite(discNum) && discNum > 0) {
                    priceRow.append(el("span", "gs-qv-pct", Math.round(discNum) + "% off"));
                }
                summary.append(priceRow);

                const badgeRow = el("div", "gs-qv-badges");
                if (row.lowest === "1") badgeRow.append(el("span", "top-deal-badge top-deal-badge-low", "All-time low"));
                if (row.drop === "1") badgeRow.append(el("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
                if (row.added === "1") badgeRow.append(el("span", "top-deal-badge top-deal-badge-new", "New"));
                if (badgeRow.childNodes.length) summary.append(badgeRow);

                const ctaRow = el("div", "gs-qv-ctas");
                const shopLink = el("a", "gs-qv-shop-btn", "Shop at " + (row.store || "store") + " ↗");
                shopLink.href = href;
                shopLink.target = "_blank";
                shopLink.rel = "noopener";
                const starred = readStars().has(href);
                const starBtn = el("button", "gs-qv-star-btn" + (starred ? " is-starred" : ""), starred ? "★ Watching" : "☆ Watch deal");
                starBtn.type = "button";
                starBtn.dataset.starUrl = href;
                starBtn.setAttribute("aria-pressed", String(starred));
                starBtn.addEventListener("click", () => toggleStarUrl(href));
                ctaRow.append(shopLink, starBtn);
                summary.append(ctaRow);
                hero.append(summary);
                qvBody.append(hero);

                if (loading) {
                    qvBody.append(el("p", "gs-qv-loading", "Loading price history, sizes & store offers…"));
                    return;
                }

                // 1. Active Store Promo
                const storeKey = normalizeStoreKey(row.store);
                const matchedPromo = (promos || []).find(p => normalizeStoreKey(p.store) === storeKey);
                if (matchedPromo) {
                    const promoBox = el("div", "gs-qv-promo");
                    const headline = matchedPromo.headline || (matchedPromo.percent ? matchedPromo.percent + "% off" : "Store promo");
                    promoBox.append(el("span", "gs-qv-promo-text", (matchedPromo.store || row.store) + " promo: " + headline));
                    if (matchedPromo.code) {
                        const codeBtn = el("button", "gs-qv-promo-code", matchedPromo.code + " · Copy");
                        codeBtn.type = "button";
                        codeBtn.addEventListener("click", () => {
                            if (win.navigator && win.navigator.clipboard) {
                                win.navigator.clipboard.writeText(matchedPromo.code).catch(() => {});
                            }
                            codeBtn.textContent = matchedPromo.code + " · Copied";
                        });
                        promoBox.append(codeBtn);
                    }
                    qvBody.append(promoBox);
                }

                // 2. Price History Sparkline & Stats
                const sparkSection = el("section", "gs-qv-section");
                sparkSection.append(el("h3", "", "Price history"));
                const sparkNode = buildSparklineSvg(histEntry && histEntry.daily);
                if (sparkNode) {
                    sparkSection.append(sparkNode);
                } else {
                    const fallbackBits = [];
                    if (catItem && Number.isFinite(Number(catItem.avg))) fallbackBits.push("90d avg " + money.format(Number(catItem.avg)));
                    if (row.first) fallbackBits.push("First seen " + row.first);
                    sparkSection.append(el("p", "gs-qv-note", fallbackBits.length ? fallbackBits.join(" · ") : "Tracked since " + (row.first || "recently") + "."));
                }
                qvBody.append(sparkSection);

                // 3. Size-specific prices & availability (technical.json offers first, then catalog shoesize/shoeprices)
                const sizeChips = [];
                if (techItem && Array.isArray(techItem.offers) && techItem.offers.length) {
                    const avail = techItem.offers.every(o => o.available !== false)
                        ? techItem.offers
                        : techItem.offers.filter(o => o.available !== false);
                    const seenSizes = new Set();
                    for (const offer of avail) {
                        const rawLabel = offer.size_label || offer.shoe_size || offer.prot_size || offer.apparel_size ||
                            offer.board_size || offer.length || offer.frame_size || offer.boot_size ||
                            offer.mondo || offer.binding_size || offer.goggle_size || "";
                        const label = Array.isArray(rawLabel) ? rawLabel[0] : String(rawLabel || "").trim();
                        if (!label) continue;
                        const oPrice = Number(offer.price);
                        const key = label + "|" + (Number.isFinite(oPrice) ? oPrice.toFixed(2) : "");
                        if (seenSizes.has(key)) continue;
                        seenSizes.add(key);
                        sizeChips.push({
                            label,
                            price: Number.isFinite(oPrice) && oPrice > 0 ? oPrice : null,
                            url: offerVariantUrl(href, offer),
                        });
                    }
                } else if (catItem && catItem.shoesize) {
                    const sPrices = shoeOfferMap(catItem.shoeprices);
                    for (const size of String(catItem.shoesize).split(",").map(s => s.trim()).filter(Boolean)) {
                        const p = Object.prototype.hasOwnProperty.call(sPrices, size) ? sPrices[size] : null;
                        sizeChips.push({ label: size, price: p, url: href });
                    }
                }
                if (sizeChips.length) {
                    const sizeSec = el("section", "gs-qv-section");
                    sizeSec.append(el("h3", "", "Available sizes (" + sizeChips.length + ")"));
                    const wrap = el("div", "gs-qv-sizes");
                    for (const sz of sizeChips.slice(0, 32)) {
                        const chip = el("a", "gs-qv-size-chip");
                        chip.href = sz.url || href;
                        chip.target = "_blank";
                        chip.rel = "noopener";
                        chip.append(el("span", "gs-qv-size-label", sz.label));
                        if (sz.price != null && Math.abs(sz.price - priceNum) >= 0.01) {
                            chip.append(el("span", "gs-qv-size-price", money.format(sz.price)));
                        }
                        wrap.append(chip);
                    }
                    sizeSec.append(wrap);
                    qvBody.append(sizeSec);
                }

                // 4. Compare across stores (grouped search offers + catalog offers)
                const offersByUrl = new Map();
                const addOffer = (storeName, offerUrl, offerPrice, availText) => {
                    const safe = webURL(offerUrl);
                    if (!safe || offersByUrl.has(safe)) return;
                    offersByUrl.set(safe, {
                        store: storeName || "Store",
                        url: safe,
                        price: Number.isFinite(Number(offerPrice)) ? Number(offerPrice) : null,
                        availability: availText || "On sale",
                    });
                };
                if (Array.isArray(item.groupedOffers) && item.groupedOffers.length > 1) {
                    for (const member of item.groupedOffers) {
                        const mRow = member.row || member;
                        const mUrl = member.detailUrl || (mRow.id === row.id ? href : "");
                        if (mUrl) addOffer(mRow.store, mUrl, mRow.price, "On sale");
                    }
                }
                if (catItem && Array.isArray(catItem.offers) && catItem.offers.length > 1) {
                    for (const off of catItem.offers) {
                        addOffer(off.store, off.url, off.price, off.availability);
                    }
                }
                if (offersByUrl.size > 1) {
                    const list = Array.from(offersByUrl.values()).sort((a, b) => (a.price ?? 1e9) - (b.price ?? 1e9));
                    const lowestOfferPrice = list[0].price;
                    const cmpSec = el("section", "gs-qv-section");
                    cmpSec.append(el("h3", "", "Compare across stores (" + list.length + ")"));
                    const listEl = el("div", "gs-qv-offers");
                    for (const off of list) {
                        const link = el("a", "gs-qv-offer-row");
                        link.href = off.url;
                        link.target = "_blank";
                        link.rel = "noopener";
                        const left = el("span", "gs-qv-offer-store", off.store);
                        const right = el("span", "gs-qv-offer-price", off.price != null ? money.format(off.price) : "See price");
                        if (lowestOfferPrice != null && off.price != null && Math.abs(off.price - lowestOfferPrice) < 0.01) {
                            right.append(el("span", "gs-qv-offer-best", "Best"));
                        }
                        link.append(left, right);
                        listEl.append(link);
                    }
                    cmpSec.append(listEl);
                    qvBody.append(cmpSec);
                }
            };

            renderQuickViewContent({ catItem: null, histEntry: null, techItem: null, promos: [], loading: true });
            if (qvClose) qvClose.focus({ preventScroll: true });

            const [sportData, promos] = await Promise.all([
                loadSportDetailData(sport),
                loadPromos(),
            ]);
            if (seq !== qvSeq || !qvOpen) return;
            const catItem = sportData?.catalog?.items?.[row.id] || null;
            const histItems = sportData?.history?.items || {};
            const histEntry = histItems[href] || (catItem && catItem.url ? histItems[catItem.url] : null) || histItems["#" + row.id] || null;
            const techItems = sportData?.technical?.items || {};
            const techItem = techItems[href] || (catItem && catItem.url ? techItems[catItem.url] : null) || null;
            renderQuickViewContent({ catItem, histEntry, techItem, promos, loading: false });
        }

        function buildCard(item, detail, stars) {
            const href = webURL(detail?.[0]);
            if (!href) return null;
            const { row, sport } = item;
            const api = gf();
            const catText = api ? api.partLabel(sport, row.part) : (row.part || "");
            const card = el("article", "top-deal-card global-search-card");
            card.dataset.sport = sport;
            if (row.part) card.dataset.part = row.part;

            const link = el("a", "gs-card-link");
            link.href = href;
            link.target = "_blank";
            link.rel = "noopener";

            const photo = el("div", "top-deal-photo", "No photo");
            const src = webURL(detail?.[1]);
            if (src) {
                const img = doc.createElement("img");
                img.alt = "";
                img.loading = "lazy";
                img.addEventListener("error", () => img.remove(), { once: true });
                img.src = src;
                photo.append(img);
            }
            const details = el("div", "top-deal-details");
            const tag = el("span", "top-deal-tag", (searchLabels[sport] || sport) + (catText ? " · " + catText : ""));
            tag.dataset.sport = sport;
            const store = el("div", "top-deal-store", row.store || "");
            const name = el("h3", "top-deal-name", row.name || "");
            const pricing = el("div", "top-deal-pricing");
            const priceNum = Number(row.price);
            const origNum = Number(row.original);
            const discNum = Number(row.discount);
            if (Number.isFinite(discNum) && discNum > 0) {
                pricing.append(el("strong", "top-deal-percent", Math.round(discNum) + "% off"));
            }
            if (Number.isFinite(priceNum) && priceNum > 0) {
                const priceText = money.format(priceNum) + (Number.isFinite(origNum) && origNum > priceNum ? " was " + money.format(origNum) : "");
                pricing.append(el("span", "top-deal-price", priceText));
            }
            details.append(tag, store, name, pricing);
            if (item.groupedCount > 1) {
                details.append(el("span", "gs-stores-badge", item.groupedCount + " stores"));
            }
            if (row.lowest === "1") details.append(el("span", "top-deal-badge top-deal-badge-low", "All-time low"));
            if (row.drop === "1") details.append(el("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
            if (row.added === "1") details.append(el("span", "top-deal-badge top-deal-badge-new", "New"));
            link.append(photo, details);

            const actions = el("div", "gs-card-actions");
            const qvBtn = el("button", "gs-card-qv-btn", "Quick view");
            qvBtn.type = "button";
            qvBtn.addEventListener("click", () => openQuickView(item, detail, qvBtn));

            const starred = stars.has(href);
            const starBtn = el("button", "gs-star-btn" + (starred ? " is-starred" : ""), starred ? "★" : "☆");
            starBtn.type = "button";
            starBtn.dataset.starUrl = href;
            starBtn.setAttribute("aria-pressed", String(starred));
            starBtn.setAttribute("aria-label", starred ? "Remove from watching" : "Watch this deal");
            starBtn.addEventListener("click", () => toggleStarUrl(href));

            actions.append(qvBtn, starBtn);
            card.append(link, actions);
            return card;
        }
        function buildTable(slice, bySport, stars) {
            const api = gf();
            const table = el("table", "gs-table");
            const thead = doc.createElement("thead");
            const headRow = doc.createElement("tr");
            for (const label of ["Watch", "Product", "Retailer", "Price", "Off", "Details"]) {
                headRow.append(el("th", "", label));
            }
            thead.append(headRow);
            const tbody = doc.createElement("tbody");
            for (const item of slice) {
                const details = bySport.get(item.sport) || {};
                const detail = details[item.row.id];
                const href = webURL(detail?.[0]);
                if (!href) continue;
                const { row, sport } = item;
                const catText = api ? api.partLabel(sport, row.part) : (row.part || "");
                const tr = el("tr", "gs-table-row");
                tr.dataset.sport = sport;

                const starTd = el("td", "gs-table-star-cell");
                const starred = stars.has(href);
                const starBtn = el("button", "gs-star-btn" + (starred ? " is-starred" : ""), starred ? "★" : "☆");
                starBtn.type = "button";
                starBtn.dataset.starUrl = href;
                starBtn.setAttribute("aria-pressed", String(starred));
                starBtn.setAttribute("aria-label", starred ? "Remove from watching" : "Watch this deal");
                starBtn.addEventListener("click", () => toggleStarUrl(href));
                starTd.append(starBtn);

                const prodTd = el("td", "gs-table-prod-cell");
                const prodLink = el("a", "gs-table-link", row.name || "");
                prodLink.href = href;
                prodLink.target = "_blank";
                prodLink.rel = "noopener";
                const metaLine = el("div", "gs-table-meta");
                const tag = el("span", "top-deal-tag", (searchLabels[sport] || sport) + (catText ? " · " + catText : ""));
                tag.dataset.sport = sport;
                metaLine.append(tag);
                if (row.lowest === "1") metaLine.append(el("span", "top-deal-badge top-deal-badge-low", "All-time low"));
                if (row.drop === "1") metaLine.append(el("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
                if (row.added === "1") metaLine.append(el("span", "top-deal-badge top-deal-badge-new", "New"));
                prodTd.append(prodLink, metaLine);

                const storeTd = el("td", "gs-table-store-cell", row.store || "");
                if (item.groupedCount > 1) {
                    storeTd.append(" ", el("span", "gs-stores-badge", "+" + (item.groupedCount - 1) + " stores"));
                }

                const priceTd = el("td", "gs-table-num");
                const priceNum = Number(row.price);
                const origNum = Number(row.original);
                if (Number.isFinite(priceNum) && priceNum > 0) {
                    priceTd.append(el("strong", "", money.format(priceNum)));
                    if (Number.isFinite(origNum) && origNum > priceNum) {
                        priceTd.append(el("span", "gs-table-was", " " + money.format(origNum)));
                    }
                }

                const discNum = Number(row.discount);
                const discTd = el("td", "gs-table-num gs-table-disc", Number.isFinite(discNum) && discNum > 0 ? Math.round(discNum) + "%" : "—");

                const actTd = el("td", "gs-table-act-cell");
                const qvBtn = el("button", "gs-card-qv-btn", "Quick view");
                qvBtn.type = "button";
                qvBtn.addEventListener("click", () => openQuickView(item, detail, qvBtn));
                actTd.append(qvBtn);

                tr.append(starTd, prodTd, storeTd, priceTd, discTd, actTd);
                tbody.append(tr);
            }
            table.append(thead, tbody);
            return table;
        }
        async function paintGrid(filtered) {
            const seq = ++runSeq;
            const api = gf();
            const sorted = api ? api.sortItems(filtered, filterState.sort) : filtered;
            const listingTotal = sorted.length;
            const displayItems = (filterState.group && api) ? api.groupItems(sorted) : sorted;
            const total = displayItems.length;
            const slice = displayItems.slice(0, shownCount);
            const neededSports = [...new Set(slice.flatMap(item =>
                Array.isArray(item.groupedOffers) ? item.groupedOffers.map(m => m.sport) : [item.sport]
            ))];
            const loaded = await Promise.all(neededSports.map(async sport => [sport, await loadCards(sport)]));
            if (seq !== runSeq || !active) return;
            const bySport = new Map(loaded);
            for (const item of slice) {
                if (Array.isArray(item.groupedOffers)) {
                    for (const m of item.groupedOffers) {
                        const d = (bySport.get(m.sport) || {})[m.row.id];
                        if (d && d[0]) m.detailUrl = d[0];
                    }
                }
            }
            grid.replaceChildren();
            if (tableWrap) {
                tableWrap.replaceChildren();
                tableWrap.hidden = true;
            }
            if (!total) {
                grid.hidden = false;
                const activeCount = api ? api.activeFilterCount(filterState) : 0;
                const box = el("div", "global-search-empty-box");
                if (allItems.length > 0 && activeCount > 0) {
                    status.textContent = '0 results match your current filters for "' + currentQuery + '"';
                    box.append(el("p", "global-search-empty", "No matching deals for this filter combination. Remove a filter or reset filters to see all " + allItems.length + " results."));
                    const resetBtn = el("button", "top-deal-reset", "Reset filters");
                    resetBtn.type = "button";
                    resetBtn.addEventListener("click", resetFiltersOnly);
                    box.append(resetBtn);
                } else {
                    status.textContent = 'No matches for "' + currentQuery + '" in any sport';
                    box.append(el("p", "global-search-empty", "Try a shorter term, another brand, or browse a sport tab above."));
                }
                grid.append(box);
                moreWrap.hidden = true;
                return;
            }
            const stars = readStars();
            let renderedCount = 0;
            if (viewMode === "table" && tableWrap) {
                grid.hidden = true;
                const tbl = buildTable(slice, bySport, stars);
                renderedCount = tbl.querySelectorAll("tbody tr").length;
                tableWrap.append(tbl);
                tableWrap.hidden = false;
            } else {
                grid.hidden = false;
                const cards = [];
                for (const item of slice) {
                    const details = bySport.get(item.sport) || {};
                    const node = buildCard(item, details[item.row.id], stars);
                    if (node) cards.push(node);
                }
                renderedCount = cards.length;
                grid.append(...cards);
            }
            const scopeLabel = filterState.sport === "all"
                ? "across all sports"
                : "in " + (searchLabels[filterState.sport] || filterState.sport);
            const groupSuffix = filterState.group && listingTotal > total
                ? " (" + listingTotal + " store listings grouped)"
                : "";
            status.textContent = (total > renderedCount
                ? "Showing " + renderedCount + " of " + total + " results for \"" + currentQuery + "\" " + scopeLabel
                : total + (total === 1 ? " result" : " results") + " for \"" + currentQuery + "\" " + scopeLabel) + groupSuffix;
            const remaining = total - slice.length;
            if (remaining > 0) {
                moreBtn.textContent = "Show more results (" + remaining + " remaining)";
                moreWrap.hidden = false;
            } else {
                moreWrap.hidden = true;
            }
        }
        function paintAll() {
            const api = gf();
            const facets = api
                ? api.computeFacets(allItems, filterState, sportMeta, searchLabels)
                : { sports: [], categories: [], brands: [], stores: [], signals: [], technical: [] };
            const filtered = api ? api.filterItems(allItems, filterState) : allItems;
            paintWarning();
            paintToolbarMeta();
            paintPills(facets);
            paintSportLink();
            paintChips();
            paintSidebar(facets);
            paintGrid(filtered);
        }
        async function show(query, { forceReload = false } = {}) {
            const trimmed = String(query || "").trim();
            if (!trimmed || !crossSport) return;
            const api = gf();
            viewMode = readSavedLayout();
            const sameQuery = !forceReload && trimmed === currentQuery && allItems.length > 0;
            currentQuery = trimmed;
            if (api) {
                filterState = api.decodeURL(new URL(win.location.href).searchParams);
            }
            if (title) title.textContent = 'Search results for "' + trimmed + '"';
            if (!sameQuery) {
                shownCount = PAGE_SIZE;
                facetSearchQuery.brands = "";
                facetSearchQuery.stores = "";
                status.textContent = 'Searching all sports for "' + trimmed + '"…';
                sportsBar.replaceChildren();
                sportsBar.hidden = true;
                if (chipsBar) { chipsBar.replaceChildren(); chipsBar.hidden = true; }
                if (warningBox) warningBox.hidden = true;
                grid.replaceChildren();
                if (tableWrap) { tableWrap.replaceChildren(); tableWrap.hidden = true; }
                moreWrap.hidden = true;
                paintSportLink();
            }
            const seq = ++runSeq;
            const groups = await crossSport.matches(trimmed);
            if (seq !== runSeq || !active || currentQuery !== trimmed) return;
            const rankAll = win.ShredInstantPreview?.rankAll || win.ShredInstantPreview?.rank;
            allItems = rankAll ? rankAll(groups) : groups.flatMap(g => g.matches || []);
            sportMeta = {};
            unavailableSports = [];
            for (const g of groups) {
                if (g.available === false) unavailableSports.push(g.sport);
                sportMeta[g.sport] = { fields: g.fields || [], facets: g.facets || [] };
            }
            if (api) api.pruneStaleSpecs(allItems, filterState, sportMeta);
            paintAll();
        }
        function setActive(on) {
            active = Boolean(on);
            panel.hidden = !active;
            if (!active) {
                runSeq++;
                win.clearTimeout(priceTimer);
                setDrawer(false);
                closeQuickView();
                shownCount = PAGE_SIZE;
            }
        }
        function setViewMode(mode) {
            const next = mode === "table" ? "table" : "cards";
            if (next === viewMode) return;
            viewMode = next;
            saveLayout(viewMode);
            paintToolbarMeta();
            const api = gf();
            paintGrid(api ? api.filterItems(allItems, filterState) : allItems);
        }
        if (moreBtn) {
            moreBtn.addEventListener("click", () => {
                shownCount += PAGE_SIZE;
                const api = gf();
                paintGrid(api ? api.filterItems(allItems, filterState) : allItems);
            });
        }
        if (clearBtn) {
            clearBtn.addEventListener("click", () => onClear && onClear());
        }
        if (retryBtn) {
            retryBtn.addEventListener("click", () => show(currentQuery, { forceReload: true }));
        }
        if (groupBtn) {
            groupBtn.addEventListener("click", () => {
                filterState.group = !filterState.group;
                shownCount = PAGE_SIZE;
                syncURL();
                paintToolbarMeta();
                const api = gf();
                paintGrid(api ? api.filterItems(allItems, filterState) : allItems);
            });
        }
        if (viewCardsBtn) viewCardsBtn.addEventListener("click", () => setViewMode("cards"));
        if (viewTableBtn) viewTableBtn.addEventListener("click", () => setViewMode("table"));
        if (sortSelect) {
            sortSelect.addEventListener("change", () => {
                filterState.sort = sortSelect.value || "relevance";
                shownCount = PAGE_SIZE;
                syncURL();
                const api = gf();
                paintGrid(api ? api.filterItems(allItems, filterState) : allItems);
            });
        }
        if (filterToggle) {
            filterToggle.addEventListener("click", () => setDrawer(!drawerOpen));
        }
        if (drawerDone) {
            drawerDone.addEventListener("click", () => setDrawer(false));
        }
        if (drawerReset) {
            drawerReset.addEventListener("click", resetFiltersOnly);
        }
        if (backdrop) {
            backdrop.addEventListener("click", () => setDrawer(false));
        }
        if (qvClose) qvClose.addEventListener("click", closeQuickView);
        if (qvBackdrop) qvBackdrop.addEventListener("click", closeQuickView);
        win.addEventListener("keydown", event => {
            if (event.key !== "Escape") return;
            if (qvOpen) {
                closeQuickView();
            } else if (drawerOpen) {
                setDrawer(false);
            }
        });
        return { setActive, show };
    }

    function mount(win, config) {
        const cleanURL = new URL(win.location.href);
        if (cleanURL.searchParams.has("discipline")) {
            cleanURL.searchParams.delete("discipline");
            win.history.replaceState(win.history.state, "", cleanURL);
        }
        const doc = win.document;
        const sportTabs = doc.getElementById("sportTabs");
        const topDeals = mountTopDeals(win, config);
        const crossSport = win.ShredCrossSport && config.searchIndexes ?
            win.ShredCrossSport.create(win.fetch.bind(win), config.searchIndexes, win.SkateSearch) : null;
        const searchLabels = Object.fromEntries(config.sports.map(sport => [sport.id, sport.label]));
        const cardCache = new Map();
        function loadCards(sport) {
            const urls = config.searchCards || {};
            if (!urls[sport]) return Promise.resolve({});
            if (!cardCache.has(sport)) {
                cardCache.set(sport, win.fetch(urls[sport]).then(response => {
                    if (!response.ok) throw new Error("Card details unavailable");
                    return response.json();
                }).catch(() => {
                    cardCache.delete(sport);
                    return {};
                }));
            }
            return cardCache.get(sport);
        }
        const paintSearchCounts = (node, groups, query, sport, localCount) =>
            win.ShredCrossSport.paintCounts(node, groups, query, sport, localCount, searchLabels, win.location.href);
        const frame = doc.getElementById("skateFrame");
        const viewport = doc.getElementById("catalogViewport");
        const loadingStatus = doc.getElementById("catalogLoading");
        const catalogErrorNode = doc.getElementById("catalogError");
        const catalogErrorMessage = doc.getElementById("catalogErrorMessage");
        const catalogRetryButton = doc.getElementById("catalogRetry");
        let departingDocument;
        let failedRetry = null;
        const unavailable = doc.getElementById("catalogUnavailable");
        const loadingAnnouncement = doc.getElementById("catalogLoadingStatus");
        const brand = doc.getElementById("brandHome");
        const shellSearch = doc.getElementById("shellSearch");
        const menu = doc.getElementById('headerMenu');
        const menuToggle = doc.getElementById('headerMenuToggle');
        const phoneHeader = win.matchMedia('(max-width: 640px)');
        function closeHeaderMenu(returnFocus = false) {
            if (menuToggle.getAttribute('aria-expanded') !== 'true') return;
            menuToggle.setAttribute('aria-expanded', 'false');
            if (returnFocus) menuToggle.focus({ preventScroll:true });
        }
        function syncHeaderWidth() {
            shellSearch.placeholder = phoneHeader.matches ? 'Search…' : 'Search deals, gear, brands or stores…';
            if (!phoneHeader.matches) closeHeaderMenu();
            const sections = menu.querySelector('.catalog-sections');
            if (sections) {
                if (phoneHeader.matches) menu.prepend(sections);
                else menu.append(sections);
            }
        }
        phoneHeader.addEventListener('change', syncHeaderWidth);
        syncHeaderWidth();
        menuToggle.addEventListener('click', () => {
            if (menuToggle.getAttribute('aria-expanded') === 'true') closeHeaderMenu();
            else menuToggle.setAttribute('aria-expanded', 'true');
        });
        menu.addEventListener('click', event => {
            if (event.target.closest('[data-catalog-control]')) closeHeaderMenu(true);
        }, { capture:true });
        for (const eventType of ['pointerdown', 'focusin']) {
            doc.addEventListener(eventType, event => {
                if (!menu.contains(event.target) && !menuToggle.contains(event.target)) closeHeaderMenu();
            });
        }
        doc.addEventListener('keydown', event => {
            if (event.key === 'Escape' && menuToggle.getAttribute('aria-expanded') === 'true') {
                event.preventDefault();
                closeHeaderMenu(true);
            }
        });
        const closedPanels = doc.getElementById('closedPanels');
        // Open panels keep their original positioning and keyboard order.
        const stuffPanel = doc.getElementById('myStuffPanel');
        const stuffToggle = doc.getElementById('myStuffToggle');
        const stuffName = doc.getElementById('myStuffName');
        let stuffReady = false, stuffReturnTabIndex = null;
        let phoneFiltersActive=false, phoneFiltersScroll=false, headerWasInert=false, phoneFiltersStart='';
        function paintPhoneFiltersHost(open) {
            const header=doc.querySelector('.shell-header');
            if(open)headerWasInert=header.inert;
            header.inert=open?true:headerWasInert;
            doc.body.classList.toggle('phone-filters-open',open);
        }
        function openPhoneFilters() {
            if(phoneFiltersActive||!win.matchMedia('(max-width: 640px)').matches)return;
            closeCategories();closeMyStuff();phoneFiltersActive=true;phoneFiltersScroll=false;
            phoneFiltersStart=win.location.href;
            win.history.pushState({...win.history.state,phoneFilters:1},'',win.location.href);
            paintPhoneFiltersHost(true);
        }
        function closePhoneFilters(scroll=false) {
            if(!phoneFiltersActive)return;
            phoneFiltersScroll=scroll;
            const next=mergeSkateURL(win.location.href,frame.contentWindow.location.href,config,state(win.location.href,config).sport.id);
            if(next.href!==phoneFiltersStart)finishPhoneFilters(false);
            else win.history.back();
        }
        function finishPhoneFilters(fromPop=true) {
            phoneFiltersActive=false;paintPhoneFiltersHost(false);
            const child=frame.contentWindow;
            // The picks apply live: consume only the sheet's history entry,
            // retaining the current catalog query rather than undoing a pick.
            try {
                const next=mergeSkateURL(win.location.href,child.location.href,config,state(win.location.href,config).sport.id);
                // Keep the pre-sheet browse entry when picks changed. Back from
                // an open sheet still closes it without undoing those picks.
                const method=fromPop&&next.href!==phoneFiltersStart?'pushState':'replaceState';
                win.history[method]({skateState:child.history.state},'',next);
                frame.dataset.currentURL=catalogURL(next,config,state(next,config).sport.id).href;
                syncSearch(next);
            }catch(_){}
            child.dispatchEvent(new child.CustomEvent('phonefiltersclose',{detail:{scroll:phoneFiltersScroll}}));
            phoneFiltersScroll=false;
        }
        function closeMyStuff(focus=false) {
            if (stuffPanel.hidden) return;
            stuffPanel.hidden = true;
            closedPanels.append(stuffPanel);
            stuffToggle.setAttribute('aria-expanded','false');
            doc.getElementById('myStuffBackdrop').hidden = true;
            doc.body.classList.remove('my-stuff-open');
            frame.inert = false;
            if (stuffReturnTabIndex == null) frame.removeAttribute('tabindex');
            else frame.setAttribute('tabindex',stuffReturnTabIndex);
            if(focus)(phoneHeader.matches ? menuToggle : stuffToggle).focus({preventScroll:true});
        }
        function sendStuff(type,extra={}) {
            if(!stuffReady || frame.hidden)return;
            const current = state(win.location.href,config);
            frame.contentWindow.postMessage({type,...extra,catalog:catalogURL(win.location.href,config,current.sport.id).pathname},win.location.origin);
        }
        stuffToggle.addEventListener('click',()=>{
            if(!stuffPanel.hidden){closeMyStuff(true);return;}
            closeCategories();closeHeaderMenu();
            stuffToggle.parentElement.append(stuffPanel);
            stuffPanel.hidden=false;stuffToggle.setAttribute('aria-expanded','true');
            doc.getElementById('myStuffBackdrop').hidden=false;
            doc.body.classList.add('my-stuff-open');
            stuffReturnTabIndex=frame.getAttribute('tabindex');frame.inert=true;frame.tabIndex=-1;
            doc.getElementById('myStuffClose').focus({preventScroll:true});
        });
        doc.getElementById('myStuffClose').addEventListener('click',()=>closeMyStuff(true));
        doc.getElementById('myStuffBackdrop').addEventListener('click',()=>closeMyStuff(true));
        doc.addEventListener('keydown',event=>{
            if(stuffPanel.hidden)return;
            if(event.key==='/'&&!event.target.closest('input,textarea,select'))closeMyStuff();
            if(event.key==='Escape'){event.preventDefault();event.stopPropagation();closeMyStuff(true);}
            if(event.key==='Tab'){
                const stops=[...stuffPanel.querySelectorAll('button,input,a[href]')].filter(node=>!node.disabled&&!node.hidden);
                const first=stops[0],last=stops[stops.length-1];
                if(event.shiftKey&&doc.activeElement===first){event.preventDefault();last?.focus();}
                else if(!event.shiftKey&&doc.activeElement===last){event.preventDefault();first?.focus();}
            }
        });
        function clearRename(){delete stuffName.dataset.rename;stuffName.value='';doc.getElementById('myStuffSave').textContent='Save current view';doc.getElementById('myStuffCancel').hidden=true;}
        doc.getElementById('myStuffCancel').addEventListener('click',clearRename);
        doc.getElementById('myStuffSaveForm').addEventListener('submit',event=>{
            event.preventDefault();const name=stuffName.value.trim();if(!name)return;
            sendStuff(stuffName.dataset.rename?'shreddeals:rename-view':'shreddeals:save-view',{name,id:stuffName.dataset.rename});
            clearRename();doc.getElementById('myStuffStatus').textContent='View saved.';
        });
        doc.getElementById('myStuffWatching').addEventListener('click',()=>sendStuff('shreddeals:toggle-watching'));
        doc.getElementById('myStuffBookmark').addEventListener('click',async()=>{
            let href=win.location.href;
            try {
                const child=frame.contentWindow;
                if(stuffReady&&typeof child.currentQuery==='function'){
                    const source=new URL(child.location.href);source.search=child.currentQuery();
                    href=mergeSkateURL(href,source,config,state(href,config).sport.id).href;
                }
                await win.navigator.clipboard.writeText(href);
                doc.getElementById('myStuffStatus').textContent='Selection link copied.';
            } catch(_){const input=doc.getElementById('myStuffCopyFallback');input.hidden=false;input.value=href;input.focus();input.select();doc.getElementById('myStuffStatus').textContent='Copy this selection link.';}
        });
        function renderStuff(data) {
            stuffReady=true;doc.getElementById('myStuffSave').disabled=false;
            const watching=doc.getElementById('myStuffWatching');watching.disabled=false;watching.setAttribute('aria-pressed',String(!!data.watching));watching.textContent=data.watching?'Show all deals':'Show watching';
            doc.getElementById('myStuffStars').textContent=data.stars+' starred deal'+(data.stars===1?'':'s')+' · '+data.matching+' matching this selection';
            const focused=doc.activeElement?.dataset?.viewKey;
            const list=doc.getElementById('myStuffViews');list.replaceChildren();
            for(const view of data.views||[]) {
                const row=doc.createElement('div');row.className='my-stuff-view';
                const apply=doc.createElement('button');apply.type='button';apply.className='apply-view';apply.textContent=view.name+(view.builtin?' · '+data.sportLabel:view.sport?' · '+(config.sports.find(sport=>sport.id===view.sport)?.label||view.sport):' · Shared');apply.dataset.viewKey='apply-'+view.id;
                apply.addEventListener('click',()=>{sendStuff('shreddeals:apply-view',{query:view.query});closeMyStuff(true);});row.appendChild(apply);
                if(!view.builtin){
                    const rename=doc.createElement('button');rename.type='button';rename.textContent='Rename';rename.dataset.viewKey='rename-'+view.id;rename.setAttribute('aria-label','Rename '+view.name);
                    rename.addEventListener('click',()=>{stuffName.value=view.name;stuffName.dataset.rename=view.id;doc.getElementById('myStuffSave').textContent='Rename view';doc.getElementById('myStuffCancel').hidden=false;stuffName.focus();});
                    const remove=doc.createElement('button');remove.type='button';remove.textContent='×';remove.dataset.viewKey='delete-'+view.id;remove.setAttribute('aria-label','Delete '+view.name);remove.addEventListener('click',()=>sendStuff('shreddeals:delete-view',{id:view.id}));row.append(rename,remove);
                }
                list.appendChild(row);
            }
            if(focused&&!stuffPanel.hidden)list.querySelector('[data-view-key='+JSON.stringify(focused)+']')?.focus({preventScroll:true});
        }
        let instantPreview = null;
        let searchSeq = 0;
        let globalSearchTimer;
        function onGlobalSearch() { return state(win.location.href, config).globalSearch; }
        function stripGlobalSearchParams(params) {
            for (const key of Array.from(params.keys())) {
                if (key.startsWith("gs_")) params.delete(key);
            }
        }
        function clearGlobalSearch({ push = true } = {}) {
            win.clearTimeout(globalSearchTimer);
            shellSearch.value = "";
            instantPreview?.close();
            const url = new URL(win.location.href);
            url.searchParams.delete("view");
            url.searchParams.delete("q");
            stripGlobalSearchParams(url.searchParams);
            if (url.href !== win.location.href) {
                win.history[push ? "pushState" : "replaceState"](win.history.state || {}, "", url);
            }
            const current = state(win.location.href, config);
            if (hasCatalog(current.sport) && frame.contentWindow && frame.dataset.ready) {
                const target = catalogURL(win.location.href, config, current.sport.id).href;
                frame.dataset.currentURL = target;
                frame.contentWindow.postMessage({ type: "shreddeals:search-query", query: "", seq: ++searchSeq }, win.location.origin);
            }
            render();
            shellSearch.focus({ preventScroll: true });
        }
        const globalSearchView = mountGlobalSearch(win, config, {
            crossSport,
            loadCards,
            searchLabels,
            onClear: () => clearGlobalSearch({ push: true }),
        });
        function submitGlobalSearch(rawQuery) {
            win.clearTimeout(globalSearchTimer);
            const query = String(rawQuery == null ? shellSearch.value : rawQuery).trim();
            instantPreview?.close();
            if (!query) {
                if (onGlobalSearch()) clearGlobalSearch({ push: true });
                else if (onTop()) submitTopSearch();
                return;
            }
            if (!crossSport) {
                if (onTop()) submitTopSearch();
                else searchEvent("shreddeals:search-key", { key: "Enter" });
                return;
            }
            const url = new URL(win.location.href);
            const prevQuery = (url.searchParams.get("q") || "").trim();
            if (prevQuery && prevQuery !== query) stripGlobalSearchParams(url.searchParams);
            url.searchParams.set("view", "search");
            url.searchParams.delete("scope");
            url.searchParams.set("q", query);
            if (url.href !== win.location.href) win.history.pushState(win.history.state || {}, "", url);
            render();
        }
        function syncSearch(url, { skipValue = false } = {}) {
            const current = state(url, config);
            const params = new URL(url).searchParams;
            const query = (hasCatalog(current.sport) || (crossSport && (current.sport.id === "top" || current.globalSearch))) ?
                params.get(current.scope ? 'ex_query' : 'q') || '' : '';
            if (!skipValue) {
                if (shellSearch.value !== query) instantPreview?.close();
                shellSearch.value = query;
            }
            shellSearch.disabled = !(hasCatalog(current.sport) || (crossSport && (current.sport.id === "top" || current.globalSearch))) ||
                (!current.globalSearch && frame.hasAttribute("data-loading"));
        }
        const topMatches = doc.getElementById("topSearchMatches");
        let topTimer, topSearchSeq = 0;
        function onTop() { return state(win.location.href, config).sport.id === "top" && !onGlobalSearch(); }
        function clearTopSearch() {
            shellSearch.value = "";
            instantPreview?.close();
            const url = new URL(win.location.href);
            if (url.searchParams.has("q")) {
                url.searchParams.delete("q");
                win.history.pushState(win.history.state, "", url);
            }
            searchTop(0);
            shellSearch.focus({ preventScroll: true });
        }
        function paintTopMatches(groups, query) {
            const found = groups
                .filter(group => group.matches.length)
                .sort((a, b) => b.matches.length - a.matches.length);
            const total = found.reduce((sum, group) => sum + group.matches.length, 0);
            topMatches.replaceChildren();
            topMatches.classList.toggle("search-other-empty", total === 0);
            const head = doc.createElement("div");
            head.className = "top-search-head";
            const summary = doc.createElement("span");
            summary.className = "top-search-summary";
            summary.textContent = total ?
                total + (total === 1 ? " result" : " results") + ' for "' + query + '" across all sports' :
                'No matches for "' + query + '" in any sport';
            const clear = doc.createElement("button");
            clear.type = "button";
            clear.className = "top-search-clear";
            clear.textContent = "Clear search";
            clear.addEventListener("click", clearTopSearch);
            head.append(summary, clear);
            topMatches.append(head);
            if (found.length) {
                const links = doc.createElement("div");
                links.className = "top-search-links";
                for (const { sport, matches } of found) {
                    const link = doc.createElement("a");
                    link.className = "top-search-link";
                    link.dataset.sport = sport;
                    const url = new URL(win.location.href);
                    url.search = new URLSearchParams({ sport, q: query });
                    url.hash = "";
                    link.href = url.href;
                    link.target = "_top";
                    link.textContent = matches.length + " in " + searchLabels[sport];
                    links.append(link);
                }
                topMatches.append(links);
            }
            topMatches.hidden = false;
        }
        function searchTop(delay) {
            win.clearTimeout(topTimer);
            const seq = ++topSearchSeq;
            const query = shellSearch.value.trim();
            if (!crossSport || !onTop() || !query) {
                topMatches.hidden = true;
                topMatches.replaceChildren();
                topDeals.setSearch("", null, 0, false);
                return;
            }
            if (delay === 0) topDeals.setSearch(query, null, 0, true);
            topTimer = win.setTimeout(async () => {
                const groups = await crossSport.matches(query);
                if (seq !== topSearchSeq || !onTop() || shellSearch.value.trim() !== query) return;
                const matchedKeys = new Map();
                let total = 0;
                for (const group of groups) {
                    total += group.matches.length;
                    if (group.matches.length) {
                        matchedKeys.set(
                            group.sport,
                            new Set(group.matches.map(item => topDeals.normKey(item.row.name, item.row.store)))
                        );
                    }
                }
                topDeals.setSearch(query, matchedKeys, total, false);
                paintTopMatches(groups, query);
            }, delay);
        }
        function submitTopSearch() {
            const url = new URL(win.location.href);
            const query = shellSearch.value.trim();
            if (query) url.searchParams.set("q", query);
            else url.searchParams.delete("q");
            if (url.href !== win.location.href) win.history.pushState(win.history.state, "", url);
            searchTop(0);
        }
        function sendSearch() {
            if (onGlobalSearch()) {
                win.clearTimeout(globalSearchTimer);
                const query = shellSearch.value.trim();
                if (!query) {
                    clearGlobalSearch({ push: false });
                    return;
                }
                globalSearchTimer = win.setTimeout(() => {
                    if (!onGlobalSearch() || shellSearch.value.trim() !== query) return;
                    const url = new URL(win.location.href);
                    url.searchParams.set("q", query);
                    if (url.href !== win.location.href) win.history.replaceState(win.history.state || {}, "", url);
                    globalSearchView.show(query);
                }, 250);
                return;
            }
            if (onTop()) {
                if (!shellSearch.value.trim()) {
                    const url = new URL(win.location.href);
                    if (url.searchParams.has("q")) {
                        url.searchParams.delete("q");
                        win.history.replaceState(win.history.state, "", url);
                    }
                    searchTop(0);
                    return;
                }
                searchTop(250);
                return;
            }
            if (frame.hidden || !frame.contentWindow) return;
            frame.contentWindow.postMessage({ type:"shreddeals:search-query", query:shellSearch.value, seq:++searchSeq }, win.location.origin);
        }
        shellSearch.addEventListener("input", sendSearch);
        if (crossSport && win.mountSearchMisses) win.mountSearchMisses(win, shellSearch, {
            apiBase: config.searchMissApiBase || win.SHRED_SEARCH_MISS_API_BASE,
            sport: () => state(win.location.href, config).sport.id,
            async isMiss(query) {
                const current = state(win.location.href, config);
                if (!onTop() && !current.globalSearch) return false;
                const groups = await crossSport.matches(query);
                const now = state(win.location.href, config);
                return (now.sport.id === "top" || now.globalSearch) &&
                    groups.every(group => group.available && !group.matches.length);
            }
        });
        function searchEvent(type, extra={}) {
            if (!frame.hidden) frame.contentWindow.postMessage({type,...extra},win.location.origin);
        }
        if (crossSport && config.searchCards && win.ShredInstantPreview) {
            instantPreview = win.ShredInstantPreview.mount(win, {
                input: shellSearch,
                popup: doc.getElementById("shellSuggestions"),
                search: crossSport,
                urls: config.searchCards,
                loadCards,
                labels: searchLabels,
                activeSport() {
                    const current = state(win.location.href, config);
                    return !shellSearch.disabled && !current.scope ? (current.globalSearch ? "all" : current.sport.id) : null;
                },
                submit() {
                    submitGlobalSearch();
                }
            });
        }
        shellSearch.addEventListener('focus', () => searchEvent('shreddeals:search-focus',{focused:true}));
        shellSearch.addEventListener('blur', () => {
            doc.getElementById('shellSuggestions').hidden = true;
            shellSearch.setAttribute('aria-expanded','false');
            searchEvent('shreddeals:search-focus',{focused:false});
        });
        shellSearch.addEventListener('keydown', event => {
            if (event.isComposing || !['ArrowDown','ArrowUp','Enter','Escape'].includes(event.key)) return;
            if (instantPreview?.keydown(event)) { event.preventDefault(); return; }
            if (event.key === "Enter" && !state(win.location.href, config).scope && crossSport && shellSearch.value.trim()) {
                event.preventDefault();
                submitGlobalSearch();
                return;
            }
            if (onTop() || onGlobalSearch()) {
                if (event.key === "Enter") { event.preventDefault(); submitGlobalSearch(); }
                return;
            }
            event.preventDefault(); searchEvent('shreddeals:search-key',{key:event.key});
        });
        doc.addEventListener("keydown", event => {
            if (event.key !== "/" || event.ctrlKey || event.altKey || event.metaKey) return;
            const t = event.target;
            if (t && (t.closest("input,textarea,select") || t.isContentEditable)) return;
            event.preventDefault(); shellSearch.focus();
        });
        brand.textContent = config.brand.name;
        brand.title = config.brand.domain || "Back to Skate";
        const panel = doc.getElementById('categoryPanel');
        const choices = doc.getElementById('categoryChoices');
        const sources = new Map();
        let menuSport = null, opener = null, dismissTimer;
        const categoryLoads = new Map(), categoryErrors = new Set(), categoryCache = new Map();
        let suppressFocus = false, hoverBlockPoint = null, pendingMenuFocus = null;
        function closeCategories(focus=false) {
            win.clearTimeout(dismissTimer);
            if (!panel.hidden) {
                panel.hidden = true;
                closedPanels.append(panel);
            }
            menuSport = null;
            pendingMenuFocus = null;
            sportTabs.querySelectorAll('a').forEach(button => button.setAttribute('aria-expanded','false'));
            doc.getElementById('categoryToggle').setAttribute('aria-expanded','false');
            if (focus && opener?.isConnected) {
                suppressFocus = true; opener.focus({preventScroll:true}); suppressFocus = false;
            }
        }
        function fitCategories() {
            if (panel.hidden) return;
            const height = win.visualViewport?.height || win.innerHeight;
            panel.style.maxHeight = Math.max(0,Math.min(460,height-panel.getBoundingClientRect().top-12)) + 'px';
        }
        win.addEventListener('resize',fitCategories);
        win.visualViewport?.addEventListener('resize',fitCategories);
        function refreshCategories() {
            const entry = sources.get(menuSport);
            choices.replaceChildren();
            const sport = config.sports.find(item => item.id === menuSport);
            doc.getElementById('categoryTitle').textContent = (sport?.label || '') + ' categories';
            panel.setAttribute('aria-busy',String(!entry));
            doc.getElementById('categoryHint').textContent = entry ?
                'Full catalog counts. Choosing a category clears filters.' : 'Loading catalog categories…';
            if (!entry) {
                if (categoryErrors.has(menuSport)) {
                    panel.setAttribute('aria-busy','false');
                    doc.getElementById('categoryHint').textContent = 'Categories could not load. Reopen this menu to retry.';
                }
                return;
            }
            const selected = entry.source?.querySelector('[aria-pressed=true]')?.dataset.part;
            for (const original of entry.categories) {
                const part = original.category;
                const button = doc.createElement('button');
                button.type = 'button'; button.className = 'category-choice'; button.dataset.part = part;
                const name = part === 'all' ? 'All products' : original.label || part;
                const count = String(original.count);
                const active = !!entry.source && menuSport === state(win.location.href,config).sport.id && selected === part;
                for (const [className,text] of [['category-name',name],['category-count',count]]) {
                    const span = doc.createElement('span'); span.className = className; span.textContent = text; button.appendChild(span);
                }
                button.dataset.count = count;
                button.setAttribute('aria-pressed',String(active));
                button.disabled = Number(count) === 0 && !active && part !== 'all';
                button.setAttribute('aria-label',name + ', ' + count + ' catalog products');
                button.addEventListener('click',() => {
                    const next = categoryURL(win.location.href,config,menuSport,original.slug);
                    win.history.pushState({},'',next); render();
                    opener = doc.getElementById('sport-'+state(win.location.href,config).sport.id);
                    closeCategories(true);
                });
                choices.appendChild(button);
            }
            if (pendingMenuFocus === menuSport && doc.activeElement === opener) {
                pendingMenuFocus = null; choices.querySelector('button:not(:disabled)')?.focus();
            }
        }
        const catalogRegistrations = new WeakMap();
        const pendingCatalogs = new WeakSet();
        function registerCategories(source,child,catalogDocument=source?.ownerDocument) {
            function isCurrent() {
                try {
                    const current = state(win.location.href,config);
                    return !current.scope && hasCatalog(current.sport) && source?.ownerDocument === catalogDocument &&
                        child === frame.contentWindow && child.document === catalogDocument &&
                        new URL(catalogDocument.URL).pathname === new URL(current.sport.catalog,win.location.href).pathname;
                } catch (_) { return false; }
            }
            if (!isCurrent()) return false;
            const sport = state(win.location.href,config).sport;
            const isExternal = isExternalCatalogDocument(catalogDocument);
            // Older cached catalogs predate the ready event. Only use their globals
            // after load on inline documents; external-data catalogs must publish
            // shredCatalogReady after their JSON fetches finish.
            const api = catalogDocument.shredCatalogReady || (!isExternal && catalogDocument.readyState === 'complete' &&
                typeof child.dealRows === 'function' && typeof child.typeSlug === 'function' ?
                {dealRows:child.dealRows,typeSlug:child.typeSlug,typedFilters:child.typedFilters} : null);
            if (!api) {
                if (!pendingCatalogs.has(catalogDocument)) {
                    pendingCatalogs.add(catalogDocument);
                    const retry = ()=>registerCategories(source,child,catalogDocument);
                    catalogDocument.addEventListener('shreddeals:catalog-ready',retry,{once:true});
                    if (!isExternal) child.addEventListener('load',retry,{once:true});
                    child.addEventListener('pagehide',()=>{
                        catalogDocument.removeEventListener('shreddeals:catalog-ready',retry);
                        if (!isExternal) child.removeEventListener('load',retry);
                    },{once:true});
                }
                return false;
            }
            const previous = catalogRegistrations.get(catalogDocument);
            if (previous && sources.get(sport.id) === previous) return true;
            // Count actual catalog rows once, before any filter semantics. Direct
            // filtered URLs may already have changed every source button count.
            const counts = baseCategoryCounts(api.dealRows());
            const categories = [...source.querySelectorAll('button[data-part]')]
                .sort((a,b)=>Number(a.dataset.order)-Number(b.dataset.order))
                .map(button=>({category:button.dataset.part, slug:api.typeSlug(button.dataset.part),
                    label:button.querySelector('.quick-name').textContent,
                    count:counts[button.dataset.part] || 0}));
            const entry = {source,child,categories}; sources.set(sport.id,entry);
            catalogRegistrations.set(catalogDocument,entry);
            function sync() {
                if (sources.get(sport.id) !== entry || !isCurrent()) return;
                if (menuSport === sport.id && !panel.hidden) {
                    // Preserve keyboard focus when counts change in the open menu.
                    const focused = choices.contains(doc.activeElement) ? doc.activeElement.dataset.part : null;
                    refreshCategories();
                    if (focused) choices.querySelector('[data-part='+JSON.stringify(focused)+']')?.focus({preventScroll:true});
                }
                if (state(win.location.href,config).sport.id !== sport.id || state(win.location.href,config).scope) return;
                const selected = source.querySelector('[aria-pressed=true]');
                const parts = typeof api.typedFilters === 'function' ? api.typedFilters(catalogDocument.getElementById('searchInput')?.value || '').parts : null;
                const searching = parts?.length && (parts.length !== 1 || parts[0] !== selected?.dataset.part);
                const label = searching ? 'Search results' : selected?.dataset.part === 'all' ? 'All products' : selected?.querySelector('.quick-name')?.textContent || 'Categories';
                doc.getElementById('categoryLabel').textContent = label;
                doc.getElementById('categoryCount').textContent = /^\s*([\d,]+)/.exec(catalogDocument.getElementById('statusCounts')?.textContent || '')?.[1] || '0';
                const toggle = doc.getElementById('categoryToggle');
                toggle.disabled = false; toggle.setAttribute('aria-label',sport.label + ': ' + label + '. Choose product category');
                doc.getElementById('categoryNavigation').hidden = false;
                if (panel.hidden && (menuSport === sport.id || !menuSport)) { menuSport = sport.id; refreshCategories(); }
            }
            const observer = new MutationObserver(sync);
            observer.observe(source,{childList:true,subtree:true,attributes:true,characterData:true});
            const status = catalogDocument.getElementById('statusCounts');
            if (status) observer.observe(status,{childList:true,subtree:true,characterData:true});
            child.addEventListener('pagehide',()=>{
                observer.disconnect();
                if(sources.get(sport.id)===entry) {
                    if(categoryCache.has(sport.id))sources.set(sport.id,{categories:categoryCache.get(sport.id)});
                    else sources.delete(sport.id);
                }
            },{once:true});
            sync();
            return true;
        }
        function openSportMenu(id,button) {
            if (id === 'top') { closeCategories(); return; }
            win.clearTimeout(dismissTimer);
            if (panel.hidden) region.append(panel);
            menuSport = id; opener = button; panel.hidden = false;
            sportTabs.querySelectorAll('a').forEach(node=>node.setAttribute('aria-expanded',String(node === button)));
            doc.getElementById('categoryToggle').setAttribute('aria-expanded',String(button.id === 'categoryToggle'));
            const sport = config.sports.find(item=>item.id===id);
            const current = state(win.location.href,config);
            // A departing catalog can still be unloading. Never show its
            // filtered live counts as another sport's unfiltered totals.
            if (sources.get(id)?.source && (current.sport.id !== id || current.scope)) {
                if (categoryCache.has(id)) sources.set(id,{categories:categoryCache.get(id)});
                else sources.delete(id);
            }
            if (hasCatalog(sport) && !sources.has(id) && !categoryLoads.has(id)) {
                categoryErrors.delete(id);
                const load = win.fetch(sport.categoriesURL).then(response=>{
                    if (!response.ok) throw new Error('Category metadata unavailable');
                    return response.json();
                }).then(categories=>{
                    if (!Array.isArray(categories) || !categories.every(item=>typeof item.category==='string' && typeof item.slug==='string' && Number.isInteger(item.order) && Number.isInteger(item.count) && item.count>=0)) throw new Error('Invalid category metadata');
                    categoryCache.set(id,categories);
                    // A catalog may have become active while the request ran.
                    if (!sources.get(id)?.source) sources.set(id,{categories:categories.sort((a,b)=>a.order-b.order)});
                }).catch(()=>categoryErrors.add(id)).finally(()=>{
                    categoryLoads.delete(id);
                    if(menuSport===id && !panel.hidden) {refreshCategories();fitCategories();}
                });
                categoryLoads.set(id,load);
            }
            refreshCategories(); fitCategories();
            if (!hasCatalog(config.sports.find(item=>item.id===id))) {
                panel.setAttribute('aria-busy','false');
                doc.getElementById('categoryHint').textContent = 'No catalog available for this sport yet.';
            }
        }
        const region = doc.querySelector('.browse-nav');
        const canHover = win.matchMedia('(any-hover: hover)');
        region.addEventListener('pointerenter',()=>win.clearTimeout(dismissTimer));
        doc.addEventListener('pointermove',event=>{
            if (!canHover.matches || !hoverBlockPoint || event.pointerType === 'touch' || Math.hypot(event.clientX-hoverBlockPoint.x,event.clientY-hoverBlockPoint.y)<3) return;
            hoverBlockPoint = null;
            const button = event.target.closest('#sportTabs a');
            if (button) openSportMenu(button.id.slice(6),button);
        });
        region.addEventListener('pointerleave',event=>{
            if (event.pointerType !== 'touch') dismissTimer = win.setTimeout(()=>closeCategories(),180);
        });
        doc.getElementById('categoryToggle').addEventListener('click',event=> {
            if (!panel.hidden) {
                closeCategories(true);
            } else {
                openSportMenu(state(win.location.href,config).sport.id,event.currentTarget);
                if (event.detail === 0) doc.getElementById('categoryClose').focus({preventScroll:true});
            }
        });
        doc.getElementById('categoryClose').addEventListener('click',()=>closeCategories(true));
        doc.addEventListener('pointerdown',event=>{if(!event.target.closest('.browse-nav'))closeCategories();});
        doc.addEventListener('focusin',event=>{if(!event.target.closest('.browse-nav'))closeCategories();});
        doc.addEventListener('keydown',event=>{if(event.key==='Escape'&&!panel.hidden){event.preventDefault();closeCategories(true);}});
        region.addEventListener('keydown',event=>{
            if (event.key !== 'ArrowDown' || choices.contains(event.target)) return;
            event.preventDefault();
            const id = event.target.id.startsWith('sport-') ? event.target.id.slice(6) : state(win.location.href,config).sport.id;
            openSportMenu(id,event.target);
            const first = choices.querySelector('button:not(:disabled)');
            if (first) first.focus(); else pendingMenuFocus = id;
        });
        choices.addEventListener('keydown',event=>{
            const buttons = [...choices.querySelectorAll('button:not(:disabled)')];
            const index = buttons.indexOf(doc.activeElement);
            const key = event.key==='ArrowDown'?'ArrowRight':event.key==='ArrowUp'?'ArrowLeft':event.key;
            const next = nextIndex(index,key,buttons.length);
            if(next==null||!buttons.length)return;
            event.preventDefault();buttons[next].focus();
        });
        function choose(sportId, focusGroup) {
            const next = navigate(win.location.href, config, sportId);
            if (next.href !== win.location.href) win.history.pushState(win.history.state || {}, "", next);
            render(focusGroup);
        }
        function chooseView(scopeId) {
            const next = new URL(win.location.href);
            const current = state(next, config);
            const scope = (config.exploreScopes || []).find(item => item.id === scopeId && item.sport === current.sport.id);
            clearCatalogQuery(next.searchParams, config);
            next.hash = "";
            next.searchParams.delete("view");
            next.searchParams.delete("scope");
            if (scope) { next.searchParams.set("view", "explore"); next.searchParams.set("scope", scope.id); }
            win.history.pushState({}, "", next);
            render();
        }
        sportTabs.setAttribute('role', 'tablist');
        for (const item of config.sports) {
            const link = doc.getElementById('sport-' + item.id);
            // Static hrefs serve script-free catalogs. New tabs should keep the shared menus.
            link.setAttribute('href', '?sport=' + encodeURIComponent(item.id));
            link.setAttribute('role', 'tab');
            if (item.id !== 'top') link.setAttribute('aria-haspopup', 'true');
            link.setAttribute('aria-expanded', 'false');
            link.setAttribute('aria-controls', item.id === 'top' ? 'sportPanel' : 'categoryPanel sportPanel');
            link.addEventListener('pointerenter',event=>{if(canHover.matches && event.pointerType !== 'touch' && !hoverBlockPoint)openSportMenu(item.id,link);});
            link.addEventListener('focus',()=>{if(!suppressFocus)openSportMenu(item.id,link);});
            let touch = false;
            link.addEventListener('pointerdown',event=>{
                touch = event.pointerType === 'touch';
                if (item.id === 'top') closeCategories();
            });
            link.addEventListener("click", event => {
                if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
                event.preventDefault();
                if (item.id === 'top') {
                    touch = false;
                    hoverBlockPoint = {x:event.clientX,y:event.clientY};
                    closeCategories();
                    const next = navigate(win.location.href, config, item.id);
                    clearCatalogQuery(next.searchParams, config);
                    if (next.href !== win.location.href) win.history.pushState({}, '', next);
                    render();
                    closeCategories();
                    return;
                }
                if (touch) {
                    touch = false;
                    if (hasCatalog(item)) {
                        openSportMenu(item.id, link);
                        return;
                    }
                }
                hoverBlockPoint = {x:event.clientX,y:event.clientY};
                const next = navigate(win.location.href,config,item.id);
                clearCatalogQuery(next.searchParams,config);
                next.searchParams.delete('type');
                next.searchParams.set('type','all');
                win.history.pushState({},'',next);render();closeCategories();
            });
            link.addEventListener("keydown", event => {
                if (event.key === ' ') {
                    event.preventDefault();
                    link.click();
                    return;
                }
                const index = nextIndex(config.sports.indexOf(item), event.key, config.sports.length);
                if (index == null) return;
                event.preventDefault();
                doc.getElementById('sport-' + config.sports[index].id).focus();
            });
        }
        function isExternalCatalogDocument(catalogDocument) {
            if (!catalogDocument || typeof catalogDocument.getElementById !== "function") return false;
            for (const id of ["catalogJson", "technicalCatalog"]) {
                const node = catalogDocument.getElementById(id);
                if (node && node.getAttribute && node.getAttribute("data-src") && !(node.textContent && node.textContent.trim())) return true;
            }
            return false;
        }
        function isActiveCatalogDocument(child, catalogDocument) {
            if (frame.hidden || child !== frame.contentWindow || catalogDocument !== frame.contentDocument ||
                catalogDocument === departingDocument) return false;
            const current = state(win.location.href, config);
            if (!hasCatalog(current.sport)) return false;
            const target = catalogURL(win.location.href, config, current.sport.id);
            try {
                const actual = new URL(catalogDocument.URL);
                return actual.origin === target.origin && actual.pathname === target.pathname;
            } catch (_) {
                return false;
            }
        }
        // An email dialog is usable before catalog hydration. Keep the true
        // loading/error flags so closing it restores the correct overlay.
        function syncCatalogOverlay() {
            const loading = frame.hasAttribute("data-loading");
            const failed = frame.hasAttribute("data-error");
            const child = frame.contentDocument;
            const alerts = (loading || failed) && child?.body?.classList.contains("alerts-open") &&
                isActiveCatalogDocument(frame.contentWindow, child);
            loadingStatus.hidden = !loading || alerts;
            loadingAnnouncement.textContent = loading && !alerts ? "Loading catalog…" : "";
            if (catalogErrorNode) catalogErrorNode.hidden = !failed || alerts;
            const blocked = (loading || failed) && !alerts;
            frame.toggleAttribute("data-blocked", blocked);
            frame.inert = blocked;
            frame.setAttribute("aria-hidden", String(frame.hidden || blocked));
            frame.tabIndex = frame.hidden || blocked ? -1 : 0;
            shellSearch.disabled = loading || failed || (frame.hidden && !(crossSport && (onTop() || onGlobalSearch())));
        }
        frame.addEventListener("shreddeals:alerts-visibility", () => {
            const child = frame.contentDocument;
            if (!isActiveCatalogDocument(frame.contentWindow, child)) return;
            // The frame may have consumed the token before its history bridge
            // loaded. Scrub the matching shell fragment without reloading it.
            const url = new URL(win.location.href);
            const fragment = new URLSearchParams(url.hash.slice(1));
            if (!child.location.hash && (fragment.has("verify") || fragment.has("manage")) &&
                url.hash === new URL(frame.dataset.currentURL).hash) {
                url.hash = "";
                win.history.replaceState(win.history.state, "", url);
                frame.dataset.currentURL = catalogURL(url, config, state(url, config).sport.id).href;
            }
            if (frame.hasAttribute("data-loading") || frame.hasAttribute("data-error")) syncCatalogOverlay();
        });
        function paintCatalogError(errorState) {
            const hasError = Boolean(errorState);
            doc.body.classList.toggle("catalog-error-open", hasError);
            frame.toggleAttribute("data-error", hasError);
            if (hasError) {
                doc.body.classList.remove("catalog-loading");
                frame.removeAttribute("data-loading");
                if (catalogErrorMessage) {
                    catalogErrorMessage.textContent = errorState.message || "Could not load this catalog. Try again.";
                }
                syncCatalogOverlay();
            } else {
                failedRetry = null;
            }
        }
        function paintCatalogLoading(loading) {
            if (loading) paintCatalogError(null);
            doc.body.classList.toggle("catalog-loading", loading);
            frame.toggleAttribute("data-loading", loading);
            syncCatalogOverlay();
        }
        function catalogReady(child, catalogDocument) {
            // Navigations reuse the iframe's WindowProxy. Only the active
            // document may reveal the catalog behind the loading state.
            if (!isActiveCatalogDocument(child, catalogDocument) ||
                (!frame.hasAttribute("data-loading") && !frame.hasAttribute("data-error"))) return false;
            departingDocument = null;
            paintCatalogError(null);
            paintCatalogLoading(false);
            return true;
        }
        function catalogFailed(child, catalogDocument, detail) {
            if (!isActiveCatalogDocument(child, catalogDocument)) return false;
            departingDocument = null;
            failedRetry = {
                child,
                catalogDocument,
                retry: typeof detail?.retry === "function" ? detail.retry : null,
            };
            paintCatalogError({ message: (detail && detail.message) || "Could not load this catalog. Try again." });
            return true;
        }
        if (catalogRetryButton) {
            catalogRetryButton.addEventListener("click", () => {
                const current = state(win.location.href, config);
                if (!hasCatalog(current.sport)) return;
                const activeRetry = failedRetry;
                paintCatalogLoading(true);
                if (activeRetry && activeRetry.child === frame.contentWindow &&
                    activeRetry.catalogDocument === frame.contentDocument &&
                    typeof activeRetry.retry === "function") {
                    try {
                        activeRetry.retry();
                        return;
                    } catch (_) { /* fall through to iframe replace */ }
                }
                const target = catalogURL(win.location.href, config, current.sport.id).href;
                departingDocument = frame.contentDocument;
                frame.dataset.currentURL = target;
                try { frame.contentWindow.location.replace(target); } catch (_) { frame.src = target; }
            });
        }
        function restoreFrame(historyState) {
            const sport = state(win.location.href, config).sport;
            if (!hasCatalog(sport) || !frame.dataset.ready) return;
            const expected = catalogURL(win.location.href, config, sport.id);
            if (frame.dataset.currentURL !== expected.href) return;
            frame.contentWindow.postMessage({ type: "shreddeals:restore", href: expected.href, state: historyState && historyState.skateState || null }, win.location.origin);
        }
        function render(focusGroup) {
            instantPreview?.close();
            closeHeaderMenu();closeMyStuff();stuffReady=false;clearRename();
            doc.getElementById('myStuffViews').replaceChildren();
            doc.getElementById('myStuffSave').disabled=true;doc.getElementById('myStuffWatching').disabled=true;
            doc.getElementById('myStuffStars').textContent='';doc.getElementById('myStuffStatus').textContent='';
            const current = state(win.location.href, config);
            const isGlobalSearch = current.globalSearch && Boolean(crossSport);
            if(current.scope || !hasCatalog(current.sport) || isGlobalSearch)doc.getElementById('myStuffStatus').textContent='Personal tools are available in Deals. You can still bookmark this selection.';
            closeCategories();
            menuSport = current.sport.id;
            const categories = doc.getElementById('categoryNavigation');
            categories.hidden = true;
            doc.getElementById('categoryToggle').disabled = true;
            syncSearch(win.location.href);
            const unchangedCatalog = !isGlobalSearch && hasCatalog(current.sport) && frame.dataset.currentURL === catalogURL(win.location.href,config,current.sport.id).href;
            if (!unchangedCatalog && !isGlobalSearch) doc.getElementById('categoryChoices').replaceChildren();
            if (unchangedCatalog && !current.scope && doc.querySelector('#categoryChoices button')) {
                categories.hidden = false;
                doc.getElementById('categoryToggle').disabled = false;
            }
            for (const link of sportTabs.querySelectorAll('a')) {
                const selected = !isGlobalSearch && link.id === 'sport-' + current.sport.id;
                link.setAttribute('aria-selected', String(selected));
                if (selected) link.setAttribute('aria-current', 'page');
                else link.removeAttribute('aria-current');
                link.tabIndex = selected || (isGlobalSearch && link.id === 'sport-' + current.sport.id) ? 0 : -1;
            }
            if (sportTabs.scrollWidth > sportTabs.clientWidth) {
                const selectedTab = doc.getElementById("sport-" + current.sport.id);
                selectedTab.scrollIntoView({ block:"nearest", inline:"nearest" });
            }
            doc.getElementById("sportPanel").setAttribute("aria-labelledby", isGlobalSearch ? "globalSearchTitle" : "sport-" + current.sport.id);
            if (!config.production) doc.title = config.brand.name + " · " + (isGlobalSearch ? "Search" : current.sport.label) + " preview";
            const top = !isGlobalSearch && current.sport.id === 'top';
            topDeals.setActive(top);
            searchTop(0);
            globalSearchView.setActive(isGlobalSearch);
            if (isGlobalSearch) {
                globalSearchView.show(new URL(win.location.href).searchParams.get("q") || "");
            }
            const skate = !isGlobalSearch && hasCatalog(current.sport);
            if (viewport) viewport.hidden = !skate;
            frame.hidden = !skate;
            unavailable.hidden = skate || top || isGlobalSearch;
            unavailable.textContent = skate ? "" : current.sport.label + " catalog is unavailable. Choose another sport.";
            const note = doc.getElementById("contextNote");
            note.hidden = !!config.production;
            if (skate) {
                note.textContent = config.production ? "" : (current.sport.id === "skate" ? "Skate · saved SkateDeals catalog" : current.sport.label + " · preview catalog") + ". Development preview; live delivery is disabled.";
                const target = catalogURL(win.location.href, config, current.sport.id).href;
                if (frame.dataset.currentURL !== target) {
                    delete frame.dataset.ready;
                    searchSeq = 0;
                    const loaded = frame.dataset.currentURL;
                    departingDocument = frame.contentDocument;
                    frame.dataset.currentURL = target;
                    paintCatalogLoading(true);
                    // Swapping catalogs (Skate to BMX) must not add a history
                    // entry of its own, or Back would only change the frame.
                    let replaced = false;
                    if (loaded) {
                        try { frame.contentWindow.location.replace(target); replaced = true; } catch (_) { /* not loaded yet */ }
                    }
                    if (!replaced) frame.src = target;
                } else {
                    paintCatalogLoading(frame.hasAttribute("data-loading"));
                }
            } else {
                paintCatalogError(null);
                paintCatalogLoading(false);
                note.textContent = config.production ? "" : (isGlobalSearch ? "All sports · search results" : current.sport.label + " · navigation prototype");
            }
            if (focusGroup) {
                const target = doc.getElementById("sport-" + current.sport.id);
                suppressFocus = true; target.focus({ preventScroll: true }); suppressFocus = false;
                target.scrollIntoView({ block: "nearest", inline: "nearest" });
            }
        }
        win.addEventListener("popstate", event => {
            if(phoneFiltersActive){finishPhoneFilters();return;}
            if(event.state?.phoneFilters&&win.matchMedia('(max-width: 640px)').matches){
                const expected=catalogURL(win.location.href,config,state(win.location.href,config).sport.id);
                if(frame.dataset.currentURL===expected.href){
                    phoneFiltersActive=true;phoneFiltersStart=win.location.href;paintPhoneFiltersHost(true);
                    frame.contentWindow.dispatchEvent(new frame.contentWindow.CustomEvent('phonefiltersopen'));return;
                }
            }
            render();restoreFrame(event.state);
        });
        win.addEventListener("message", event => {
            if (event.origin !== win.location.origin || event.source !== frame.contentWindow || !event.data) return;
            const currentState = state(win.location.href, config);
            const current = currentState.sport;
            const currentSport = current.id;
            if(event.data.type==='shreddeals:my-stuff'){
                if (currentState.globalSearch) return;
                try {mergeSkateURL(win.location.href,event.data.href,config,currentSport);renderStuff(event.data);}catch(_){}
                return;
            }
            if (event.data.type === "shreddeals:search-sync") {
                if (currentState.globalSearch || !hasCatalog(current) || typeof event.data.query !== 'string') return;
                const seq = event.data.seq;
                if (searchSeq > 0 && (typeof seq !== "number" || seq < searchSeq)) return;
                try {
                    // Reject messages still queued from the previous sport/view.
                    mergeSkateURL(win.location.href, event.data.href, config, currentSport);
                    if (shellSearch.value !== event.data.query) instantPreview?.close();
                    shellSearch.value = event.data.query;
                } catch (_) { /* Ignore a late load or foreign path. */ }
                return;
            }
            if (event.data.type === "shreddeals:back") { if (!currentState.globalSearch && hasCatalog(current)) win.history.back(); return; }
            if (event.data.type !== "shreddeals:skate-url") return;
            try {
                if (currentState.globalSearch || !hasCatalog(current)) {
                    // A late load while hidden must not rewrite global search or another active sport.
                    frame.dataset.ready = "true";
                    return;
                }
                // Throws for a late load of another sport's catalog: ignored.
                const next = mergeSkateURL(win.location.href, event.data.href, config, currentSport);
                const seq = event.data.seq;
                const staleSearch = searchSeq > 0 && (typeof seq !== "number" || seq < searchSeq);
                syncSearch(next.href, { skipValue: staleSearch || doc.activeElement === shellSearch });
                frame.dataset.ready = "true";
                // Cache the shell's logical URL, including retained unknown keys,
                // rather than reloading whenever the embedded normalizer drops one.
                frame.dataset.currentURL = catalogURL(next, config, currentSport).href;
                const method = !phoneFiltersActive&&event.data.action === "push" ? "pushState" : "replaceState";
                const value={skateState:event.data.state || null};
                if(phoneFiltersActive)value.phoneFilters=1;
                win.history[method](value, "", next);
            } catch (_) { /* Ignore foreign paths and malformed messages. */ }
        });
        brand.addEventListener("click", () => choose("skate", "sport"));
        render();
        return { render, choose, chooseView, state: () => state(win.location.href, config), closeCategories, registerCategories, catalogReady, catalogFailed, openPhoneFilters, closePhoneFilters, crossSport, paintSearchCounts,
            handlesSearchPreview: () => instantPreview?.ownsPopup(), bridgeVersion: config.bridgeVersion };
    }
    return { state, navigate, categoryURL, baseCategoryCounts, skateURL, catalogURL, mergeSkateURL, nextIndex, mount };
});
