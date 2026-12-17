/* Search the published catalogs without changing the open page's vocabulary. */
(function (root) {
    "use strict";

    function create(fetch, urls, engine) {
        const catalogs = new Map();
        function load(sport) {
            if (!catalogs.has(sport)) {
                const pending = fetch(urls[sport]).then(response => {
                    if (!response.ok) throw new Error("Search index unavailable");
                    return response.json();
                }).then(data => {
                    const search = engine.createEngine();
                    search.configure(data.aliases, data.fields || []);
                    return {
                        search,
                        rows: data.rows,
                        fields: data.fields || [],
                        facets: data.facets || [],
                        index: search.createIndex(data.rows.map(search.docFromRow)),
                    };
                }).catch(() => {
                    catalogs.delete(sport);
                    return null;
                });
                catalogs.set(sport, pending);
            }
            return catalogs.get(sport);
        }

        async function matches(query, exclude) {
            const sports = Object.keys(urls).filter(sport => sport !== exclude);
            return Promise.all(sports.map(async sport => {
                const catalog = await load(sport);
                if (!catalog) return { sport, matches: [], fields: [], facets: [], available: false };
                if (catalog.query === query) return catalog.result;
                const { search, rows, index } = catalog;
                const { filters, remainingText, preferText } = search.parseQuery(query);
                const hits = remainingText ? search.search(index, remainingText) : null;
                const preferred = preferText ? search.preferred(index, preferText) : null;
                // Compact rows carry native truck keys, not the individual offers.
                const { truckNatives, ...specs } = filters;
                const found = rows.filter(row =>
                    (!hits || hits.has(row.id)) &&
                    (!filters.parts || filters.parts.includes(row.part)) &&
                    (!filters.stores || filters.stores.includes(row.store)) &&
                    (!truckNatives || truckNatives.some(key => (row.truckNatives || "").split(" ").includes(key))) &&
                    (filters.priceMin == null || +row.price >= filters.priceMin) &&
                    (filters.priceMax == null || +row.price <= filters.priceMax) &&
                    (filters.discountMin == null || +row.discount >= filters.discountMin) &&
                    search.rowAllows(specs, row)
                ).map(row => {
                    const rel = hits ? (hits.get(row.id) ?? 1) : 1;
                    const quality = !hits ? 2 : (rel >= 2000 ? 2 : (rel >= 1000 ? 1 : 0));
                    const rawRelevance = !hits ? 1 : Math.max(0.01, rel - quality * 1000);
                    return { row, sport, relevance: rel, quality, rawRelevance, preferred: preferred?.has(row.id) || false };
                });
                const narrow = found.filter(item => item.preferred);
                catalog.query = query;
                catalog.result = {
                    sport,
                    matches: narrow.length ? narrow : found,
                    fields: catalog.fields,
                    facets: catalog.facets,
                    available: true,
                };
                return catalog.result;
            }));
        }

        return { matches };
    }

    function paintCounts(node, groups, query, openSport, localCount, labels, baseURL) {
        const found = groups.filter(group => group.matches.length);
        node.replaceChildren();
        node.hidden = !found.length;
        if (!found.length) return;
        const empty = openSport !== "top" && localCount === 0;
        node.classList.toggle("search-other-empty", empty);
        node.append(empty ? "No matches in " + labels[openSport] + ". Found " :
            (openSport === "top" ? "Found: " : "Also found: "));
        found.forEach(({ sport, matches }, i) => {
            if (i) node.append(" · ");
            const link = node.ownerDocument.createElement("a");
            const url = new URL(baseURL);
            url.search = new URLSearchParams({ sport, q: query });
            url.hash = "";
            link.href = url.href;
            link.target = "_top";
            link.textContent = matches.length + " in " + labels[sport];
            node.append(link);
        });
        if (empty) node.append(" →");
    }

    const api = { create, paintCounts };
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.ShredCrossSport = api;
})(typeof window === "undefined" ? globalThis : window);
