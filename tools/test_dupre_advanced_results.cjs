// Optional local regression for the standalone match report. Run from the
// repository root with Node and jsdom available. No server is needed.
"use strict";
const {JSDOM,VirtualConsole} = require("jsdom");
const fs=require("node:fs");
const assert=require("node:assert/strict");
const path=require("node:path");
const html=fs.readFileSync("docs/ai/advanced-matches.html","utf8");
const bundle=fs.readFileSync(process.argv[2] || "tools/dupre_engine/advanced/matches.js","utf8");
const prefix="window.dupreMatches = ";
assert.ok(bundle.startsWith(prefix) && bundle.endsWith(";\n"));
const data=JSON.parse(bundle.slice(prefix.length,-2));
const log=new VirtualConsole();
const errors=[];
log.on("jsdomError",e=>{errors.push(e);console.error(e.stack)});
const external='<script src="../../tools/dupre_engine/advanced/matches.js"></script>';
assert.ok(html.includes(external));
const dom=new JSDOM(html.replace(external,""),{
  runScripts:"dangerously",
  beforeParse(window){ window.dupreMatches=data; },
  url:"file://"+path.resolve("docs/ai/advanced-matches.html"),
  virtualConsole:log
});
const {window:w}=dom;
const d=w.document;
const at=id=>d.getElementById(id);
function fire(id,value,type="change") {
 if(typeof value==="boolean") at(id).checked=value;
 else at(id).value=String(value);
 at(id).dispatchEvent(new w.Event(type));
 assert.equal(errors.length,0);
}
assert.equal(at("report").hidden,false);
assert.equal(at("problem").hidden,true);
const dataset=w.dupreMatches.games;
const seen=new Set();
let examined=0,totals=0;
for(const section of at("panel").options) {
 const key=section.value;
 const scope=dataset.filter(g=>g.series===key);
 for(const variant of new Set(scope.map(g=>g.start))) {
  fire("panel",key);
  fire("preset",variant==="preset");
  fire("army","");
  const games=scope.filter(g=>g.start===variant);
  assert.equal(at("games").children.length,games.length);
  console.log(key,variant,games.length,at("outcome").textContent,at("limits").textContent);
  assert.equal(at("outcome").children[0].firstChild.textContent,String(games.filter(g=>g.outcome==="advanced").length));
  assert.equal(at("outcome").children[1].firstChild.textContent,String(games.filter(g=>["regular","openings"].includes(g.outcome)).length));
  assert.equal(at("outcome").lastChild.firstChild.textContent,String(games.filter(g=>g.outcome==="unfinished").length));
  assert.equal(at("before").hidden,variant==="developed");
  const available=Array.from(at("army").options,e=>e.value);
  for(const king of available.slice(1)) {
   fire("army",king);
   const labels=games.filter(g=>g[g.side]===king);
   assert.equal(at("games").children.length,labels.length);
   assert.equal(at("games").querySelectorAll("tr.current").length,1);
   for(const row of at("games").children) {
    const game=labels.find(g=>g.id===row.dataset.id);
    row.querySelector("button").click();
    assert.ok(row.classList.contains("current"));
    assert.equal(at("slider").max,String(game.turns.length));
    assert.equal(at("bars").children.length,game.turns.length+1);
    assert.equal(at("games").querySelectorAll('[aria-pressed="true"]').length,1);
    seen.add(game.start+"."+game.id);
    const steps=game.turns;
    for(const [i,t]of steps.entries()) {
      fire("slider",i+1,"input");
      assert.ok(at("turn").textContent.endsWith(t[1]));
      assert.ok(at("why").textContent.endsWith((t[2]/1e6).toFixed(3)+" s"));
      assert.equal(at("why").textContent.includes("undefined"),false);
      assert.equal(at("why").classList.contains("warning"),t[2]>7e6);
      if(typeof t[3]==="number")assert.ok(at("why").textContent.startsWith(t[3]+" pl"));
      assert.equal(at("turn").textContent.includes("Advanced"),Boolean(t[0]));
      examined++;
    }
   }
  }
  totals+=games.reduce((n,g)=>n+g.turns.length,0);
 }
}
assert.equal(errors.length,0);
assert.equal(seen.size,dataset.length);
assert.equal(examined,totals);
console.log("Report controls passed",seen.size,"games",examined,"decisions.");
w.close();
