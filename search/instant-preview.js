/* Reuses the header's suggestion list and keeps cards separate from search indexes. */
(function (root) {
    "use strict";

    function itemQuality(item) {
        if (typeof item.quality === "number") return item.quality;
        const rel = Number(item.relevance) || 0;
        if (rel >= 2000) return 2;
        if (rel >= 1000) return 1;
        return 2;
    }

    function itemRawRelevance(item) {
        if (typeof item.rawRelevance === "number") return item.rawRelevance;
        const rel = Number(item.relevance) || 0;
        if (rel >= 2000) return Math.max(0.01, rel - 2000);
        if (rel >= 1000) return Math.max(0.01, rel - 1000);
        return rel || 1;
    }

    function buildGroups(groups) {
        const active = [];
        for (const group of groups) {
            if (!group.matches || !group.matches.length) continue;
            const localWeight = item => itemRawRelevance(item) * (1 + (Number(item.row.score) || 0) / 200);
            const items = [...group.matches].sort((a, b) =>
                Number(b.preferred) - Number(a.preferred) ||
                itemQuality(b) - itemQuality(a) ||
                localWeight(b) - localWeight(a));
            const topQuality = items.reduce((max, item) => Math.max(max, itemQuality(item)), 0);
            const maxByQuality = new Map();
            for (const item of items) {
                const q = itemQuality(item);
                const raw = itemRawRelevance(item);
                if (raw > (maxByQuality.get(q) || 0)) maxByQuality.set(q, raw);
            }
            active.push({
                sport: group.sport,
                count: items.length,
                topQuality,
                topQualityCount: items.filter(item => itemQuality(item) === topQuality).length,
                quota: 0,
                entries: items.map(item => {
                    const q = itemQuality(item);
                    const maxRel = maxByQuality.get(q) || 1;
                    return {
                        item,
                        quality: q,
                        sportCount: items.length,
                        normWeight: (itemRawRelevance(item) / maxRel) * (1 + (Number(item.row.score) || 0) / 200)
                    };
                })
            });
        }
        return active;
    }

    const compareEntry = (a, b) =>
        Number(b.item.preferred) - Number(a.item.preferred) ||
        b.quality - a.quality ||
        b.normWeight - a.normWeight ||
        b.sportCount - a.sportCount;

    function rank(groups, limit = 5) {
        const active = buildGroups(groups);
        if (!active.length) return [];

        const bestQuality = active.reduce((max, g) => Math.max(max, g.topQuality), 0);
        const primary = active.filter(g => g.topQuality === bestQuality);
        const primaryTopTotal = primary.reduce((sum, g) => sum + g.topQualityCount, 0);
        const pool = primaryTopTotal >= limit || primary.length === active.length ? primary : active;

        const total = pool.reduce((sum, g) => sum + (pool === primary ? g.topQualityCount : g.count), 0);
        const slots = Math.min(limit, total);

        if (pool.length >= slots) {
            const byPriority = [...pool].sort((a, b) =>
                b.topQuality - a.topQuality ||
                b.count - a.count ||
                compareEntry(a.entries[0], b.entries[0]));
            for (let i = 0; i < slots; i++) byPriority[i].quota = 1;
        } else {
            for (const g of pool) g.quota = 1;
            let remaining = slots - pool.length;
            while (remaining > 0) {
                let best = null;
                let bestDeficit = -Infinity;
                for (const g of pool) {
                    const cap = pool === primary ? g.topQualityCount : g.count;
                    if (g.quota >= cap) continue;
                    const deficit = (slots * cap) / total - g.quota;
                    if (
                        !best ||
                        deficit > bestDeficit + 1e-9 ||
                        (Math.abs(deficit - bestDeficit) <= 1e-9 && (
                            cap > (pool === primary ? best.topQualityCount : best.count) ||
                            (cap === (pool === primary ? best.topQualityCount : best.count) && compareEntry(g.entries[g.quota], best.entries[best.quota]) < 0)
                        ))
                    ) {
                        best = g;
                        bestDeficit = deficit;
                    }
                }
                if (!best) break;
                best.quota++;
                remaining--;
            }
        }

        const picked = active.flatMap(g => g.entries.slice(0, g.quota)).sort(compareEntry);
        const rest = active.flatMap(g => g.entries.slice(g.quota)).sort(compareEntry);
        return [...picked, ...rest].map(entry => entry.item);
    }

    function rankAll(groups) {
        const active = buildGroups(groups);
        if (!active.length) return [];
        return active.flatMap(g => g.entries).sort(compareEntry).map(entry => entry.item);
    }

    function mount(win, { input, popup, search, urls, labels, activeSport, submit, loadCards }) {
        const doc = win.document;
        const cards = new Map();
        const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
        let generation = 0;
        let timer;
        let active = -1;

        function load(sport) {
            if (typeof loadCards === "function") return loadCards(sport);
            if (!urls[sport]) return {};
            if (!cards.has(sport)) {
                cards.set(sport, win.fetch(urls[sport]).then(response => {
                    if (!response.ok) throw new Error("Card details unavailable");
                    return response.json();
                }).catch(() => {
                    cards.delete(sport);
                    return {};
                }));
            }
            return cards.get(sport);
        }

        function webURL(value) {
            try {
                const url = new URL(value);
                return ["https:", "http:"].includes(url.protocol) && !url.username && !url.password ? url.href : "";
            } catch (_) { return ""; }
        }

        function element(tag, className, text) {
            const node = doc.createElement(tag);
            node.className = className;
            if (text != null) node.textContent = text;
            return node;
        }

        function result(item, sport, details) {
            const href = webURL(details?.[0]);
            if (!href) return null;
            const { row } = item;
            const link = element("a", "search-preview-result");
            link.href = href;
            link.target = "_blank";
            link.rel = "noopener";
            const photo = element("span", "search-preview-photo", "No photo");
            photo.setAttribute("aria-hidden", "true");
            const src = webURL(details[1]);
            if (src) {
                const img = element("img", "");
                img.alt = "";
                img.loading = "lazy";
                img.addEventListener("load", () => photo.classList.add("has-photo"), { once: true });
                img.addEventListener("error", () => img.remove(), { once: true });
                img.src = src;
                photo.append(img);
            }
            const text = element("span", "search-preview-text");
            text.append(element("span", "search-preview-name", row.name));
            const meta = element("span", "search-preview-meta", row.store);
            const sports = root.ShredGlobalFilters?.sportsOf(item) || [item.sport];
            if (sports.length > 1 || item.sport !== sport)
                sports.forEach(id => meta.append(element("span", "search-preview-sport", labels[id] || id)));
            text.append(meta);
            const pricing = element("span", "search-preview-pricing");
            pricing.append(element("strong", "", money.format(Number(row.price))));
            if (Number(row.discount) > 0)
                pricing.append(element("span", "search-preview-discount", "↓ " + Math.floor(Number(row.discount)) + "%"));
            link.append(photo, text, pricing);
            link.addEventListener("click", () => win.setTimeout(close, 0));
            return link;
        }

        function ownsPopup() {
            return Boolean(activeSport() && input.value.trim().length >= 2);
        }

        function close() {
            win.clearTimeout(timer);
            generation++;
            active = -1;
            if (!popup.classList.contains("has-search-preview")) return;
            popup.hidden = true;
            popup.classList.remove("has-search-preview");
            popup.replaceChildren();
            input.setAttribute("aria-expanded", "false");
            input.removeAttribute("aria-activedescendant");
        }

        function schedule(event) {
            close();
            if (!ownsPopup()) return;
            popup.hidden = true;
            popup.replaceChildren();
            input.setAttribute("aria-expanded", "false");
            input.removeAttribute("aria-activedescendant");
            if (event?.isComposing) return;
            const query = input.value.trim();
            const sport = activeSport();
            const current = generation;
            const relevant = () => current === generation && activeSport() === sport &&
                input.value.trim() === query && doc.activeElement === input;
            timer = win.setTimeout(async () => {
                if (!relevant()) return;
                const groups = await search.matches(query);
                if (!relevant()) return;
                const all = rank(groups);
                const ranked = root.ShredGlobalFilters?.uniqueOffers(all) || all;
                const nodes = [];
                // Request only the sports represented by the next visible cards.
                // If a saved row has no card, use the next ranked result.
                for (let i = 0; i < ranked.length && nodes.length < 5 && relevant();) {
                    const batch = ranked.slice(i, i + 5 - nodes.length);
                    i += batch.length;
                    const details = await Promise.all(batch.map(item => load(item.sport)));
                    if (!relevant()) return;
                    batch.forEach((item, j) => {
                        const node = result(item, sport, details[j][item.row.id]);
                        if (node) nodes.push(node);
                    });
                }
                if (!nodes.length || !relevant()) return;
                const more = element("button", "search-preview-all", "See all " + ranked.length + " results");
                more.type = "button";
                more.addEventListener("click", () => { close(); submit(); });
                nodes.push(more);
                nodes.forEach((node, i) => {
                    node.id = "searchPreview" + i;
                    node.tabIndex = -1;
                    node.setAttribute("role", "option");
                    node.setAttribute("aria-selected", "false");
                    node.addEventListener("pointerdown", event => event.preventDefault());
                    node.addEventListener("mousedown", event => event.preventDefault());
                });
                popup.classList.add("has-search-preview");
                popup.replaceChildren(...nodes);
                popup.hidden = false;
                input.setAttribute("aria-expanded", "true");
            }, 250);
        }

        function keydown(event) {
            if (!ownsPopup() || event.isComposing) return false;
            if (event.key === "Escape") {
                close();
                return true;
            }
            const nodes = popup.classList.contains("has-search-preview") && !popup.hidden ?
                [...popup.children] : [];
            if (event.key === "Enter") {
                if (active >= 0 && nodes[active]) {
                    nodes[active].click();
                    return true;
                }
                close();
                return false;
            }
            if (!["ArrowDown", "ArrowUp"].includes(event.key)) return false;
            if (!nodes.length) {
                if (popup.hidden) schedule();
                return true;
            }
            active = active < 0 ? (event.key === "ArrowDown" ? 0 : nodes.length - 1) :
                (active + (event.key === "ArrowDown" ? 1 : -1) + nodes.length) % nodes.length;
            nodes.forEach((node, i) => node.setAttribute("aria-selected", String(i === active)));
            input.setAttribute("aria-activedescendant", nodes[active].id);
            nodes[active].scrollIntoView({ block: "nearest" });
            return true;
        }

        input.addEventListener("input", schedule);
        input.addEventListener("compositionend", schedule);
        input.addEventListener("focus", schedule);
        input.addEventListener("blur", close);
        popup.addEventListener("mousedown", event => event.preventDefault());
        doc.addEventListener("pointerdown", event => {
            if (event.target !== input && !popup.contains(event.target)) close();
        });
        win.addEventListener("pagehide", close);
        return { close, keydown, ownsPopup };
    }

    const api = { mount, rank, rankAll };
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.ShredInstantPreview = api;
})(typeof window === "undefined" ? globalThis : window);
