/* Report settled misses without adding UI, cookies, or persistent state. */
(function (root, mount) {
    if (typeof module === "object" && module.exports) module.exports = mount;
    else root.mountSearchMisses = mount;
})(typeof window === "undefined" ? globalThis : window, function (win, input, options) {
    const { apiBase, sport, isMiss } = options;
    if (!apiBase || !input) return;
    // The shell keeps this set when navigating between its catalog frames.
    let visit = win;
    try {
        if (win.parent.location.origin === win.location.origin) visit = win.parent;
    } catch (_) { /* A standalone or cross-origin catalog has its own visit. */ }
    const sent = visit.shredSearchMisses ||= new Set();
    let edited = false;
    let timer;
    function schedule(delay) {
        win.clearTimeout(timer);
        const query = input.value.trim();
        const key = query.toLowerCase().replace(/\s+/g, " ");
        if (!edited || query.length < 2 || sent.has(key)) return;
        timer = win.setTimeout(() => {
            if (input.value.trim() !== query || sent.has(key) || !isMiss(query)) return;
            sent.add(key);
            win.fetch(apiBase.replace(/\/+$/, "") + "/v1/search-miss", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ sport, query }),
                keepalive: true,
                credentials: "omit"
            }).catch(() => {});
        }, delay);
    }
    input.addEventListener("input", event => {
        edited = true;
        if (event.isComposing) win.clearTimeout(timer);
        else schedule(1500);
    });
    input.addEventListener("compositionend", () => schedule(1500));
    input.addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.isComposing) schedule(0);
    });
    win.addEventListener("pagehide", () => win.clearTimeout(timer));
});
