DBI.interactiveModels = (() => {
  const esc=value=>String(value).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll('"',"&quot;");
  const action=(name,...args)=>`DBI.modelAction(this,'${name}'${args.map(v=>`,${JSON.stringify(v).replaceAll('"',"'")}`).join("")})`;
  const button=(label,name,...args)=>`<button type="button" onclick="${action(name,...args)}">${esc(label)}</button>`;
  const choice=(key,value,label,selected)=>`<button type="button" class="${selected===value?"is-selected":""}" aria-pressed="${selected===value}" onclick="${action("set",key,value)}">${esc(label)}</button>`;
  const slider=(key,label,value,min,max,step=1)=>`<label for="live-${key}">${esc(label)}: <output>${value}</output></label><input id="live-${key}" type="range" min="${min}" max="${max}" step="${step}" value="${value}" oninput="DBI.modelAction(this,'set','${key}',Number(this.value))">`;
  const note=text=>`<p class="model-readout" data-outcome>${esc(text)}</p>`;
  const measure=document.createElement("canvas").getContext("2d");
  if(!measure)throw new Error("Diagram text measurement requires a browser with Canvas 2D support.");
  measure.font="650 12px system-ui";
  function boxes(items,title) {
    const width=760, gap=20, boxWidth=(width-gap*(items.length+1))/items.length;
    const lines=items.map(item=>item.lines.flatMap(text=>{
      const words=String(text).split(" "),result=[];let line="";
      for(const word of words){
        if(measure.measureText((line+" "+word).trim()).width>boxWidth-28&&line){result.push(line);line="";}
        if(measure.measureText(word).width>boxWidth-28) {
          let chunk="";
          for(const char of word){if(measure.measureText(chunk+char).width>boxWidth-28&&chunk){result.push(chunk);chunk="";}chunk+=char;}
          line=chunk;
        } else line+=(line?" ":"")+word;
      }
      if(line)result.push(line);return result;
    }));
    const height=Math.max(...lines.map(l=>l.length))*22+70;
    return `<div class="model-scroll"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(title)}">${items.map((item,i)=>{
      const x=gap+i*(boxWidth+gap);
      return `<rect x="${x}" y="20" width="${boxWidth}" height="${height-40}" class="${item.kind??"svg-box-white"}"/>${lines[i].map((line,j)=>`<text x="${x+boxWidth/2}" y="${48+j*22}" text-anchor="middle" class="svg-title">${esc(line)}</text>`).join("")}${i<items.length-1?`<path d="M${x+boxWidth} ${height/2} L${x+boxWidth+gap} ${height/2}" class="svg-arrow-blue"/>`:""}`;
    }).join("")}</svg></div>`;
  }
  function hash(text,seed=2166136261) {
    let h=seed>>>0;
    for(const byte of new TextEncoder().encode(text)){h^=byte;h=Math.imul(h,16777619)>>>0;}
    return h>>>0;
  }
  function bloom(state) {
    const positions=key=>Array.from({length:state.hashes},(_,i)=>hash(key,2166136261+i*104729)%state.bits);
    const bits=Array(state.bits).fill(0);
    for(const key of state.keys)for(const p of positions(key))bits[p]=1;
    const query=state.query.trim(),probe=positions(query);
    return {bits,probe,mayContain:probe.every(p=>bits[p]===1),present:state.keys.includes(query),positions};
  }
  function bw(state) {
    const base=state.base??["k02","k08","k12","k20"];
    const operations=state.operations??[];
    const visible=new Set(base);
    for(const op of operations){if(op.kind==="insert")visible.add(op.key);else visible.delete(op.key);}
    return {base,deltas:operations.slice().reverse(),visible:[...visible].sort(),version:state.version??0};
  }
  function logView(state) {
    const index=new Map();
    for(const r of state.records)index.set(r.key,r);
    return {index,live:state.records.filter(r=>index.get(r.key)===r),obsolete:state.records.filter(r=>index.get(r.key)!==r)};
  }
  function btree(state) {
    if(state.mode==="merge") {
      return state.step===0?{parent:[40],left:[12,25],right:[55]}:
        state.step===1?{parent:[40],left:[12,25,40,55],right:[]}:
        {parent:[],left:[12,25,40,55],right:null};
    }
    return state.step===0?{parent:[],left:[10,22,35],right:null}:
      state.step===1?{parent:[],left:[10,22,35,48],right:null}:
      {parent:state.step===3?[35]:[],left:[10,22],right:[35,48]};
  }
  function btreeGraphic(state,tree) {
    const merge=state.mode==="merge",collapsed=merge&&state.step===2,splitVisible=!merge&&state.step>=2;
    const node=(x,y,label,keys,kind)=>`<rect x="${x}" y="${y}" width="260" height="64" class="${kind}"/><text x="${x+130}" y="${y+25}" text-anchor="middle" class="svg-title">${label}</text><text x="${x+130}" y="${y+47}" text-anchor="middle" class="svg-mono">[${keys.join(", ")}]</text>`;
    const link=(x1,y1,x2,y2)=>`<path d="M${x1} ${y1} L${x2} ${y2}" class="svg-arrow-blue" marker-end="url(#tree-arrow)"/>`;
    let body;
    if(collapsed)body=node(250,130,"Merged nonleaf root",tree.left,"svg-box-green")+`<text x="380" y="70" text-anchor="middle" class="svg-sub">Empty parent and right page reclaimed</text>`;
    else {
      body=node(250,20,tree.parent.length?"Parent routing separators":"Parent: single child / pending split",tree.parent,"svg-box-accent");
      body+=node(50,150,merge?"Left nonleaf":state.step===1?"Leaf + pending insert":"Left leaf",tree.left,"svg-box-green")+link(330,84,180,144);
      if(tree.right!==null)body+=node(450,150,merge?"Right nonleaf":"Right leaf",tree.right,"svg-box-purple");
      if(merge||state.step===3)body+=link(430,84,580,144);
      if(splitVisible)body+=link(310,182,445,182);
      if(state.step===1&&merge||state.step===2&&!merge)body+=`<text x="380" y="255" text-anchor="middle" class="svg-sub">Protected rewrite: finish routing updates before exposing this state</text>`;
    }
    return `<div class="model-scroll"><svg viewBox="0 0 760 280" role="img" aria-label="${merge?"Nonleaf merge and root collapse":"B+-tree leaf split with parent and sibling links"}"><defs><marker id="tree-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 1 L10 5 L0 9 Z" fill="var(--primary)"/></marker></defs>${body}</svg></div>`;
  }
  function makeStorage(id) {
    if(!["btree_ops","bw_tree","bloom_rum","unordered_lsm"].includes(id))return null;
    const state=id==="btree_ops"?{mode:"split",step:0,fanout:16}:
      id==="bw_tree"?{step:0,race:false,base:["k02","k08","k12","k20"],operations:[],version:0}:
      id==="bloom_rum"?{bits:16,hashes:3,keys:["user:101","user:204","order:77"],query:"ghost:99",error:""}:
      {mode:"bitcask",records:[{key:"k1",version:1,offset:0},{key:"k2",version:1,offset:32}],selected:null};
    const initial=structuredClone(state);
    function reset(){for(const key of Object.keys(state))delete state[key];Object.assign(state,structuredClone(initial));}
    function perform(name,args) {
      if(id==="bloom_rum") {
        if(name==="bloomQuery"){state.query=args[0];state.error="";return true;}
        if(name==="bloomAdd") {
          const key=String(args[0]).trim();
          if(!key||key.length>40){state.error="Enter a key of 1–40 characters.";return true;}
          if(!state.keys.includes(key))state.keys.push(key);
          state.query=key;state.error="";return true;
        }
        if(name==="bloomCollision") {
          const b=bloom(state);
          const found=Array.from({length:2000},(_,i)=>`missing:${i}`).find(k=>!state.keys.includes(k)&&b.positions(k).every(p=>b.bits[p]));
          if(found){state.query=found;state.error="";}else state.error="No false positive found in this bounded search. Reduce bits or insert more keys.";
          return true;
        }
      }
      if(id==="bw_tree") {
        if(name==="bwPrepend"){
          if(state.operations.length>=3)return true;
          const op=state.version===0?{kind:"delete",key:"k08"}:{kind:"insert",key:`k${13+state.version*2}`};
          state.operations.push(op);state.version++;state.step=Math.min(3,state.step+1);state.race=false;return true;
        }
        if(name==="bwRace"){
          const expected=state.version;
          state.raceExpected=expected;
          state.operations.push({kind:"insert",key:"k15"});state.version++;
          state.race=state.version!==expected;state.step=2;return true;
        }
        if(name==="bwConsolidate"){state.base=bw(state).visible;state.operations=[];state.version++;state.step=4;return true;}
      }
      if(id==="unordered_lsm") {
        if(name==="logUpdate"){const view=logView(state);state.records.push({key:"k1",version:view.index.get("k1").version+1,offset:state.records.length*32});return true;}
        if(name==="logRead"){state.selected=logView(state).index.get("k1").offset;return true;}
        if(name==="logCollect"){state.records=logView(state).live.map((r,i)=>({...r,offset:i*32}));state.selected=null;return true;}
      }
      return false;
    }
    return {state,native:true,reset,action:perform,render() {
      if(id==="btree_ops") {
        const t=btree(state);
        const controls=choice("mode","split","Node split",state.mode)+choice("mode","merge","Nonleaf merge",state.mode)+choice("mode","layout","Tree layout",state.mode);
        if(state.mode==="layout")return `<div class="model-inputs">${controls}${slider("fanout","Wide-tree fanout",state.fanout,2,128)}</div>${boxes([{lines:["Binary routing","1,024 leaf pages","10 routing levels"]},{lines:["Wide routing","1,024 leaf pages",`${Math.ceil(Math.log(1024)/Math.log(state.fanout))} routing levels at fanout ${state.fanout}`]}],"Idealized fanout comparison")}${note("Full routing-level capacity is computed here; real leaf occupancy and cache effects differ.")}`;
        return `<div class="model-inputs">${controls}</div>${btreeGraphic(state,t)}
        ${note(state.mode==="merge"?["Right underflows; merging fits the four-key capacity.","Move right keys and the parent separator into the left node under structural protection.","Remove the right pointer/page; an empty root can collapse."][Math.min(state.step,2)]:["The leaf has three keys and is full.","Insert 48: four keys now exceed the three-key capacity.","Move [35,48] right; all records remain in the leaves.","Copy separator 35 into the parent; leaf links preserve ordered scans."][state.step])}`;
      }
      if(id==="bw_tree") {
        const view=bw(state);
        return `<div class="model-inputs">${button("+ Prepend Delta (Atomic CAS)","bwPrepend").replace("<button ",`<button ${view.deltas.length>=3?"disabled":""} `)}${button("Race two writers","bwRace").replace("<button ",`<button ${view.deltas.length>=3?"disabled":""} `)}${button("Consolidate Chain → New Base","bwConsolidate")}</div>${boxes([
          {lines:["Mapping table","PID 42",`Head version ${view.version}`],kind:"svg-box-accent"},
          {lines:["Newest deltas",...view.deltas.map(d=>`${d.kind} ${d.key}`),...(view.deltas.length?[]:["No pending deltas"])],kind:"svg-box-purple"},
          {lines:["Base keys",view.base.join(", "),`Visible: ${view.visible.join(", ")}`],kind:"svg-box-green"}
        ],"Bw-tree base and merged view")}${note(state.race&&state.step===2?`Both writers expected head ${state.raceExpected}. Writer A installs k15; B's stale CAS fails and must retry.`:"Read newest deltas over the base. Consolidation preserves the visible keys while shortening the chain.")}`;
      }
      if(id==="bloom_rum") {
        const b=bloom(state),out=state.query.trim()?b.mayContain?(b.present?"Possible match → disk confirms present.":"Possible match → disk finds nothing: an actual false positive."):"A zero probe bit proves this key absent.":"Enter a query key.";
        return `<div class="model-inputs">${slider("bits","Filter bits",state.bits,8,64,8)}${slider("hashes","Hash functions",state.hashes,2,4)}<label for="bloom-key">Query / insert key</label><input id="bloom-key" data-bloom-key value="${esc(state.query)}" maxlength="40" oninput="DBI.modelAction(this,'set','query',this.value)">${button("Insert key","bloomAdd","__input__").replace("'__input__'","this.closest('.model-host').querySelector('[data-bloom-key]').value")}${button("Probe inserted key","bloomQuery",state.keys[0])}${button("Probe absent key","bloomQuery","ghost:99")}${button("Find a false positive","bloomCollision")}</div>
          <div class="bloom-bits" data-bloom-bits>${b.bits.map((bit,i)=>`<div class="bloom-bit ${bit?"is-one":""} ${b.probe.includes(i)?"is-probe":""}">${i}:${bit}</div>`).join("")}</div>
          ${boxes([{lines:["Inserted keys",...state.keys.slice(-5)]},{lines:["Query",state.query,`Probe positions: ${b.probe.join(", ")}`],kind:b.mayContain?"svg-box-purple":"svg-box-green"}],"Computed Bloom filter lookup")}
          ${note(out+" Toy seeded hashes; the bit array is recomputed from every inserted key.")}${state.error?`<p class="notice" role="alert">${esc(state.error)}</p>`:""}`;
      }
      const view=logView(state);
      return `<div class="model-inputs">${choice("mode","bitcask","Bitcask",state.mode)}${choice("mode","wisckey","WiscKey",state.mode)}${button("Update k1","logUpdate")}${button("Read k1","logRead")}${button("Collect old values","logCollect").replace("<button ",`<button ${view.obsolete.length?"":"disabled"} `)}</div>
        ${boxes([{lines:[state.mode==="bitcask"?"RAM keydir":"Sorted key index",...[...view.index].sort(state.mode==="wisckey"?(a,b)=>a[0].localeCompare(b[0]):()=>0).map(([key,r])=>`${key} → offset ${r.offset}`)],kind:"svg-box-accent"},{lines:["Append-only value log",...state.records.slice(-5).map(r=>`${r.offset}: ${r.key}=v${r.version}${view.index.get(r.key)===r?" live":" old"}`)],kind:"svg-box-purple"}],"Key-to-latest-log-record lookup")}
        ${note(state.selected!==null?`Read k1 follows the index to offset ${state.selected}, returning v${view.index.get("k1").version}.`:`${view.obsolete.length} obsolete record(s). Collection keeps latest values and updates relocated offsets; offsets are illustrative.`)}`;
    }};
  }
  function merkle(values) {
    const leaf=values.map((v,i)=>hash(`bucket:${i}=${v}`).toString(16).padStart(8,"0"));
    const branch=[hash(leaf[0]+"|"+leaf[1]).toString(16).padStart(8,"0"),hash(leaf[2]+"|"+leaf[3]).toString(16).padStart(8,"0")];
    return {leaf,branch,root:hash(branch.join("|")).toString(16).padStart(8,"0")};
  }
  function ring(state) {
    const tokens=[{id:"A",position:0},{id:"B",position:25},{id:"C",position:75}];
    const next=[...tokens,{id:"D",position:state.ringPosition??50}].sort((a,b)=>a.position-b.position);
    const owner=(point,nodes)=>(nodes.find(n=>n.position>=point)??nodes[0]).id;
    const keys=Array.from({length:state.ringKeys??32},(_,i)=>({key:`k${i}`,point:(i*37)%100}));
    return {tokens,next,keys,old:keys.map(k=>owner(k.point,tokens)),new:keys.map(k=>owner(k.point,next)),owner};
  }
  function ringHTML(s,added) {
    const r=ring(s),moved=r.keys.filter((k,i)=>r.old[i]!==r.new[i]),migrated=added&&(s.ringStep??2)>=2,nodes=added?r.next:r.tokens;
    const point=position=>({x:220+100*Math.sin(position/100*2*Math.PI),y:130-100*Math.cos(position/100*2*Math.PI)});
    return `<div class="model-inputs">${slider("ringPosition","New node position",s.ringPosition??50,30,70)}${slider("ringKeys","Toy keys",s.ringKeys??32,16,64,16)}</div><div class="model-scroll"><svg viewBox="0 0 760 270" role="img" aria-label="Computed consistent-hash movement"><circle cx="220" cy="130" r="100" fill="none" stroke="var(--outline)" stroke-width="2"/>${r.keys.map((k,i)=>{
      const p=point(k.point);return `<circle cx="${p.x}" cy="${p.y}" r="4" fill="${added&&r.old[i]!==r.new[i]?"var(--error)":"var(--primary)"}"/>`;
    }).join("")}${nodes.map(n=>{const p=point(n.position);return `<circle cx="${p.x}" cy="${p.y}" r="16" fill="var(--primary)"/><text x="${p.x}" y="${p.y+5}" text-anchor="middle" font-size="13" fill="white">${n.id}</text>`;}).join("")}<text x="380" y="70" class="svg-title">${r.keys.length} keys; ${nodes.length} nodes</text><text x="380" y="100" class="svg-title">${added?`${moved.length} keys ${migrated?"moved":"to migrate"}`:"No node added: 0 keys moved"}</text><text x="380" y="130" class="svg-title">B → D interval changes C → D</text><text x="380" y="160" class="svg-sub">Red dots: changed owner</text><text x="380" y="190" class="svg-sub">${migrated?"New ownership active":"Original ownership / migration plan"}</text></svg></div>${note(`Adding D at ${s.ringPosition??50} ${added?"changes":"would change"} ${moved.length}/${r.keys.length} owners in this actual toy mapping, not an assumed K/n percentage.`)}`;
  }
  function augment(diagram,adapter) {
    const original=adapter.render,s=adapter.state;
    adapter.render=id=>{
      const value=original(id);
      const gallery=diagram.kind==="gallery";
      if(gallery&&id==="fig3_6") {
        const count=s.f36_cells??3,payload=s.cellPayload??32,total=512,header=32,directory=count*4,data=count*payload,free=total-header-directory-data;
        value.controls+=slider("cellPayload","Cell payload bytes",payload,16,64,8);
        value.visual=`<div class="byte-page" role="img" aria-label="512-byte page: header, slot directory, free space and payloads">${[[header,"Header","var(--primary)"],[directory,"Directory","var(--data-2)"],[free,"Free","var(--surface-container)"],[data,"Cells","var(--positive)"]].map(([bytes,label,color])=>`<span style="flex-basis:${bytes/total*100}%;background:${color}" title="${label}: ${bytes} bytes"></span>`).join("")}</div>${boxes([{lines:[`Header ${header} B`,`Directory ${directory} B`]},{lines:[`${count} cells × ${payload} B`,`Payload total ${data} B`]},{lines:[`Contiguous free ${free} B`,`Total ${total} B`],kind:"svg-box-green"}],"Computed page byte allocation")}`;
        value.inspectorNote="Slots use four bytes each in this toy page; larger payloads reduce free space without changing key order.";
      }
      if(gallery&&id==="fig6_2") {
        const order=s.f62_veb===false?Array.from({length:15},(_,i)=>i+1):[1,2,3,4,8,9,5,10,11,6,12,13,7,14,15];
        const path=(s.path??0)===0?[1,2,4,8]:[1,3,7,15],blocks=new Set(path.map(n=>Math.floor(order.indexOf(n)/4))).size;
        value.controls+=choice("path",0,"Lookup 8",s.path??0)+choice("path",1,"Lookup 15",s.path??0);
        value.visual=boxes([{lines:["Memory order",...Array.from({length:4},(_,i)=>order.slice(i*4,i*4+4).join(", "))]},{lines:["Lookup path",path.join(" → "),`${blocks} distinct 4-node blocks`],kind:"svg-box-accent"}],"Actual BFS and vEB block access");
        value.inspectorNote="Layout changes the blocks touched, not the tree's logical search order; cache misses are not measured.";
      }
      if(gallery&&id==="fig13_2") {
        value.visual=ringHTML(s,s.f132_four===true);
        value.controls=value.controls.replace("(K/n moved)","(compute movement)");
      }
      if(diagram.source==="p2"&&id==="5.5") {
        if(s.merkleTab==="bvv") {
          s.bvvSeen??=[1,2,3,5];
          let base=0;while(s.bvvSeen.includes(base+1))base++;
          const max=Math.max(...s.bvvSeen),bits=Array.from({length:max-base},(_,i)=>s.bvvSeen.includes(base+i+1)?1:0);
          return `<div class="model-inputs">${choice("merkleTab","merkle","Merkle Hash Tree",s.merkleTab)}${choice("merkleTab","bvv","Bitmap Version Vector",s.merkleTab)}${button("Deliver missing dot 4","dot",4)}${button("Deliver dot 6","dot",6)}${button("Deliver dot 7 out of order","dot",7)}</div>${boxes([{lines:["Received P1 dots",s.bvvSeen.slice().sort((a,b)=>a-b).join(", ")]},{lines:[`Contiguous base ${base}`,`Gap bitmap [${bits}]`],kind:"svg-box-accent"}],"Computed version-vector gaps")}${note("A received gap closes only when all preceding dots are present; repeated delivery does not add an event twice.")}`;
        }
        const a=[1,2,3,4],b=[...a],bad=s.merkleBad??2;
        if(!s.merkleRepaired)b[bad]=s.bucketValue??9;
        const A=merkle(a),B=merkle(b),same=A.root===B.root;
        return `<div class="model-inputs">${choice("merkleTab","merkle","Merkle Hash Tree",s.merkleTab)}${choice("merkleTab","bvv","Bitmap Version Vector",s.merkleTab)}${a.map((v,i)=>choice("merkleBad",i,`Mutate Bucket ${i+1}`,bad)).join("")}${slider("bucketValue","Replica B bucket value",s.bucketValue??9,0,9)}${button("Repair differing bucket","merkleRepair")}</div>${boxes([{lines:["Replica A",`Values [${a}]`,`Root ${A.root}`],kind:"svg-box-green"},{lines:["Replica B",`Values [${b}]`,`Root ${B.root}`],kind:same?"svg-box-green":"svg-box-red"}],"Computed Merkle roots")}
          ${boxes(B.leaf.map((h,i)=>({lines:[`Bucket ${i+1}: ${b[i]}`,h],kind:a[i]===b[i]?"svg-box-green":"svg-box-red"})),"Merkle leaf comparison")}${note(same?"Roots match after comparing/reparing the same encoded buckets; toy hash collisions remain possible.":`Root and branch ${bad<2?"left":"right"} differ. Descend to bucket ${bad+1}; repair only its differing value.`)}`;
      }
      if(diagram.source==="p2"&&id==="6.2") {
        const controls=choice("calvinTab","calvin","Calvin (Deterministic)",s.calvinTab)+choice("calvinTab","spanner","Spanner (TrueTime)",s.calvinTab);
        if(s.calvinTab==="spanner") {
          const eps=s.trueTimeEps,time=s.trueTimeNow??100,stamp=100+eps,earliest=time-eps,latest=time+eps,allowed=earliest>stamp;
          return `<div class="model-inputs">${controls}${slider("trueTimeEps","Clock uncertainty (ms)",eps,1,10)}${slider("trueTimeNow","Current clock time (ms)",time,100,130)}${button("Advance 1 ms","advanceTime").replace("<button ",`<button ${time>=130?"disabled":""} `)}</div>${boxes([{lines:[`Commit timestamp s=${stamp}`,`TT.now=[${earliest},${latest}]`,`earliest ${allowed?">":"≤"} s`],kind:allowed?"svg-box-green":"svg-box-red"},{lines:[allowed?"TIME GATE PASSED":"WAIT; retain locks",allowed?"Time is definitely past s":"Equality is not enough"],kind:allowed?"svg-box-green":"svg-box-white"}],"TrueTime strict commit-wait boundary")}${note("Fixed-bound illustration: earliest must exceed s. Transaction and replication checks are assumed separately.")}`;
        }
        const step=s.calvinStep??0;
        return `<div class="model-inputs">${controls}</div>${boxes([{lines:["Agreed inputs","T1: x += 1","T2: x *= 2",step?"Order persisted":"Order pending"],kind:"svg-box-accent"},{lines:["Deterministic execution",`Replica A: x=${step>=3?4:step>=2?2:1}`,`Replica B: x=${step>=3?4:step>=2?2:1}`],kind:"svg-box-green"}],"Calvin ordered-input execution")}${note(["Agree on the input order before execution.","Replicate the same T1,T2 sequence; scheduling uses that order.","Apply T1: x=1+1=2 at both replicas.","Apply T2: x=2×2=4 at both replicas; deterministic inputs produce matching results."][step])}`;
      }
      if(diagram.source==="p2"&&id==="6.3"&&s.hashTab==="ring") {
        return `<div class="model-inputs">${choice("hashTab","ring","Consistent Hash Ring",s.hashTab)}${choice("hashTab","perc","Percolator Primary Lock",s.hashTab)}${button(s.hashNodes===3?"+ Add Node D":"− Remove Node D","ringToggle")}</div>${ringHTML(s,s.hashNodes===4)}`;
      }
      if(diagram.source==="p2"&&id==="5.3"&&s.qTab==="crdt") {
        s.a??=[5,2,0];s.b??=[3,4,1];
        return `<div class="model-inputs">${choice("qTab","calc","Quorum Calculator (N/R/W)",s.qTab)}${choice("qTab","crdt","Witness & CRDT Merge",s.qTab)}${button("Increment A","incA")}${button("Increment B","incB")}${button("Merge both replicas","merge")}</div>${boxes([{lines:["Replica A",`Components [${s.a}]`,`Value ${s.a.reduce((a,b)=>a+b,0)}`]},{lines:["Replica B",`Components [${s.b}]`,`Value ${s.b.reduce((a,b)=>a+b,0)}`],kind:"svg-box-green"}],"Live G-counter merge")}${note("Merge componentwise maxima, not totals. Witness votes are a separate protocol role and are not readable data copies.")}`;
      }
      return value;
    };
    const originalAction=adapter.action;
    adapter.action=(name,args)=>{
      if(name==="dot"){s.bvvSeen??=[1,2,3,5];if(!s.bvvSeen.includes(args[0]))s.bvvSeen.push(args[0]);return true;}
      if(name==="merkleRepair"){s.merkleRepaired=true;s.merkleStep=3;return true;}
      if(name==="advanceTime"){s.trueTimeNow=Math.min(130,(s.trueTimeNow??100)+1);return true;}
      if(name==="ringToggle"){s.hashNodes=s.hashNodes===3?4:3;s.ringStep=s.hashNodes===3?0:2;return true;}
      return originalAction?.(name,args)??false;
    };
    return adapter;
  }
  return {boxes,hash,bloom,bw,btree,logView,merkle,ring,makeStorage,augment};
})();
