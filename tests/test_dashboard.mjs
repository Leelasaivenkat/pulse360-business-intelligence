import fs from "node:fs";import vm from "node:vm";import assert from "node:assert/strict";
const html=fs.readFileSync(new URL("../index.html", import.meta.url),"utf8");
const code=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const ctx=vm.createContext({console});vm.runInContext(code,ctx);
const P=ctx.Pulse;
const all={language:"all",hour:"all",channel:"all",capacity:20,fill:60};
const a=P.summarize("2026-10",all),b=P.summarize("2026-11",all);
assert.equal(a.visitors,35000);assert.equal(b.visitors,50000);assert.equal(b.accepted,3500);
assert.equal(b.completed,2800);assert.equal(b.gross,140000);assert.equal(b.refunds,4550);assert.equal(b.net,135450);
assert.equal(b.unaccepted,2500);assert.equal(b.cancelled+b.late_cancelled,700);
assert.equal(b.acceptance,3500/6000);
let checked=0;
for(const language of ["all",...P.DATA.languages])for(const hour of ["all",...Array.from({length:24},(_,i)=>String(i))])for(const channel of ["all",...P.DATA.channels]){
 const f={...all,language,hour,channel}; const m=P.summarize("2026-11",f);
 assert.equal(m.requests,m.accepted+m.unaccepted);assert.equal(m.accepted,m.completed+m.cancelled+m.late_cancelled);assert.equal(m.gross,m.completed*50);
 for(const page of ["executive","conversion","staffing","finance","scenario"]){
  const markup=P.pageHTML(page,f);
  assert(markup.includes("panel"));assert(!/NaN|Infinity/.test(markup));checked++;
 }
 const s=P.scenario(f,20,60);
 if(channel==="all"){
  assert(s.recovered>=0&&s.recovered<=m.unaccepted+1e-9);
  assert(s.newCompleted<=m.requests+1e-9);assert.equal(P.scenario(f,0,60).extraGross,0);
  assert(P.scenario(f,40,60).extraGross>=s.extraGross);
 }else assert.equal(s.disabled,true);
}
const report=fs.readFileSync(new URL("../reports/validation.json",import.meta.url),"utf8");
const source=JSON.parse(report);
assert.equal(source.monthly["2026-11"].gross,b.gross);assert.equal(source.monthly["2026-11"].net,b.net);
assert(P.csvText(all).includes("2026-11,50000,12000,6000,3500,2800"));
console.log("PASS: all "+checked+" page/filter render combinations, reconciliation and scenario bounds.");
const s=P.scenario(all,20,60);
console.log("Scenario: "+JSON.stringify({slots:s.slots,additionalSlots:s.extraSlots,recovered:s.recovered,newAcceptance:s.newAcceptance,completed:s.newCompleted,incrementalGross:s.extraGross,totalGross:s.newGross}));
// Tiny DOM contract test (not a real browser rendering engine). Exercise event wiring.
class Element {
 constructor(id=""){this.id=id;this.children=[];this.handlers={};this.dataset={};this.value="";this.classList={toggle:()=>{}};}
 setAttribute(){} appendChild(x){this.children.push(x)} addEventListener(k,fn){this.handlers[k]=fn}
}
const elems=new Map(), get=id=>{if(!elems.has(id))elems.set(id,new Element(id));return elems.get(id);};
const buttons=["executive","conversion","staffing","finance","scenario"].map(page=>{const e=new Element();e.dataset.page=page;return e;});
const doc={getElementById:get,querySelectorAll:()=>buttons,createElement:()=>new Element()};
const ui=vm.createContext({console,document:doc});vm.runInContext(code,ui);
assert(get("title").textContent.includes("traffic"));
get("language").handlers.change({target:{value:"Telugu"}});
assert(get("scope").textContent.includes("Telugu"));
buttons[2].handlers.click();assert(get("content").innerHTML.includes("Acceptance rate by hour"));
buttons[4].handlers.click();assert(get("title").textContent.includes("capacity"));
get("capacity-slider").handlers.input({target:{value:"40"}});assert.equal(get("cap-output").textContent,"40%");
get("reset").handlers.click();assert.equal(ui.Pulse.state.language,"all");assert.equal(ui.Pulse.state.capacity,20);
assert(get("scenario-output").innerHTML.includes("Incremental gross receipts"));
console.log("PASS: simulated DOM event wiring for navigation, language filter, slider and reset; not browser pixels.");
