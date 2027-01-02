// Worldwide airport name box on the zfwhh page. Names come from zfwhh_world_airports.txt.
(function(){
  "use strict";
  const input=document.getElementById("worldInput"),status=document.getElementById("worldStatus"),results=document.getElementById("worldResults");
  let index=null,codes=null,loading=null,timer=null,held="";
  function day(iso){const p=iso.split("-").map(Number);return new Date(p[0],p[1]-1,p[2]).toLocaleDateString("en-US",{month:"short",day:"numeric",year:"numeric"})}
  function load(){
    if(!loading)loading=fetch("zfwhh_world_airports.txt",{cache:"no-cache"})
      .then(r=>{if(!r.ok)throw new Error("HTTP "+r.status);return r.text()}).then(parse)
      .catch(error=>{console.warn("Airport names failed to load:",error);loading=null;throw error});
    return loading;
  }
  // Lines: main code, IATA, FAA/Canadian code, other codes, name, city, place number.
  function parse(text){
    index=new Map();
    const parts=text.replace(/\n$/,"").split("\n\n"),dates=parts.shift().split("\t");
    document.getElementById("worldNote").textContent="Reference only. US: FAA data effective "+day(dates[0])+". Other countries: OurAirports, "+day(dates[1])+".";
    const places=parts[0].split("\n").map(l=>l.split("\t"));
    parts[1].split("\n").forEach(line=>{
      const f=line.split("\t"),p=places[f[6]]||["",""];
      const rec={code:f[0],iata:f[1],local:f[2],name:f[4],place:[f[5],p[0],p[1]].filter(Boolean).join(", "),faa:f[7]==="F",nav:f[8],closed:f[9]==="closed"};
      const rank=new Map();
      [f[0],f[1],f[2],...f[3].split(" ")].forEach((c,i)=>{if(c&&!rank.has(c))rank.set(c,i)});
      rank.forEach((n,c)=>{if(!index.has(c))index.set(c,[]);index.get(c).push([n,rec])});
    });
    codes=[...index.keys()];
  }
  const longer=c=>codes.some(k=>k.length>c.length&&k.startsWith(c));
  function el(cls,text){const d=document.createElement("div");d.className=cls;d.textContent=text;return d}
  function show(list,typed){
    results.textContent="";
    list.forEach(([,rec])=>{
      const row=el("world-row",""),info=el("","");
      row.append(el("world-code",typed),info);
      info.append(el("world-name",rec.name),el("world-place",rec.place));
      const other=[];
      if(rec.code&&rec.code!==typed)other.push("ICAO/ID "+rec.code);
      if(rec.iata&&rec.iata!==typed)other.push("IATA "+rec.iata);
      if(rec.local&&rec.local!==typed&&rec.local!==rec.iata&&rec.local!==rec.code)other.push("Local "+rec.local);
      if(other.length)info.append(el("world-codes",other.join("  |  ")));
      const meta=el("world-codes",(rec.faa?"Source: FAA":"Source: OurAirports")+(rec.closed?"  |  Closed indefinitely":""));
      if(rec.nav){
        const link=document.createElement("a");
        link.className="world-link";link.textContent="Open in AirNav";
        link.href="https://www.airnav.com/airport/"+encodeURIComponent(rec.nav);
        link.target="_blank";link.rel="noopener noreferrer";
        row.append(link);
      }
      info.append(meta);
      results.append(row);
    });
  }
  function say(text,color){status.textContent=text;status.style.color=color||""}
  function clearLater(ms){clearTimeout(timer);const was=input.value;timer=setTimeout(()=>{if(input.value===was){input.value="";held=""}},ms)}
  function search(enter){
    clearTimeout(timer);
    if(!index){
      say("Loading airport names...");
      load().then(()=>{if(input.value)search(enter);else say("3 or 4 characters")},()=>say("Airport names could not load. Type again to retry.","var(--red)"));
      return;
    }
    let typed=input.value.toUpperCase().replace(/[^A-Z0-9]/g,"");
    // A character that can't extend the code still in the box starts a new one.
    if(held&&typed.length===held.length+1&&typed.startsWith(held)&&!index.has(typed)&&!longer(typed))typed=typed.slice(-1);
    held="";
    if(input.value!==typed)input.value=typed;
    if(typed.length<3){if(typed)say("3 or 4 characters");return}
    const list=(index.get(typed)||[]).slice().sort((a,b)=>a[0]-b[0]);
    show(list,typed);
    if(list.length){
      say(list.length>1?list.length+" airports use "+typed:typed+" found",list.length>1?"var(--amber)":"var(--green)");
      held=typed;clearLater(longer(typed)?8000:1000);
    }else if(!enter&&longer(typed)){say(typed+"...");clearLater(8000)}
    else{say(typed+" not found","var(--red)");clearLater(1000)}
  }
  input.addEventListener("focus",()=>{load().catch(()=>{})});
  input.addEventListener("input",()=>search(false));
  input.addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();if(input.value.trim())search(true)}});
  document.getElementById("logoutButton").addEventListener("click",()=>{clearTimeout(timer);held="";input.value="";results.textContent="";say("3 or 4 characters")});
})();
