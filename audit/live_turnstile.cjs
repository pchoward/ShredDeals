// Render the alerts Turnstile widget with the site's real key on each of our
// hostnames and print what Cloudflare answers (token, or the error code).
// Read-only: no form is submitted and the Worker is never called.
// Usage: node audit/live_turnstile.cjs <sitekey>
const { chromium } = require(process.env.PW || 'playwright');

const sitekey = process.argv[2];
const hosts = ['https://shreddeals.com', 'https://www.shreddeals.com', 'https://pchoward.github.io'];
const html = `<!doctype html><meta charset="utf-8"><body><div id="slot"></div>
<script>
window.result = null;
window.onload_ts = function () {
  turnstile.render('#slot', {
    sitekey: ${JSON.stringify(sitekey)},
    callback: function (t) { window.result = 'token (' + t.length + ' chars)'; },
    'error-callback': function (code) { window.result = 'error ' + code; return true; },
  });
};
</script>
<script src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=onload_ts" async defer></script>`;

(async () => {
  const browser = await chromium.launch();
  for (const host of hosts) {
    const page = await browser.newPage();
    await page.route(host + '/turnstile-check', route => route.fulfill({ contentType: 'text/html', body: html }));
    const failed = [];
    page.on('requestfailed', r => failed.push(r.url().slice(0, 90) + ' ' + (r.failure() || {}).errorText));
    await page.goto(host + '/turnstile-check');
    let result = null;
    for (let i = 0; i < 30 && !result; i++) {
      await page.waitForTimeout(1000);
      result = await page.evaluate(() => window.result);
    }
    console.log(`${host}: ${result || 'no answer in 30 s'}`);
    for (const f of failed.slice(0, 5)) console.log('   failed request: ' + f);
    await page.close();
  }
  await browser.close();
})();
