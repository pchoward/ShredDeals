/* Optional, configured technical facets. Existing page.js owns filtering/history.
 * Each field is a Skate-style chip section (sports/facets.py): tap several
 * values to match any of them; "All" clears the field. Values are matched per
 * variant offer, so a picked size shows that size's price. */
(function(root,factory){
    const create=factory();
    if(typeof module==='object'&&module.exports)module.exports=create;
    else {
        root.createSportSpecFilters=create;
        const node=document.getElementById('technicalCatalog');
        const raw=node&&node.textContent?node.textContent.trim():'';
        if(raw){root.SportSpecFilters=create(JSON.parse(raw));
            document.addEventListener('DOMContentLoaded',()=>root.SportSpecFilters.mount(document));}
    }
})(typeof window==='undefined'?this:window,function(){
    'use strict';
    return function(config){
        const fields=config.fields||[];
        fields.forEach(f=>{f._valueSet=new Set(f.values||[]);});
        const cleanCache=new WeakMap();
        const kind=fields.find(field=>field.key==='kind');
        const kindByPart=new Map();
        let selected={};
        let doc=null;
        let showingMain=false;
        function list(value){
            if(Array.isArray(value))return value.map(String);
            if(value===undefined||value===null||value==='')return [];
            return String(value).split(',').map(v=>v.trim()).filter(Boolean);
        }
        function clean(value){
            if(value&&typeof value==='object'){
                const hit=cleanCache.get(value);
                if(hit)return hit;
            }
            const result={};
            fields.forEach(f=>{
                const raw=value&&value[f.key];
                if(raw===undefined||raw===null||raw===''||(Array.isArray(raw)&&!raw.length))return;
                const requested=list(raw);
                const picked=requested.filter(v=>f._valueSet.has(v));
                if(f.main&&requested.includes('all'))result[f.key]=['all'];
                else if(picked.length)result[f.key]=Array.from(new Set(picked));
            });
            if(value&&typeof value==='object')cleanCache.set(value,result);
            return result;
        }
        function mainValues(part,search){
            return kind?.main&&part!=='all'&&!search&&applies(kind,part)?kind.main:[];
        }
        function resolve(part,search,value=selected){
            const main=mainValues(part,search);
            return main.length&&!value.kind?{...value,kind:main}:value;
        }
        function paint(){
            if(!doc||typeof doc.querySelectorAll!=='function')return;
            doc.querySelectorAll('.tech-chip').forEach(chip=>{
                const picked=selected[chip.dataset.techKey]||[];
                const value=chip.dataset.value;
                const allChip=chip.dataset.techKey==='kind'&&value==='all'&&kind?.main;
                const on=allChip ? picked.includes('all')||(!showingMain&&!picked.length)
                    : value===''?!picked.length:picked.includes(value);
                chip.classList.toggle('active',on);
                chip.setAttribute('aria-pressed',String(on));
            });
        }
        function restore(value){selected=clean(value);paint();}
        function applies(field,part){return !(field.categories||[]).length||field.categories.includes(part);}
        function narrowed(field,picked){return picked[field.key]&&!(field.main&&picked[field.key].includes('all'));}
        function active(url,picked=selected,part){const item=(config.items||{})[url];const effectivePart=part!==undefined?part:item&&item.part;return fields.filter(f=>narrowed(f,picked)&&(effectivePart===undefined||applies(f,effectivePart)));}
        function inRange(offer,ranges){
            if(!ranges)return true;
            const pMin=ranges.priceMin,pMax=ranges.priceMax,dMin=ranges.discountMin,dMax=ranges.discountMax;
            if(pMin==null&&pMax==null&&dMin==null&&dMax==null)return true;
            const price=Number(offer.price),compare=Number(offer.compare);
            const discount=compare>0&&price>0?((compare-price)/compare)*100:null;
            return (pMin==null||price>=pMin)&&
                (pMax==null||price<=pMax)&&
                (dMin==null||(discount!=null&&discount>=dMin))&&
                (dMax==null||(discount!=null&&discount<=dMax));
        }
        function options(url,picked=selected,ranges,part){
            const item=(config.items||{})[url];
            if(!item||!item.offers||!item.offers.length)return [];
            const act=active(url,picked,part);
            const out=[];
            for(let i=0;i<item.offers.length;i++){
                const offer=item.offers[i];
                if(offer.available===false||!inRange(offer,ranges))continue;
                let ok=true;
                for(let j=0;j<act.length;j++){
                    const fk=act[j].key,vals=(offer.specs||{})[fk],want=picked[fk];
                    if(!vals||!vals.length){ok=false;break;}
                    let hit=false;
                    for(let k=0;k<vals.length;k++){if(want.includes(vals[k])){hit=true;break;}}
                    if(!hit){ok=false;break;}
                }
                if(ok)out.push(offer);
            }
            return out;
        }
        function sync(part){if(doc)fields.forEach(f=>{const node=doc.querySelector('[data-technical-field="'+f.key+'"]');
            if(node){node.hidden=part!=='all'&&!applies(f,part);node.style.display=node.hidden||(node.dataset||{}).techEmpty?'none':'';}});}
        function shoeSizeSystem(value){
            const text=String(value||'').trim();
            if(/^US\s+Youth\b/i.test(text))return {id:'youth',short:'Youth',label:'US Youth',order:2};
            if(/^US\s+W\b/i.test(text))return {id:'us-w',short:"Women's",label:"US Women's",order:1};
            if(/^US\b/i.test(text))return {id:'us',short:'US',label:"US Men's / Unisex",order:0};
            if(/^UK\b/i.test(text))return {id:'uk',short:'UK',label:'UK',order:3};
            if(/^EU\b/i.test(text))return {id:'eu',short:'EU',label:'EU',order:4};
            return {id:'other',short:'Other',label:'Other',order:5};
        }
        function shoeSizeCompare(a,b){
            const sa=shoeSizeSystem(a),sb=shoeSizeSystem(b);
            if(sa.order!==sb.order)return sa.order-sb.order;
            const na=String(a||'').match(/\d+(?:\.\d+)?/);
            const nb=String(b||'').match(/\d+(?:\.\d+)?/);
            if(na&&nb){
                const da=Number(na[0]),db=Number(nb[0]);
                if(da!==db)return da-db;
            }
            return String(a||'').localeCompare(String(b||''));
        }
        let activeShoeSys='all';
        let lastShoeCounts=null;
        let shoeSysTabsEl=null;
        function syncShoeSystems(shoeCounts){
            if(shoeCounts!==undefined)lastShoeCounts=shoeCounts;
            if(!doc||typeof doc.getElementById!=='function')return;
            const box=doc.getElementById('tech-shoe_size');
            if(!box)return;
            const chips=Array.from(box.querySelectorAll('.tech-chip[data-tech-key="shoe_size"]'));
            const counts=lastShoeCounts;
            const sysVisibleCount={};
            chips.forEach(chip=>{
                const val=chip.dataset.value||'';
                if(!val)return;
                const sysId=chip.dataset.shoeSys||'other';
                const c=counts?Number(counts[val]||0):Number(chip.dataset.count||0);
                const pressed=chip.getAttribute('aria-pressed')==='true';
                if(c>0||pressed)sysVisibleCount[sysId]=(sysVisibleCount[sysId]||0)+1;
            });
            const liveSystems=Object.keys(sysVisibleCount).filter(id=>sysVisibleCount[id]>0);
            if(activeShoeSys!=='all'&&!sysVisibleCount[activeShoeSys])activeShoeSys='all';
            if(shoeSysTabsEl){
                shoeSysTabsEl.hidden=liveSystems.length<2;
                shoeSysTabsEl.querySelectorAll('.shoe-sys-tab').forEach(btn=>{
                    const sid=btn.dataset.shoeSysTab;
                    const active=sid===activeShoeSys;
                    btn.classList.toggle('active',active);
                    btn.setAttribute('aria-pressed',String(active));
                    if(sid!=='all')btn.hidden=!sysVisibleCount[sid];
                });
            }
            chips.forEach(chip=>{
                const val=chip.dataset.value||'';
                if(!val)return;
                const sysId=chip.dataset.shoeSys||'other';
                const pressed=chip.getAttribute('aria-pressed')==='true';
                const hide=activeShoeSys!=='all'&&sysId!==activeShoeSys&&!pressed;
                chip.classList.toggle('shoe-sys-hidden',hide);
            });
            box.querySelectorAll('.shoe-sys-heading').forEach(h=>{
                const sid=h.dataset.shoeSysHeading;
                h.hidden=activeShoeSys!=='all'||liveSystems.length<2||!sysVisibleCount[sid];
            });
        }
        function initShoeSizeGroups(document){
            if(!document||typeof document.getElementById!=='function')return;
            const box=document.getElementById('tech-shoe_size');
            if(!box||box.dataset.shoeGrouped==='1')return;
            const chips=Array.from(box.querySelectorAll('.tech-chip[data-tech-key="shoe_size"]'));
            const allChip=chips.find(c=>(c.dataset.value||'')==='');
            const sizeChips=chips.filter(c=>(c.dataset.value||'')!=='');
            if(sizeChips.length<2)return;
            sizeChips.sort((a,b)=>shoeSizeCompare(a.dataset.value,b.dataset.value));
            const systems=[];
            const seenSys=new Set();
            sizeChips.forEach(chip=>{
                const sys=shoeSizeSystem(chip.dataset.value);
                chip.dataset.shoeSys=sys.id;
                if(!seenSys.has(sys.id)){seenSys.add(sys.id);systems.push(sys);}
            });
            const frag=document.createDocumentFragment();
            if(allChip)frag.appendChild(allChip);
            let curSys=null;
            sizeChips.forEach(chip=>{
                const sysId=chip.dataset.shoeSys;
                if(systems.length>=2&&sysId!==curSys){
                    curSys=sysId;
                    const info=systems.find(s=>s.id===sysId);
                    const heading=document.createElement('span');
                    heading.className='shoe-sys-heading';
                    heading.dataset.shoeSysHeading=sysId;
                    heading.textContent=info?info.label:sysId;
                    frag.appendChild(heading);
                }
                frag.appendChild(chip);
            });
            box.replaceChildren(frag);
            box.dataset.shoeGrouped='1';
            if(systems.length>=2&&box.parentNode){
                const tabs=document.createElement('div');
                tabs.className='shoe-sys-tabs';
                tabs.setAttribute('role','group');
                tabs.setAttribute('aria-label','Shoe sizing system');
                const makeTab=(id,label)=>{
                    const btn=document.createElement('button');
                    btn.type='button';
                    btn.className='shoe-sys-tab'+(id==='all'?' active':'');
                    btn.dataset.shoeSysTab=id;
                    btn.setAttribute('aria-pressed',String(id==='all'));
                    btn.textContent=label;
                    btn.addEventListener('click',()=>{activeShoeSys=id;syncShoeSystems();});
                    return btn;
                };
                tabs.appendChild(makeTab('all','All'));
                systems.forEach(sys=>tabs.appendChild(makeTab(sys.id,sys.short)));
                box.parentNode.insertBefore(tabs,box);
                shoeSysTabsEl=tabs;
            }
            syncShoeSystems();
        }
        return {
            // One value reads back as a string (older links and callers), several as a list.
            capture(){const out={};Object.keys(selected).forEach(k=>{out[k]=selected[k].length===1?selected[k][0]:[...selected[k]];});return out;},
            restore,
            clear(){restore({});},
            decode(params){const result={};fields.forEach(f=>{const v=params.get(f.param);if(v)result[f.key]=v;});return clean(result);},
            encode(params,value){const result=clean(value);fields.forEach(f=>{if(result[f.key])params.set(f.param,result[f.key].join(','));});},
            allows(url,part,value,ranges){
                const picked=value===undefined?selected:clean(value);
                const effectivePart=part===undefined?((config.items||{})[url]||{}).part:part;
                const applicable=fields.some(f=>narrowed(f,picked)&&applies(f,effectivePart));
                return !applicable||options(url,picked,ranges,effectivePart).length>0;
            },
            // Metadata for the existing active-filter/zero-result UI. Facet
            // labels and values remain owned by each sport's configuration.
            actions(part){return fields.filter(f=>part===undefined||part==='all'||applies(f,part)).flatMap(f=>(selected[f.key]||[]).map(value=>{
                const remaining={...selected,[f.key]:selected[f.key].filter(v=>v!==value)};
                if(!remaining[f.key].length)delete remaining[f.key];
                return {key:'technical:'+f.key+':'+value,label:f.label+': '+(value==='all'?'All':value),remaining};
            }));},
            sync,
            syncShoeSystems,
            mainValues,
            resolve,
            typedSelection(specs){
                return Object.fromEntries(fields.filter(field=>specs[field.param])
                    .map(field=>[field.key,specs[field.param]]));
            },
            typedPartAllows(part,specs){
                return fields.every(field=>!specs[field.param]||applies(field,part));
            },
            paintSelection(part,search){showingMain=mainValues(part,search).length>0;paint();},
            kindValues(part){
                if(!kind||part==='all'||!applies(kind,part))return [];
                if(!kindByPart.has(part)){
                    const values=new Set();
                    Object.values(config.items||{}).forEach(item=>{
                        if(item.part!==part)return;
                        (item.offers||[]).forEach(offer=>
                            ((offer.specs||{}).kind||[]).forEach(value=>values.add(String(value))));
                    });
                    kindByPart.set(part,kind.values.filter(value=>values.has(value)));
                }
                return kindByPart.get(part);
            },
            // Live chip counts, like Skate's: each field counts the listings
            // that pass every other filter (brand, store, type, price and the
            // other spec picks), by the values of their matching offers.
            // ``matches(row, technical)`` is the page's own filter test.
            counts(rows,matches,ranges,part,search){
                const out={},cache={},itemsMap=config.items||{};
                const hasRanges=!!(ranges&&(ranges.priceMin!=null||ranges.priceMax!=null||ranges.discountMin!=null||ranges.discountMax!=null));
                const rangeOffers=new Map();
                function offersFor(url){
                    let list=rangeOffers.get(url);
                    if(list!==undefined)return list;
                    const item=itemsMap[url];
                    if(!item||!item.offers||!item.offers.length){rangeOffers.set(url,null);return null;}
                    if(!hasRanges){
                        list=item.offers.every(o=>o.available!==false)?item.offers:item.offers.filter(o=>o.available!==false);
                    } else {
                        list=item.offers.filter(o=>o.available!==false&&inRange(o,ranges));
                    }
                    rangeOffers.set(url,list.length?list:null);
                    return list.length?list:null;
                }
                for(let fi=0;fi<fields.length;fi++){
                    const f=fields[fi];
                    if(part&&part!=='all'&&!applies(f,part)){out[f.key]={'':0};continue;}
                    const rest={...selected};delete rest[f.key];
                    if(f.main)rest[f.key]=['all']; // Count this field without its implicit Main selection.
                    const effective=resolve(part,search,rest);
                    const cacheKey=JSON.stringify(rest);
                    let passing=cache[cacheKey];
                    if(!passing){
                        passing=[];
                        for(let ri=0;ri<rows.length;ri++){
                            if(matches(rows[ri],rest))passing.push(rows[ri]);
                        }
                        cache[cacheKey]=passing;
                    }
                    const narrowedFields=fields.filter(g=>narrowed(g,effective));
                    const pickedSets=narrowedFields.length?narrowedFields.map(g=>({field:g,set:new Set(effective[g.key])})):null;
                    const mainSet=f.main?new Set(f.main):null;
                    const tally={'':0};
                    for(let pi=0;pi<passing.length;pi++){
                        const row=passing[pi];
                        if(!applies(f,row.part))continue;
                        const offers=offersFor(row.url);
                        if(!offers)continue;
                        const itemPart=row.part||itemsMap[row.url].part;
                        let values=null;
                        for(let oi=0;oi<offers.length;oi++){
                            const offer=offers[oi];
                            const specs=offer.specs;
                            if(!specs)continue;
                            const fv=specs[f.key];
                            if(!fv||!fv.length)continue;
                            if(pickedSets){
                                let ok=true;
                                for(let j=0;j<pickedSets.length;j++){
                                    const entry=pickedSets[j];
                                    if(!applies(entry.field,itemPart))continue;
                                    const ov=specs[entry.field.key];
                                    if(!ov||!ov.length){ok=false;break;}
                                    let hit=false;
                                    for(let k=0;k<ov.length;k++){if(entry.set.has(ov[k])){hit=true;break;}}
                                    if(!hit){ok=false;break;}
                                }
                                if(!ok)continue;
                            }
                            if(!values)values=new Set();
                            for(let k=0;k<fv.length;k++)values.add(String(fv[k]));
                        }
                        if(!values)continue;
                        tally['']+=1;
                        let hitMain=false;
                        values.forEach(v=>{
                            tally[v]=(tally[v]||0)+1;
                            if(mainSet&&mainSet.has(v))hitMain=true;
                        });
                        if(hitMain)tally.main=(tally.main||0)+1;
                    }
                    out[f.key]=tally;
                }
                return out;
            },
            offers(url,part){
                const item=(config.items||{})[url];
                if(!item||!item.offers||!item.offers.length)return [];
                const effectivePart=part===undefined?item.part:part;
                if(effectivePart&&item.part&&effectivePart!==item.part)return [];
                const live=item.offers.every(o=>o.available!==false)?item.offers:item.offers.filter(o=>o.available!==false);
                return live.map(o=>{
                    const copy={price:Number(o.price),compare:Number(o.compare),specs:o.specs||{}};
                    if(o.vid)copy.vid=String(o.vid);
                    if(o.size_label)copy.size_label=String(o.size_label);
                    return copy;
                });
            },
            price(url,value,ranges,part){
                const picked=value===undefined?selected:clean(value);
                if(!active(url,picked,part).length)return null;
                const offers=options(url,picked,ranges,part).filter(o=>Number.isFinite(Number(o.price))&&Number(o.price)>0&&Number(o.compare)>Number(o.price));
                if(!offers.length)return null;
                const best=offers.reduce((a,b)=>Number(a.price)<=Number(b.price)?a:b);
                const out={price:Number(best.price),compare:Number(best.compare)};
                if(best.vid)out.vid=String(best.vid);
                if(best.size_label)out.size_label=String(best.size_label);
                return out;
            },
            offerUrl(url,offer){
                const base=String(url||''),vid=offer&&offer.vid?String(offer.vid).trim():'';
                if(!vid||!/^\d+$/.test(vid)||!base.includes('/products/')||base.includes('?'))return '';
                return base+'?variant='+vid;
            },
            paintLink(node,offer){
                const next=this.offerUrl(node&&node.dataset&&node.dataset.url,offer);
                if(node&&node.dataset)node.dataset.activeLink=next;
                const link=node&&typeof node.querySelector==='function'&&node.querySelector('.card-store-link, .product-link');
                if(!link)return;
                if(link.dataset.baseHref===undefined)link.dataset.baseHref=link.getAttribute('href')||'';
                const href=next||link.dataset.baseHref;
                if(href)link.setAttribute('href',href);
            },
            paintCompare(node,offer){
                if(node.dataset.techCompareBase===undefined)node.dataset.techCompareBase=node.dataset.original||'';
                node.dataset.original=offer&&Number.isFinite(offer.compare)?String(offer.compare):node.dataset.techCompareBase;
                const was=node.querySelector('.was-price, .avg-price');
                if(!was||!/^Was\s/.test(was.dataset.techBaseText||was.textContent))return;
                if(!was.dataset.techBaseText)was.dataset.techBaseText=was.textContent;
                const symbol=was.dataset.techBaseText.includes('€')?'€':'$';
                was.textContent=offer&&Number.isFinite(offer.compare)?'Was '+symbol+offer.compare.toFixed(2):was.dataset.techBaseText;
            },
            mount(document){
                doc=document;initShoeSizeGroups(doc);restore(selected);sync((doc.getElementById("partSelect")||{}).value||"all");
                if(typeof doc.addEventListener==='function')doc.addEventListener('click',event=>{
                    const chip=event.target.closest&&event.target.closest('.tech-chip');
                    if(!chip)return;
                    const key=chip.dataset.techKey;
                    const picked=new Set(selected[key]||[]);
                    if(chip.dataset.value==='all'&&key==='kind'&&kind?.main){
                        picked.clear();if(showingMain)picked.add('all');
                    }
                    else if(chip.dataset.value==='')picked.clear();
                    else if(chip.hasAttribute('data-exclusive')){picked.clear();picked.add(chip.dataset.value);}
                    else if(picked.delete('all'))picked.add(chip.dataset.value);
                    else if(picked.has(chip.dataset.value))picked.delete(chip.dataset.value);
                    else picked.add(chip.dataset.value);
                    const next={...selected};
                    if(picked.size)next[key]=Array.from(picked);else delete next[key];
                    selected=clean(next);paint();syncShoeSystems();
                    if(typeof applyFilters==='function')applyFilters();
                });
            }
        };
    };
});
