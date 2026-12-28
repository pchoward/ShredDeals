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
    const NAV_KEYS = ["sport", "discipline", "view", "scope", "u", "vid"];
    function safeWebURL(value) {
        try {
            const url = new URL(String(value || ""));
            return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password ? url.href : "";
        } catch (_) { return ""; }
    }
    function dealURL(baseURL, sportId, productUrl, vid) {
        const safe = safeWebURL(productUrl);
        if (!safe) return "";
        const next = new URL(baseURL);
        next.search = "";
        next.hash = "";
        next.searchParams.set("sport", sportId || "skate");
        next.searchParams.set("view", "deal");
        next.searchParams.set("u", safe);
        if (vid && /^\d+$/.test(String(vid).trim())) next.searchParams.set("vid", String(vid).trim());
        return next.href;
    }
    function state(url, config) {
        const parsed = new URL(url);
        const sport = config.sports.find(item => item.id === parsed.searchParams.get("sport")) || config.sports.find(item => item.id === config.defaultSport);
        const view = parsed.searchParams.get("view");
        const scope = (config.exploreScopes || []).find(item => item.sport === sport.id && item.id === parsed.searchParams.get("scope"));
        const globalSearch = view === "search" && Boolean((parsed.searchParams.get("q") || "").trim());
        const dealUrl = view === "deal" ? safeWebURL(parsed.searchParams.get("u") || "") : "";
        const dealVid = dealUrl ? (parsed.searchParams.get("vid") || "").trim() : "";
        const productDetail = Boolean(dealUrl);
        return { sport, scope: view === "explore" ? scope : null, globalSearch, productDetail, dealUrl, dealVid };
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
        if ((current.id !== sport.id || currentState.scope || currentState.globalSearch || currentState.productDetail) && hasCatalog(current) && hasCatalog(sport)) clearCatalogQuery(next.searchParams, config);
        if (currentState.globalSearch) next.searchParams.delete("q");
        next.searchParams.set("sport", sport.id);
        next.searchParams.delete("discipline");
        next.searchParams.delete("view");
        next.searchParams.delete("scope");
        next.searchParams.delete("u");
        next.searchParams.delete("vid");
        return next;
    }
    // Global category navigation starts fresh; sidebar category facets do not.
    function categoryURL(url, config, sportId, slug) {
        const next = navigate(url, config, sportId);
        clearCatalogQuery(next.searchParams, config);
        next.searchParams.set('type', slug);
        return next;
    }
    // A menu entry that opens a filter over all products ("Dirt Jump").
    function menuFilterURL(url, config, sportId, filter) {
        const next = navigate(url, config, sportId);
        clearCatalogQuery(next.searchParams, config);
        next.searchParams.set(filter.param, filter.value);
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
    const PROMO_DISMISS_KEY = "shreddeals.promo-dismissed";
    const PROMO_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    const PROMO_SITEWIDE_WORDS = new Set(["sitewide", "storewide", "site-wide", "store-wide"]);
    const PROMO_GENERIC_SCOPES = new Set([
        "", "sitewide", "storewide", "site-wide", "store-wide", "everything",
        "sale items", "select items", "eligible items", "full-price items",
        "one full-price item", "1 full-price item",
    ]);
    function promoNormalizeStore(name) {
        return String(name || "").toLowerCase().replace(/[^a-z0-9]+/g, "");
    }
    function promoIdentity(store, code) {
        return "[" + JSON.stringify(store) + ", " + JSON.stringify(code) + "]";
    }
    function parsePromoIsoDate(raw) {
        if (!raw || !/^\d{4}-\d{2}-\d{2}$/.test(raw)) return null;
        const [y, m, d] = raw.split("-").map(Number);
        const dt = new Date(y, m - 1, d);
        if (dt.getFullYear() !== y || dt.getMonth() !== m - 1 || dt.getDate() !== d) return null;
        return dt;
    }
    function promoTodayParts() {
        const now = new Date();
        const date = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const iso = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(v => String(v).padStart(2, "0")).join("-");
        return { date, iso };
    }
    function promoUrgencyLabel(ends, todayDate) {
        const endDate = parsePromoIsoDate(String(ends || "").trim());
        if (!endDate) return "";
        const daysLeft = Math.round((endDate.getTime() - todayDate.getTime()) / 86400000);
        if (daysLeft === 0) return "Ends today";
        if (daysLeft === 1) return "Ends tomorrow";
        return "";
    }
    function promoIsSitewide(promo) {
        const kind = String(promo?.kind || "").trim().toLowerCase();
        if (kind === "sitewide_auto" || kind === "sitewide_code") return true;
        for (const key of ["reach", "applies_to"]) {
            if (PROMO_SITEWIDE_WORDS.has(String(promo?.[key] || "").trim().toLowerCase())) return true;
        }
        const tiers = Array.isArray(promo?.tiers) ? promo.tiers : [];
        return tiers.length === 1 && PROMO_SITEWIDE_WORDS.has(String(tiers[0]?.on || "").trim().toLowerCase());
    }
    function promoIsExtra(promo) {
        if (promo?.extra) return true;
        if (String(promo?.kind || "").trim().toLowerCase() === "extra_on_sale") return true;
        const tiers = Array.isArray(promo?.tiers) ? promo.tiers : [];
        return tiers.length === 1 && Boolean(tiers[0]?.extra);
    }
    function promoIsMember(promo) {
        const req = String(promo?.requirement || "").trim().toLowerCase();
        return req === "free_account" || String(promo?.kind || "").trim().toLowerCase() === "member_full_price";
    }
    function promoSpecificScope(promo) {
        const applies = String(promo?.applies_to || "").trim();
        if (applies && !PROMO_GENERIC_SCOPES.has(applies.toLowerCase()) && !applies.toLowerCase().includes("full-price")) {
            return applies;
        }
        const tiers = Array.isArray(promo?.tiers) ? promo.tiers : [];
        if (tiers.length === 1 && tiers[0] && typeof tiers[0] === "object") {
            const on = String(tiers[0].on || "").trim();
            if (on && !PROMO_GENERIC_SCOPES.has(on.toLowerCase())) return on;
        }
        return "";
    }
    function promoHeadline(promo, sitewide = promoIsSitewide(promo), extra = promoIsExtra(promo)) {
        if (typeof promo?.headline === "string" && promo.headline.trim()) return promo.headline.trim();
        const tiers = Array.isArray(promo?.tiers) ? promo.tiers : [];
        const upTo = Boolean(promo?.up_to || tiers.length > 1);
        let base = "Discount";
        if (promo?.percent) base = promo.percent + "% off";
        else if (promo?.amount) base = "$" + promo.amount + " off";
        if (upTo && base !== "Discount") base = "Up to " + base;
        if (extra && !upTo && base !== "Discount" && !base.toLowerCase().startsWith("extra ")) {
            base = "Extra " + base;
        }
        if (sitewide && base !== "Discount") return base + " sitewide";
        const specific = promoSpecificScope(promo);
        if (specific && specific.length <= 24 && !specific.toLowerCase().includes("item") && base !== "Discount") {
            return base + " " + specific;
        }
        const reach = String(promo?.reach || "").trim().toLowerCase();
        if (reach === "sale items" && base !== "Discount") return base + " sale";
        if (promo?.minimum && !promo?.applies_to && !promo?.reach && base !== "Discount") {
            return base + " $" + promo.minimum + "+";
        }
        return base;
    }
    function promoDescription(promo) {
        if (typeof promo?.description === "string" && promo.description.trim()) return promo.description.trim();
        const tiers = Array.isArray(promo?.tiers) ? promo.tiers : [];
        let text = "";
        if (promo?.auto && tiers.length) {
            text = tiers.map(tier =>
                ((tier.extra ? "extra " : "") + tier.percent + "% off " + (tier.on || "")).trim()
            ).join(", ");
            if (text) text = text[0].toUpperCase() + text.slice(1);
        } else {
            if (promo?.percent) text = promo.percent + "% off";
            else if (promo?.amount) text = "$" + promo.amount + " off";
            else text = "Discount";
            if (promo?.up_to && text !== "Discount") text = "Up to " + text;
            if (promo?.applies_to) {
                const applies = String(promo.applies_to).trim();
                const reach = String(promo.reach || "").trim().toLowerCase();
                if (reach === "full-price items" && !applies.toLowerCase().includes("full-price")) {
                    text += " full-price " + applies;
                } else if (reach === "sale items" && !applies.toLowerCase().includes("sale")) {
                    text += " sale " + applies;
                } else {
                    text += " " + applies;
                }
            } else if (promo?.reach) {
                text += " " + promo.reach;
            }
            if (promo?.minimum) text += ", orders $" + promo.minimum + "+";
        }
        const endDate = parsePromoIsoDate(String(promo?.ends || ""));
        if (endDate) text += ", until " + PROMO_MONTHS[endDate.getMonth()] + " " + endDate.getDate();
        return text;
    }
    function promoSort(list) {
        return (Array.isArray(list) ? list : []).slice().sort((a, b) => {
            const aAuto = Boolean(a?.auto && !a?.code);
            const bAuto = Boolean(b?.auto && !b?.code);
            const aSite = promoIsSitewide(a);
            const bSite = promoIsSitewide(b);
            const rank = (site, auto) => (site && auto ? 0 : (site ? 1 : (auto ? 2 : 3)));
            return (rank(aSite, aAuto) - rank(bSite, bAuto))
                || ((Number(b?.percent) || 0) - (Number(a?.percent) || 0))
                || ((Number(b?.amount) || 0) - (Number(a?.amount) || 0))
                || String(a?.store || "").localeCompare(String(b?.store || ""), undefined, { sensitivity: "base" });
        });
    }
    function promoScopeMatchesText(scope, haystack) {
        const clean = String(scope || "").trim();
        if (!clean || PROMO_GENERIC_SCOPES.has(clean.toLowerCase())) return true;
        const hay = " " + String(haystack || "").toLowerCase().replace(/[^a-z0-9]+/g, " ") + " ";
        const stripped = clean.replace(/\b(?:products?|gear|items?|styles?|collections?|equipment)\b/gi, "").trim();
        const terms = stripped.split(/\s*(?:&|,|\band\b)\s*/i).map(t => t.trim().toLowerCase()).filter(Boolean);
        if (!terms.length) return true;
        for (const term of terms) {
            const norm = term.replace(/[^a-z0-9]+/g, " ").trim();
            if (!norm) continue;
            if (hay.includes(" " + norm + " ")) return true;
            if (norm.length >= 4 && norm.endsWith("s") && hay.includes(" " + norm.slice(0, -1) + " ")) return true;
            if (!norm.endsWith("s") && hay.includes(" " + norm + "s ")) return true;
        }
        return false;
    }
    function matchingPromosForItem(promos, item) {
        if (!Array.isArray(promos) || !promos.length || !item) return [];
        const storeKey = promoNormalizeStore(item.store);
        if (!storeKey) return [];
        const { iso: todayIso } = promoTodayParts();
        const haystack = [item.brand, item.name, item.part, item.heading].filter(Boolean).join(" ");
        return promoSort(promos.filter(p => {
            if (!p || typeof p !== "object") return false;
            if (promoNormalizeStore(p.store) !== storeKey) return false;
            const ends = String(p.ends || "").trim();
            if (ends && ends < todayIso) return false;
            const specific = promoSpecificScope(p);
            if (specific && !promoScopeMatchesText(specific, haystack)) return false;
            return Boolean(p.code || p.auto);
        }));
    }
    function renderProductPromos(win, doc, promos, item, container) {
        const matched = matchingPromosForItem(promos, item);
        if (!matched.length) return;
        const { date: todayDate } = promoTodayParts();
        const makeEl = (tag, cls, txt) => {
            const n = doc.createElement(tag);
            if (cls) n.className = cls;
            if (txt != null) n.textContent = txt;
            return n;
        };
        const stack = makeEl("div", "gs-qv-promo-list");
        for (const promo of matched) {
            const box = makeEl("div", "gs-qv-promo" + (promoIsMember(promo) ? " is-member" : ""));
            const main = makeEl("div", "gs-qv-promo-main");
            const desc = promoDescription(promo);
            const titleLine = makeEl("div", "gs-qv-promo-head");
            titleLine.append(makeEl("span", "gs-qv-promo-text", (promo.store || item.store) + " promo: " + desc));
            if (promoIsMember(promo)) {
                titleLine.append(makeEl("span", "gs-qv-promo-tag is-member", "Free account"));
            }
            const urgency = promoUrgencyLabel(promo.ends, todayDate);
            if (urgency) {
                titleLine.append(makeEl("span", "gs-qv-promo-tag is-urgent", urgency));
            }
            main.append(titleLine);
            const subNote = promo.code
                ? "Applied at checkout — not reflected in listed price"
                : "No code needed · Applied at checkout — not reflected in listed price";
            main.append(makeEl("div", "gs-qv-promo-sub", subNote));
            box.append(main);
            if (promo.code) {
                const codeBtn = makeEl("button", "gs-qv-promo-code", promo.code + " · Copy");
                codeBtn.type = "button";
                codeBtn.setAttribute("aria-label", "Copy code " + promo.code);
                codeBtn.addEventListener("click", () => {
                    if (win.navigator && win.navigator.clipboard) {
                        win.navigator.clipboard.writeText(promo.code).catch(() => {});
                    }
                    codeBtn.textContent = promo.code + " · Copied";
                });
                box.append(codeBtn);
            }
            stack.append(box);
        }
        container.append(stack);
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
            const allToggle = doc.getElementById("topPromoAll");
            const toggle = doc.getElementById("topPromoToggle");
            const row = doc.getElementById("topPromoRow");
            const rail = doc.getElementById("topPromoOffers");
            const advance = doc.getElementById("topPromoAdvance");
            const statusNode = doc.getElementById("topPromoStatus");
            const details = doc.getElementById("topPromoDetails");
            const copied = doc.getElementById("topPromoCopied");
            const dismissKey = PROMO_DISMISS_KEY;
            const collapseKey = "shreddeals.promo-strip-collapsed";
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
            let showAllPromos = false;
            let lastPromos = [];
            let lastAllPromos = [];
            let lastSelected = selected;
            let activeNodes = [];
            let detailButton = null;
            let copyTimer = null;
            let closeTimer = null;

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
            function buildOffer(promo, todayDate) {
                const store = String(promo.store || "").trim();
                const code = String(promo.code || "").trim();
                const automatic = Boolean(!code && promo.auto);
                const href = webURL(promo.url);
                if (!store || !(code || automatic) || !href) return null;
                const ends = String(promo.ends || "").trim();
                const sitewide = promoIsSitewide(promo);
                const extra = promoIsExtra(promo);
                const isMember = promoIsMember(promo);
                const identity = promoIdentity(store, code);
                const headline = promoHeadline(promo, sitewide, extra);
                const description = promoDescription(promo);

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
                const urgency = promoUrgencyLabel(ends, todayDate);
                if (urgency) {
                    offer.append(element("span", "promo-tag promo-tag-urgent", urgency));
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
            function filterVisiblePromos(source, dismissed, today) {
                return promoSort(source).filter(promo => {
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
            }
            function paintPromos(promos, selectedSports, allPromos) {
                lastPromos = Array.isArray(promos) ? promos : [];
                if (Array.isArray(allPromos)) lastAllPromos = allPromos;
                else if (allPromos === undefined && !lastAllPromos.length) lastAllPromos = [];
                else if (allPromos === null) lastAllPromos = [];
                lastSelected = selectedSports || selected;
                closePopups();
                const { date: todayDate, iso: today } = promoTodayParts();
                const dismissed = loadDismissed();
                const visibleTop = filterVisiblePromos(lastPromos, dismissed, today);
                const visibleAll = lastAllPromos.length ? filterVisiblePromos(lastAllPromos, dismissed, today) : [];
                const hasMorePromos = visibleAll.length > visibleTop.length;
                if (!hasMorePromos) showAllPromos = false;
                const chosen = (showAllPromos && hasMorePromos) ? visibleAll : (visibleTop.length ? visibleTop : visibleAll);
                activeNodes = chosen.map(promo => buildOffer(promo, todayDate)).filter(Boolean);
                rail.replaceChildren(...activeNodes);
                rail.scrollLeft = 0;
                strip.hidden = !activeNodes.length;
                title.textContent = "Sales & promos (" + activeNodes.length + ")";
                if (allToggle) {
                    allToggle.hidden = !hasMorePromos;
                    allToggle.setAttribute("aria-pressed", String(showAllPromos));
                    allToggle.textContent = showAllPromos ? "Top promos (" + visibleTop.length + ")" : "All promos (" + visibleAll.length + ")";
                }
                row.hidden = collapsed;
                toggle.textContent = collapsed ? "Show ▾" : "Hide ▴";
                toggle.setAttribute("aria-expanded", String(!collapsed));
                overflow();
            }

            if (allToggle) {
                allToggle.addEventListener("click", () => {
                    showAllPromos = !showAllPromos;
                    paintPromos(lastPromos, lastSelected, lastAllPromos);
                });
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
            topPromos.paint(feed.promos, selected, feed.all_promos);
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
                topPromos.paint(feed.promos, selected, feed.all_promos);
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

    function shoeSizeSystem(value) {
        const text = String(value || "").trim();
        if (/^US\s+Youth\b/i.test(text)) return { id: "youth", short: "Youth", label: "US Youth", order: 2 };
        if (/^US\s+W\b/i.test(text)) return { id: "us-w", short: "Women's", label: "US Women's", order: 1 };
        if (/^US\b/i.test(text)) return { id: "us", short: "US", label: "US Men's / Unisex", order: 0 };
        if (/^UK\b/i.test(text)) return { id: "uk", short: "UK", label: "UK", order: 3 };
        if (/^EU\b/i.test(text)) return { id: "eu", short: "EU", label: "EU", order: 4 };
        if (/^\d+(?:\.\d+)?$/.test(text)) return { id: "us", short: "US", label: "US Men's / Unisex", order: 0 };
        return { id: "other", short: "Other", label: "Other", order: 5 };
    }

    function shoeSizeCompare(a, b) {
        const sa = shoeSizeSystem(a), sb = shoeSizeSystem(b);
        if (sa.order !== sb.order) return sa.order - sb.order;
        const na = String(a || "").match(/\d+(?:\.\d+)?/);
        const nb = String(b || "").match(/\d+(?:\.\d+)?/);
        if (na && nb) {
            const da = Number(na[0]), db = Number(nb[0]);
            if (da !== db) return da - db;
        }
        return String(a || "").localeCompare(String(b || ""));
    }

    function formatOfferSizeLabel(offer) {
        const specs = (offer && offer.specs) || {};
        const shoeSpecs = Array.isArray(specs.shoe_size) ? specs.shoe_size : [];
        const rawSpec = specs.shoe_size || specs.prot_size || specs.apparel_size ||
            specs.board_size || specs.length || specs.frame_size || specs.boot_size ||
            specs.mondo || specs.binding_size || specs.goggle_size || "";
        const raw = offer && offer.size_label ? String(offer.size_label).trim()
            : (Array.isArray(rawSpec) ? String(rawSpec[0] || "").trim() : String(rawSpec || "").trim());
        if (!raw) return "";
        // Clarify bare numeric shoe sizes (e.g. "39" -> "EU 39") when canonical shoe_size supplies the system.
        if (/^\d+(?:\.\d+)?$/.test(raw) && shoeSpecs.length === 1 && /^(?:EU|US|UK)\b/i.test(String(shoeSpecs[0]))) {
            return String(shoeSpecs[0]).trim();
        }
        return raw;
    }

    function buildOfferSizeEntries(techItem, baseUrl, offerUrlFn, preferredVid) {
        if (!techItem || !Array.isArray(techItem.offers) || !techItem.offers.length) return [];
        const avail = techItem.offers.every(o => o.available !== false)
            ? techItem.offers
            : techItem.offers.filter(o => o.available !== false);
        const byLabel = new Map();
        for (const offer of avail) {
            const label = formatOfferSizeLabel(offer);
            if (!label) continue;
            const oPrice = Number(offer.price);
            const validPrice = Number.isFinite(oPrice) && oPrice > 0 ? oPrice : null;
            const url = offerUrlFn(baseUrl, offer);
            const picked = Boolean(preferredVid && offer.vid && String(offer.vid) === String(preferredVid));
            const color = offer.specs && Array.isArray(offer.specs.color) && offer.specs.color.length
                ? String(offer.specs.color[0]) : "";
            const prev = byLabel.get(label);
            // Keep the explicitly selected variant, otherwise the cheapest in-stock sale colorway per size.
            if (!prev || (picked && !prev.picked) || (picked === prev.picked && validPrice != null && (prev.price == null || validPrice < prev.price))) {
                byLabel.set(label, { label, price: validPrice, url, picked, color });
            }
        }
        const list = Array.from(byLabel.values());
        list.sort((a, b) => shoeSizeCompare(a.label, b.label));
        return list;
    }

    function splitVariantUrl(rawUrl) {
        const clean = safeWebURL(rawUrl);
        if (!clean) return { canonical: "", vid: "" };
        try {
            const parsed = new URL(clean);
            const v = parsed.searchParams.get("variant");
            if (v && /^\d+$/.test(v.trim())) {
                parsed.searchParams.delete("variant");
                return { canonical: parsed.href, vid: v.trim() };
            }
        } catch (_) { /* ignore malformed URL */ }
        return { canonical: clean, vid: "" };
    }

    function trapTabKey(container, event, doc) {
        if (!container || event.key !== "Tab") return;
        const focusable = Array.from(container.querySelectorAll(
            'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )).filter(node => !node.hidden && node.getClientRects().length > 0);
        if (!focusable.length) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        const activeEl = doc.activeElement;
        if (event.shiftKey) {
            if (activeEl === first || !container.contains(activeEl)) {
                event.preventDefault();
                last.focus();
            }
        } else if (activeEl === last || !container.contains(activeEl)) {
            event.preventDefault();
            first.focus();
        }
    }

    function mountGlobalSearch(win, config, { crossSport, loadCards, loadSportDetailData, loadPromos, searchLabels, onClear, onOpenDeal, onStarsChanged }) {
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
        const promoStrip = doc.getElementById("globalSearchPromos");
        const promoTitle = doc.getElementById("gsPromoTitle");
        const promoOffers = doc.getElementById("gsPromoOffers");
        const promoStatus = doc.getElementById("gsPromoStatus");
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
        function syncStars() {
            const stars = readStars();
            for (const btn of doc.querySelectorAll('.gs-star-btn[data-star-url]')) {
                const starred = stars.has(btn.dataset.starUrl);
                btn.setAttribute("aria-pressed", String(starred));
                btn.setAttribute("aria-label", starred ? "Remove from watching" : "Watch this deal");
                btn.textContent = starred ? "★" : "☆";
                btn.classList.toggle("is-starred", starred);
            }
            if (qvBody) {
                const qvBtn = qvBody.querySelector('.gs-qv-star-btn[data-star-url]');
                if (qvBtn) {
                    const starred = stars.has(qvBtn.dataset.starUrl);
                    qvBtn.setAttribute("aria-pressed", String(starred));
                    qvBtn.textContent = starred ? "★ Watching" : "☆ Watch deal";
                    qvBtn.classList.toggle("is-starred", starred);
                }
            }
        }
        function toggleStarUrl(url) {
            if (!url) return false;
            const key = splitVariantUrl(url).canonical || url;
            const stars = readStars();
            const next = !stars.has(key);
            if (next) stars.add(key);
            else stars.delete(key);
            writeStars(stars);
            syncStarButtons(key, next);
            if (typeof onStarsChanged === "function") onStarsChanged();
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
        const shoeSystemTab = {};
        const collapsedSections = new Set();

        function webURL(value) { return safeWebURL(value); }
        function el(tag, className, text) {
            const node = doc.createElement(tag);
            if (className) node.className = className;
            if (text != null) node.textContent = text;
            return node;
        }
        function setDrawer(open) {
            drawerOpen = Boolean(open);
            if (sidebar) {
                sidebar.classList.toggle("is-open", drawerOpen);
                if (drawerOpen) {
                    sidebar.setAttribute("role", "dialog");
                    sidebar.setAttribute("aria-modal", "true");
                    sidebar.setAttribute("aria-labelledby", "globalSearchDrawerTitle");
                } else {
                    sidebar.removeAttribute("role");
                    sidebar.removeAttribute("aria-modal");
                    sidebar.removeAttribute("aria-labelledby");
                }
            }
            if (backdrop) backdrop.hidden = !drawerOpen;
            if (filterToggle) filterToggle.setAttribute("aria-expanded", String(drawerOpen));
            if (drawerOpen && drawerDone && typeof drawerDone.focus === "function") {
                drawerDone.focus({ preventScroll: true });
            } else if (!drawerOpen && filterToggle && doc.activeElement && sidebar && sidebar.contains(doc.activeElement)) {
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
            const total = facets.total ?? facets.sports.reduce((sum, g) => sum + g.count, 0);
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
                            const isShoeSize = /(?:^|_)shoesize$/.test(field.param);
                            const orderedOpts = isShoeSize
                                ? [...field.values].sort((a, b) => shoeSizeCompare(a.value, b.value))
                                : field.values;
                            const systems = [];
                            const seenSys = new Set();
                            if (isShoeSize) {
                                for (const opt of orderedOpts) {
                                    const sys = shoeSizeSystem(opt.value);
                                    if (!seenSys.has(sys.id)) {
                                        seenSys.add(sys.id);
                                        systems.push(sys);
                                    }
                                }
                            }
                            let activeSys = shoeSystemTab[field.param] || "all";
                            if (activeSys !== "all" && !seenSys.has(activeSys)) {
                                activeSys = "all";
                                shoeSystemTab[field.param] = "all";
                            }
                            const gridWrap = el("div", "gs-pill-grid");
                            gridWrap.setAttribute("role", "group");
                            gridWrap.setAttribute("aria-label", field.label);
                            const renderPills = () => {
                                gridWrap.replaceChildren();
                                let curSys = null;
                                for (const opt of orderedOpts) {
                                    const sys = isShoeSize ? shoeSizeSystem(opt.value) : null;
                                    const isSel = selected.includes(opt.value);
                                    if (isShoeSize && systems.length >= 2 && activeSys !== "all" && sys.id !== activeSys && !isSel) {
                                        continue;
                                    }
                                    if (isShoeSize && systems.length >= 2 && activeSys === "all" && sys.id !== curSys) {
                                        curSys = sys.id;
                                        gridWrap.append(el("span", "gs-shoe-sys-heading", sys.label));
                                    }
                                    const btn = el("button", "gs-spec-pill");
                                    btn.type = "button";
                                    btn.dataset.gsSpecParam = field.param;
                                    btn.dataset.gsSpecVal = opt.value;
                                    btn.setAttribute("aria-pressed", String(isSel));
                                    btn.append(
                                        el("span", "", opt.value),
                                        el("span", "gs-spec-pill-count", String(opt.count))
                                    );
                                    btn.addEventListener("click", () => toggleSpec(opt.value));
                                    gridWrap.append(btn);
                                }
                            };
                            if (isShoeSize && systems.length >= 2) {
                                const tabs = el("div", "gs-shoe-sys-tabs");
                                tabs.setAttribute("role", "group");
                                tabs.setAttribute("aria-label", "Shoe sizing system");
                                const syncTabBtns = () => {
                                    for (const b of tabs.querySelectorAll(".gs-shoe-sys-tab")) {
                                        b.setAttribute("aria-pressed", String(b.dataset.gsShoeSys === activeSys));
                                    }
                                };
                                const makeTab = (id, label) => {
                                    const b = el("button", "gs-shoe-sys-tab", label);
                                    b.type = "button";
                                    b.dataset.gsShoeSys = id;
                                    b.setAttribute("aria-pressed", String(activeSys === id));
                                    b.addEventListener("click", () => {
                                        activeSys = id;
                                        shoeSystemTab[field.param] = id;
                                        syncTabBtns();
                                        renderPills();
                                    });
                                    return b;
                                };
                                tabs.append(makeTab("all", "All"));
                                for (const sys of systems) tabs.append(makeTab(sys.id, sys.short));
                                body.append(tabs);
                            }
                            renderPills();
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
                const { canonical: qvCanonical, vid: qvVid } = splitVariantUrl(href);
                const qvStarKey = qvCanonical || href;
                const starred = readStars().has(qvStarKey);
                const starBtn = el("button", "gs-qv-star-btn" + (starred ? " is-starred" : ""), starred ? "★ Watching" : "☆ Watch deal");
                starBtn.type = "button";
                starBtn.dataset.starUrl = qvStarKey;
                starBtn.setAttribute("aria-pressed", String(starred));
                starBtn.addEventListener("click", () => toggleStarUrl(qvStarKey));
                const detailHref = dealURL(win.location.href, sport, qvStarKey, qvVid);
                if (detailHref && onOpenDeal) {
                    const detailLink = el("a", "gs-qv-detail-btn", "Full details →");
                    detailLink.href = detailHref;
                    detailLink.addEventListener("click", event => {
                        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
                        event.preventDefault();
                        closeQuickView();
                        onOpenDeal(sport, qvCanonical || href, qvVid);
                    });
                    ctaRow.append(shopLink, starBtn, detailLink);
                } else {
                    ctaRow.append(shopLink, starBtn);
                }
                summary.append(ctaRow);
                hero.append(summary);
                qvBody.append(hero);

                if (loading) {
                    qvBody.append(el("p", "gs-qv-loading", "Loading price history, sizes & store offers…"));
                    return;
                }

                // 1. Active Store Promos (scope-matched across all active offers)
                renderProductPromos(win, doc, promos, {
                    store: (catItem && catItem.store) || row.store,
                    brand: (catItem && catItem.brand) || row.brand,
                    name: (catItem && catItem.name) || row.name,
                    part: (catItem && catItem.part) || row.part,
                    heading: row.heading,
                }, qvBody);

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
                let sizeChips = buildOfferSizeEntries(techItem, (catItem && safeWebURL(catItem.url)) || qvCanonical || href, offerVariantUrl, qvVid);
                if (!sizeChips.length && catItem && catItem.shoesize) {
                    const sPrices = shoeOfferMap(catItem.shoeprices);
                    sizeChips = String(catItem.shoesize).split(",").map(s => s.trim()).filter(Boolean).map(size => ({
                        label: size,
                        price: Object.prototype.hasOwnProperty.call(sPrices, size) ? sPrices[size] : null,
                        url: href,
                        color: "",
                    }));
                }
                if (sizeChips.length) {
                    const sizeSec = el("section", "gs-qv-section");
                    sizeSec.append(el("h3", "", "In-stock sale sizes (" + sizeChips.length + ")"));
                    const wrap = el("div", "gs-qv-sizes");
                    for (const sz of sizeChips.slice(0, 32)) {
                        const chip = el("a", "gs-qv-size-chip");
                        chip.href = sz.url || href;
                        chip.target = "_blank";
                        chip.rel = "noopener";
                        const tipBits = [sz.label];
                        if (sz.color) tipBits.push(sz.color);
                        if (sz.price != null) tipBits.push(money.format(sz.price));
                        if (tipBits.length > 1) chip.title = tipBits.join(" · ");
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
                if (Array.isArray(item.groupOffers) && item.groupOffers.length > 1) {
                    for (const member of item.groupOffers) {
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

            const { canonical: cleanHref, vid: parsedVid } = splitVariantUrl(href);
            const [sportData, promos] = await Promise.all([
                loadSportDetailData(sport),
                loadPromos(),
            ]);
            if (seq !== qvSeq || !qvOpen) return;
            const catItem = sportData?.catalog?.items?.[row.id] || null;
            const histItems = sportData?.history?.items || {};
            const histEntry = histItems[cleanHref] || histItems[href] || (catItem && catItem.url ? histItems[catItem.url] : null) || histItems["#" + row.id] || null;
            const techItems = sportData?.technical?.items || {};
            const techItem = techItems[cleanHref] || techItems[href] || (catItem && catItem.url ? techItems[catItem.url] : null) || null;
            renderQuickViewContent({ catItem, histEntry, techItem, promos, loading: false });
        }

        // A grouped card's stores (ShredGlobalFilters.groupItems).
        function storeCount(item) {
            return new Set((item.groupOffers || [item]).map(offer => (offer.row || offer).store || "")).size;
        }

        // One tag per sport the offer is listed under, its own sport's first
        // with the category ("MTB · Bikes" "BMX").
        function sportTags(item, catText) {
            const others = (gf()?.sportsOf(item) || []).filter(id => id !== item.sport);
            return [item.sport, ...others].map((id, i) => {
                const tag = el("span", "top-deal-tag", (searchLabels[id] || id) + (!i && catText ? " · " + catText : ""));
                tag.dataset.sport = id;
                return tag;
            });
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
            const { canonical: cleanCardUrl, vid: cardVid } = splitVariantUrl(href);
            const detailHref = dealURL(win.location.href, sport, cleanCardUrl || href, cardVid);
            if (detailHref && onOpenDeal) {
                link.href = detailHref;
                link.addEventListener("click", event => {
                    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
                    event.preventDefault();
                    onOpenDeal(sport, cleanCardUrl || href, cardVid);
                });
            } else {
                link.href = href;
                link.target = "_blank";
                link.rel = "noopener";
            }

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
            const tags = el("div", "gs-sport-tags");
            tags.append(...sportTags(item, catText));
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
            details.append(tags, store, name, pricing);
            if (storeCount(item) > 1) {
                details.append(el("span", "gs-stores-badge", storeCount(item) + " stores"));
            }
            if (row.lowest === "1") details.append(el("span", "top-deal-badge top-deal-badge-low", "All-time low"));
            if (row.drop === "1") details.append(el("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
            if (row.added === "1") details.append(el("span", "top-deal-badge top-deal-badge-new", "New"));
            link.append(photo, details);

            const actions = el("div", "gs-card-actions");
            const actionGroup = el("div", "gs-card-action-group");
            const qvBtn = el("button", "gs-card-qv-btn", "Quick view");
            qvBtn.type = "button";
            qvBtn.addEventListener("click", () => openQuickView(item, detail, qvBtn));

            const shopLink = el("a", "gs-card-shop-link", "Shop ↗");
            shopLink.href = href;
            shopLink.target = "_blank";
            shopLink.rel = "noopener";
            shopLink.setAttribute("aria-label", "View " + (row.name || "deal") + (row.store ? " at " + row.store : ""));
            actionGroup.append(qvBtn, shopLink);

            const cardStarKey = cleanCardUrl || href;
            const starred = stars.has(cardStarKey);
            const starBtn = el("button", "gs-star-btn" + (starred ? " is-starred" : ""), starred ? "★" : "☆");
            starBtn.type = "button";
            starBtn.dataset.starUrl = cardStarKey;
            starBtn.setAttribute("aria-pressed", String(starred));
            starBtn.setAttribute("aria-label", starred ? "Remove from watching" : "Watch this deal");
            starBtn.addEventListener("click", () => toggleStarUrl(cardStarKey));

            actions.append(actionGroup, starBtn);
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

                const { canonical: cleanRowUrl, vid: rowVid } = splitVariantUrl(href);
                const rowStarKey = cleanRowUrl || href;
                const starTd = el("td", "gs-table-star-cell");
                const starred = stars.has(rowStarKey);
                const starBtn = el("button", "gs-star-btn" + (starred ? " is-starred" : ""), starred ? "★" : "☆");
                starBtn.type = "button";
                starBtn.dataset.starUrl = rowStarKey;
                starBtn.setAttribute("aria-pressed", String(starred));
                starBtn.setAttribute("aria-label", starred ? "Remove from watching" : "Watch this deal");
                starBtn.addEventListener("click", () => toggleStarUrl(rowStarKey));
                starTd.append(starBtn);

                const prodTd = el("td", "gs-table-prod-cell");
                const prodLink = el("a", "gs-table-link", row.name || "");
                const detailHref = dealURL(win.location.href, sport, rowStarKey, rowVid);
                if (detailHref && onOpenDeal) {
                    prodLink.href = detailHref;
                    prodLink.addEventListener("click", event => {
                        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
                        event.preventDefault();
                        onOpenDeal(sport, cleanRowUrl || href, rowVid);
                    });
                } else {
                    prodLink.href = href;
                    prodLink.target = "_blank";
                    prodLink.rel = "noopener";
                }
                const metaLine = el("div", "gs-table-meta");
                metaLine.append(...sportTags(item, catText));
                if (row.lowest === "1") metaLine.append(el("span", "top-deal-badge top-deal-badge-low", "All-time low"));
                if (row.drop === "1") metaLine.append(el("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
                if (row.added === "1") metaLine.append(el("span", "top-deal-badge top-deal-badge-new", "New"));
                prodTd.append(prodLink, metaLine);

                const storeTd = el("td", "gs-table-store-cell", row.store || "");
                const others = storeCount(item) - 1;
                if (others > 0) {
                    storeTd.append(" ", el("span", "gs-stores-badge", "+" + others + (others === 1 ? " store" : " stores")));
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
                const actGroup = el("div", "gs-card-action-group");
                const qvBtn = el("button", "gs-card-qv-btn", "Quick view");
                qvBtn.type = "button";
                qvBtn.addEventListener("click", () => openQuickView(item, detail, qvBtn));
                const shopLink = el("a", "gs-card-shop-link", "Shop ↗");
                shopLink.href = href;
                shopLink.target = "_blank";
                shopLink.rel = "noopener";
                shopLink.setAttribute("aria-label", "View " + (row.name || "deal") + (row.store ? " at " + row.store : ""));
                actGroup.append(qvBtn, shopLink);
                actTd.append(actGroup);

                tr.append(starTd, prodTd, storeTd, priceTd, discTd, actTd);
                tbody.append(tr);
            }
            table.append(thead, tbody);
            return table;
        }
        async function paintGrid(filtered) {
            const seq = ++runSeq;
            const api = gf();
            const sorted = api ? api.uniqueOffers(api.sortItems(filtered, filterState.sort)) : filtered;
            const listingTotal = sorted.length;
            const displayItems = (filterState.group && api) ? api.groupItems(sorted) : sorted;
            const total = displayItems.length;
            const slice = displayItems.slice(0, shownCount);
            const neededSports = [...new Set(slice.flatMap(item =>
                Array.isArray(item.groupOffers) ? item.groupOffers.map(m => m.sport) : [item.sport]
            ))];
            const loaded = await Promise.all(neededSports.map(async sport => [sport, await loadCards(sport)]));
            if (seq !== runSeq || !active) return;
            const bySport = new Map(loaded);
            for (const item of slice) {
                if (Array.isArray(item.groupOffers)) {
                    for (const m of item.groupOffers) {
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
                    box.append(el("p", "global-search-empty", "No matching deals for this filter combination. Remove a filter or reset filters to see all " + (api ? api.countOffers(allItems) : allItems.length) + " results."));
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
        let cachedSearchPromos = null;
        function readDismissedPromos() {
            const set = new Set();
            try {
                const raw = win.localStorage && win.localStorage.getItem(PROMO_DISMISS_KEY);
                const stored = raw == null ? [] : JSON.parse(raw);
                if (Array.isArray(stored)) {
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
                }
            } catch (_) {}
            return set;
        }
        function dismissSearchPromo(store, code) {
            const id = promoIdentity(store, code);
            const set = readDismissedPromos();
            set.add(id);
            try { if (win.localStorage) win.localStorage.setItem(PROMO_DISMISS_KEY, JSON.stringify([...set])); } catch (_) {}
        }
        function paintSearchPromos(filtered) {
            if (!promoStrip || !promoOffers) return;
            if (!Array.isArray(cachedSearchPromos) || !cachedSearchPromos.length || !Array.isArray(filtered) || !filtered.length) {
                promoOffers.replaceChildren();
                promoStrip.hidden = true;
                return;
            }
            const { date: todayDate, iso: todayIso } = promoTodayParts();
            const dismissed = readDismissedPromos();
            // Build per-store combined haystack from the current filtered results.
            const storeHaystack = new Map();
            const storeSports = new Map();
            for (const entry of filtered) {
                const r = entry && entry.row;
                if (!r || !r.store) continue;
                const key = promoNormalizeStore(r.store);
                if (!key) continue;
                const chunk = [r.brand, r.name, r.part, r.heading].filter(Boolean).join(" ");
                const prev = storeHaystack.get(key) || "";
                if (prev.length < 4000) storeHaystack.set(key, prev ? prev + " " + chunk : chunk);
                if (entry.sport) {
                    if (!storeSports.has(key)) storeSports.set(key, new Set());
                    storeSports.get(key).add(entry.sport);
                }
            }
            const matching = promoSort(cachedSearchPromos).filter(promo => {
                if (!promo || typeof promo !== "object") return false;
                const store = String(promo.store || "").trim();
                const code = String(promo.code || "").trim();
                if (!store || !(code || promo.auto)) return false;
                if (dismissed.has(promoIdentity(store, code))) return false;
                const ends = String(promo.ends || "").trim();
                if (ends && ends < todayIso) return false;
                const key = promoNormalizeStore(store);
                if (!storeHaystack.has(key)) return false;
                const pSports = Array.isArray(promo.sports) ? promo.sports : [];
                const hitSports = storeSports.get(key);
                if (pSports.length && hitSports && hitSports.size && !pSports.some(s => hitSports.has(s))) return false;
                const specific = promoSpecificScope(promo);
                if (specific && !promoScopeMatchesText(specific, storeHaystack.get(key))) return false;
                return Boolean(safeWebURL(promo.url));
            });
            if (!matching.length) {
                promoOffers.replaceChildren();
                promoStrip.hidden = true;
                return;
            }
            const nodes = [];
            for (const promo of matching.slice(0, 8)) {
                const store = String(promo.store || "").trim();
                const code = String(promo.code || "").trim();
                const automatic = Boolean(!code && promo.auto);
                const isMember = promoIsMember(promo);
                const headline = promoHeadline(promo);
                const desc = promoDescription(promo);
                const offer = el("div", "promo-offer " + (automatic ? "promo-automatic" : "promo-code") + (isMember ? " promo-member" : ""));
                offer.dataset.store = store;
                offer.dataset.promoId = promoIdentity(store, code);
                const link = el("a", "", store);
                link.href = safeWebURL(promo.url);
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                link.title = desc;
                offer.append(link, el("span", "promo-headline", headline));
                if (automatic) {
                    offer.append(el("span", "promo-no-code", "No code"));
                } else {
                    const copyBtn = el("button", "");
                    copyBtn.type = "button";
                    copyBtn.setAttribute("data-copy-promo", "");
                    copyBtn.setAttribute("aria-label", "Copy code " + code);
                    const codeEl = el("code", "", code);
                    copyBtn.append(codeEl);
                    copyBtn.addEventListener("click", () => {
                        if (win.navigator && win.navigator.clipboard) {
                            win.navigator.clipboard.writeText(code).catch(() => {});
                        }
                        if (promoStatus) promoStatus.textContent = code + " copied";
                        codeEl.textContent = "Copied!";
                        win.setTimeout(() => { codeEl.textContent = code; }, 1400);
                    });
                    offer.append(copyBtn);
                }
                if (isMember) offer.append(el("span", "promo-tag promo-tag-member", "Free account"));
                const urgency = promoUrgencyLabel(promo.ends, todayDate);
                if (urgency) offer.append(el("span", "promo-tag promo-tag-urgent", urgency));
                const dismissBtn = el("button", "", "×");
                dismissBtn.type = "button";
                dismissBtn.setAttribute("data-dismiss-promo", "");
                dismissBtn.setAttribute("aria-label", "Hide " + store + " offer");
                dismissBtn.addEventListener("click", () => {
                    dismissSearchPromo(store, code);
                    paintSearchPromos(filtered);
                });
                offer.append(dismissBtn);
                nodes.push(offer);
            }
            promoOffers.replaceChildren(...nodes);
            if (promoTitle) promoTitle.textContent = "Matching store promos (" + nodes.length + ")";
            promoStrip.hidden = false;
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
            paintSearchPromos(filtered);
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
                if (promoStrip) { if (promoOffers) promoOffers.replaceChildren(); promoStrip.hidden = true; }
                if (chipsBar) { chipsBar.replaceChildren(); chipsBar.hidden = true; }
                if (warningBox) warningBox.hidden = true;
                grid.replaceChildren();
                if (tableWrap) { tableWrap.replaceChildren(); tableWrap.hidden = true; }
                moreWrap.hidden = true;
                paintSportLink();
            }
            const seq = ++runSeq;
            if (!cachedSearchPromos && typeof loadPromos === "function") {
                loadPromos().then(loadedPromos => {
                    if (Array.isArray(loadedPromos)) cachedSearchPromos = loadedPromos;
                    if (seq === runSeq && active && currentQuery === trimmed && allItems.length) {
                        const apiNow = gf();
                        paintSearchPromos(apiNow ? apiNow.filterItems(allItems, filterState) : allItems);
                    }
                }).catch(() => {});
            }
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
            if (event.key === "Tab") {
                if (qvOpen && qvModal) trapTabKey(qvModal, event, doc);
                else if (drawerOpen && sidebar) trapTabKey(sidebar, event, doc);
                return;
            }
            if (event.key !== "Escape") return;
            if (qvOpen) {
                closeQuickView();
            } else if (drawerOpen) {
                setDrawer(false);
            }
        });
        return { setActive, show, syncStars };
    }

    function mountProductDetail(win, config, { loadSportDetailData, loadPromos, searchLabels, onBack, onOpenDeal, onBrowseSport, onSearchSimilar, onStarsChanged }) {
        const doc = win.document;
        const panel = doc.getElementById("productDetail");
        const backBtn = doc.getElementById("productDetailBack");
        const crumbNav = doc.getElementById("productDetailCrumb");
        const body = doc.getElementById("productDetailBody");
        if (!panel || !body) return { setActive() {}, show() {} };

        const STAR_KEY = "salesscraper2.stars";
        const moneyUsd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
        const gf = () => win.ShredGlobalFilters || null;

        let active = false;
        let runSeq = 0;
        let currentSport = "";
        let currentUrl = "";

        function el(tag, className, text) {
            const node = doc.createElement(tag);
            if (className) node.className = className;
            if (text != null) node.textContent = text;
            return node;
        }
        function fmtMoney(val, currency) {
            const num = Number(val);
            if (!Number.isFinite(num)) return "";
            if (String(currency || "USD").toUpperCase() === "EUR") return "€" + num.toFixed(2);
            return moneyUsd.format(num);
        }
        function normalizeStoreKey(name) {
            return String(name || "").toLowerCase().replace(/[^a-z0-9]+/g, "");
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
            if (!vid || !/^\d+$/.test(vid) || !base.includes("/products/") || base.includes("?")) return safeWebURL(base);
            return safeWebURL(base + "?variant=" + vid) || safeWebURL(base);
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
        function toggleStar(url, btn) {
            if (!url) return;
            const stars = readStars();
            const next = !stars.has(url);
            if (next) stars.add(url);
            else stars.delete(url);
            writeStars(stars);
            if (btn) {
                btn.setAttribute("aria-pressed", String(next));
                btn.textContent = next ? "★ Watching" : "☆ Watch deal";
                btn.classList.toggle("is-starred", next);
            }
            if (typeof onStarsChanged === "function") onStarsChanged();
        }
        function buildInteractiveChart(dailyPoints, currency, firstSeen) {
            const pts = (Array.isArray(dailyPoints) ? dailyPoints : [])
                .map(p => (Array.isArray(p) && p.length >= 2 ? [String(p[0] || ""), Number(p[1])] : null))
                .filter(p => p && Number.isFinite(p[1]) && p[1] > 0);
            const card = el("section", "pd-card pd-history-card");
            card.append(el("h2", "pd-card-title", "Price history"));
            if (!pts.length) {
                card.append(el("p", "pd-muted", firstSeen ? "First seen on " + firstSeen + ". No multi-day price history tracked yet." : "No tracked price history yet."));
                return card;
            }
            const prices = pts.map(p => p[1]);
            const low = Math.min(...prices);
            const high = Math.max(...prices);
            const avg = prices.reduce((s, n) => s + n, 0) / prices.length;
            const firstDate = pts[0][0].slice(0, 10);
            const lastDate = pts[pts.length - 1][0].slice(0, 10);

            if (pts.length >= 2) {
                const ns = "http://www.w3.org/2000/svg";
                const W = 720, H = 150, padL = 14, padR = 14, padT = 14, padB = 22;
                const svg = doc.createElementNS(ns, "svg");
                svg.setAttribute("class", "pd-chart-svg");
                svg.setAttribute("viewBox", "0 0 " + W + " " + H);
                svg.setAttribute("role", "img");
                svg.setAttribute("aria-label", "Price history from " + firstDate + " to " + lastDate + ": low " + fmtMoney(low, currency) + ", avg " + fmtMoney(avg, currency) + ", high " + fmtMoney(high, currency));

                const span = high - low;
                const xFor = i => padL + (i / (pts.length - 1)) * (W - padL - padR);
                const yFor = val => span < 0.01 ? (padT + (H - padB)) / 2 : (H - padB) - ((val - low) / span) * (H - padT - padB);

                const avgY = yFor(avg).toFixed(1);
                const avgLine = doc.createElementNS(ns, "line");
                avgLine.setAttribute("x1", String(padL));
                avgLine.setAttribute("x2", String(W - padR));
                avgLine.setAttribute("y1", avgY);
                avgLine.setAttribute("y2", avgY);
                avgLine.setAttribute("class", "pd-chart-avg");
                svg.append(avgLine);

                const coords = pts.map((p, i) => [xFor(i), yFor(p[1]), p[0].slice(0, 10), p[1]]);
                const lineD = coords.map((c, i) => (i === 0 ? "M" : "L") + c[0].toFixed(1) + "," + c[1].toFixed(1)).join(" ");
                const areaD = lineD + " L" + coords[coords.length - 1][0].toFixed(1) + "," + (H - padB) +
                    " L" + coords[0][0].toFixed(1) + "," + (H - padB) + " Z";
                const area = doc.createElementNS(ns, "path");
                area.setAttribute("d", areaD);
                area.setAttribute("class", "pd-chart-area");
                const path = doc.createElementNS(ns, "path");
                path.setAttribute("d", lineD);
                path.setAttribute("class", "pd-chart-line");
                svg.append(area, path);

                // Highlight earliest lowest-price point in gold
                const lowIdx = prices.indexOf(low);
                if (lowIdx >= 0) {
                    const lowDot = doc.createElementNS(ns, "circle");
                    lowDot.setAttribute("cx", coords[lowIdx][0].toFixed(1));
                    lowDot.setAttribute("cy", coords[lowIdx][1].toFixed(1));
                    lowDot.setAttribute("r", "4.5");
                    lowDot.setAttribute("class", "pd-chart-low-dot");
                    svg.append(lowDot);
                }

                // Interactive hover/tap indicator dot
                const focusDot = doc.createElementNS(ns, "circle");
                focusDot.setAttribute("cx", coords[coords.length - 1][0].toFixed(1));
                focusDot.setAttribute("cy", coords[coords.length - 1][1].toFixed(1));
                focusDot.setAttribute("r", "5");
                focusDot.setAttribute("class", "pd-chart-focus-dot");
                svg.append(focusDot);

                const axisStart = doc.createElementNS(ns, "text");
                axisStart.setAttribute("x", String(padL));
                axisStart.setAttribute("y", String(H - 5));
                axisStart.setAttribute("class", "pd-chart-axis");
                axisStart.textContent = firstDate;
                const axisEnd = doc.createElementNS(ns, "text");
                axisEnd.setAttribute("x", String(W - padR));
                axisEnd.setAttribute("y", String(H - 5));
                axisEnd.setAttribute("text-anchor", "end");
                axisEnd.setAttribute("class", "pd-chart-axis");
                axisEnd.textContent = lastDate;
                svg.append(axisStart, axisEnd);

                const readout = el("p", "pd-chart-readout", "Latest (" + lastDate + "): " + fmtMoney(pts[pts.length - 1][1], currency));
                readout.setAttribute("aria-live", "polite");
                let activeIdx = coords.length - 1;
                const pickIdx = idx => {
                    const clamped = Math.max(0, Math.min(coords.length - 1, idx));
                    activeIdx = clamped;
                    const c = coords[clamped];
                    focusDot.setAttribute("cx", c[0].toFixed(1));
                    focusDot.setAttribute("cy", c[1].toFixed(1));
                    readout.textContent = c[2] + ": " + fmtMoney(c[3], currency);
                };
                const pickAt = clientX => {
                    const rect = svg.getBoundingClientRect();
                    if (!rect.width) return;
                    const relX = ((clientX - rect.left) / rect.width) * W;
                    let bestIdx = 0, bestDist = Infinity;
                    for (let i = 0; i < coords.length; i++) {
                        const d = Math.abs(coords[i][0] - relX);
                        if (d < bestDist) { bestDist = d; bestIdx = i; }
                    }
                    pickIdx(bestIdx);
                };
                svg.setAttribute("tabindex", "0");
                svg.setAttribute("role", "img");
                svg.setAttribute("aria-label", "Price history chart from " + firstDate + " to " + lastDate + ". Use Left and Right arrow keys to inspect tracked prices.");
                svg.addEventListener("pointermove", e => pickAt(e.clientX));
                svg.addEventListener("click", e => pickAt(e.clientX));
                svg.addEventListener("keydown", e => {
                    if (e.key === "ArrowLeft") { e.preventDefault(); pickIdx(activeIdx - 1); }
                    else if (e.key === "ArrowRight") { e.preventDefault(); pickIdx(activeIdx + 1); }
                    else if (e.key === "Home") { e.preventDefault(); pickIdx(0); }
                    else if (e.key === "End") { e.preventDefault(); pickIdx(coords.length - 1); }
                });
                card.append(svg, readout);
            } else {
                card.append(el("p", "pd-muted", "Only one tracked price (" + fmtMoney(pts[0][1], currency) + " on " + firstDate + "). Not enough history to chart yet."));
            }

            const stats = el("div", "pd-stats-grid");
            const addStat = (label, value) => {
                const cell = el("div", "pd-stat");
                cell.append(el("span", "pd-stat-label", label), el("strong", "pd-stat-val", value));
                stats.append(cell);
            };
            addStat("Tracked low", fmtMoney(low, currency));
            addStat("Tracked average", fmtMoney(avg, currency));
            addStat("Tracked high", fmtMoney(high, currency));
            addStat("Observation window", firstDate === lastDate ? firstDate : firstDate + " → " + lastDate);
            card.append(stats);
            return card;
        }
        function collectSpecs(catItem, techItem, techFields) {
            const rows = [];
            const seen = new Set();
            const add = (label, value) => {
                const txt = String(value == null ? "" : value).trim();
                if (!txt || seen.has(label)) return;
                seen.add(label);
                rows.push([label, txt]);
            };
            if (catItem) {
                add("Brand", catItem.brand);
                add("Category", catItem.part);
                add("Width", catItem.widths ? String(catItem.widths).split(",").map(v => v.trim().endsWith('"') ? v.trim() : v.trim() + '"').join(", ") : "");
                add("Length", catItem.length);
                add("Wheelbase", catItem.wheelbase);
                add("Deck shape", catItem.deckshape);
                add("Diameter", catItem.diameters ? String(catItem.diameters).split(",").map(v => v.trim() + "mm").join(", ") : "");
                add("Durometer", catItem.duros);
                add("Wheel shape", catItem.shape);
                add("Truck size", catItem.trucksize);
                add("Truck height", catItem.truckheight);
                add("Construction", catItem.construction);
                add("Bearing type", catItem.bearingtype);
                add("Certification", catItem.helmetcert);
                add("Rotational protection", catItem.helmetrot);
                add("Gender", catItem.gender);
                add("Condition", catItem.condition);
            }
            if (techItem && Array.isArray(techItem.offers) && techItem.offers.length) {
                const fieldMap = new Map((techFields || []).map(f => [f.key, f.label || f.key]));
                const aggregated = new Map();
                for (const off of techItem.offers) {
                    if (off.available === false) continue;
                    const sp = off.specs || {};
                    for (const [k, vals] of Object.entries(sp)) {
                        if (k === "shoe_size") continue; // Shown in dedicated size chips
                        if (!Array.isArray(vals) || !vals.length) continue;
                        if (!aggregated.has(k)) aggregated.set(k, new Set());
                        for (const v of vals) aggregated.get(k).add(String(v));
                    }
                }
                for (const [k, set] of aggregated.entries()) {
                    add(fieldMap.get(k) || k.replace(/_/g, " "), Array.from(set).join(", "));
                }
            }
            return rows;
        }
        function buildScoreCard(catItem) {
            if (!catItem || (!catItem.why && catItem.score == null)) return null;
            const card = el("section", "pd-card");
            const scoreNum = Number(catItem.score);
            const titleText = Number.isFinite(scoreNum) ? "Deal score · " + Math.round(scoreNum) + " / 100" : "Deal score";
            card.append(el("h2", "pd-card-title", titleText));
            const why = catItem.why || {};
            const parts = Array.isArray(why.p) ? why.p : [];
            const detail = why.d || {};
            const labels = parts.length === 3
                ? [["Discount", parts[0], detail.d], ["Historical low", parts[1], detail.l], ["Recent price drop", parts[2], detail.r]]
                : [["Discount", parts[0], detail.d], ["Historical low", parts[1], detail.l], ["Recent price drop", parts[2], detail.r], ["Popular size", parts[3], detail.s]];
            if (parts.length) {
                const dl = el("dl", "pd-spec-list");
                for (const [lbl, pts, note] of labels) {
                    if (pts == null) continue;
                    const dt = el("dt", "", lbl);
                    const dd = el("dd", "", "+" + pts + " pts" + (note ? " (" + note + ")" : ""));
                    dl.append(dt, dd);
                }
                card.append(dl);
            }
            if (Array.isArray(why.n) && why.n.length) {
                card.append(el("p", "pd-muted", why.n.join(" · ")));
            }
            return card;
        }
        function findRelated(catalog, sportId, selfId, catItem) {
            if (!catalog || !catalog.items || !catItem || !catItem.brand || !catItem.part) return [];
            const wantBrand = String(catItem.brand).toLowerCase();
            const wantPart = String(catItem.part);
            const out = [];
            for (const id of catalog.order || []) {
                if (id === selfId) continue;
                const it = catalog.items[id];
                if (!it || it.removed || it.soldout || !it.url || !it.name) continue;
                if (it.url === catItem.url) continue;
                if (String(it.part || "") !== wantPart) continue;
                if (String(it.brand || "").toLowerCase() !== wantBrand) continue;
                out.push({ id, item: it });
                if (out.length >= 6) break;
            }
            return out;
        }
        function renderUnavailable(sportId, productUrl, histEntry) {
            const sportName = searchLabels[sportId] || sportId;
            if (crumbNav) {
                crumbNav.replaceChildren();
                const sportLink = el("a", "pd-crumb-link", sportName);
                sportLink.href = navigate(win.location.href, config, sportId).href;
                sportLink.addEventListener("click", e => { e.preventDefault(); onBrowseSport && onBrowseSport(sportId); });
                crumbNav.append(sportLink, el("span", "pd-crumb-sep", "›"), el("span", "", "Unavailable deal"));
            }
            body.replaceChildren();
            const box = el("section", "pd-card pd-unavailable");
            const h1 = el("h1", "pd-title", "This deal is no longer active");
            h1.id = "productDetailTitle";
            box.append(h1);
            box.append(el("p", "pd-muted", "This listing may have sold out or returned to full price since the last " + sportName + " catalog update."));
            const ctas = el("div", "pd-ctas");
            const checkStore = el("a", "pd-shop-btn", "Check at retailer ↗");
            checkStore.href = productUrl;
            checkStore.target = "_blank";
            checkStore.rel = "noopener";
            const browseBtn = el("button", "pd-secondary-btn", "Browse " + sportName + " deals");
            browseBtn.type = "button";
            browseBtn.addEventListener("click", () => onBrowseSport && onBrowseSport(sportId));
            ctas.append(checkStore, browseBtn);
            try {
                const slug = new URL(productUrl).pathname.split("/").filter(Boolean).pop() || "";
                const guessQuery = slug.replace(/[-_]+/g, " ").replace(/\b\d+\b/g, "").trim().split(/\s+/).slice(0, 4).join(" ");
                if (guessQuery.length >= 3 && onSearchSimilar) {
                    const searchBtn = el("button", "pd-secondary-btn", 'Search similar ("' + guessQuery + '")');
                    searchBtn.type = "button";
                    searchBtn.addEventListener("click", () => onSearchSimilar(guessQuery));
                    ctas.append(searchBtn);
                }
            } catch (_) { /* ignore */ }
            box.append(ctas);
            body.append(box);
            if (histEntry && Array.isArray(histEntry.daily) && histEntry.daily.length) {
                body.append(buildInteractiveChart(histEntry.daily, "USD", ""));
            }
            doc.title = "Unavailable deal — " + config.brand.name;
        }
        async function show(sportId, productUrl, vid) {
            const safeUrl = safeWebURL(productUrl);
            if (!safeUrl) return;
            const { canonical: parsedCanonical, vid: parsedVid } = splitVariantUrl(safeUrl);
            const effectiveVid = vid || parsedVid || "";
            currentSport = sportId || config.defaultSport;
            currentUrl = safeUrl;
            const seq = ++runSeq;
            body.replaceChildren();
            const loading = el("div", "pd-card pd-loading-card");
            const h = el("h1", "pd-title", "Loading deal details…");
            h.id = "productDetailTitle";
            loading.append(h, el("p", "pd-muted", "Fetching catalog details, price history, and variant availability…"));
            body.append(loading);

            const [sportData, promos] = await Promise.all([
                loadSportDetailData(currentSport),
                loadPromos(),
            ]);
            if (seq !== runSeq || !active || currentUrl !== safeUrl) return;

            const catalog = sportData && sportData.catalog;
            const history = sportData && sportData.history;
            const technical = sportData && sportData.technical;
            let selfId = "";
            let catItem = null;
            if (catalog && catalog.items) {
                for (const [id, it] of Object.entries(catalog.items)) {
                    if (!it) continue;
                    if (it.url === safeUrl || (parsedCanonical && it.url === parsedCanonical) || it.link === safeUrl) {
                        selfId = id;
                        catItem = it;
                        break;
                    }
                }
            }
            const canonicalUrl = (catItem && safeWebURL(catItem.url)) || parsedCanonical || safeUrl;
            const histItems = (history && history.items) || {};
            const histEntry = histItems[canonicalUrl] || histItems[safeUrl] || (selfId ? histItems["#" + selfId] : null) || null;
            const techItems = (technical && technical.items) || {};
            const techItem = techItems[canonicalUrl] || techItems[safeUrl] || null;

            if (!catItem) {
                renderUnavailable(currentSport, canonicalUrl, histEntry);
                return;
            }

            const sportName = searchLabels[currentSport] || currentSport;
            const api = gf();
            const catText = api ? api.partLabel(currentSport, catItem.part) : (catItem.part || "");
            if (crumbNav) {
                crumbNav.replaceChildren();
                const sLink = el("a", "pd-crumb-link", sportName);
                sLink.href = navigate(win.location.href, config, currentSport).href;
                sLink.addEventListener("click", e => { e.preventDefault(); onBrowseSport && onBrowseSport(currentSport); });
                crumbNav.append(sLink);
                if (catText) {
                    crumbNav.append(el("span", "pd-crumb-sep", "›"), el("span", "", catText));
                }
            }

            doc.title = (catItem.name || "Deal") + " — " + config.brand.name;
            body.replaceChildren();

            const currency = catItem.currency || "USD";
            const hero = el("section", "pd-card pd-hero");

            // Left: gallery + thumbnails + color swatches
            const mediaCol = el("div", "pd-media");
            const photoFrame = el("div", "pd-photo-frame");
            const mainImg = doc.createElement("img");
            mainImg.alt = catItem.name || "Product photo";
            const images = [];
            const addImg = u => { const s = safeWebURL(u); if (s && !images.includes(s)) images.push(s); };
            addImg(catItem.image);
            if (histEntry && Array.isArray(histEntry.images)) histEntry.images.forEach(addImg);
            if (images.length) {
                const fallback = el("span", "pd-muted", "Photo unavailable");
                fallback.hidden = true;
                mainImg.src = images[0];
                mainImg.addEventListener("error", () => { mainImg.hidden = true; fallback.hidden = false; });
                photoFrame.append(mainImg, fallback);
            } else {
                photoFrame.append(el("span", "pd-muted", "Photo unavailable"));
            }
            mediaCol.append(photoFrame);

            if (images.length > 1) {
                const thumbs = el("div", "pd-thumbs");
                images.slice(0, 6).forEach((src, i) => {
                    const btn = el("button", "pd-thumb" + (i === 0 ? " is-active" : ""));
                    btn.type = "button";
                    btn.setAttribute("aria-label", "View photo " + (i + 1));
                    const tImg = doc.createElement("img");
                    tImg.src = src;
                    tImg.alt = "";
                    tImg.loading = "lazy";
                    tImg.addEventListener("error", () => btn.remove(), { once: true });
                    btn.append(tImg);
                    btn.addEventListener("click", () => {
                        mainImg.hidden = false;
                        const fb = photoFrame.querySelector(".pd-muted");
                        if (fb) fb.hidden = true;
                        mainImg.src = src;
                        thumbs.querySelectorAll(".pd-thumb").forEach(b => b.classList.toggle("is-active", b === btn));
                    });
                    thumbs.append(btn);
                });
                mediaCol.append(thumbs);
            }

            // Right: identity, pricing, promo, sizes, CTAs
            const infoCol = el("div", "pd-info");
            const tag = el("span", "top-deal-tag", sportName + (catText ? " · " + catText : ""));
            tag.dataset.sport = currentSport;
            const kicker = el("p", "pd-kicker", [catItem.store, catItem.brand].filter(Boolean).join(" · "));
            const titleEl = el("h1", "pd-title", catItem.name || "Deal details");
            titleEl.id = "productDetailTitle";

            const priceRow = el("div", "pd-pricing");
            const nowEl = el("strong", "pd-now", fmtMoney(catItem.price, currency));
            const wasEl = el("span", "pd-was", Number(catItem.original) > Number(catItem.price) ? "Was " + fmtMoney(catItem.original, currency) : "");
            if (!wasEl.textContent) wasEl.hidden = true;
            const pctEl = el("span", "pd-pct", Number(catItem.discount) > 0 ? Math.round(Number(catItem.discount)) + "% off" : "");
            if (!pctEl.textContent) pctEl.hidden = true;
            priceRow.append(nowEl, wasEl, pctEl);

            const badges = el("div", "pd-badges");
            const crossoverEntry = Array.isArray(catItem.badges)
                ? catItem.badges.find(pair => Array.isArray(pair) && pair[0] === "crossover" && pair[1])
                : null;
            if (crossoverEntry) {
                const label = String(crossoverEntry[1]);
                const phrases = {
                    "HOCKEY GEAR": "hockey",
                    "EQUESTRIAN GEAR": "equestrian riding",
                    "MOTO GEAR": "moto",
                    "TEAM SPORT GEAR": "team sports",
                };
                const phrase = phrases[label.toUpperCase()] || label.replace(/\s+gear$/i, "").trim().toLowerCase() || "another sport";
                const pill = el("span", "pill-crossover", label);
                pill.title = "Made for " + phrase + "; protects the same zones as our sport's armor.";
                badges.append(pill);
            }
            if (catItem.lowest) badges.append(el("span", "top-deal-badge top-deal-badge-low", "All-time low"));
            if (catItem.drop) badges.append(el("span", "top-deal-badge top-deal-badge-drop", "Just dropped"));
            if (catItem.added) badges.append(el("span", "top-deal-badge top-deal-badge-new", "New"));
            if (catItem.soldout) badges.append(el("span", "pd-badge-soldout", "Sold out"));

            infoCol.append(tag, kicker, titleEl, priceRow);
            if (badges.childNodes.length) infoCol.append(badges);

            // Interactive color swatches (catItem.sw)
            if (Array.isArray(catItem.sw) && catItem.sw.length >= 2) {
                const swBox = el("div", "pd-swatches");
                const swHead = el("p", "pd-sublabel", "Sale colors: ");
                const swName = el("strong", "", String(catItem.sw[0][0] || ""));
                swHead.append(swName);
                const swRow = el("div", "pd-swatch-row");
                catItem.sw.forEach((entry, idx) => {
                    const [cName, cImg, cPrice, cWas] = entry;
                    const btn = el("button", "pd-swatch-btn" + (idx === 0 ? " is-selected" : ""));
                    btn.type = "button";
                    btn.setAttribute("aria-pressed", String(idx === 0));
                    btn.setAttribute("aria-label", cName + ", " + fmtMoney(cPrice, currency));
                    btn.title = String(cName || "");
                    const swatchAbbr = String(cName || "")
                        .split(/[\s/\-_]+/)
                        .filter(Boolean)
                        .slice(0, 2)
                        .map(w => w[0])
                        .join("")
                        .toUpperCase() || String(idx + 1);
                    const imgSrc = safeWebURL(cImg);
                    if (imgSrc) {
                        const img = doc.createElement("img");
                        img.src = imgSrc;
                        img.alt = "";
                        img.loading = "lazy";
                        img.addEventListener("error", () => {
                            img.remove();
                            if (!btn.querySelector(".pd-swatch-abbr")) {
                                btn.append(el("span", "pd-swatch-abbr", swatchAbbr));
                            }
                        }, { once: true });
                        btn.append(img);
                    } else {
                        btn.append(el("span", "pd-swatch-abbr", swatchAbbr));
                    }
                    btn.addEventListener("click", () => {
                        swName.textContent = String(cName || "");
                        if (safeWebURL(cImg)) { mainImg.hidden = false; mainImg.src = safeWebURL(cImg); }
                        if (Number.isFinite(Number(cPrice))) nowEl.textContent = fmtMoney(cPrice, currency);
                        if (Number.isFinite(Number(cWas)) && Number(cWas) > Number(cPrice)) {
                            wasEl.textContent = "Was " + fmtMoney(cWas, currency);
                            wasEl.hidden = false;
                            pctEl.textContent = Math.round(100 * (1 - Number(cPrice) / Number(cWas))) + "% off";
                            pctEl.hidden = false;
                        }
                        swRow.querySelectorAll(".pd-swatch-btn").forEach(b => {
                            const on = b === btn;
                            b.classList.toggle("is-selected", on);
                            b.setAttribute("aria-pressed", String(on));
                        });
                    });
                    swRow.append(btn);
                });
                swBox.append(swHead, swRow);
                infoCol.append(swBox);
            }

            // Active Store Promos (scope-matched across all active offers)
            renderProductPromos(win, doc, promos, {
                store: catItem.store,
                brand: catItem.brand,
                name: catItem.name,
                part: catItem.part,
            }, infoCol);

            // In-stock sale sizes / variants
            let primaryRetailerHref = safeWebURL(catItem.link || canonicalUrl) || canonicalUrl;
            let sizeEntries = buildOfferSizeEntries(techItem, canonicalUrl, offerVariantUrl, effectiveVid);
            const pickedEntry = sizeEntries.find(e => e.picked && e.url);
            if (pickedEntry) primaryRetailerHref = pickedEntry.url;
            if (!sizeEntries.length && catItem.shoesize) {
                const seenSz = new Set();
                const sPrices = shoeOfferMap(catItem.shoeprices);
                for (const sz of String(catItem.shoesize).split(",").map(s => s.trim()).filter(Boolean)) {
                    if (seenSz.has(sz)) continue;
                    seenSz.add(sz);
                    const p = Object.prototype.hasOwnProperty.call(sPrices, sz) ? sPrices[sz] : null;
                    sizeEntries.push({ label: sz, price: p, url: primaryRetailerHref, picked: false, color: "" });
                }
            }
            if (sizeEntries.length) {
                const sizeBox = el("div", "pd-sizes-box");
                sizeBox.append(el("p", "pd-sublabel", "In-stock sale sizes (" + sizeEntries.length + ")"));
                const rowEl = el("div", "gs-qv-sizes");
                const baseP = Number(catItem.price);
                for (const entry of sizeEntries.slice(0, 40)) {
                    const chip = el("a", "gs-qv-size-chip" + (entry.picked ? " is-picked" : ""));
                    chip.href = entry.url || primaryRetailerHref;
                    chip.target = "_blank";
                    chip.rel = "noopener";
                    const tipBits = [entry.label];
                    if (entry.color) tipBits.push(entry.color);
                    if (entry.price != null) tipBits.push(fmtMoney(entry.price, currency));
                    if (tipBits.length > 1) chip.title = tipBits.join(" · ");
                    chip.append(el("span", "gs-qv-size-label", entry.label));
                    if (entry.price != null && (!Number.isFinite(baseP) || Math.abs(entry.price - baseP) >= 0.01)) {
                        chip.append(el("span", "gs-qv-size-price", fmtMoney(entry.price, currency)));
                    }
                    rowEl.append(chip);
                }
                sizeBox.append(rowEl);
                infoCol.append(sizeBox);
            }

            // Primary CTAs
            const ctas = el("div", "pd-ctas");
            const shopBtn = el("a", "pd-shop-btn", "View at " + (catItem.store || "retailer") + " ↗");
            shopBtn.href = primaryRetailerHref;
            shopBtn.target = "_blank";
            shopBtn.rel = "noopener";

            const starred = readStars().has(canonicalUrl);
            const starBtn = el("button", "pd-secondary-btn pd-star-btn" + (starred ? " is-starred" : ""), starred ? "★ Watching" : "☆ Watch deal");
            starBtn.type = "button";
            starBtn.setAttribute("aria-pressed", String(starred));
            starBtn.addEventListener("click", () => toggleStar(canonicalUrl, starBtn));

            const shareBtn = el("button", "pd-secondary-btn", "Copy deal link");
            shareBtn.type = "button";
            shareBtn.addEventListener("click", () => {
                const shareHref = dealURL(win.location.href, currentSport, canonicalUrl, effectiveVid) || win.location.href;
                if (win.navigator && win.navigator.clipboard) win.navigator.clipboard.writeText(shareHref).catch(() => {});
                shareBtn.textContent = "Link copied";
            });
            ctas.append(shopBtn, starBtn, shareBtn);
            infoCol.append(ctas);

            if (catItem.first) {
                infoCol.append(el("p", "pd-meta-foot", "First tracked " + catItem.first + (catalog && catalog.generated ? " · Catalog updated " + String(catalog.generated).slice(0, 10) : "")));
            }

            hero.append(mediaCol, infoCol);
            body.append(hero);

            // Price History Card
            body.append(buildInteractiveChart(histEntry && histEntry.daily, currency, catItem.first || ""));

            // Deal Score + Specs two-column row
            const scoreCard = buildScoreCard(catItem);
            const specRows = collectSpecs(catItem, techItem, technical && technical.fields);
            let specCard = null;
            if (specRows.length) {
                specCard = el("section", "pd-card");
                specCard.append(el("h2", "pd-card-title", "Specifications"));
                const dl = el("dl", "pd-spec-list");
                for (const [k, v] of specRows) {
                    dl.append(el("dt", "", k), el("dd", "", v));
                }
                specCard.append(dl);
            }
            if (scoreCard || specCard) {
                const split = el("div", "pd-two-col");
                if (scoreCard) split.append(scoreCard);
                if (specCard) split.append(specCard);
                body.append(split);
            }

            // Compare across stores
            if (Array.isArray(catItem.offers) && catItem.offers.length > 1) {
                const cmpCard = el("section", "pd-card");
                cmpCard.append(el("h2", "pd-card-title", "Compare across stores (" + catItem.offers.length + ")"));
                const sortedOffers = [...catItem.offers].sort((a, b) => (Number(a.price) || 1e9) - (Number(b.price) || 1e9));
                const listEl = el("div", "gs-qv-offers");
                for (const off of sortedOffers) {
                    const oHref = safeWebURL(off.url);
                    if (!oHref) continue;
                    const row = el("a", "gs-qv-offer-row");
                    row.href = oHref;
                    row.target = "_blank";
                    row.rel = "noopener";
                    const left = el("span", "gs-qv-offer-store", (off.store || "Store") + (off.availability && off.availability !== "On sale" ? " · " + off.availability : ""));
                    const right = el("span", "gs-qv-offer-price", fmtMoney(off.price, off.currency || currency));
                    if (off.cheapest) right.append(el("span", "gs-qv-offer-best", "Cheapest"));
                    row.append(left, right);
                    listEl.append(row);
                }
                cmpCard.append(listEl);
                body.append(cmpCard);
            }

            // Conservative related deals (same sport + category + brand)
            const related = findRelated(catalog, currentSport, selfId, catItem);
            if (related.length) {
                const relCard = el("section", "pd-card");
                relCard.append(el("h2", "pd-card-title", "More " + catItem.brand + " " + (catText || catItem.part || "deals")));
                const grid = el("div", "pd-related-grid");
                for (const { item: rel } of related) {
                    const relHref = dealURL(win.location.href, currentSport, rel.url);
                    if (!relHref) continue;
                    const card = el("a", "top-deal-card pd-related-card");
                    card.href = relHref;
                    card.addEventListener("click", event => {
                        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
                        event.preventDefault();
                        onOpenDeal && onOpenDeal(currentSport, rel.url);
                    });
                    const ph = el("div", "top-deal-photo", "No photo");
                    const rImg = safeWebURL(rel.image);
                    if (rImg) {
                        const img = doc.createElement("img");
                        img.src = rImg;
                        img.alt = "";
                        img.loading = "lazy";
                        img.addEventListener("error", () => img.remove(), { once: true });
                        ph.append(img);
                    }
                    const det = el("div", "top-deal-details");
                    det.append(el("div", "top-deal-store", rel.store || ""), el("h3", "top-deal-name", rel.name || ""));
                    const pr = el("div", "top-deal-pricing");
                    if (Number(rel.discount) > 0) pr.append(el("strong", "top-deal-percent", Math.round(Number(rel.discount)) + "% off"));
                    if (Number(rel.price) > 0) pr.append(el("span", "top-deal-price", fmtMoney(rel.price, rel.currency || currency)));
                    det.append(pr);
                    card.append(ph, det);
                    grid.append(card);
                }
                relCard.append(grid);
                body.append(relCard);
            }
        }
        function setActive(on) {
            active = Boolean(on);
            panel.hidden = !active;
            if (!active) runSeq++;
        }
        if (backBtn) {
            backBtn.addEventListener("click", () => onBack && onBack(currentSport));
        }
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
        const sportDataCache = new Map();
        let promosPromise = null;
        function fetchJsonSafe(url) {
            if (!url) return Promise.resolve(null);
            return win.fetch(url).then(res => (res.ok ? res.json() : null)).catch(() => null);
        }
        function extractInlineJson(html, id) {
            const re = new RegExp('<script[^>]*\\bid="' + id + '"[^>]*>([\\s\\S]*?)</script>', "i");
            const m = re.exec(html);
            if (!m) return null;
            try { return JSON.parse(m[1]); } catch (_) { return null; }
        }
        function loadSportDetailData(sportId) {
            if (!sportDataCache.has(sportId)) {
                const entry = (config.sports || []).find(s => s.id === sportId);
                let base = "";
                try { base = entry && entry.catalog ? new URL(entry.catalog, win.location.href).href : ""; } catch (_) { base = ""; }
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
                    ]).then(async ([catalog, history, technical]) => {
                        // Inline preview builds keep #catalogJson/#technicalCatalog inside sale_items_chart.html.
                        if (!catalog) {
                            const html = await win.fetch(base).then(r => (r.ok ? r.text() : "")).catch(() => "");
                            if (html) {
                                catalog = extractInlineJson(html, "catalogJson");
                                if (!technical) technical = extractInlineJson(html, "technicalCatalog");
                                if (!history) history = extractInlineJson(html, "historyJson");
                            }
                        }
                        return { catalog, history, technical };
                    }));
                }
            }
            return sportDataCache.get(sportId);
        }
        function loadPromos() {
            if (!promosPromise) {
                promosPromise = config.topDealsURL
                    ? fetchJsonSafe(config.topDealsURL).then(data => {
                        if (data && Array.isArray(data.all_promos) && data.all_promos.length) return data.all_promos;
                        return data && Array.isArray(data.promos) ? data.promos : [];
                    })
                    : Promise.resolve([]);
            }
            return promosPromise;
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
        let hadInternalHistory = false;
        function openDeal(sportId, productUrl, vid) {
            const target = dealURL(win.location.href, sportId, productUrl, vid);
            if (!target) return;
            hadInternalHistory = true;
            win.history.pushState({ fromShredDeals: 1 }, "", target);
            render();
            if (typeof win.scrollTo === "function") win.scrollTo(0, 0);
        }
        function onProductDetail() { return state(win.location.href, config).productDetail; }
        let globalSearchView = null;
        function syncAllStars() {
            if (globalSearchView && typeof globalSearchView.syncStars === "function") {
                globalSearchView.syncStars();
            }
            if (frame && frame.contentWindow) {
                try {
                    frame.contentWindow.postMessage({ type: "shreddeals:sync-stars" }, win.location.origin);
                } catch (_) { /* ignore cross-origin or detached iframe */ }
            }
        }
        const productDetailView = mountProductDetail(win, config, {
            loadSportDetailData,
            loadPromos,
            searchLabels,
            onBack: sportId => {
                if (hadInternalHistory && win.history.length > 1) {
                    win.history.back();
                } else {
                    choose(sportId || config.defaultSport, "sport");
                }
            },
            onOpenDeal: (sportId, productUrl, vid) => openDeal(sportId, productUrl, vid),
            onBrowseSport: sportId => choose(sportId || config.defaultSport, "sport"),
            onSearchSimilar: query => submitGlobalSearch(query),
            onStarsChanged: syncAllStars,
        });
        globalSearchView = mountGlobalSearch(win, config, {
            crossSport,
            loadCards,
            loadSportDetailData,
            loadPromos,
            searchLabels,
            onClear: () => clearGlobalSearch({ push: true }),
            onOpenDeal: (sportId, productUrl, vid) => openDeal(sportId, productUrl, vid),
            onStarsChanged: syncAllStars,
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
            url.searchParams.delete("u");
            url.searchParams.delete("vid");
            url.searchParams.set("q", query);
            hadInternalHistory = true;
            if (url.href !== win.location.href) win.history.pushState(win.history.state || {}, "", url);
            render();
        }
        function syncSearch(url, { skipValue = false } = {}) {
            const current = state(url, config);
            const params = new URL(url).searchParams;
            const query = (hasCatalog(current.sport) || (crossSport && (current.sport.id === "top" || current.globalSearch || current.productDetail))) ?
                params.get(current.scope ? 'ex_query' : 'q') || '' : '';
            if (!skipValue) {
                if (shellSearch.value !== query) instantPreview?.close();
                shellSearch.value = query;
            }
            shellSearch.disabled = !(hasCatalog(current.sport) || (crossSport && (current.sport.id === "top" || current.globalSearch || current.productDetail))) ||
                (!current.globalSearch && !current.productDetail && frame.hasAttribute("data-loading"));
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
        // Offers matched in any sport, each counted once.
        function offerTotal(groups) {
            const items = groups.flatMap(group => group.matches);
            return win.ShredGlobalFilters ? win.ShredGlobalFilters.countOffers(items) : items.length;
        }
        function paintTopMatches(groups, query) {
            const found = groups
                .filter(group => group.matches.length)
                .sort((a, b) => b.matches.length - a.matches.length);
            const total = offerTotal(found);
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
                const total = offerTotal(groups);
                for (const group of groups) {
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
        // The filter entry the page shows now: over all products, with only its value picked.
        function activeMenuFilter(sport, part) {
            if (part !== 'all') return null;
            const params = new URL(win.location.href).searchParams;
            return (sport?.menuFilters || []).find(filter => params.get(filter.param) === filter.value) || null;
        }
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
            const here = !!entry.source && menuSport === state(win.location.href,config).sport.id;
            const picked = here ? activeMenuFilter(sport, selected) : null;
            function addChoice(name, count, active, target) {
                const button = doc.createElement('button');
                button.type = 'button'; button.className = 'category-choice';
                for (const [className,text] of [['category-name',name],['category-count',count]]) {
                    const span = doc.createElement('span'); span.className = className; span.textContent = text; button.appendChild(span);
                }
                button.dataset.count = count;
                button.setAttribute('aria-pressed',String(active));
                button.setAttribute('aria-label',name + ', ' + count + ' catalog products');
                button.addEventListener('click',() => {
                    win.history.pushState({},'',target()); render();
                    opener = doc.getElementById('sport-'+state(win.location.href,config).sport.id);
                    closeCategories(true);
                });
                choices.appendChild(button);
                return button;
            }
            for (const original of entry.categories) {
                const part = original.category;
                const count = String(original.count);
                const active = here && selected === part && !picked;
                const button = addChoice(part === 'all' ? 'All products' : original.label || part, count, active,
                    () => categoryURL(win.location.href,config,menuSport,original.slug));
                button.dataset.part = part;
                button.disabled = Number(count) === 0 && !active && part !== 'all';
                if (part !== 'all') continue;
                for (const filter of sport?.menuFilters || []) {
                    addChoice(filter.label, String(filter.count), picked === filter,
                        () => menuFilterURL(win.location.href,config,menuSport,filter)).dataset.filter = filter.param;
                }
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
                const label = searching ? 'Search results' : selected?.dataset.part === 'all' ? activeMenuFilter(sport,'all')?.label || 'All products' : selected?.querySelector('.quick-name')?.textContent || 'Categories';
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
            const isProductDetail = current.productDetail;
            const isGlobalSearch = !isProductDetail && current.globalSearch && Boolean(crossSport);
            if(current.scope || !hasCatalog(current.sport) || isGlobalSearch || isProductDetail)doc.getElementById('myStuffStatus').textContent='Personal tools are available in Deals. You can still bookmark this selection.';
            closeCategories();
            menuSport = current.sport.id;
            const categories = doc.getElementById('categoryNavigation');
            categories.hidden = true;
            doc.getElementById('categoryToggle').disabled = true;
            syncSearch(win.location.href);
            const unchangedCatalog = !isGlobalSearch && !isProductDetail && hasCatalog(current.sport) && frame.dataset.currentURL === catalogURL(win.location.href,config,current.sport.id).href;
            if (!unchangedCatalog && !isGlobalSearch && !isProductDetail) doc.getElementById('categoryChoices').replaceChildren();
            if (unchangedCatalog && !current.scope && doc.querySelector('#categoryChoices button')) {
                categories.hidden = false;
                doc.getElementById('categoryToggle').disabled = false;
            }
            for (const link of sportTabs.querySelectorAll('a')) {
                const selected = !isGlobalSearch && !isProductDetail && link.id === 'sport-' + current.sport.id;
                link.setAttribute('aria-selected', String(selected));
                if (selected) link.setAttribute('aria-current', 'page');
                else link.removeAttribute('aria-current');
                link.tabIndex = selected || ((isGlobalSearch || isProductDetail) && link.id === 'sport-' + current.sport.id) ? 0 : -1;
            }
            if (sportTabs.scrollWidth > sportTabs.clientWidth) {
                const selectedTab = doc.getElementById("sport-" + current.sport.id);
                selectedTab.scrollIntoView({ block:"nearest", inline:"nearest" });
            }
            doc.getElementById("sportPanel").setAttribute("aria-labelledby", isProductDetail ? "productDetailTitle" : (isGlobalSearch ? "globalSearchTitle" : "sport-" + current.sport.id));
            if (!config.production && !isProductDetail) doc.title = config.brand.name + " · " + (isGlobalSearch ? "Search" : current.sport.label) + " preview";
            const top = !isGlobalSearch && !isProductDetail && current.sport.id === 'top';
            topDeals.setActive(top);
            searchTop(0);
            globalSearchView.setActive(isGlobalSearch);
            if (isGlobalSearch) {
                globalSearchView.show(new URL(win.location.href).searchParams.get("q") || "");
            }
            productDetailView.setActive(isProductDetail);
            if (isProductDetail) {
                productDetailView.show(current.sport.id, current.dealUrl, current.dealVid);
            }
            const skate = !isGlobalSearch && !isProductDetail && hasCatalog(current.sport);
            if (viewport) viewport.hidden = !skate;
            frame.hidden = !skate;
            unavailable.hidden = skate || top || isGlobalSearch || isProductDetail;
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
                note.textContent = config.production ? "" : (isProductDetail ? current.sport.label + " · deal details" : (isGlobalSearch ? "All sports · search results" : current.sport.label + " · navigation prototype"));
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
            if (event.data.type === "shreddeals:open-deal") {
                const safe = safeWebURL(event.data.url);
                if (safe) openDeal(event.data.sport || currentSport, safe, event.data.vid || "");
                return;
            }
            if(event.data.type==='shreddeals:my-stuff'){
                if (currentState.globalSearch || currentState.productDetail) return;
                try {mergeSkateURL(win.location.href,event.data.href,config,currentSport);renderStuff(event.data);}catch(_){}
                return;
            }
            if (event.data.type === "shreddeals:search-sync") {
                if (currentState.globalSearch || currentState.productDetail || !hasCatalog(current) || typeof event.data.query !== 'string') return;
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
            if (event.data.type === "shreddeals:back") { if (!currentState.globalSearch && !currentState.productDetail && hasCatalog(current)) win.history.back(); return; }
            if (event.data.type !== "shreddeals:skate-url") return;
            try {
                if (currentState.globalSearch || currentState.productDetail || !hasCatalog(current)) {
                    // A late load while hidden must not rewrite global search, product detail, or another active sport.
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
        return { render, choose, chooseView, openDeal, state: () => state(win.location.href, config), closeCategories, registerCategories, catalogReady, catalogFailed, openPhoneFilters, closePhoneFilters, crossSport, paintSearchCounts,
            handlesSearchPreview: () => instantPreview?.ownsPopup(), bridgeVersion: config.bridgeVersion };
    }
    return { state, navigate, dealURL, categoryURL, menuFilterURL, baseCategoryCounts, skateURL, catalogURL, mergeSkateURL, nextIndex, mount,
        promoHeadline, promoDescription, promoScopeMatchesText, matchingPromosForItem };
});
