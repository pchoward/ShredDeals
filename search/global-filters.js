/*
 * ShredDeals 1.1 — Shared global search filtering, disjunctive facet counts,
 * contextual technical specs, sorting, grouping, and URL state codec.
 *
 * DOM-free so the exact same module runs in navigation/search.js and Node tests.
 */
(function (root, factory) {
    if (typeof module === "object" && module.exports) {
        module.exports = factory();
    } else {
        root.ShredGlobalFilters = factory();
    }
})(typeof self !== "undefined" ? self : this, function () {
    "use strict";

    const PART_LABELS = {
        Sneakers: "Shoes",
        Accessories: "Grip, Hardware & Tools",
    };

    const VALID_SORTS = new Set(["relevance", "discount", "price-asc", "price-desc", "newest"]);
    const VALID_SIGNALS = new Set(["lowest", "drop", "added"]);
    const SIGNAL_LABELS = {
        lowest: "All-time low",
        drop: "Just dropped",
        added: "New",
    };

    function partLabel(sport, part) {
        if (!part) return "";
        if (part === "Packs" && sport === "skate") return "Backpacks";
        return PART_LABELS[part] || part;
    }

    function categoryKey(sport, part) {
        return sport + ":" + part;
    }

    function parseCategoryKey(key) {
        const idx = String(key || "").indexOf(":");
        if (idx <= 0) return null;
        return { sport: key.slice(0, idx), part: key.slice(idx + 1) };
    }

    function emptyState() {
        return {
            sport: "all",
            categories: [],
            brands: [],
            stores: [],
            priceMin: null,
            priceMax: null,
            discountMin: null,
            signals: [],
            specs: {},
            sort: "relevance",
            group: false,
        };
    }

    function cloneState(s) {
        const src = s || emptyState();
        const specs = {};
        for (const [k, vals] of Object.entries(src.specs || {})) {
            if (Array.isArray(vals) && vals.length) specs[k] = vals.slice();
        }
        return {
            sport: src.sport || "all",
            categories: (src.categories || []).slice(),
            brands: (src.brands || []).slice(),
            stores: (src.stores || []).slice(),
            priceMin: Number.isFinite(src.priceMin) ? src.priceMin : null,
            priceMax: Number.isFinite(src.priceMax) ? src.priceMax : null,
            discountMin: Number.isFinite(src.discountMin) ? src.discountMin : null,
            signals: (src.signals || []).slice(),
            specs,
            sort: VALID_SORTS.has(src.sort) ? src.sort : "relevance",
            group: Boolean(src.group),
        };
    }

    function specMapOf(item) {
        if (item._specMap) return item._specMap;
        const map = new Map();
        const row = item.row || item;
        for (const raw of [row.values, row.sv]) {
            if (!raw) continue;
            for (const pair of String(raw).split("|")) {
                const eq = pair.indexOf("=");
                if (eq <= 0) continue;
                const param = pair.slice(0, eq);
                const val = pair.slice(eq + 1);
                if (!val) continue;
                let set = map.get(param);
                if (!set) {
                    set = new Set();
                    map.set(param, set);
                }
                set.add(val);
            }
        }
        item._specMap = map;
        return map;
    }

    function matches(item, state, skip = null) {
        const row = item.row || item;
        if (skip !== "sport" && state.sport && state.sport !== "all") {
            if (item.sport !== state.sport) return false;
        }
        if (skip !== "categories" && state.categories && state.categories.length) {
            const key = categoryKey(item.sport, row.part || "");
            if (!state.categories.includes(key)) return false;
        }
        if (skip !== "brands" && state.brands && state.brands.length) {
            if (!state.brands.includes(row.brand || "")) return false;
        }
        if (skip !== "stores" && state.stores && state.stores.length) {
            if (!state.stores.includes(row.store || "")) return false;
        }
        if (skip !== "price") {
            const price = Number(row.price);
            if (state.priceMin != null && (!Number.isFinite(price) || price < state.priceMin)) return false;
            if (state.priceMax != null && (!Number.isFinite(price) || price > state.priceMax)) return false;
        }
        if (skip !== "discount" && state.discountMin != null) {
            const disc = Number(row.discount);
            if (!Number.isFinite(disc) || disc < state.discountMin) return false;
        }
        if (skip !== "signals" && state.signals && state.signals.length) {
            const hasAny = state.signals.some(sig => row[sig] === "1" || row[sig] === 1 || row[sig] === true);
            if (!hasAny) return false;
        }
        if (state.specs) {
            for (const [param, wanted] of Object.entries(state.specs)) {
                if (!wanted || !wanted.length) continue;
                if (skip === "spec:" + param) continue;
                const map = specMapOf(item);
                const vals = map.get(param);
                if (!vals) return false;
                let ok = false;
                for (const w of wanted) {
                    if (vals.has(w)) { ok = true; break; }
                }
                if (!ok) return false;
            }
        }
        return true;
    }

    function filterItems(allItems, state) {
        return allItems.filter(item => matches(item, state));
    }

    function sortItems(items, sortKey) {
        const key = VALID_SORTS.has(sortKey) ? sortKey : "relevance";
        if (key === "relevance") return items.slice();
        const indexed = items.map((item, idx) => ({ item, idx }));
        indexed.sort((a, b) => {
            const ra = a.item.row || a.item;
            const rb = b.item.row || b.item;
            if (key === "discount") {
                const da = Number(ra.discount) || 0;
                const db = Number(rb.discount) || 0;
                if (db !== da) return db - da;
                const sa = Number(ra.score) || 0;
                const sb = Number(rb.score) || 0;
                if (sb !== sa) return sb - sa;
            } else if (key === "price-asc" || key === "price-desc") {
                const pa = Number(ra.price);
                const pb = Number(rb.price);
                const va = Number.isFinite(pa) && pa > 0;
                const vb = Number.isFinite(pb) && pb > 0;
                if (va !== vb) return va ? -1 : 1;
                if (va && pa !== pb) return key === "price-asc" ? pa - pb : pb - pa;
            } else if (key === "newest") {
                const aa = ra.added === "1" ? 1 : 0;
                const ab = rb.added === "1" ? 1 : 0;
                if (ab !== aa) return ab - aa;
                const fa = String(ra.first || "");
                const fb = String(rb.first || "");
                if (fb !== fa) return fb.localeCompare(fa);
                const da = ra.drop === "1" ? 1 : 0;
                const db = rb.drop === "1" ? 1 : 0;
                if (db !== da) return db - da;
            }
            return a.idx - b.idx;
        });
        return indexed.map(entry => entry.item);
    }

    // One store's offer listed under several sports carries the same ``dup``
    // ("mtb,bmx:<hash>", search_index._mark_shared) on each sport's row.
    function offerKey(item) {
        const row = item.row || item;
        return row.dup || item.sport + "#" + row.id;
    }

    // The sports an offer is listed under, in tab order.
    function sportsOf(item) {
        const dup = (item.row || item).dup;
        return dup ? dup.slice(0, dup.indexOf(":")).split(",") : [item.sport];
    }

    // Show each offer once, at its first copy's place. Of the copies present
    // the first sport in tab order stands for it, so MTB leads BMX. Filter
    // before this: each copy has its own sport's category and specs.
    function uniqueOffers(items) {
        const out = [];
        const place = new Map();
        for (const item of items) {
            const dup = (item.row || item).dup;
            if (dup && place.has(dup)) {
                const at = place.get(dup);
                const sports = sportsOf(item);
                if (sports.indexOf(item.sport) < sports.indexOf(out[at].sport)) out[at] = item;
                continue;
            }
            if (dup) place.set(dup, out.length);
            out.push(item);
        }
        return out;
    }

    function countOffers(items) {
        return new Set(items.map(offerKey)).size;
    }

    function groupItems(items, sortKey) {
        const grouped = [];
        const seen = new Map();
        for (const item of items) {
            const row = item.row || item;
            const gKey = row.group ? item.sport + ":" + row.group : "";
            if (!gKey) {
                grouped.push({ ...item, groupOffers: [item] });
                continue;
            }
            const existing = seen.get(gKey);
            if (!existing) {
                const entry = { ...item, groupOffers: [item] };
                seen.set(gKey, entry);
                grouped.push(entry);
            } else {
                existing.groupOffers.push(item);
                // Under price-asc or default tie, keep cheapest offer as primary card.
                if (sortKey === "price-asc") {
                    const pCur = Number((existing.row || existing).price) || Infinity;
                    const pNew = Number(row.price) || Infinity;
                    if (pNew < pCur) {
                        const offers = existing.groupOffers;
                        Object.assign(existing, item, { groupOffers: offers });
                    }
                }
            }
        }
        return grouped;
    }

    function resolveContextualScope(allItems, state) {
        // Explicit category selection narrows scope immediately.
        if (state.categories && state.categories.length) {
            const parsed = state.categories.map(parseCategoryKey).filter(Boolean);
            const sports = new Set(parsed.map(p => p.sport));
            if (sports.size === 1) {
                return { sport: [...sports][0], parts: [...new Set(parsed.map(p => p.part))] };
            }
            return null;
        }
        // Otherwise check if items in the active sport/search naturally belong to 1 sport + 1 category.
        const scoped = allItems.filter(item => matches(item, state, "specs"));
        if (!scoped.length) return null;
        const sports = new Set();
        const parts = new Set();
        for (const item of scoped) {
            sports.add(item.sport);
            if (sports.size > 1) return null;
            parts.add((item.row || item).part || "");
            if (parts.size > 1) return null;
        }
        const onlySport = [...sports][0];
        const onlyPart = [...parts][0];
        return onlySport && onlyPart ? { sport: onlySport, parts: [onlyPart] } : null;
    }

    function mergedFieldsForSport(meta) {
        if (!meta) return [];
        const out = [];
        const seen = new Set();
        for (const list of [meta.facets || [], meta.fields || []]) {
            for (const f of list) {
                if (!f || !f.param || seen.has(f.param)) continue;
                seen.add(f.param);
                out.push(f);
            }
        }
        return out;
    }

    function pruneStaleSpecs(allItems, state, sportMeta) {
        const scope = resolveContextualScope(allItems, state);
        if (!scope) {
            state.specs = {};
            return;
        }
        const fields = mergedFieldsForSport(sportMeta && sportMeta[scope.sport]);
        const allowed = new Set();
        for (const f of fields) {
            const cats = f.categories || [];
            if (!cats.length || scope.parts.some(p => cats.includes(p))) {
                allowed.add(f.param);
            }
        }
        for (const param of Object.keys(state.specs || {})) {
            if (!allowed.has(param)) delete state.specs[param];
        }
    }

    function computeFacets(allItems, state, sportMeta, sportLabels) {
        const labels = sportLabels || {};

        // 1. Sport counts (all filters except sport; drop incompatible category filter when computing sport alternatives)
        const sportCounts = new Map();
        for (const item of allItems) {
            if (!matches(item, { ...state, sport: "all", categories: [], specs: {} }, "sport")) continue;
            sportCounts.set(item.sport, (sportCounts.get(item.sport) || 0) + 1);
        }
        const sports = [...sportCounts.entries()]
            .map(([id, count]) => ({ id, label: labels[id] || id, count }))
            .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));

        // 2. Category counts (disjunctive on categories; sport-qualified when ambiguous)
        const catCounts = new Map();
        const labelSports = new Map();
        for (const item of allItems) {
            if (!matches(item, { ...state, specs: {} }, "categories")) continue;
            const part = (item.row || item).part || "";
            if (!part) continue;
            const key = categoryKey(item.sport, part);
            catCounts.set(key, (catCounts.get(key) || 0) + 1);
            const lbl = partLabel(item.sport, part);
            let sSet = labelSports.get(lbl);
            if (!sSet) { sSet = new Set(); labelSports.set(lbl, sSet); }
            sSet.add(item.sport);
        }
        for (const sel of state.categories || []) {
            if (!catCounts.has(sel)) {
                catCounts.set(sel, 0);
                const parsed = parseCategoryKey(sel);
                if (parsed) {
                    const lbl = partLabel(parsed.sport, parsed.part);
                    let sSet = labelSports.get(lbl);
                    if (!sSet) { sSet = new Set(); labelSports.set(lbl, sSet); }
                    sSet.add(parsed.sport);
                }
            }
        }
        const multiSportActive = state.sport === "all" && sports.length > 1;
        const categories = [...catCounts.entries()].map(([key, count]) => {
            const parsed = parseCategoryKey(key) || { sport: "", part: key };
            const base = partLabel(parsed.sport, parsed.part);
            const ambiguous = multiSportActive && (labelSports.get(base)?.size || 0) > 1;
            const sportName = labels[parsed.sport] || parsed.sport;
            return {
                key,
                sport: parsed.sport,
                part: parsed.part,
                baseLabel: base,
                label: ambiguous ? sportName + " · " + base : base,
                fullLabel: sportName + " · " + base,
                count,
            };
        }).sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));

        // 3. Brand counts (disjunctive)
        const brandCounts = new Map();
        for (const item of uniqueOffers(allItems.filter(item => matches(item, state, "brands")))) {
            const b = (item.row || item).brand || "";
            if (!b) continue;
            brandCounts.set(b, (brandCounts.get(b) || 0) + 1);
        }
        for (const sel of state.brands || []) {
            if (!brandCounts.has(sel)) brandCounts.set(sel, 0);
        }
        const brands = [...brandCounts.entries()]
            .map(([value, count]) => ({ value, count }))
            .sort((a, b) => b.count - a.count || a.value.localeCompare(b.value));

        // 4. Retailer counts (disjunctive)
        const storeCounts = new Map();
        for (const item of uniqueOffers(allItems.filter(item => matches(item, state, "stores")))) {
            const st = (item.row || item).store || "";
            if (!st) continue;
            storeCounts.set(st, (storeCounts.get(st) || 0) + 1);
        }
        for (const sel of state.stores || []) {
            if (!storeCounts.has(sel)) storeCounts.set(sel, 0);
        }
        const stores = [...storeCounts.entries()]
            .map(([value, count]) => ({ value, count }))
            .sort((a, b) => b.count - a.count || a.value.localeCompare(b.value));

        // 5. Deal signal counts (disjunctive)
        const signalCounts = { lowest: 0, drop: 0, added: 0 };
        for (const item of uniqueOffers(allItems.filter(item => matches(item, state, "signals")))) {
            const row = item.row || item;
            if (row.lowest === "1") signalCounts.lowest += 1;
            if (row.drop === "1") signalCounts.drop += 1;
            if (row.added === "1") signalCounts.added += 1;
        }
        const signals = ["lowest", "drop", "added"]
            .map(id => ({ id, label: SIGNAL_LABELS[id], count: signalCounts[id] }))
            .filter(entry => entry.count > 0 || (state.signals || []).includes(entry.id));

        // 6. Contextual technical facets (disjunctive per facet param)
        const scope = resolveContextualScope(allItems, state);
        const technical = [];
        if (scope && sportMeta && sportMeta[scope.sport]) {
            const fields = mergedFieldsForSport(sportMeta[scope.sport]);
            for (const field of fields) {
                const cats = field.categories || [];
                if (cats.length && !scope.parts.some(p => cats.includes(p))) continue;
                const param = field.param;
                const valCounts = new Map();
                for (const item of allItems) {
                    if (!matches(item, state, "spec:" + param)) continue;
                    const vals = specMapOf(item).get(param);
                    if (!vals) continue;
                    for (const v of vals) {
                        valCounts.set(v, (valCounts.get(v) || 0) + 1);
                    }
                }
                const selected = (state.specs && state.specs[param]) || [];
                for (const sel of selected) {
                    if (!valCounts.has(sel)) valCounts.set(sel, 0);
                }
                if (!valCounts.size) continue;
                const ordered = [];
                const seenVal = new Set();
                for (const entry of field.values || []) {
                    const v = typeof entry === "string" ? entry : entry.value;
                    if (valCounts.has(v)) {
                        ordered.push({ value: v, count: valCounts.get(v) });
                        seenVal.add(v);
                    }
                }
                for (const [v, count] of valCounts.entries()) {
                    if (!seenVal.has(v)) ordered.push({ value: v, count });
                }
                if (ordered.length) {
                    technical.push({
                        key: field.key,
                        param,
                        label: field.label || field.key,
                        sport: scope.sport,
                        values: ordered,
                    });
                }
            }
        }

        const total = countOffers(allItems.filter(item =>
            matches(item, { ...state, sport: "all", categories: [], specs: {} }, "sport")));

        return { total, sports, categories, brands, stores, signals, technical, contextualScope: scope };
    }

    function activeFilterCount(state) {
        let count = 0;
        if (state.sport && state.sport !== "all") count += 1;
        count += (state.categories || []).length;
        count += (state.brands || []).length;
        count += (state.stores || []).length;
        if (state.priceMin != null || state.priceMax != null) count += 1;
        if (state.discountMin != null) count += 1;
        count += (state.signals || []).length;
        for (const vals of Object.values(state.specs || {})) {
            count += (vals || []).length;
        }
        return count;
    }

    function activeChips(state, sportLabels, sportMeta) {
        const labels = sportLabels || {};
        const chips = [];
        if (state.sport && state.sport !== "all") {
            chips.push({ kind: "sport", value: state.sport, label: "Sport: " + (labels[state.sport] || state.sport) });
        }
        for (const key of state.categories || []) {
            const parsed = parseCategoryKey(key);
            const text = parsed
                ? (state.sport === "all" ? (labels[parsed.sport] || parsed.sport) + " · " : "") + partLabel(parsed.sport, parsed.part)
                : key;
            chips.push({ kind: "category", value: key, label: text });
        }
        for (const brand of state.brands || []) {
            chips.push({ kind: "brand", value: brand, label: "Brand: " + brand });
        }
        for (const store of state.stores || []) {
            chips.push({ kind: "store", value: store, label: "Store: " + store });
        }
        if (state.priceMin != null || state.priceMax != null) {
            const txt = state.priceMin != null && state.priceMax != null
                ? "$" + state.priceMin + "–$" + state.priceMax
                : state.priceMin != null ? "$" + state.priceMin + "+" : "Under $" + state.priceMax;
            chips.push({ kind: "price", value: "price", label: "Price: " + txt });
        }
        if (state.discountMin != null) {
            chips.push({ kind: "discount", value: String(state.discountMin), label: state.discountMin + "%+ off" });
        }
        for (const sig of state.signals || []) {
            chips.push({ kind: "signal", value: sig, label: SIGNAL_LABELS[sig] || sig });
        }
        // Build param -> label lookup from sportMeta
        const paramLabels = new Map();
        for (const meta of Object.values(sportMeta || {})) {
            for (const f of mergedFieldsForSport(meta)) {
                if (f.param && !paramLabels.has(f.param)) paramLabels.set(f.param, f.label || f.key);
            }
        }
        for (const [param, vals] of Object.entries(state.specs || {})) {
            const lbl = paramLabels.get(param) || param;
            for (const val of vals || []) {
                chips.push({ kind: "spec", param, value: val, label: lbl + ": " + val });
            }
        }
        return chips;
    }

    function decodeURL(searchParams) {
        const s = emptyState();
        const getNum = (k) => {
            const raw = searchParams.get(k);
            if (raw == null || raw === "") return null;
            const n = Number(raw);
            return Number.isFinite(n) && n >= 0 ? n : null;
        };
        const sport = (searchParams.get("gs_sport") || "").trim();
        if (sport && sport !== "all") s.sport = sport;
        s.categories = searchParams.getAll("gs_cat").filter(Boolean);
        s.brands = searchParams.getAll("gs_brand").filter(Boolean);
        s.stores = searchParams.getAll("gs_store").filter(Boolean);
        s.priceMin = getNum("gs_min");
        s.priceMax = getNum("gs_max");
        s.discountMin = getNum("gs_disc");
        s.signals = searchParams.getAll("gs_sig").filter(v => VALID_SIGNALS.has(v));
        const sort = searchParams.get("gs_sort");
        if (sort && VALID_SORTS.has(sort)) s.sort = sort;
        s.group = searchParams.get("gs_group") === "1";
        for (const [key, val] of searchParams.entries()) {
            if (!key.startsWith("gs_spec_") || !val) continue;
            const param = key.slice(8);
            if (!param) continue;
            if (!s.specs[param]) s.specs[param] = [];
            if (!s.specs[param].includes(val)) s.specs[param].push(val);
        }
        return s;
    }

    function clearURL(searchParams) {
        for (const key of Array.from(searchParams.keys())) {
            if (key.startsWith("gs_")) searchParams.delete(key);
        }
    }

    function encodeURL(searchParams, state) {
        clearURL(searchParams);
        if (!state) return;
        if (state.sport && state.sport !== "all") searchParams.set("gs_sport", state.sport);
        for (const c of state.categories || []) searchParams.append("gs_cat", c);
        for (const b of state.brands || []) searchParams.append("gs_brand", b);
        for (const st of state.stores || []) searchParams.append("gs_store", st);
        if (state.priceMin != null) searchParams.set("gs_min", String(state.priceMin));
        if (state.priceMax != null) searchParams.set("gs_max", String(state.priceMax));
        if (state.discountMin != null) searchParams.set("gs_disc", String(state.discountMin));
        for (const sig of state.signals || []) searchParams.append("gs_sig", sig);
        if (state.sort && state.sort !== "relevance" && VALID_SORTS.has(state.sort)) {
            searchParams.set("gs_sort", state.sort);
        }
        if (state.group) searchParams.set("gs_group", "1");
        for (const [param, vals] of Object.entries(state.specs || {})) {
            for (const v of vals || []) searchParams.append("gs_spec_" + param, v);
        }
    }

    return {
        PART_LABELS,
        VALID_SORTS,
        SIGNAL_LABELS,
        partLabel,
        categoryKey,
        parseCategoryKey,
        emptyState,
        cloneState,
        specMapOf,
        matches,
        filterItems,
        sortItems,
        offerKey,
        sportsOf,
        uniqueOffers,
        countOffers,
        groupItems,
        resolveContextualScope,
        pruneStaleSpecs,
        computeFacets,
        activeFilterCount,
        activeChips,
        decodeURL,
        encodeURL,
        clearURL,
    };
});
