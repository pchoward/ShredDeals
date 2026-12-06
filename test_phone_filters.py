"""Phone sheet presentation does not introduce another filter engine."""
import json
from pathlib import Path
import subprocess
import unittest

from report import build_report_html

ROOT = Path(__file__).resolve().parent


class PhoneFilterTests(unittest.TestCase):
    def test_top_eight_brands_use_live_counts_with_stable_ties(self):
        script = r"""
const assert=require('node:assert/strict');const {topBrands}=require('./phone-filters.js');
const rows=Array.from({length:12},(_,i)=>({key:'brand-'+i,count:i%4,order:i}));
assert.deepEqual(topBrands(rows),['brand-3','brand-7','brand-11','brand-2','brand-6','brand-10','brand-1','brand-5']);
assert.deepEqual(topBrands([{key:'none',count:0,order:0}]),[]);
assert.deepEqual(rows.map(r=>r.key),Array.from({length:12},(_,i)=>'brand-'+i),'ranking cannot mutate catalog order');
"""
        result = subprocess.run(['node','-e',script],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_report_embeds_phone_controller_without_new_filter_parameters(self):
        item={'name':'Satori Wheels 52mm Brian Delatorre Artist Conical Red Swirl',
              'part':'Wheels','store':'TGM','url':'https://example.test/wheel','price_new':20,'price_old':40}
        html=build_report_html({'TGM_Wheels':[item]},{},{},set(),generated_at='2026-11-12T00:00:00+00:00')
        self.assertIn('root.ShredPhoneFilters=api',html)
        self.assertIn('id="filterDrawer"',html)
        self.assertIn('id="brandSelect"',html)
        self.assertIn('id="clearAll"',html)
        self.assertIn('id="statusCounts"',html)
        self.assertNotIn('name="phoneFilters"',html)
        self.assertIn('@media (max-width:640px)',html)

    def test_embedded_filters_button_stays_in_toolbar_when_bridge_loads_after_mount(self):
        script = r"""
const assert=require('node:assert/strict');const {mount}=require('./phone-filters.js');
function el(tag,attrs={}){
  const node={tagName:tag.toUpperCase(),className:'',children:[],dataset:{},style:{},attributes:{},
    parentNode:null,nextSibling:null,
    classList:{_s:new Set(),add(...a){a.forEach(x=>this._s.add(x));},remove(...a){a.forEach(x=>this._s.delete(x));},
      toggle(x,v){if(v===undefined)v=!this._s.has(x);if(v)this._s.add(x);else this._s.delete(x);},
      contains(x){return this._s.has(x);}},
    appendChild(c){if(c.parentNode)c.parentNode.removeChild(c);c.parentNode=this;this.children.push(c);return c;},
    append(...a){a.forEach(c=>this.appendChild(c));},prepend(c){if(c.parentNode)c.parentNode.removeChild(c);c.parentNode=this;this.children.unshift(c);},
    insertBefore(c,ref){if(c.parentNode)c.parentNode.removeChild(c);c.parentNode=this;const i=ref?this.children.indexOf(ref):-1;if(i<0)this.children.push(c);else this.children.splice(i,0,c);return c;},
    removeChild(c){const i=this.children.indexOf(c);if(i>=0)this.children.splice(i,1);c.parentNode=null;},
    remove(){if(this.parentNode)this.parentNode.removeChild(this);},
    after(c){if(this.parentNode)this.parentNode.appendChild(c);},
    setAttribute(k,v){this.attributes[k]=String(v);},getAttribute(k){return this.attributes[k]??null;},removeAttribute(k){delete this.attributes[k];},
    addEventListener(){},querySelector(){return null;},querySelectorAll(){return [];},focus(){},getClientRects(){return [];},
    ...attrs};
  return node;
}
const topnav=el('div'), toolbar=el('div'), drawer=el('aside'), head=el('div'), show=el('button'), clear=el('button'), close=el('button');
const filtersOpen=el('button'), group=el('button'), changeLine=el('div'), brands=el('div'), brandSearch=el('input');
topnav.appendChild(filtersOpen); toolbar.appendChild(group); toolbar.appendChild(changeLine);
drawer.append(head, show, clear);
drawer.querySelector=s=>s==='.drawer-head'?head:s==='.show-results'?show:null;
const byId={filterDrawer:drawer,filtersClose:close,clearAll:clear,filtersOpen,groupToggle:group,changeLine,brandList:brands,brandSearch};
const doc={documentElement:el('html'),body:el('body'),getElementById:id=>byId[id]||null,
  querySelector:s=>s==='.tool-display'?toolbar:null,querySelectorAll:()=>[],createElement:t=>el(t),addEventListener(){}};
const win={document:doc,parent:null,location:{origin:'http://test',href:'http://test/'},
  matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener(){},queueMicrotask:fn=>fn(),requestAnimationFrame:fn=>fn()};
win.parent=win;
const ctrl=mount(win,{count:()=>10,section(){},query:()=>'',restore(){},results(){}});
// Simulate skate-bridge.js running after ShredPhoneFilters.mount() on a fast-parsing page:
toolbar.appendChild(filtersOpen);
doc.documentElement.classList.add('shred-embedded');
ctrl.sync();
assert.equal(filtersOpen.parentNode,toolbar,'#filtersOpen must remain in .tool-display when shred-embedded is active');
"""
        result = subprocess.run(['node','-e',script],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
