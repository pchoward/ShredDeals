// Four-sport acceptance coverage, reusing the topbar preview server/Playwright.
// node ci/audit_sports.cjs PREVIEW_DIR OUTPUT_DIR
const {serve,catalogSports} = require('./check_topbar.cjs');
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const [site, output] = process.argv.slice(2);
const results = [];
async function check(sport,width,name,fn) {
    try { const detail=await fn(); results.push({sport,width,name,status:'pass',detail}); }
    catch(error) { results.push({sport,width,name,status:'fail',detail:error.message}); }
    console.log(sport,width,name,results[results.length-1].status,results[results.length-1].detail||'');
    fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(results,null,2)+'\n');
}
const rows = frame => frame.evaluate(() => [...document.querySelectorAll('.deal-row:not(.filtered-out)')].map(n=>({...n.dataset,price:String(rowPrice(n)),discount:String(rowDiscount(n))})));
async function control(frame,id,value) {
    const isSelect=await frame.evaluate(({id,value})=>{
        const node=document.getElementById(id);
        node.value=value;
        const isSelect=node.tagName==='SELECT';
        node.dispatchEvent(new Event(isSelect?'change':'input',{bubbles:true}));
        return isSelect;
    },{id,value});
    if(!isSelect) await frame.waitForFunction(({id,value})=>state[id]===(value===''?null:Number(value)),{id,value});
}
async function technical(frame,key,value,mobile) {
    if(mobile && !await frame.locator('#filterDrawer').evaluate(n=>n.classList.contains('is-open'))) await frame.locator('#filtersOpen').click();
    const section=frame.locator(`[data-technical-field="${key}"] .section-toggle`);
    if(await section.getAttribute('aria-expanded')!=='true') await section.click();

    await frame.locator(`#contextSpecs .tech-chip[data-tech-key="${key}"]`).filter({has:frame.locator('span.spec-label',{hasText:new RegExp('^'+value.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'$')})}).click();
    await frame.waitForTimeout(180);
    if(mobile) await frame.locator('#filtersClose').click();
}
async function main(){
 fs.mkdirSync(output,{recursive:true});const {server,base}=await serve(site);
 const browser=await chromium.launch({headless:true,...(process.env.BROWSER_BINARY?{executablePath:process.env.BROWSER_BINARY}:{}),args:['--no-sandbox','--disable-dev-shm-usage']});
 try{
  for(const width of (process.env.AUDIT_WIDTHS === 'fixtures' ? [] : (process.env.AUDIT_WIDTHS||'1440,1024,768,430,390').split(',').map(Number))) for(const sport of catalogSports(site,['skate','bmx','ski','mtb'])){
    const mobile=width<=800;
    const errors=[];
    let page,frame;
    // A failed assertion can leave URL, drawer, or watch state behind. Give
    // each scenario a fresh document and storage, including after failures.
    const scenario=(name,fn)=>check(sport,width,name,async()=>{
     page=await browser.newPage({viewport:{width,height:mobile?900:1000},isMobile:mobile,hasTouch:mobile});
     page.setDefaultTimeout(5000);
     page.on('pageerror',e=>errors.push(e.stack || String(e)));
     try{
      await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
      await page.goto(base+'/?sport='+sport,{waitUntil:'domcontentloaded'});
      await page.waitForFunction(()=>{
       const catalog=document.getElementById('skateFrame')?.contentDocument;
       return catalog?.shredCatalogReady && document.getElementById('categoryToggle')?.disabled===false;
      },undefined,{timeout:30000});
      frame=await(await page.waitForSelector('#skateFrame')).contentFrame();
      return await fn();
     }finally{
      await page.close();
     }
    });
    await scenario('Layout and active sport',async()=>{
     if(width===1440||width===390) await page.screenshot({path:path.join(output,`${sport}-${width===1440?'desktop':'mobile'}.png`),animations:'disabled'});
     assert.equal(await page.locator('#sport-'+sport).getAttribute('aria-selected'),'true');
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
     assert(await frame.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
     assert.equal(await frame.locator('.topnav').isVisible(),false);
     if(sport==='skate'&&width===1440){
      for(const [targetWidth,expectedColumns] of [[1280,5],[1440,6],[1600,7],[1920,8]]){
       await page.setViewportSize({width:targetWidth,height:1000});
       await frame.waitForFunction(expected=>innerWidth===expected,targetWidth);
       const desktop=await frame.evaluate(()=>{
        const bounds=selector=>document.querySelector(selector).getBoundingClientRect();
        const deals=bounds('#stickyBar .tool-deals'), sort=bounds('#stickyBar .sort-field');
        const mediaEl=document.querySelector('#cardGrid .deal-card:not(.filtered-out) .media');
        const cardEl=document.querySelector('#cardGrid .deal-card:not(.filtered-out)');
        const media=mediaEl.getBoundingClientRect();
        const card=cardEl.getBoundingClientRect();
        const ratio=media.width/media.height;
        const metaEl=cardEl.querySelector('.card-meta');
        const storeEl=cardEl.querySelector('.store-mark');
        return {
         columns:getComputedStyle(document.getElementById('cardGrid')).gridTemplateColumns.split(' ').length,
         cardWideEnough:card.width>=180,
         toolbarAligned:sort.top>=deals.top-4&&sort.bottom<=deals.bottom+4,
         sidebarAligned:Math.abs(bounds('.rail').top-bounds('.board').top)<=1,
         imageFits:media.left>=card.left&&media.right<=card.right,
         photoRatioOk:Math.abs(ratio-(4/3))<0.05,
         photoLightBg:getComputedStyle(mediaEl).backgroundColor!=='rgba(0, 0, 0, 0)',
         metaNoClip:getComputedStyle(metaEl).textOverflow!=='ellipsis'&&metaEl.scrollWidth<=metaEl.clientWidth+1,
         storeNoClip:getComputedStyle(storeEl).textOverflow!=='ellipsis'&&storeEl.scrollWidth<=storeEl.clientWidth+1,
        };
       });
       assert.deepEqual(desktop,{
        columns:expectedColumns,
        cardWideEnough:true,
        toolbarAligned:true,
        sidebarAligned:true,
        imageFits:true,
        photoRatioOk:true,
        photoLightBg:true,
        metaNoClip:true,
        storeNoClip:true,
       });
      }
      await page.setViewportSize({width,height:1000});
      await frame.waitForFunction(expected=>innerWidth===expected,width);
     }
     if(sport==='skate'&&width===390){
      const phoneColumns=await frame.evaluate(()=>getComputedStyle(document.getElementById('cardGrid')).gridTemplateColumns.split(' ').length);
      assert.equal(phoneColumns,2,'phones keep two card columns at 390px');
     }
     const stores=await frame.evaluate(()=>({
      options:[...document.querySelectorAll('#storeSelect option')].map(n=>n.value).sort(),
      strip:[...document.querySelectorAll('#storeFilters button[data-store]')].map(n=>n.dataset.store).sort(),
      sidebar:[...document.querySelectorAll('#storeList button[data-store]')].map(n=>n.dataset.store).sort(),
      inlineTops:[...document.querySelectorAll('#storeFilters .quick-row > button[data-store]')].filter(n=>n.getClientRects().length).map(n=>Math.round(n.getBoundingClientRect().top)),
      moreVisible:!document.getElementById('moreStores')?.hidden,
      moreText:document.querySelector('#moreStores .more-toggle')?.textContent?.trim()||'',
      moreCount:[...document.querySelectorAll('#moreStoresList button[data-store]')].filter(n=>!n.hidden).length,
      prefix:document.getElementById('changePrefix')?.textContent?.trim()||'',
      scan:document.querySelector('#stickyBar .scan-wrap')?.textContent?.trim()||'',
     }));
     // Every eligible store stays reachable in the strip (inline or +N more) and fully visible in the sidebar.
     assert.deepEqual(stores.strip.filter(store=>stores.options.includes(store)),stores.options,'eligible stores remain in the store strip');
     assert.deepEqual(stores.sidebar.filter(store=>stores.options.includes(store)),stores.options,'sidebar store list stays complete');
     assert.equal(stores.prefix,'Since last update');
     assert.match(stores.scan,/^Updated /);
     if(width>=1280){
      assert(stores.inlineTops.length>0&&stores.inlineTops.every(t=>Math.abs(t-stores.inlineTops[0])<=2),'desktop store strip stays on one row');
      if(stores.moreVisible){
       assert.equal(stores.moreText,'+'+stores.moreCount+' more');
       await frame.locator('#moreStores .more-toggle').click();
       await frame.locator('#moreStoresList').waitFor({state:'visible'});
       await page.keyboard.press('Escape');
       await frame.locator('#moreStoresList').waitFor({state:'hidden'});
      }
     }
     const buttons=await page.locator('.catalog-sections button').evaluateAll(ns=>ns.map(n=>{const r=n.getBoundingClientRect();return {x:r.left,right:r.right,y:r.top,bottom:r.bottom}}));
     assert(buttons.every(r=>r.x>=0&&r.right<=width+1));
     assert(buttons.every((r,i)=>buttons.slice(i+1).every(b=>r.right<=b.x+1||r.bottom<=b.y+1||b.right<=r.x+1||b.bottom<=r.y+1)));
     return {rows:(await rows(frame)).length};
    });
    await scenario('Capabilities are honest',async()=>{
     const supported=sport==='skate';
     assert.equal(await page.locator('[data-catalog-control="navAlerts"]').isDisabled(),!supported);
     const alerts=await frame.locator('.card-alert:visible').count();assert.equal(alerts>0,supported);
     assert(await frame.locator('.star:visible').count()>0,'local Watch remains usable');
    });
    const category={skate:'Decks',bmx:'Frames & Forks',ski:'Skis',snowboard:'Snowboards',mtb:'Suspension'}[sport];
    await scenario('Category, store, brand, search, sort and ranges',async()=>{
     await control(frame,'partSelect',category);
     const baseRows=await rows(frame);assert(baseRows.length>0);assert(baseRows.every(r=>r.part===category));
     if(sport==='skate'){
      await page.waitForFunction(n=>Number(document.getElementById('categoryCount').textContent)===n,baseRows.length);
      const stores=await frame.locator('#storeFilters button[data-store]').evaluateAll(nodes=>Object.fromEntries(nodes.map(node=>[node.dataset.store,Number(node.dataset.count)])));
      const observed=Object.create(null);
      for(const row of baseRows)observed[row.store]=(observed[row.store]||0)+1;
      for(const [store,count] of Object.entries(observed))assert.equal(stores[store],count,store+' deck count');
      await frame.locator('#sortSelect').selectOption('discount');
      // Sold-out listings sort after everything that can be bought (page.js
      // compareSort), so check each group's order and that sold-out comes last.
      const sorted=(await rows(frame)).filter(row=>row.discount!=='null');
      const soldAt=sorted.findIndex(row=>row.soldout==='1');
      if(soldAt>=0)assert(sorted.slice(soldAt).every(row=>row.soldout==='1'),'sold-out listings come after buyable ones');
      for(const group of [sorted.filter(row=>row.soldout!=='1'),sorted.filter(row=>row.soldout==='1')]){
       const discounts=group.map(row=>Number(row.discount));
       assert.deepEqual(discounts,[...discounts].sort((a,b)=>b-a));
      }
     }
     const sample=baseRows[0];
     await control(frame,'storeSelect',sample.store);await control(frame,'brandSelect',sample.brand);
     await page.locator('#shellSearch').fill(sample.brand);
     // The shell forwards search to the iframe, which filters on a debounce.
     // Its URL update is sent back only after the results have been rendered.
     await page.waitForURL(url=>url.searchParams.get('q')===sample.brand,{timeout:30000});
     const live=await rows(frame);assert(live.length>0);assert(live.every(r=>r.part===category&&r.store===sample.store&&r.brand.toLowerCase()===sample.brand.toLowerCase()));
     await frame.locator('#sortSelect').selectOption('price');
     const prices=(await rows(frame)).map(r=>Number(r.price));assert.deepEqual(prices,[...prices].sort((a,b)=>a-b));
     await control(frame,'priceMax','1');await frame.locator('#emptyState').waitFor({state:'visible'});assert.equal((await rows(frame)).length,0);
     await frame.evaluate(()=>clearFilters());
     await control(frame,'partSelect',category);await control(frame,'discountMin','99');
     assert((await rows(frame)).every(r=>Number(r.discount)>=99));
    });
    if(sport==='skate') await scenario('Deck width plus independent brand/store choices',async()=>{
     await control(frame,'partSelect',category);
     if(mobile)await frame.locator('#filtersOpen').click();
     const chip=frame.locator('#sizeFilters .width-chip[data-buckets*="8.5-8.75"]').first();
     await chip.click();if(mobile)await frame.locator('#filtersClose').click();
     let live=await rows(frame);assert(live.length>0);assert(live.every(r=>r.part==='Decks'&&Number(r.size)>=8.5&&Number(r.size)<8.75));
     const sample=live[0];await control(frame,'storeSelect',sample.store);await control(frame,'brandSelect',sample.brand);
     live=await rows(frame);assert(live.length>0);assert(live.every(r=>r.store===sample.store&&r.brand===sample.brand&&Number(r.size)>=8.5&&Number(r.size)<8.75));
    });
    if(sport!=='skate') await scenario('Technical combinations and variant price oracle',async()=>{
     await control(frame,'partSelect',category);
     const config=await frame.evaluate(()=>{const live=document.shredCatalogReady?.technicalCatalog?.();if(live)return live;const n=document.getElementById('technicalCatalog');return n&&n.textContent.trim()?JSON.parse(n.textContent):null;});
     const preferred={bmx:['wheel_size','22'],ski:['length','170–179 cm'],snowboard:['board_size',config.fields.find(f=>f.key==='board_size')?.values[0]],mtb:['wheel_size','29']}[sport];
     const field=config.fields.find(f=>f.key===preferred[0]);if(sport==='snowboard'&&!field)return 'No board size offers in saved catalog';
     assert(field&&field.values.includes(preferred[1]));
     await technical(frame,field.key,preferred[1],mobile);
     let selection=await frame.evaluate(()=>SportSpecFilters.capture());
     const original=await frame.evaluate(()=>[...document.querySelectorAll('.deal-row')].filter(r=>r.dataset.part===document.getElementById('partSelect').value&&r.dataset.removed!=='1').map(r=>({...r.dataset})));
     function oracle(picked){
      const main=config.fields.find(f=>f.key==='kind'&&f.categories?.includes(category))?.main;
      const selected=main&&!picked.kind?{...picked,kind:main}:picked;
      return original.flatMap(row=>{
      const item=config.items[row.url];const fields=config.fields.filter(f=>selected[f.key]&&(!f.categories?.length||f.categories.includes(row.part)));
      const offers=(item?.offers||[]).filter(o=>o.available!==false&&fields.every(f=>(o.specs?.[f.key]||[]).some(v=>(Array.isArray(selected[f.key])?selected[f.key]:[selected[f.key]]).includes(v))));
      if(!offers.length)return [];const best=offers.reduce((a,b)=>Number(a.price)<=Number(b.price)?a:b);return [{id:row.id,price:Number(best.price)}];});}
     let expected=oracle(selection);let actual=await rows(frame);assert.deepEqual(actual.map(r=>r.id).sort(),expected.map(r=>r.id).sort());
     for(const row of actual)assert.equal(Number(row.price),expected.find(x=>x.id===row.id).price);
     const brand=sport==='ski'?'Armada':(actual[0]?.brand||'all');
     if(brand!=='all'){
      await control(frame,'brandSelect',brand);
      const ids=new Set(original.filter(r=>r.brand.toLowerCase()===brand.toLowerCase()).map(r=>r.id));
      assert.deepEqual((await rows(frame)).map(r=>r.id).sort(),expected.filter(r=>ids.has(r.id)).map(r=>r.id).sort());
      await control(frame,'brandSelect','all');
     }
     // Native controls debounce URL writes; a sport menu can also load another
     // catalog in the background. Wait for committed state, not a fixed delay.
     await page.waitForFunction(()=>{
      const child=document.getElementById('skateFrame').contentWindow;
      if(typeof child.encodeState!=='function')return false;
      const actual=new URL(location.href).searchParams;actual.delete('sport');
      return actual.toString()===child.encodeState(child.captureState());
     });
     const savedTechnicalURL=page.url();
     const nextSport=sport==='ski'?'bmx':'ski';
     await page.locator('#sport-'+nextSport).click();
     await page.waitForURL(url=>url.searchParams.get('sport')===nextSport);
     for(const f of config.fields)assert.equal(new URL(page.url()).searchParams.has(f.param),false,'technical parameters must not leak between sports');
     await page.goBack();await page.waitForURL(savedTechnicalURL);
     frame=await(await page.waitForSelector('#skateFrame')).contentFrame();
     await frame.waitForFunction(expected=>typeof SportSpecFilters!=='undefined'&&JSON.stringify(SportSpecFilters.capture())===JSON.stringify(expected),selection);
     assert.equal(page.url(),savedTechnicalURL);assert.deepEqual(await frame.evaluate(()=>SportSpecFilters.capture()),selection);
     const chips=await frame.locator('#activeChips').textContent();assert(chips.includes(preferred[1]),'technical choice must appear in removable active filters');
     // A second scoped field combines with AND on one offer. Counts are live
     // (as on Skate), so options and fields with no match under the first pick
     // are hidden: pick a value that is still offered.
     const second=await frame.evaluate(first=>{
      for(const section of document.querySelectorAll('[data-technical-field]')){
       const key=section.dataset.technicalField;
       if(key===first||section.hidden||section.style.display==='none')continue;
       const chip=[...section.querySelectorAll('.tech-chip')].find(c=>c.dataset.value&&c.dataset.value!=='all'&&!c.hidden&&Number(c.dataset.count)>0);
       if(chip)return {key,value:chip.dataset.value};
      }
      return null;
     },field.key);
     if(second){await technical(frame,second.key,second.value,mobile);selection=await frame.evaluate(()=>SportSpecFilters.capture());expected=oracle(selection);actual=await rows(frame);assert.deepEqual(actual.map(r=>r.id).sort(),expected.map(r=>r.id).sort());}
     await frame.evaluate(()=>clearFilters());assert.deepEqual(await frame.evaluate(()=>SportSpecFilters.capture()),{});
    });
    if((sport==='mtb'||sport==='bmx')&&(width===1440||width===390)){
     await scenario('Tools & Care opens from the category menu',async()=>{
      await page.locator('#categoryToggle').click();
      await page.locator('#categoryChoices [data-part="Tools & Care"]').click();
      await page.waitForURL(url=>url.searchParams.get('type')==='tools-care'&&url.searchParams.get('sport')===sport);
      await frame.waitForFunction(()=>document.getElementById('partSelect')?.value==='Tools & Care');
      const shown=await rows(frame);
      assert(shown.length>0&&shown.every(row=>row.part==='Tools & Care'));
     });
     await scenario('Parts heading displays type chips',async()=>{
      const slug=sport==='mtb'?'suspension':'brakes';
      await page.goto(base+'/?sport='+sport+'&type='+slug);
      frame=await(await page.waitForSelector('#skateFrame')).contentFrame();
      await frame.locator('#kindChips').waitFor({state:'visible'});
      await page.screenshot({path:path.join(output,`${sport}-${slug}-${width===390?'mobile':'desktop'}.png`)});
     });
    }
    await scenario('Quick View, retailer-first links, chart and Watch',async()=>{
     const cards=frame.locator('#cardGrid .deal-card:not(.filtered-out):not(.grouped-hide)');
     const card=cards.first();
     if(sport==='skate'&&width===390){
      // Preview banners aren't part of the live 560px content viewport.
      for(const document of [page,frame])await document.addStyleTag({content:'#previewBanner{display:none!important}'});
      await page.setViewportSize({width:375,height:560});
      await frame.waitForFunction(()=>innerWidth===375);
      for(const part of ['Decks','Completes']){
       await control(frame,'partSelect',part);
       for(let i=0;i<2;i++){
        const product=cards.nth(i);
        assert.equal(await product.getAttribute('data-part'),part);
        const price=await product.locator('.now-price').boundingBox();
        assert(price&&price.y>=0&&price.y+price.height<=560,part+' prices fit in the short mobile viewport: '+JSON.stringify(price));
        const labelFit=await product.locator('.card-quick').evaluate(button=>{
         const label=document.createRange();label.selectNodeContents(button);
         return {lines:label.getClientRects().length,text:label.getBoundingClientRect().width,space:button.clientWidth};
        });
        assert(labelFit.lines===1&&labelFit.text<=labelFit.space,
         part+' Quick View must fit on one line: '+JSON.stringify(labelFit));
       }
      }
      await control(frame,'partSelect','Decks');
      await page.setViewportSize({width,height:900});
      await frame.waitForFunction(expected=>innerWidth===expected,width);
     }
     if(width<=640){
      const layout=await card.evaluate(node=>{
       const rect=selector=>node.querySelector(selector)?.getBoundingClientRect();
       const photo=rect('.card-photo'),quick=rect('.card-quick'),store=rect('.store-mark');
       const alert=rect('.card-alert'),star=rect('.star');
       const labels=[...node.querySelectorAll('.card-alert,.card-quick')].filter(button=>button.getClientRects().length).map(button=>{
        const text=document.createRange();text.selectNodeContents(button);
        return {lines:text.getClientRects().length, fits:text.getBoundingClientRect().width<=button.clientWidth};
       });
       const now=rect('.now-price'), offer=rect('.card-offer');
       return {labels,priceTogether:now.top<offer.bottom&&offer.top<now.bottom,
        photoBottom:photo.bottom,quickTop:quick.top,quickHeight:quick.height,
        storeBottom:store.bottom, quickLeft:quick.left, alertRight:alert?.right || 0,
        alertTop:alert?.height?alert.top:quick.top, starTop:star.top, starRight:star.right};
      });
      assert(layout.labels.every(label=>label.lines===1&&label.fits),'action labels fit on a single line');
      assert(layout.priceTogether,'current price and discount share the same row');
      assert(layout.quickTop>=layout.photoBottom&&layout.quickHeight>=36);
      assert(layout.quickTop>=layout.storeBottom,'Quick View does not cover the retailer');
      assert(layout.alertTop===layout.quickTop&&layout.starTop===layout.quickTop);
      assert(Math.max(layout.alertRight,layout.starRight)<=layout.quickLeft);
     }
     assert.equal(await frame.locator('#searchInput').getAttribute('aria-expanded'),'false');
     await card.hover();const dataset=await card.evaluate(n=>({...n.dataset}));
     if(width>640){
      const desktopQuick=await card.evaluate(node=>{
       const q=node.querySelector('.card-quick'), s=node.querySelector('.store-mark');
       const qr=q.getBoundingClientRect(), sr=s.getBoundingClientRect();
       return {opacity:getComputedStyle(q).opacity, overlapsStore:!(qr.right<=sr.left||qr.left>=sr.right||qr.bottom<=sr.top||qr.top>=sr.bottom)};
      });
      assert.equal(desktopQuick.opacity,'1','Quick view button shows on desktop card hover');
      assert.equal(desktopQuick.overlapsStore,false,'desktop Quick view button does not overlap store label');
     }
     const current=await card.locator('.now-price').textContent();
     assert.equal(Number(current.replace(/[^0-9.]/g,'')),Number(dataset.price));
     if(sport==='skate'&&Number(dataset.original)>0){
      const label=await card.locator('.card-offer .card-off').textContent();
      const markdown=100*(Number(dataset.original)-Number(dataset.price))/Number(dataset.original);
      assert(Math.abs(Number(label.match(/[-\d]+(?=%)/)?.[0])-markdown)<=0.51,'displayed discount matches the list and sale prices');
     }
     const expectedHref=await frame.evaluate(id=>{
      const item=(typeof catalog==='function'&&(catalog().items||{})[id])||{};
      return item.link||item.url||'';
     },dataset.id)||dataset.url;
     assert.equal(new URL(expectedHref).origin+new URL(expectedHref).pathname,new URL(dataset.url).origin+new URL(dataset.url).pathname);
     const link=card.locator('.card-store-link');assert.equal(await link.getAttribute('href'),expectedHref);assert.equal(await link.getAttribute('target'),'_blank');
     await card.locator('.card-quick').click();await frame.waitForSelector('#quickView:not([hidden])');
     assert((await frame.locator('#quickView').textContent()).includes(dataset.name));
     assert((await frame.locator('#quickView .quick-price').textContent()).includes(Number(dataset.price).toFixed(2)));
     if(width>640){
      const clear=await frame.locator('#quickView').evaluate(p=>{
       const t=p.querySelector('.quick-title').getBoundingClientRect();
       const c=p.querySelector('.quick-close').getBoundingClientRect();
       return c.left>=t.right-1;
      });
      assert(clear,'Quick view close button stays clear of product title');
     }
     const links=await frame.locator('#quickView a').evaluateAll(ns=>ns.filter(n=>n.href.startsWith('http')).map(n=>({href:n.href,target:n.target})));
     assert(links.some(l=>l.href===expectedHref&&l.target==='_blank'));
     assert(await frame.locator('#quickView .history-chart').count()>0||/No tracked|one tracked/i.test(await frame.locator('#quickView').textContent()));
     await page.goBack();await frame.waitForSelector('#quickView[hidden]',{state:'attached'});
     if(width>640){
      await card.locator('.card-quick').focus();
      assert.equal(await card.locator('.card-quick').evaluate(n=>getComputedStyle(n).opacity),'1','Quick view button shows on keyboard focus');
     }
     await card.locator('.star').click();assert.equal(await card.locator('.star').getAttribute('aria-pressed'),'true');await card.locator('.star').click();
     if(sport==='skate'&&width<=640){
      const alerts=frame.locator('#alertsRoot');
      await card.locator('.card-alert').press('Enter');
      await alerts.waitFor();
      await alerts.locator('.alerts-close').click();
     }
     assert.equal(page.context().pages().length,1,'card actions do not open the retailer page');
    });
    await scenario('Grouping, layout, empty deal types and drawer',async()=>{
     assert.equal(await frame.locator('#cardPool .deal-card').count(),0);
     assert(await frame.evaluate(()=>lazyCardMarkup.size>0),'the catalog has unparsed cards');
     assert.equal(await frame.locator('#mainTable tbody td').count(),0);

     if(width<=640)await frame.locator('#filtersOpen').click();
     await frame.locator('#groupToggle').click();assert.equal(await frame.locator('#groupToggle').getAttribute('aria-pressed'),'true');await frame.locator('#groupToggle').click();
     if(mobile){if(width>640)await frame.locator('#filtersOpen').click();assert(await frame.locator('#filterDrawer').evaluate(n=>n.classList.contains('is-open')));await frame.waitForTimeout(300);
      const drawer=await frame.locator('#filterDrawer').evaluate(n=>{const r=n.getBoundingClientRect();return {left:r.left,right:r.right,width:innerWidth,small:[...n.querySelectorAll('button')].filter(b=>b.getClientRects().length&&b.getBoundingClientRect().height<24).map(b=>b.getAttribute('aria-label')||b.textContent.trim())};});
      assert(drawer.left>=-1&&drawer.right<=drawer.width+1,'drawer must finish inside the phone viewport');
      assert.deepEqual(drawer.small,[],'visible drawer buttons must be at least 24px tall');
      if(width===390)await page.screenshot({path:path.join(output,sport+'-mobile-filters.png'),animations:'disabled'});await frame.locator('#filtersClose').click();}
     else{
      await frame.locator('#layoutTable').click();
      assert(await frame.locator('.table-wrap').isVisible());
      assert(await frame.locator('#mainTable tbody td').count()>0);
      assert.equal(await frame.locator('#tableRows').count(),0);
      const row=frame.locator('#mainTable tbody tr.deal-row:not(.filtered-out)').first();
      const rowQuick=row.locator('.row-quick');
      await rowQuick.waitFor({state:'visible'});
      const rowName=await row.getAttribute('data-name');
      assert.equal(await row.locator('.product-link').getAttribute('target'),'_blank');
      await rowQuick.click();
      await frame.waitForSelector('#quickView:not([hidden])');
      assert.equal(await rowQuick.getAttribute('aria-expanded'),'true');
      assert((await frame.locator('#quickView').textContent()).includes(rowName));
      await page.keyboard.press('Escape');
      await frame.waitForSelector('#quickView[hidden]',{state:'attached'});
      assert.equal(await rowQuick.getAttribute('aria-expanded'),'false');
      if(width===1440){
       await page.setViewportSize({width:1280,height:800});
       await frame.waitForFunction(()=>innerWidth===1280);
       const fit=await frame.evaluate(()=>{
        const board=document.querySelector('.board');
        const br=board.getBoundingClientRect();
        const tbl=document.getElementById('mainTable');
        const tr=tbl.getBoundingClientRect();
        const th=tbl.querySelector('thead th').getBoundingClientRect();
        const r1=tbl.querySelector('tbody tr.deal-row:not(.filtered-out)');
        const r1r=r1.getBoundingClientRect();
        const thumbR=r1.querySelector('.thumb-wrap').getBoundingClientRect();
        const starR=r1.querySelector('.star').getBoundingClientRect();
        const priceR=r1.querySelector('.price-cell').getBoundingClientRect();
        const scoreR=r1.querySelector('.score-cell').getBoundingClientRect();
        const rows=[...tbl.querySelectorAll('tbody tr.deal-row:not(.filtered-out)')];
        let scrolledClear=true;
        if(rows.length>5){
         rows[5].scrollIntoView({block:'start'});
         const thAfter=tbl.querySelector('thead th').getBoundingClientRect();
         const r6After=rows[5].getBoundingClientRect();
         scrolledClear=document.documentElement.scrollTop===0&&r6After.top>=thAfter.bottom-1;
         board.scrollTop=0;
        }
        return {
         fitsBoard:tr.right<=br.right+1&&board.scrollWidth<=board.clientWidth+1,
         priceVisible:priceR.width>0&&priceR.right<=br.right+1,
         scoreVisible:scoreR.width>0&&scoreR.right<=br.right+1,
         thumbClearOfStar:thumbR.right<=starR.left+1,
         row1ClearAtTop:r1r.top>=th.bottom-1,
         scrolledClear,
        };
       });
       assert.deepEqual(fit,{fitsBoard:true,priceVisible:true,scoreVisible:true,thumbClearOfStar:true,row1ClearAtTop:true,scrolledClear:true});
       await page.setViewportSize({width,height:1000});
       await frame.waitForFunction(expected=>innerWidth===expected,width);
      }
      await frame.locator('#layoutCards').click();
      assert(await frame.locator('#cardGrid .deal-card:not(.filtered-out)').first().isVisible());
     }
     if(width<=640){
      assert.equal(await frame.locator('#stickyBar #changeLine').count(),0);
      assert(await frame.locator('#storeFilters').isVisible());
      await frame.locator('#filtersOpen').click();
      assert(await frame.getByRole('group',{name:'Deal status',exact:true}).isVisible());
     }else assert(await frame.locator('#stickyBar #changeLine').isVisible());
     await frame.locator('#btnNew').click();
     assert((await rows(frame)).every(r=>r.added==='1'&&r.removed!=='1'));
     if(width<=640){
      await frame.locator('#filtersClose').click();
      await page.waitForURL(url=>url.searchParams.get('change')==='new');
      const chip=frame.locator('#activeFilters').getByRole('button',{name:'Remove New since the previous scrape'});
      assert(await chip.isVisible());
      await page.goBack();
      await chip.waitFor({state:'hidden'});
      await page.goForward();
      await chip.waitFor();
      await frame.locator('#filtersOpen').click();
      assert.equal(await frame.locator('#btnNew').getAttribute('aria-pressed'),'true');
     }
     await frame.locator('#btnGone').click();
     assert((await rows(frame)).every(r=>r.removed==='1'));
     await frame.locator('#btnAll').click();
     assert((await rows(frame)).every(r=>r.removed!=='1'));
     if(width<=640)await frame.locator('#filtersClose').click();
    });
    await scenario('Back/Forward and cross-sport state isolation',async()=>{
     // Each step waits for its own result (URL, restored search, rows), not a
     // fixed delay: slower CI runners made the fixed 250-400 ms waits flaky.
     const until=async(test,what,limit=10000)=>{const end=Date.now()+limit;let last;
      while(Date.now()<end){try{last=await test();if(last)return last;}catch(e){last=e.message;}await page.waitForTimeout(100);}
      throw new Error('Timed out waiting for '+what+' (last: '+last+')');};
     await page.locator('#shellSearch').fill('audit-no-such-product-zzzz');
     await until(async()=>(await rows(frame)).length===0,'the search to empty the list');
     // The page writes the search into the URL a moment after typing; capture
     // the URL only once it holds it (the old fixed 250 ms raced this).
     await until(()=>new URL(page.url()).searchParams.get('q')==='audit-no-such-product-zzzz','the search in the URL');
     const url=page.url();const next=sport==='ski'?'bmx':'ski';
     await page.locator('#sport-'+next).click();
     await until(()=>new URL(page.url()).searchParams.get('sport')===next,'the '+next+' tab');
     await page.goBack();
     await until(()=>page.url()===url,'Back to '+sport);
     frame=await(await page.waitForSelector('#skateFrame')).contentFrame();await frame.waitForSelector('#searchInput',{state:'attached'});
     await until(async()=>(await frame.locator('#searchInput').inputValue())==='audit-no-such-product-zzzz','the search to be restored');
     assert.equal(page.url(),url);
     await page.goForward();
     await until(()=>new URL(page.url()).searchParams.get('sport')===next,'Forward to '+next);
    });
    await check(sport,width,'No browser errors',async()=>assert.deepEqual(errors,[]));
  }
  const fixturePath=path.join(site,'audit-fixtures','manifest.json');
  if(process.env.AUDIT_FIXTURES!=='off'&&fs.existsSync(fixturePath)) {
   const fixtures=JSON.parse(fs.readFileSync(fixturePath));
   for(const width of [1440,390]) for(const [sport,fixture] of Object.entries(fixtures)) {
    if(fixture.apparel){
     await check(sport,width,'Skate Apparel facets count available offers and round-trip filters',async()=>{
      const phone=width===390;
      const page=await browser.newPage({viewport:{width,height:900},isMobile:phone,hasTouch:phone});
      try{
       await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
       const url=base+'/'+fixture.apparel;
       const fields=page.locator('#contextSpecs [data-technical-field^="apparel_"]');
       await page.goto(url+'?type=apparel');
       if(phone)await page.locator('#filtersOpen').click();
       const sections=await fields.evaluateAll(nodes=>nodes.map(node=>({
        label:node.querySelector('.section-toggle').textContent,
        chips:[...node.querySelectorAll('.tech-chip')].map(chip=>[chip.dataset.value,Number(chip.dataset.count)]),
       })));
       assert.deepEqual(sections,[
        {label:'Type',chips:[['',4],['Pants',1],['Tees',2],['Hoodies',1]]},
        {label:'Gender',chips:[['',4],["Men's",1],["Women's",1],['Unisex',2]]},
        {label:'Size',chips:[['',4],['S',1],['L',2],['30',1]]},
       ]);
       assert.equal(await fields.locator('[data-value="XL"]').count(),0);
       const hoodies=page.locator('#tech-apparel_type [data-value="Hoodies"]');
       await hoodies.click();
       if(phone)await page.locator('#filtersClose').click();
       await page.waitForURL(value=>value.searchParams.get('skate_appareltype')==='Hoodies');
       assert.deepEqual((await rows(page)).map(row=>row.url),['https://example.test/skate/hoodie']);
       await page.reload();
       assert.equal(await hoodies.getAttribute('aria-pressed'),'true');
       assert.deepEqual((await rows(page)).map(row=>row.url),['https://example.test/skate/hoodie']);
       for (const heading of ['deck','all']){
        await page.goto(url+'?type='+heading);
        if(phone)await page.locator('#filtersOpen').click();
        assert.equal(await page.locator('#contextSpecs [data-technical-field^="apparel_"]:visible').count(),0);
        if(heading==='deck')assert(await page.locator('#sizeFilters').isVisible());
       }
      }finally{await page.close();}
     });
     continue;
    }
    await check(sport,width,'Technical sidebar order follows heading ranks when present',async()=>{
     const phone=width===390;
     const page=await browser.newPage({viewport:{width,height:900},isMobile:phone,hasTouch:phone});
     try{
      await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
      await page.goto(base+'/'+fixture.path);
      await page.waitForFunction(()=>Boolean(document.shredCatalogReady));
      const fields='#contextSpecs > [data-technical-field]';
      const order=selector=>page.locator(selector).evaluateAll(nodes=>nodes.map(node=>node.dataset.technicalField));
      const built=await page.evaluate(()=>{const live=document.shredCatalogReady?.technicalCatalog?.();if(live)return live.fields.map(field=>field.key);const node=document.getElementById('technicalCatalog');return JSON.parse(node.textContent).fields.map(field=>field.key);});
      await page.evaluate(()=>filterByPart('all'));
      assert.deepEqual(await order(fields),built);
      if(sport!=='ski'){
       // MTB, BMX and Snowboard order their headings too (Wave C C-C4):
       // the chosen heading's ranked fields lead, in rank order, and the
       // rest keep their built order.
       await control(page, 'partSelect', fixture.part);
       const part=await page.evaluate(()=>state.part);
       const ranked=await page.locator(fields).evaluateAll((nodes,part)=>nodes.map(node=>{
        const entry=[...(node.dataset.rank||'').matchAll(/(?:^| )(.*?):(\d+)(?= |$)/g)].find(found=>found[1]===part);
        return {key:node.dataset.technicalField,rank:entry?Number(entry[2]):Infinity};
       }),part);
       const wanted=built.map((key,index)=>({key,index,rank:ranked.find(item=>item.key===key).rank}))
        .sort((a,b)=>(a.rank-b.rank)||(a.index-b.index)).map(item=>item.key);
       assert.deepEqual(ranked.map(item=>item.key),wanted);
       return;
      }
      if(phone)await page.locator('#filtersOpen').click();
      for(const [heading,wanted] of [
       ['Boots',['mondo','gender','flex','last']],
       ['Bindings',['din','brake','gender']],
       ['Goggles',['gender','goggle_size']],
      ]){
       await control(page,'partSelect',heading);
       assert.deepEqual((await order(fields+':visible')).slice(0,wanted.length),wanted);
       assert.equal(await page.locator('#contextSpecs').evaluate(node=>node.previousElementSibling.dataset.section),'brand');
      }
      await page.evaluate(()=>filterByPart('Packs'));
      assert.deepEqual(await order(fields),built);
      await control(page,'partSelect','Boots');
      assert.deepEqual((await order(fields+':visible')).slice(0,4),['mondo','gender','flex','last']);
      const mondo=page.locator('[data-technical-field="mondo"]');
      const toggle=mondo.locator('.section-toggle');
      const count=await mondo.locator('.tech-chip[data-value=""]').getAttribute('data-count');
      assert.equal(count,'1');
      const nextExpanded=String(await toggle.getAttribute('aria-expanded')==='false');
      await toggle.click();
      assert.equal(await toggle.getAttribute('aria-expanded'),nextExpanded);
      await control(page,'partSelect','Bindings');
      await control(page,'partSelect','Boots');
      assert.equal(await toggle.getAttribute('aria-expanded'),nextExpanded);
      assert.equal(await mondo.locator('.tech-chip[data-value=""]').getAttribute('data-count'),count);
      await page.evaluate(()=>filterByPart('all'));
      assert.deepEqual(await order(fields),built);
     }finally{await page.close();}
    });
    if(sport==='mtb') await check(sport,width,'MTB Motor quick filters share facet counts and history',async()=>{
     const page=await browser.newPage({viewport:{width,height:900},isMobile:width<800,hasTouch:width<800});
     try{
      await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
      await page.goto(base+'/'+fixture.path+'?type=bikes');
      const bar=page.locator('#mtbPowerChips');
      await bar.waitFor({state:'visible'});
      for(const [value,count] of [['',2],['E-MTB',1],['Regular',1]]){
       assert.equal(await bar.locator(`[data-value="${value}"]`).getAttribute('data-count'),String(count));
       assert.equal(await page.locator(`#tech-power [data-value="${value}"]`).getAttribute('data-count'),String(count));
      }
      await bar.locator('[data-value="E-MTB"]').click();
      await page.waitForURL(url=>url.searchParams.get('mtb_motor')==='E-MTB');
      assert.deepEqual((await rows(page)).map(row=>row.url),['https://example.test/mtb/bike-0']);
      assert.equal(await page.locator('#tech-power [data-value="E-MTB"]').getAttribute('aria-pressed'),'true');
      await page.goBack();
      await page.waitForFunction(()=>document.querySelector('#mtbPowerChips [data-value=""]').getAttribute('aria-pressed')==='true');
      assert.equal((await rows(page)).length,2);
     }finally{await page.close();}
    });
    if(fixture.types) await check(sport,width,'Heading type chips share facet counts and browser history',async()=>{
     const {path:report,slug,param,values}=fixture.types;
     const page=await browser.newPage({viewport:{width,height:900},isMobile:width===390,hasTouch:width===390});
     try{
      await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
      await page.goto(base+'/'+report+'?type='+slug);
      const bar=page.locator('#kindChips');
      await bar.waitFor({state:'visible'});
      const mtb=sport==='mtb';
      const main=mtb?['Forks','Rear Shocks']:[];
      const all=mtb?'all':'';
      assert.deepEqual(await bar.locator('.tech-chip:visible').evaluateAll(chips=>
       chips.map(chip=>[chip.dataset.value,Number(chip.dataset.count)])),
       [...(mtb?[['',main.length]]:[]),[all,values.length],...values.map(value=>[value,1])]);
      for(const value of [all,...values]){
       const count=await bar.locator(`[data-value="${value}"]`).getAttribute('data-count');
       assert.equal(await page.locator(`#tech-kind [data-value="${value}"]`).getAttribute('data-count'),count);
      }
      assert.deepEqual(await bar.locator('.kind-secondary').evaluateAll(chips=>chips.map(chip=>chip.dataset.value)),
       values.filter(value=>value.endsWith(' Parts')));
      await bar.locator(`[data-value="${values[0]}"]`).click();
      await page.waitForURL(url=>url.searchParams.get(param)===values[0]);
      assert.deepEqual((await rows(page)).map(row=>row.url),[`https://example.test/${sport}/kind-0`]);
      assert.equal(await page.locator(`#tech-kind [data-value="${values[0]}"]`).getAttribute('aria-pressed'),'true');
      await page.goBack();
      await page.waitForFunction(()=>document.querySelector('#kindChips [data-value=""]').getAttribute('aria-pressed')==='true');
      assert.equal((await rows(page)).length,mtb?main.length:values.length);
      await control(page,'partSelect','Helmets');
      assert.equal(await bar.isVisible(),false);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
     }finally{await page.close();}
    });
    if(fixture.tires) await check(sport,width,'Tires default to Main items and retain explicit All',async()=>{
     const page=await browser.newPage({viewport:{width,height:900},isMobile:width===390,hasTouch:width===390});
     try{
      await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
      const url=base+'/'+fixture.tires+'?type=tires';
      const bar=page.locator('#kindChips');
      const main=bar.getByRole('button',{name:/Main items/});
      const shown=async()=>(await rows(page)).map(row=>row.url.split('/').pop());
      await page.goto(url);
      await main.waitFor();
      assert.equal(await main.getAttribute('aria-pressed'),'true');
      assert.equal(Number(await main.getAttribute('data-count')),Number(await bar.locator('[data-value="Tires"]').getAttribute('data-count')));
      assert.deepEqual(await shown(),['tire']);
      await page.locator('#sortSelect').selectOption('price');
      assert.match(await page.locator('#cardGrid .deal-card:not(.filtered-out)').first().getAttribute('data-url'),/\/tire$/);
      await bar.locator('[data-value="all"]').click();
      await page.waitForURL(value=>value.searchParams.get('mtb_type')==='all');
      assert.deepEqual(await shown(),['tube','sealant','tire']);
      await page.reload();
      await bar.locator('[data-value="all"][aria-pressed="true"]').waitFor();
      assert.deepEqual(await shown(),['tube','sealant','tire']);
      if(width<=640)await page.locator('#filtersOpen').click();
      await page.locator('#clearAll').click();
      await page.waitForURL(value=>!value.searchParams.has('mtb_type'));
      assert.equal(await main.getAttribute('aria-pressed'),'true');
      assert.deepEqual(await shown(),['tire']);
      await page.goto(url+'&mtb_type=Tubes');
      await bar.locator('[data-value="Tubes"][aria-pressed="true"]').waitFor();
      assert.deepEqual(await shown(),['tube']);
      await page.goto(url.replace('type=tires','type=all'));
      await page.waitForFunction(()=>document.shredCatalogReady);
      assert.deepEqual((await shown()).sort(),['sealant','tire','tube']);
      await page.goto(url+'&q=maxxis');
      await page.locator('#kindChips [data-value="all"][aria-pressed="true"]').waitFor();
      assert.deepEqual((await shown()).sort(),['sealant','tire','tube']);
      await page.evaluate(()=>applySnapshot(decodeQuery('type=tires')));
      assert.equal(await main.getAttribute('aria-pressed'),'true');
      assert.deepEqual(await shown(),['tire']);
     }finally{await page.close();}
    });
    if(sport==='ski') await check(sport,width,'Typed size uses the variant facet and a removable chip',async()=>{
     const page=await browser.newPage({viewport:{width,height:900},isMobile:width===390,hasTouch:width===390});
     try{
      await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
      await page.goto(base+'/'+fixture.path);
      await page.waitForFunction(()=>document.shredCatalogReady);
      const search=page.locator('#searchInput');
      await search.fill('177 skis');
      const chip=page.locator('#searchChips').getByRole('button',{name:/Remove Ski length/i});
      await chip.waitFor();
      await page.waitForFunction(()=>state.search==='177 skis');
      const matching=await rows(page);
      assert.deepEqual(matching.map(row=>row.url).sort(),[
       'https://example.test/ski/match','https://example.test/ski/split',
      ]);
      assert.equal(Number(matching.find(row=>row.url.endsWith('/match')).price),250);
      assert.deepEqual(await page.evaluate(()=>SportSpecFilters.capture()),{});
      await chip.click();
      await page.waitForFunction(()=>state.search==='skis');
      assert((await rows(page)).length>matching.length);
     }finally{await page.close();}
    });
    await check(sport,width,'Synthetic same-variant, missing-spec, sold-out and price boundaries',async()=>{
     const page=await browser.newPage({viewport:{width,height:900},isMobile:width<800,hasTouch:width<800});
     try {
      await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
      await page.goto(base+'/'+fixture.path);const frame=page.mainFrame();
      await frame.waitForSelector('.deal-row',{state:'attached'});
      await control(frame,'partSelect',fixture.part);
      for(const [key,values] of Object.entries(fixture.selected))await technical(frame,key,values[0],width<800);
      let live=await rows(frame);assert.deepEqual(live.map(r=>r.url),[fixture.match]);assert.equal(Number(live[0].price),250);
      assert((await frame.locator('#cardGrid .deal-card:not(.filtered-out) .now-price').first().textContent()).includes('250.00'));
      // The price bound must choose another matching variant, rather than
      // rejecting the product because its cheapest matching variant is $250.
      await control(frame,'priceMin','275');live=await rows(frame);assert.deepEqual(live.map(r=>r.url),[fixture.match]);assert.equal(Number(live[0].price),300);
      assert((await frame.locator('#cardGrid .deal-card:not(.filtered-out) .now-price').first().textContent()).includes('300.00'));
      await control(frame,'priceMax','280');assert.equal((await rows(frame)).length,0);assert(await frame.locator('#emptyState').isVisible());
      const summary=await frame.locator('#emptyState').textContent();assert(summary.includes('Remove'),'zero results must offer targeted recovery');
      await control(frame,'priceMax','');await control(frame,'priceMin','');
      const card=frame.locator('#cardGrid .deal-card:not(.filtered-out)').first();await card.hover();await card.locator('.card-quick').click();
      assert((await frame.locator('#quickView .quick-price').textContent()).includes('250.00'));assert.equal(await frame.locator('#quickView .quick-alert').count(),0);
      assert.match(await frame.locator('#quickView .quick-price-note').textContent(),/history is for this listing and may include other variants/);
      return 'Only one available variant matches all specifications and ranges; the card/Quick View agree';
     }finally{await page.close();}
    });
   }
   for(const width of [1366,1920,390]) await check('mtb',width,'Promo chips, store filters and persistence',async()=>{
    const phone=width===390;
    const page=await browser.newPage({viewport:{width,height:phone?844:768},isMobile:phone,hasTouch:phone});
    try{
     await page.context().grantPermissions(['clipboard-read','clipboard-write']);
     await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
     if(phone){
      await page.goto(base+'/'+fixtures.bmx.path);
      assert.equal(await page.locator('#promoStrip').count(),0);
     }
     await page.goto(base+'/'+fixtures.mtb.path+'?type=bikes');
     const strip=page.locator('#promoStrip');
     const offers=strip.locator('.promo-offer:visible');
     const stores=()=>offers.locator('a').allTextContents();
     const advance=strip.locator('#promoAdvance');
     const rail=strip.locator('#promoOffers');
     await strip.waitFor({state:'visible'});
     assert.deepEqual(await stores(),['Alpine','Zebra','CCS','GeneralFixture']);
     assert.equal(await strip.locator('#promoTitle').textContent(),'Sales & promos (4)');
     const positions=await offers.evaluateAll(nodes=>nodes.map(node=>{
      const {top,height}=node.getBoundingClientRect();return {top,height};
     }));
     assert(positions.every(node=>node.top===positions[0].top&&node.height>=36&&node.height<=40));
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
     const info=strip.getByRole('button',{name:'Alpine offer details'});
     const details=strip.locator('#promoDetails');
     if(phone){
      assert(await advance.isVisible());
      const promoOverlap=await strip.evaluate(()=>{
       const a=document.getElementById('promoAdvance').getBoundingClientRect();
       return [...document.querySelectorAll('#promoOffers .promo-offer:not([hidden])')].some(node=>{
        const b=node.getBoundingClientRect();
        return a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;
       });
      });
      assert.equal(promoOverlap,false,'promo advance button must not overlap promo chips');
      await advance.click();
      await page.waitForFunction(()=>document.getElementById('promoOffers').scrollLeft>0);
      await rail.evaluate(node=>node.scrollLeft=0);
      await page.waitForFunction(()=>document.getElementById('promoOffers').scrollLeft===0);
      await info.tap();
     }else{
      assert.equal(await advance.isVisible(),false);
      assert(await rail.evaluate(node=>node.scrollWidth<=node.clientWidth));
      await info.hover();
     }
     await details.waitFor({state:'visible'});
     assert.match(await details.textContent(),/25% off gear, 15% off parts, until Dec 2 · Applied at checkout/);
     assert.equal(await details.locator('[data-report-promo]').count(),0);
     assert.equal(await strip.locator('[data-report-promo]').count(),0);
     assert.equal(await strip.getByRole('button',{name:'CCS offer details'}).count(),0);
     await page.keyboard.press('Escape');
     await details.waitFor({state:'hidden'});
     if(!phone){
      await info.focus();
      await details.waitFor({state:'visible'});
      await page.keyboard.press('Escape');
     }
     await strip.getByRole('button',{name:'Copy code FIXTURE40'}).click();
     await page.waitForFunction(async()=>await navigator.clipboard.readText()==='FIXTURE40');
     const copied=strip.locator('#promoCopied');
     await copied.waitFor({state:'visible'});
     assert.equal(await copied.textContent(),'Copied!');
     assert.equal(await strip.locator('#promoStatus').textContent(),'FIXTURE40 copied');
     await copied.waitFor({state:'hidden'});
     const toggle=strip.locator('#promoToggle');
     await toggle.click();
     await page.reload();
     await strip.waitFor({state:'visible'});
     assert.equal(await toggle.getAttribute('aria-expanded'),'false');
     assert.equal(await offers.count(),0);
     await toggle.click();
     await strip.getByRole('button',{name:'Hide Alpine offer'}).click();
     assert.deepEqual(await stores(),['Zebra','CCS','GeneralFixture']);
     await page.reload();
     await strip.waitFor({state:'visible'});
     assert.deepEqual(await stores(),['Zebra','CCS','GeneralFixture']);
     await page.evaluate(()=>filterByStore('AuditFixture'));
     assert.equal(await strip.isVisible(),false);
     await page.evaluate(()=>filterByStore('CCS'));
     assert.deepEqual(await stores(),['CCS']);
     await page.evaluate(()=>filterByStore('CCS,AuditFixture'));
     assert.deepEqual(await stores(),['CCS']);
     await page.evaluate(()=>filterByStore('all'));
     await offers.first().evaluate(offer=>{
      offer.dataset.ends='2000-01-01';
      document.dispatchEvent(new Event('visibilitychange'));
     });
     assert.deepEqual(await stores(),['CCS','GeneralFixture']);
    }finally{await page.close();}
   });
   for(const width of [1366,390]) await check('mtb',width,'Promo "Didn\'t work?" report button',async()=>{
    const phone=width===390;
    const page=await browser.newPage({viewport:{width,height:phone?844:768},isMobile:phone,hasTouch:phone});
    const requests=[];
    try{
     if(phone)await page.addInitScript(()=>{window.SHRED_SEARCH_MISS_API_BASE='https://alerts.example.test/';});
     else await page.addInitScript(()=>{window.SKATEDEALS_ALERTS={apiBase:'https://alerts.example.test'};});
     await page.route('**/*',async route=>{
      const url=new URL(route.request().url());
      if(url.origin===base)return route.continue();
      if(url.origin==='https://alerts.example.test'&&url.pathname==='/v1/promo-report'&&route.request().method()==='POST'){
       const body=JSON.parse(route.request().postData()||'{}');
       requests.push(body);
       if(body.store==='CCS'){
        return route.fulfill({status:202,contentType:'application/json',body:JSON.stringify({ok:true})});
       }
       if(phone)return route.abort('failed');
       return route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({error:'off'})});
      }
      return route.abort();
     });
     await page.goto(base+'/'+fixtures.mtb.path+'?type=bikes');
     const strip=page.locator('#promoStrip');
     const offers=strip.locator('.promo-offer:visible');
     const stores=()=>offers.locator('a').allTextContents();
     const details=strip.locator('#promoDetails');
     await strip.waitFor({state:'visible'});
     assert.deepEqual(await stores(),['Alpine','Zebra','CCS','GeneralFixture']);
     const positions=await offers.evaluateAll(nodes=>nodes.map(node=>{
      const {top,height}=node.getBoundingClientRect();return {top,height};
     }));
     assert(positions.every(node=>node.top===positions[0].top&&node.height>=36&&node.height<=40));
     assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
     // No-code offers never get a "Didn't work?" button.
     for(const storeName of ['Alpine','Zebra']){
      const noCodeInfo=strip.getByRole('button',{name:storeName+' offer details'});
      await noCodeInfo.scrollIntoViewIfNeeded();
      if(phone)await noCodeInfo.tap();else await noCodeInfo.hover();
      await details.waitFor({state:'visible'});
      assert.equal(await details.locator('[data-report-promo]').count(),0);
      await page.keyboard.press('Escape');
      await details.waitFor({state:'hidden'});
     }
     // 202 report hides offer, persists in existing dismiss key, and confirms in #promoStatus.
     const ccsInfo=strip.getByRole('button',{name:'CCS offer details'});
     await ccsInfo.scrollIntoViewIfNeeded();
     if(phone)await ccsInfo.tap();else await ccsInfo.click();
     await details.waitFor({state:'visible'});
     const reportBtn=details.getByRole('button',{name:"Didn't work?"});
     await reportBtn.waitFor({state:'visible'});
     if(phone)await reportBtn.tap();else await reportBtn.click();
     await page.waitForFunction(()=>document.querySelectorAll('#promoOffers .promo-offer:not([hidden])').length===3);
     assert.deepEqual(requests,[{store:'CCS',code:'FIXTURE40'}]);
     assert.deepEqual(await stores(),['Alpine','Zebra','GeneralFixture']);
     assert.equal(await strip.locator('#promoStatus').textContent(),"Thanks, we'll stop showing it");
     const stored=await page.evaluate(()=>({
      keys:Object.keys(localStorage).filter(k=>k.includes('promo')),
      dismissed:JSON.parse(localStorage.getItem('shreddeals.promo-dismissed')||'[]'),
     }));
     assert.deepEqual(stored.keys,['shreddeals.promo-dismissed']);
     assert.deepEqual(stored.dismissed.map(id=>JSON.parse(id)),[['CCS','FIXTURE40']]);
     await page.reload();
     await strip.waitFor({state:'visible'});
     assert.deepEqual(await stores(),['Alpine','Zebra','GeneralFixture']);
     // Non-202 reply still hides offer and says "Thanks" without promising removal.
     const genInfo=strip.getByRole('button',{name:'GeneralFixture offer details'});
     await genInfo.scrollIntoViewIfNeeded();
     if(phone)await genInfo.tap();else await genInfo.click();
     await details.waitFor({state:'visible'});
     const genReport=details.getByRole('button',{name:"Didn't work?"});
     await genReport.waitFor({state:'visible'});
     if(phone)await genReport.tap();else await genReport.click();
     await page.waitForFunction(()=>document.querySelectorAll('#promoOffers .promo-offer:not([hidden])').length===2);
     assert.deepEqual(requests,[{store:'CCS',code:'FIXTURE40'},{store:'GeneralFixture',code:'SPORTS10'}]);
     assert.deepEqual(await stores(),['Alpine','Zebra']);
     assert.equal(await strip.locator('#promoStatus').textContent(),'Thanks');
    }finally{await page.close();}
   });
  }
 }finally{await browser.close();server.close();fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(results,null,2)+'\n');}
 const failed=results.filter(r=>r.status==='fail');console.log(JSON.stringify({passed:results.length-failed.length,failed},null,2));if(failed.length)process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=1});
