(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const escape = text => String(text ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
  const chapters = DBI.gallery.chapters;
  const themes = [...DBI.p1.themes.filter(t=>t.part===1), ...DBI.p2.themes.filter(t=>t.part===2)];
  const chapterFor = {t1c1:"ch1",t1c2:"ch1",t1c3:"ch1",t1c4:"ch1",t1c5:"ch3",t2c1:"ch2",t2c2:"ch4",t2c3:"ch6",t2c4:"ch6",t3c1:"ch7",t3c2:"ch7",t3c3:"ch7",t3c4:"ch5",t3c5:"ch5","4.1":"ch8","4.2":"ch8","4.3":"ch9","4.4":"ch9","4.5":"ch10","4.6":"ch10","5.1":"ch11","5.2":"ch11","5.3":"ch11","5.4":"ch12","5.5":"ch12","5.6":"ch12","6.1":"ch13","6.2":"ch13","6.3":"ch13","6.4":"ch14","6.5":"ch14","6.6":"ch14"};
  const lessons = [
    ...DBI.p1.concepts.map(c=>({...c,source:"p1",chapter:chapterFor[c.id]})),
    ...DBI.p2.concepts.map(c=>({...c,source:"p2",chapter:chapterFor[c.id]})),
    ...DBI.enhancements.map(c=>({...c,reference:c.source,source:"added",visualId:c.id,visualTitle:c.title,visualCaption:"Added, illustrative model. Predict the next state before changing a control."}))
  ];
  const byId = new Map(lessons.map(c=>[c.id,c]));
  const corrections = {
    t1c1: {
      explanation: ["A DBMS separates request handling, planning, execution and persistence. Its storage/access methods may expose byte-oriented APIs, but this is an architectural example rather than a universal promise that every database has a pluggable key-value boundary.", "The comparator and encoding contract must agree: bytewise ordering of serialized integers, strings or compound keys is not automatically the same as their logical order. Different engines expose different transaction and indexing interfaces."],
      why: "Separating responsibilities helps locate a performance or correctness problem. A benchmark measures a declared workload and constraints, not a guarantee that any application SLA will hold."
    },
    t1c5: {
      why: "Indirection lets cell payloads move while references can remain stable when the engine preserves slot identity. A sorted pointer-array position is not necessarily a stable identifier; PostgreSQL heap item identifiers have their own explicit contract.",
      example: "PostgreSQL uses usually-8-KiB pages with a 24-byte header and four-byte item identifiers. Heap item identifiers can remain in place while tuple bytes move. Other sorted index-page layouts may reorder pointers, so their reference contracts must be checked separately."
    },
    t2c3: {
      explanation: ["Copy-on-write writes changed pages and ancestor paths to new locations, allowing readers to retain an immutable old root. Durable root publication and safe reclamation are essential; immutability alone proves neither.", "WiredTiger distinguishes its in-memory representation and update structures from its on-disk pages. Reconciliation writes a new disk image rather than implying every dirty edit overwrites the same disk offset. Buffering reduces immediate work but cache misses, eviction pressure and reconciliation can still affect foreground latency."],
      example: "Compare a reader holding an old root with a writer preparing a new root. The added copy-on-write lesson makes the publication and reclamation boundaries explicit.",
      why: "Different representations allow independent read/write and storage lifecycles, at a cost in memory, reconciliation, I/O and reclamation complexity."
    },
    t3c1: {
      example: "A delete marker must remain while an older file version or active snapshot can still require it. Distributed engines must also prevent an unrepaired replica from reintroducing old data. Bottommost compaction and Cassandra's grace period are relevant mechanisms, not sufficient universal conditions on their own."
    },
    t3c4: {
      visualTitle: "WAL ordering and a simplified 2Q scan demonstration",
      visualCaption: "Try a dirty-page flush before WAL, then follow the safe order. The scan control illustrates hot-page protection, not a complete 2Q/LRU implementation.",
      explanation: ["Buffer management caches pages in bounded RAM. A WAL can make committed changes durable before every corresponding data page has reached disk.", "Before writing a dirty page to durable data storage, flush the log through the relevant pageLSN. Pinning tracks active use and is separate from dirtiness. An unpinned dirty page can be selected for replacement, then safely written and evicted. Log retention also depends on checkpoint/recovery horizons and other consumers, not only one page's flush."],
      quiz: [{q:"Which durable-write ordering must WAL enforce?",a:"The relevant WAL record must be durable before the dirty data page is written to storage."},{q:"Why is a dirty page not necessarily pinned?",a:"Dirtiness means memory differs from durable data; pinning means an active user needs the frame. They are independent states."}]
    },
    "4.3": {
      explanation: "Failure detectors suspect peers based on missing or delayed observations. Heartbeats, pings and peer-assisted probes balance detection delay against false positives. A response through B or C demonstrates D was reachable on that path then; absence of every reply still cannot prove D crashed in an asynchronous network. Counter-based progress checks also depend on communication/progress assumptions.",
      why: "Overaggressive suspicion causes unnecessary failovers and churn. Choose a policy appropriate to the environment rather than equating a timeout with certain failure."
    },
    "4.4": {
      summary: "Accrual detectors expose a suspicion score to a policy; gossip disseminates observations rather than proving a peer's death.",
      fit: "Separate historical arrival statistics, a continuous suspicion value and the application's chosen action threshold."
    },
    "5.1": {
      title: "Availability, CAP, PACELC and harvest/yield",
      explanation: "CAP's consistency is linearizability, and its availability requires successful responses to every request at a nonfailing node under the model. During a partition, a register service cannot preserve both guarantees. An error response is not CAP availability. PACELC, as introduced by Abadi, also discusses latency versus consistency when there is no partition. Harvest/yield are operational measures of data completeness and successful requests; the illustrated percentages are synthetic examples, not universal CP/AP values.",
      misconception: "CAP is not a workload-free 'pick two' product rating. Specify the operation, failure assumptions, response contract and consistency model."
    },
    "5.3": {
      explanation: "For a fixed set of full-data replicas, R+W>N guarantees read/write set intersection after a W-ack write, not linearizability by itself. Partial writes, concurrent versions and read/write-back behavior still matter. Witness replicas contribute protocol-specific metadata/votes and cannot be counted as interchangeable readable payload copies. State-based CRDTs converge through associative, commutative, idempotent merge under their type and eventual-delivery assumptions.",
      deeper: ["Witness-based durability and availability depend on the protocol and on enough full-data copies surviving; a voting majority does not promise readable data.", "A state-based G-counter merges componentwise maxima. Operation-based CRDTs instead require compatible delivery/causality/deduplication contracts."],
      quiz: [{q:"With N=5 and W=2, what R guarantees fixed-set intersection?",a:"R=4. This gives a set-intersection property and reads tolerate one unavailable replica, while writes need only two responses. It is not a linearizability proof."},{q:"Can a witness replace a missing data replica in an ordinary read quorum?",a:"Not generically. It lacks a full payload; its voting or metadata role needs a separate protocol-specific data-availability analysis."}]
    },
    "5.4": {
      quiz: [{q:"What does a mismatched digest prove?",a:"The compared representations differ; the digest alone does not identify which version is newer. Fetch full data/metadata and reconcile under the declared version policy."},{q:"Why are hints not a complete repair strategy?",a:"They are bounded, can expire and may not cover every missed change. Cold data and long outages still need background anti-entropy."}]
    },
    "5.5": {
      misconception: "Merkle hashes can be maintained incrementally for mutable data; rebuilding from a consistent snapshot is another option. The trade-off is update cost and comparison consistency, not a universal ban on mutable trees."
    },
    "5.6": {
      summary: "Redundant gossip paths improve dissemination under a connected live overlay; expected fast convergence is not an unconditional delivery deadline.",
      deeper: ["Push often spreads quickly initially; pull helps uninformed nodes near the tail. These are model/workload-dependent tendencies.", "Partial views bound membership state, but exact sizes depend on the overlay protocol. Prune/Graft adapts eager delivery paths and lazy recovery paths."]
    },
    "6.1": {
      explanation: "2PC participants durably prepare and vote; after yes they cannot unilaterally decide until a valid outcome is learned. The coordinator records commit only after the required yes votes and records its decision before dissemination. Uncertain prepared participants can block on coordinator/decision recovery. 3PC adds an intermediate phase with stronger timing and failure assumptions; it is not safe to replace those assumptions with arbitrary asynchronous partitions.",
      example: "A coordinator can crash before a decision exists or after a durable commit that only some participants learned. The added 2PC model distinguishes these cases.",
      deeper: ["Coordinator replication can cover minority crashes but still needs decision-quorum access and valid participant recovery.", "Prepared does not mean committed. Some termination cases can learn an existing decision; a collection of only uncertain participants may have to wait."]
    },
    "6.2": {
      explanation: "Calvin agrees on transaction inputs/order before deterministic scheduling and execution, moving coordination rather than eliminating its costs. Spanner combines replicated shard groups, multi-shard 2PC and TrueTime intervals. The commit timestamp is chosen under the protocol's constraints; visibility waits until TT.after(s), meaning time is definitely past s. A constant 2ε is only an idealized fixed uncertainty-width illustration, not the general wait algorithm.",
      misconception: "Replicating 2PC decision state improves failure tolerance but does not remove blocking when its quorum or required transaction participants are unavailable."
    },
    "6.3": {
      explanation: "Consistent hashing assigns a key to an owner on a ring. Adding one uniformly placed node to n nodes moves an expected K/(n+1) keys in the ideal single-token model; particular ring spacings can be highly uneven and vnodes change the distribution. Percolator uses a primary-record decision and secondary locks to recover client-driven transactions. Coordination avoidance applies only when merging independently valid states preserves the declared invariant.",
      why: "Partitioning affects locality and movement; transaction records/locks affect recovery; invariant confluence determines which application constraints require coordination. These are related but distinct design decisions."
    },
    "6.5": {
      deeper: ["EPaxos fast paths need agreement on command dependencies and protocol-specific quorums; a generic round-trip label is not a quorum derivation.", "Fast and Flexible Paxos change quorum families under precise intersection constraints. N and tolerated failures must be stated before quoting a fast-quorum size."]
    },
    "6.6": {
      example: "Raft directly commits current-term entries after majority replication and indirectly commits their prior prefix. PBFT's two sets of 2f+1 replicas among 3f+1 intersect in at least f+1 replicas, including an honest one; the full protocol also needs authenticated messages and certificates.",
      quiz: [{q:"Why must an old Raft leader step down on a higher term?",a:"It has evidence of a newer term and updates its persistent term/follower state. An isolated leader may not yet know, but cannot safely complete conflicting quorum operations."},{q:"What does PBFT's quorum intersection ensure?",a:"Two 2f+1 sets among 3f+1 share at least f+1 replicas, so their intersection contains an honest replica. Authentication, preparation/commit rules and view changes are also needed."}]
    }
  };
  for(const [id, patch] of Object.entries(corrections)) Object.assign(byId.get(id),patch);
  const figureRefs = {
    fig4_1:"Chapter 4 composite: sibling links / high-key material (4-1, 4-4–4-5)",
    fig4_2:"Figure 4-6 subject: overflow pages (input called this 4-2)",
    fig5_1:"Chapter 5 composite: page cache (5-1) plus WAL ordering",
    fig6_1:"Figure 6-7 subject: Bw-tree (input called this 6-1)",
    fig6_2:"Figure 6-8 subject: cache-oblivious layout (input called this 6-2)",
    fig7_4:"Chapter 7 merge-iteration model (7-5 subject; input called this 7-4)",
    fig9_1:"Figure 9-3 subject: outsourced heartbeats (input called this 9-1)",
    fig9_2:"Chapter 9 editorial φ model; 9-2 depicts delayed acknowledgments",
    fig11_5:"Chapter 11 comparison extending sequential-ordering figure 11-5",
    fig11_6:"Chapter 11 editorial quorum model; 11-6 depicts causal ordering",
    fig13_2:"Chapter 13 hashing model; 13-2 depicts cohort failure",
    fig14_1:"Chapter 14 editorial Paxos comparison; generic round subject 14-3",
    fig14_2:"Chapter 14 editorial Raft role model; 14-2 depicts ZAB",
    fig14_3:"Figure 14-13 subject: PBFT (input called this 14-3)",
    figII_1:"Part II editorial synthesis; not an exact numbered book figure"
  };
  const galleryLesson = {fig1_1:"t1c1",fig1_2:"t1c3",fig1_3:"t1c3",fig1_4:"t1c3",fig1_5:"t1c1",fig1_6:"t1c1",fig2_6:"t2c1",fig2_7:"t2c1",fig2_9:"t2c1",fig2_14:"t2c1",fig3_6:"t1c5",fig3_9:"t1c5",fig4_1:"x2",fig4_2:"x2",fig5_1:"t3c4",fig5_4:"x5",fig5_9:"t3c5",fig6_1:"t2c4",fig6_2:"x6",fig7_3:"t3c1",fig7_4:"t3c1",fig7_16:"t3c2",figI_1:"t1c4",fig8_1:"4.1",fig8_2:"4.2",fig9_1:"4.3",fig9_2:"4.4",fig10_2:"4.5",fig11_5:"5.2",fig11_6:"5.3",fig12_1:"5.6",fig13_1:"6.1",fig13_2:"6.3",fig14_1:"6.5",fig14_2:"6.6",fig14_3:"6.6",figII_1:"x12"};
  const diagrams = [
    ...chapters.flatMap(ch=>ch.figures.map(f=>({id:`gallery-${f.renderer}`,model:f.renderer,kind:"gallery",chapter:ch.id,title:f.title,explanation:f.explanation,reference:figureRefs[f.renderer]??`${f.num} subject association checked; independent illustration`,lesson:galleryLesson[f.renderer]}))),
    ...lessons.map(c=>({id:`model-${c.id}`,model:c.visualId??c.id,kind:c.source==="added"?"added":"lesson",source:c.source,chapter:c.chapter,title:c.visualTitle??c.vizTitle??c.title,explanation:c.visualCaption??c.vizCaption??c.fit,lesson:c.id}))
  ];
  if(new Set(diagrams.map(d=>d.id)).size!==diagrams.length||diagrams.some(d=>!byId.has(d.lesson)||!chapters.some(ch=>ch.id===d.chapter))) throw new Error("Incomplete or duplicate model inventory");
  DBI.inventory = {lessons:lessons.map(c=>({id:c.id,title:c.title,chapter:c.chapter,source:c.source})),diagrams,chapters};
  DBI.inventory.interactions=DBI.interactions.register(diagrams);
  DBI.math = {
    phi(elapsed, mean, deviation) {
      const z=(elapsed-mean)/deviation;
      if(z<-9) return 0;
      const x=Math.abs(z), t=1/(1+0.2316419*x);
      const tail=Math.exp(-x*x/2)/Math.sqrt(2*Math.PI)*t*(0.319381530+t*(-0.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));
      return -Math.log10(Math.max(Number.MIN_VALUE,z>=0?tail:1-tail));
    }
  };

  const key="learning.database-internals.reading.v1";
  const fresh=()=>({schema:1,visited:[],reviewed:[],expanded:["root","part1","part2"],lastLesson:null});
  let record=fresh(), activeLesson=null, activeView="read", uid=0, scale=1, mapNodes=new Map(), dialogReturn=null;
  const validMapKey=id=>id==="root"||/^part[12]$/.test(id)||themes.some(t=>id===`theme${t.id}`)||lessons.some(c=>id===`concept-${c.id}`);
  function validateRecord(value) {
    if(!value||value.schema!==1||Object.keys(value).some(k=>!["schema","visited","reviewed","expanded","lastLesson"].includes(k))) throw new Error("Unsupported reading-record schema");
    for(const field of ["visited","reviewed","expanded"]) {
      if(!Array.isArray(value[field])||value[field].length>500||value[field].some(id=>typeof id!=="string"||(field==="expanded"?!validMapKey(id):!byId.has(id)))) throw new Error(`Invalid ${field} entries`);
      value[field]=[...new Set(value[field])];
    }
    if(value.lastLesson!==null&&!byId.has(value.lastLesson)) throw new Error("Unknown last lesson");
    return value;
  }
  function storageWarning(message) { $("storage-notice").hidden=false;$("storage-notice").textContent=message; }
  try { const raw=localStorage.getItem(key);if(raw) record=validateRecord(JSON.parse(raw)); }
  catch(error) { storageWarning(`Reading storage could not be loaded: ${error.message}. Reading and models still work; export your record to keep it.`); }
  function save() {
    try {localStorage.setItem(key,JSON.stringify(record));}
    catch(error) {storageWarning(`Reading storage could not be saved: ${error.message}. Export your record before closing.`);}
    updateProgress();
  }
  function updateProgress() {
    $("progress").max=lessons.length;$("progress").value=record.visited.length;
    $("progress-label").textContent=`${record.visited.length} / ${lessons.length} lessons visited`;
    $("review-label").textContent=`${record.reviewed.length} self-reported review marks · not mastery`;
    const review=$("review-lesson");
    if(review&&activeLesson) {review.setAttribute("aria-pressed",String(record.reviewed.includes(activeLesson)));review.textContent=record.reviewed.includes(activeLesson)?"Remove my review mark":"Mark reviewed by me";}
  }
  window.addEventListener("storage",event=>{
    if(event.key!==key)return;
    try {record=event.newValue?validateRecord(JSON.parse(event.newValue)):fresh();updateProgress();if(activeView==="map")renderMap();}
    catch(error){storageWarning(`Another tab wrote an invalid record: ${error.message}. Your current in-memory record was retained.`);}
  });

  function chapterOptions(select) {
    for(const ch of chapters) {const o=document.createElement("option");o.value=ch.id;o.textContent=`${ch.shortCode}: ${ch.title}`;select.append(o);}
  }
  chapterOptions($("chapter-select"));chapterOptions($("diagram-chapter"));
  function lessonHref(id){return `#lesson/${encodeURIComponent(id)}`;}
  function renderContents() {
    const query=$("lesson-search").value.toLowerCase().trim(), chapter=$("chapter-select").value;
    const matches=lessons.filter(c=>(chapter==="all"||c.chapter===chapter)&&`${c.title} ${c.fit} ${c.id}`.toLowerCase().includes(query));
    $("lesson-list").innerHTML=themes.map(t=>{
      const cs=matches.filter(c=>c.themeId===t.id);
      return cs.length?`<details open><summary>${escape(t.title)}</summary>${cs.map(c=>`<a class="lesson-link" href="${lessonHref(c.id)}" ${activeLesson===c.id?'aria-current="page"':""}>${escape(c.title)}</a>`).join("")}</details>`:"";
    }).join("")||"<p>No matching concepts. Clear the search or choose all chapters.</p>";
  }
  function paragraphList(value){return (Array.isArray(value)?value:[value]).filter(Boolean).map(p=>`<p>${escape(p)}</p>`).join("");}
  function renderWelcome() {
    activeLesson=null;
    $("lesson").innerHTML=`<h2>From local pages to distributed agreement</h2><p class="lesson-intro">Start with the bytes, then move outward: page layout → index maintenance → recovery → replication → coordination.</p><h3>Before you begin</h3><p>You should know basic arrays, trees, hash maps, threads and client/server requests. New storage and distributed-systems terms are introduced in the lessons and linked glossary.</p><p>Use the original first-edition book alongside this companion. Its 14 chapters are the source sequence; the six learning themes below are editorial groupings. Each lesson combines explanation, a model, hidden-answer self-checks and a transfer task.</p><div class="lesson-nav"><a href="${lessonHref(record.lastLesson??"t1c1")}">${record.lastLesson?"Resume last lesson":"Begin with DBMS architecture"}</a><a href="#map">Open mind map</a><a href="#diagrams">Browse all diagrams</a></div><h3>Chapter reading route</h3><ol class="chapter-route">${chapters.map(ch=>{
      const c=lessons.find(c=>c.chapter===ch.id)??byId.get(ch.id==="part1_conc"?"t1c4":"x12");
      return `<li><a href="${lessonHref(c.id)}">${escape(ch.code)}: ${escape(ch.title)}</a>${ch.id.includes("conc")?" — synthesis, not an additional numbered chapter":""}</li>`;
    }).join("")}</ol><p class="teaching-note">${lessons.length} concepts, ${diagrams.length} distinct models, including all ${chapters.reduce((n,ch)=>n+ch.figures.length,0)} supplied atlas entries. Added models fill encoding, B-link/overflow, recovery, isolation, variant-locality and protocol-safety gaps. See <a href="#coverage">Quality &amp; sources</a> for corrections and limits.</p>`;
    renderContents();
  }
  function renderLesson(id, markVisit=true) {
    const c=byId.get(id);if(!c)throw new Error(`Unknown lesson: ${id}`);
    activeLesson=id;
    if(markVisit&&!record.visited.includes(id))record.visited.push(id);
    record.lastLesson=id;save();
    const pos=lessons.indexOf(c), ch=chapters.find(ch=>ch.id===c.chapter), d=diagrams.find(d=>d.lesson===id&&d.kind!=="gallery");
    const deeper=Array.isArray(c.deeper)?c.deeper:c.deeper?.points??[];
    const practice=DBI.chapterPractice[c.chapter];
    $("lesson").innerHTML=`<article id="lesson-${escape(c.id)}"><div class="lesson-nav"><a href="#read">Chapter route</a><div>${pos>0?`<a href="${lessonHref(lessons[pos-1].id)}">Previous concept</a>`:""} ${pos<lessons.length-1?`<a href="${lessonHref(lessons[pos+1].id)}">Next concept</a>`:""}</div></div><p class="lesson-meta">${escape(ch.shortCode)} · ${escape(themes.find(t=>t.id===c.themeId).title)} · ${c.source==="added"?"Added gap lesson":"Enhanced supplied lesson"}</p><h2 tabindex="-1">${escape(c.title)}</h2><p class="lesson-intro">${escape(c.fit)}</p><div id="lesson-model"></div><details class="explanation-details"><summary>Why this happens — the complete explanation</summary><p><strong>Prerequisite:</strong> ${escape(c.prereq??c.dependsOn)}</p><div class="prose">${paragraphList(c.explanation)}</div><h3>Concrete example</h3>${paragraphList(c.example)}<div class="teaching-note"><p><strong>Boundary:</strong> ${escape(c.misconception)}</p><p><strong>Why it matters:</strong> ${escape(c.why)}</p></div></details><section class="quiz" aria-labelledby="quiz-heading"><h3 id="quiz-heading">Self-check — explain before revealing</h3>${c.quiz.map((q,i)=>`<details><summary>${i+1}. ${escape(q.q)}</summary><p>${escape(q.a)}</p></details>`).join("")}</section><details class="practice"><summary>Go deeper: mechanisms and caveats</summary>${deeper.map(p=>`<p>${escape(p)}</p>`).join("")}</details><section class="practice"><h3>Transfer practice</h3><p>${escape(c.exercise??practice[0])}</p><details><summary>Hints and acceptance criteria</summary><p>${escape(c.acceptance??practice[1])}</p><p>Use the relevant diagram to predict a state change, then justify it. A displayed outcome is not a proof that a production implementation has the same behavior.</p></details></section><p class="lesson-meta"><strong>Sources:</strong> ${escape(c.reference??`Supplied companion and book ${ch.shortCode}; targeted corrections documented in Quality & sources.`)}</p><div class="lesson-nav"><button id="review-lesson" type="button" aria-pressed="false">Mark reviewed by me</button><a href="#map">Find this concept in mind map</a><a href="#diagrams/${c.chapter}">Chapter diagrams</a></div></article>`;
    $("lesson-model").append(modelSection(d));
    for(const selector of [".quiz",".practice"]) {
      for(const section of $("lesson").querySelectorAll(`section${selector}`)) {
        const fold=document.createElement("details");fold.className="optional-learning";
        const summary=document.createElement("summary");summary.textContent=selector===".quiz"?"Check your understanding":"Try an unfamiliar case";
        section.replaceWith(fold);fold.append(summary,section);
      }
    }
    $("review-lesson").onclick=()=>{record.reviewed=record.reviewed.includes(id)?record.reviewed.filter(x=>x!==id):[...record.reviewed,id];save();};
    updateProgress();renderContents();
  }
  const models=new WeakMap();
  function namespace(fragment,prefix) {
    const ids=new Map([...fragment.querySelectorAll("[id]")].map(el=>[el.id,`${prefix}-${el.id}`]));
    for(const el of fragment.querySelectorAll("*")) {
      if(el.id)el.id=ids.get(el.id);
      for(const attr of ["for","aria-controls","aria-labelledby","aria-describedby"]) {
        if(el.hasAttribute(attr))el.setAttribute(attr,el.getAttribute(attr).split(" ").map(id=>ids.get(id)??id).join(" "));
      }
      for(const attr of [...el.attributes]) {
        let value=attr.value.replace(/url\(#([^)]+)\)/g,(full,id)=>`url(#${ids.get(id)??id})`);
        if(["href","xlink:href"].includes(attr.name)&&value.startsWith("#"))value=`#${ids.get(value.slice(1))??value.slice(1)}`;
        if(value!==attr.value)el.setAttribute(attr.name,value);
      }
    }
  }
  function enhanceHost(host) {
    for(const svg of host.querySelectorAll("svg")) {
      svg.setAttribute("role","img");if(!svg.hasAttribute("aria-label"))svg.setAttribute("aria-label",models.get(host).diagram.title);
      if(!svg.parentElement.classList.contains("model-scroll")) {const scroll=document.createElement("div");scroll.className="model-scroll";svg.replaceWith(scroll);scroll.append(svg);}
    }
    for(const el of host.querySelectorAll("button")) {
      if(/^(Previous state|Next state|← Prev Step|Step Merge-Iteration|Step Messenger|Next Step|Advance Token|Advance Round|Step Raft|Step \d+$)/.test(el.textContent.trim()))el.setAttribute("data-legacy-stepper","");
      if(models.get(host).diagram.source!=="added"&&(el.classList.contains("is-active")||el.classList.contains("is-selected")||el.hasAttribute("aria-pressed")))el.setAttribute("aria-pressed",String(el.classList.contains("is-active")||el.classList.contains("is-selected")));
    }
    for(const output of host.querySelectorAll("output"))if(/^State \d+\/\d+$/.test(output.textContent.trim()))output.setAttribute("data-legacy-stepper","");
    for(const g of host.querySelectorAll("g[onclick]")) {
      g.setAttribute("role","button");g.setAttribute("tabindex","0");g.setAttribute("aria-label",g.textContent.trim().replace(/\s+/g," "));
      g.onkeydown=e=>{if(e.key===" "||e.key==="Enter"){e.preventDefault();g.dispatchEvent(new MouseEvent("click",{bubbles:true}));}};
    }
  }
  function patchChildren(old,fresh) {
    const before=[...old.childNodes], after=[...fresh.childNodes];
    for(let i=0;i<Math.max(before.length,after.length);i++) {
      const a=before[i], b=after[i];
      if(!b){a.remove();continue;}if(!a){old.append(b.cloneNode(true));continue;}
      if(a.nodeType!==b.nodeType||a.nodeName!==b.nodeName){a.replaceWith(b.cloneNode(true));continue;}
      if(a.nodeType===Node.TEXT_NODE){if(a.textContent!==b.textContent)a.textContent=b.textContent;continue;}
      if(a.nodeType!==Node.ELEMENT_NODE)continue;
      for(const attr of [...a.attributes])if(!b.hasAttribute(attr.name))a.removeAttribute(attr.name);
      for(const attr of [...b.attributes])if(a.getAttribute(attr.name)!==attr.value)a.setAttribute(attr.name,attr.value);
      if(a instanceof HTMLInputElement) {if(document.activeElement!==a||a.type==="range")a.value=b.value;a.checked=b.checked;}
      patchChildren(a,b);
    }
  }
  function updateModel(host) {
    const model=models.get(host), template=document.createElement("template");
    let html;
    if(model.diagram.kind==="gallery") {
      const r=model.adapter.render(model.diagram.model);
      html=`<div class="figure-controls">${r.controls??""}</div><div class="diagram-canvas">${r.visual}</div><div class="figure-inspector">${r.inspectorNote??""}</div>`;
      if(model.inspector)html+=`<p class="model-readout">${model.inspector}</p>`;
    } else html=model.adapter.render(model.diagram.model);
    template.innerHTML=html;namespace(template.content,model.prefix);
    // Normalize scroll containers before reconciliation so active range inputs retain identity.
    for(const svg of template.content.querySelectorAll("svg")) {
      if(!svg.parentElement.classList.contains("model-scroll")){const scroll=document.createElement("div");scroll.className="model-scroll";svg.replaceWith(scroll);scroll.append(svg);}
    }
    patchChildren(host,template.content);enhanceHost(host);
    model.player?.refresh();
  }
  function mountModel(host,diagram) {
    let adapter;
    const native=DBI.interactiveModels.makeStorage(diagram.kind==="gallery"&&diagram.model==="fig6_1"?"bw_tree":diagram.source==="p1"?diagram.model:"");
    if(native) {
      adapter=native;
      if(diagram.kind==="gallery"){const render=adapter.render;adapter.render=()=>({controls:"",visual:render(),inspectorNote:""});}
    }
    else if(diagram.kind==="gallery") {
      adapter=DBI.gallery.make();
      const render=adapter.render;
      adapter.render=id=>DBI.adaptGallery(id,render(id),adapter.state);
    }
    else if(diagram.source==="p2")adapter=DBI.p2.make();
    else if(diagram.source==="added")adapter=DBI.makeAdded(diagram.model);
    if(adapter&&!adapter.native&&diagram.source!=="added")DBI.interactiveModels.augment(diagram,adapter);
    const model={diagram,adapter,prefix:`visual-${++uid}`,extraState:{}};
    models.set(host,model);host.className=`model-host imported ${diagram.source??"gallery"}`;
    if(diagram.source==="p1"&&!adapter) {
      DBI.p1.render(diagram.model,host);enhanceHost(host);
      const observer=new MutationObserver(()=>enhanceHost(host));observer.observe(host,{childList:true,subtree:true,attributes:true,attributeFilter:["class"]});model.observer=observer;
    } else updateModel(host);
    const root=host.parentElement.querySelector("[data-interaction]");
    const api={
      diagram,host,prefix:model.prefix,
      get state(){return model.adapter?.state??model.extraState;},
      setState(patch){Object.assign(this.state,structuredClone(patch));},
      resetContent(){
        if(model.adapter?.reset) {
          const mode=model.adapter.state.mode;model.adapter.reset();
          if(mode!==undefined)model.adapter.state.mode=mode;
        } else if(!model.adapter)DBI.p1.render(diagram.model,host);
      },
      click(selector){
        const element=host.querySelector(selector);
        if(!element)throw new Error(`Missing walkthrough control ${diagram.id}: ${selector}`);
        element.click();
      },
      act(action,...args){
        if(!model.adapter?.action?.(action,args))throw new Error(`Missing model action ${diagram.id}: ${action}`);
      },
      render(){if(model.adapter)updateModel(host);else enhanceHost(host);},
      resetModel(){resetModel(host);}
    };
    model.player=DBI.interactions.attach(api,root);
    host.addEventListener("click",model.onClick=e=>model.player?.refresh(e.target));
    host.addEventListener("input",model.onInput=e=>model.player?.refresh(e.target));
  }
  function modelSection(d) {
    const section=document.createElement("section");section.className="model-section";section.dataset.modelId=d.id;
    const c=byId.get(d.lesson), prompts={
      x1:"Change separator width: how many child pointers fit? Then make a checksum-preserving byte change.",
      x2:"Split the leaf before updating the parent. Predict which page contains key 75 and follow its lookup path.",
      x3:"Build a new root, then try reclaiming the old pages while the old reader is still active.",
      x4:"Advance analysis → redo → undo. Watch which disk values change and which log records explain them.",
      x5:"Run the two-worker snapshot schedule. Compare its final state with serial order, then break a deadlock.",
      x6:"Compare BFS and vEB layouts for each lookup path. Count the blocks actually touched.",
      x7:"Change compaction coverage, snapshots and repair assumptions. Which condition still prevents deletion?",
      x8:"Create independent local events, then send a message. Observe how the scalar and vector clocks change.",
      x9:"Follow the partial-write reads, then increment two counters independently and merge twice.",
      x10:"Crash before and after logging commit. Predict what the prepared participants are allowed to decide.",
      x11:"Change the prior accepted values, then step prepare → select → accept. Which value must be preserved?",
      x12:"Vary entry term and replica count, then send a higher term. Test stale fencing at the receiver."
    };
    section.innerHTML=`<div class="model-toolbar"><h3>${escape(d.title)}</h3><div><button type="button" data-enlarge>Enlarge</button> <button type="button" data-reset>Reset model</button></div></div><p class="experiment-prompt"><strong>Try it:</strong> ${escape(prompts[c.id]??d.explanation)}</p><div class="model-surface"><div class="model-interaction" data-interaction></div><div data-host></div></div><details><summary class="muted">Assumptions &amp; source</summary><p>${escape(d.explanation)}</p><p class="muted">${escape(d.reference??"Independent illustration; not an exact book-figure reproduction.")} Guided steps replay a fixed example. Free inputs pause playback. Timings are illustrative, not measured.</p></details>`;
    const host=section.querySelector("[data-host]");mountModel(host,d);
    section.querySelector("[data-enlarge]").onclick=()=>DBI.enlargeModel(host);
    section.querySelector("[data-reset]").onclick=()=>resetModel(host);
    return section;
  }
  function disposeModel(host) {
    const model=models.get(host);
    model?.player?.dispose();model?.observer?.disconnect();
    if(model?.onClick)host.removeEventListener("click",model.onClick);
    if(model?.onInput)host.removeEventListener("input",model.onInput);
  }
  function resetModel(host) {
    const diagram=models.get(host).diagram;disposeModel(host);mountModel(host,diagram);
    host.parentElement.querySelector('[data-playback="reset"]')?.focus({preventScroll:true});
  }
  function dispose(container) {
    for(const host of container.querySelectorAll(".model-host"))disposeModel(host);
    container.replaceChildren();
  }
  DBI.modelAction=(element,action,...args)=>{
    const host=element.closest(".model-host"), model=models.get(host), s=model.adapter.state;
    if(!model.player?.applying)model.player?.pause?.();
    if(action==="setVizProp"||action==="setFigVar"||action==="set"){
      s[args[0]]=args[1];
      if(action==="set"&&args[0]==="mode"&&(model.diagram.source==="added"||model.adapter.native))s.step=0;
      if(args[0]==="merkleBad"||args[0]==="bucketValue"){s.merkleRepaired=false;s.merkleStep=0;}
      if(args[0]==="trueTimeEps")s.trueTimeNow=100;
      if(model.diagram.model==="fig13_2"&&args[0]==="f132_four")s.ringStep=args[1]?2:0;
      if(model.diagram.model==="fig14_3") {
        if(args[0]==="pbftPhase"&&args[1]===0)s.prepareVotes=0;
        if(s.pbftPhase===1)s.prepareVotes=s.matching??1;
      }
    }
    else if(action==="setFigSlider")s[args[1]]=args[2];
    else if(action==="setInspector")model.inspector=args.slice(1).join(": ");
    else if(action.startsWith("syncQuorum")) {
      const v=Number(args[0]), field={syncQuorumN:"qN",syncQuorumW:"qW",syncQuorumR:"qR"}[action];
      if(!Number.isFinite(v)||args[0]===""||!Number.isInteger(v)||v<1||v>(field==="qN"?7:s.qN)) {element.setCustomValidity("Enter a whole number within the displayed range.");element.reportValidity();return;}
      element.setCustomValidity("");
      s[field]=Math.min(field==="qN"?7:s.qN,Math.max(1,v));s.qW=Math.min(s.qW,s.qN);s.qR=Math.min(s.qR,s.qN);
    } else if(action==="toggle")s[args[0]]=!s[args[0]];
    else if(action==="step")s.step=Math.min(args[1]-1,Math.max(0,s.step+args[0]));
    else if(action==="endian")s.endian=s.endian==="big"?"little":"big";
    else if(action==="clockA"){s.la++;s.a[0]++;}
    else if(action==="clockB"){s.lb++;s.b[1]++;}
    else if(action==="send"){s.sent=[...s.a];s.lb=Math.max(s.lb,s.la)+1;s.b=s.b.map((n,i)=>Math.max(n,s.a[i]));s.b[1]++;}
    else if(action==="incA")s.a[0]++;
    else if(action==="incB")s.b[1]++;
    else if(action==="merge"){const merged=s.a.map((n,i)=>Math.max(n,s.b[i]));s.a=[...merged];s.b=[...merged];}
    else if(!model.adapter.action?.(action,args))throw new Error(`Unknown model action ${action}`);
    updateModel(host);
  };
  DBI.enlargeModel=element=>{
    const host=element.closest(".model-host")??element.querySelector(".model-host");
    if(!host)return;
    models.get(host).player?.pause?.();
    const surface=host.closest(".model-surface");
    dialogReturn={host,surface,parent:surface.parentNode,next:surface.nextSibling,focus:document.activeElement};
    $("dialog-title").textContent=models.get(host).diagram.title;
    $("dialog-body").append(surface);$("diagram-dialog").showModal();$("dialog-close").focus();
  };
  function closeDialog() {
    if(!$("diagram-dialog").open)return;
    for(const host of $("dialog-body").querySelectorAll(".model-host"))models.get(host)?.player?.pause?.();
    $("diagram-dialog").close();
  }
  $("dialog-close").onclick=closeDialog;
  $("diagram-dialog").addEventListener("close",()=>{
    if(!dialogReturn)return;const {host,surface,parent,next,focus}=dialogReturn;
    models.get(host)?.player?.pause?.();parent.insertBefore(surface,next);focus?.focus();dialogReturn=null;
  });
  function renderDiagrams() {
    dispose($("diagram-list"));
    const query=$("diagram-search").value.toLowerCase().trim(),ch=$("diagram-chapter").value,kind=$("diagram-kind").value;
    const matches=diagrams.filter(d=>(ch==="all"||d.chapter===ch)&&(kind==="all"||d.kind===kind)&&`${d.title} ${d.explanation} ${d.reference??""}`.toLowerCase().includes(query));
    $("diagram-results").textContent=`${matches.length} / ${diagrams.length} models match`;
    if(!matches.length){$("diagram-list").innerHTML="<p>No diagrams match those filters. Use Reset filters to return to all diagrams.</p>";return;}
    for(const d of matches) {
      const detail=document.createElement("details");detail.className="atlas-entry";detail.id=d.id;
      const interaction=DBI.interactions.manifest.get(d.id).type;
      detail.innerHTML=`<summary>${escape(chapters.find(ch=>ch.id===d.chapter).shortCode)} · ${escape(d.title)} <span class="muted">(${interaction==="comparison"?"Live inputs":"Step / Play"})</span></summary><a href="${lessonHref(d.lesson)}">Read the linked lesson</a><div data-mount></div>`;
      let mounted=false;
      detail.addEventListener("toggle",()=>{
        if(detail.open&&!mounted){detail.querySelector("[data-mount]").append(modelSection(d));mounted=true;}
        if(!detail.open)for(const host of detail.querySelectorAll(".model-host"))models.get(host)?.player?.pause?.();
      });
      $("diagram-list").append(detail);
    }
  }
  const playbackCount=DBI.inventory.interactions.filter(i=>i.type!=="comparison").length;
  $("diagram-count").textContent=`${diagrams.length} interactive models: ${playbackCount} guided processes/traces with Step and Play; ${diagrams.length-playbackCount} input-driven comparisons. All source models remain accounted for.`;
  for(const id of ["diagram-search","diagram-chapter","diagram-kind"])$(id).addEventListener(id.endsWith("search")?"input":"change",renderDiagrams);
  $("diagram-reset").onclick=()=>{$("diagram-search").value="";$("diagram-chapter").value="all";$("diagram-kind").value="all";renderDiagrams();};
  $("lesson-search").oninput=renderContents;$("chapter-select").onchange=renderContents;

  const extraTerms = [
    ["pageLSN","Log sequence of the page's latest reflected change; relevant to WAL ordering and idempotent redo.","x4"],
    ["CLR","Compensation log record: redoable undo action with a continuation pointer; not itself undone.","x4"],
    ["B-link high key","A page-range boundary used with a right-sibling link to traverse safely during delayed parent updates.","x2"],
    ["Fencing","Receiver-enforced rejection of operations carrying stale authority; separate from election alone.","x12"],
    ["Vector clock","One counter per process; componentwise comparison distinguishes causal precedence from concurrency.","x8"]
  ];
  const glossary=[...DBI.p1.glossary,...DBI.p2.glossary].map(g=>({term:g.term,def:g.def??g.definition,concept:g.conceptId}));
  glossary.push(...extraTerms.map(([term,def,concept])=>({term,def,concept})));
  for(const g of glossary) {
    if(!byId.has(g.concept)) {
      const dest=g.term.toLowerCase().includes("paxos")?"6.5":g.term.toLowerCase().includes("raft")||g.term.toLowerCase().includes("pbft")?"6.6":g.term.toLowerCase().includes("2pc")?"6.1":"4.1";
      g.concept=dest;
    }
    if(g.term.includes("Tombstone"))g.def="Delete marker retained while older file versions, snapshots or unrepaired replicas could still need it; grace expiry alone is not a universal purge permission.";
    if(g.term.includes("Phi")||g.term.includes("φ"))g.def="Accrual suspicion based on the historical likelihood of a later heartbeat arrival. Not a calibrated probability of a crash.";
    if(g.term==="Fanout")g.def="Number of child pointers an internal node can hold; F children normally require F−1 separator keys.";
  }
  function renderGlossary() {
    const query=$("glossary-search").value.toLowerCase();
    const unique=[...new Map(glossary.map(g=>[g.term.toLowerCase(),g])).values()].sort((a,b)=>a.term.localeCompare(b.term));
    $("glossary-list").innerHTML=unique.filter(g=>`${g.term} ${g.def}`.toLowerCase().includes(query)).map(g=>`<article class="glossary-term"><h3>${escape(g.term)}</h3><p>${escape(g.def)}</p><a href="${lessonHref(g.concept)}">Open related lesson</a></article>`).join("")||"<p>No terms match. Clear the search to show all definitions.</p>";
  }
  $("glossary-search").oninput=renderGlossary;

  const root={id:"root",title:"Database Internals",description:"Bytes, state changes and agreement",children:[1,2].map(part=>({id:`part${part}`,title:part===1?"Part I · Storage engines":"Part II · Distributed systems",description:part===1?"One node's persistence and concurrency":"Multiple nodes, failures and ordering",children:themes.filter(t=>t.part===part).map(t=>({id:`theme${t.id}`,title:t.title,description:t.takeaway,children:lessons.filter(c=>c.themeId===t.id).map(c=>({id:`concept-${c.id}`,title:c.title,description:c.fit,lesson:c.id,children:[["Mechanism",Array.isArray(c.explanation)?c.explanation[0]:c.explanation],["Boundary",c.misconception],["Why / cost",c.why]].map(([title,description],i)=>({id:`idea-${c.id}-${i}`,title,description,lesson:c.id,children:[]}))}))}))}))};
  function indexMap(node,parent=null){mapNodes.set(node.id,{...node,parent:parent?.id});node.children.forEach(ch=>indexMap(ch,node));}indexMap(root);
  function mapMarkup(node) {
    const open=record.expanded.includes(node.id), has=node.children.length>0, region=`branch-${node.id}`;
    const kind=node.id==="root"?"root":node.id.startsWith("part")?"part":node.id.startsWith("theme")?"theme":has?"concept":"idea";
    return `<li data-node="${node.id}"><div class="map-node map-${kind}" data-map-id="${node.id}"><button type="button" ${has?`data-expand="${node.id}" aria-expanded="${open}" aria-controls="${region}"`:`data-inspect="${node.id}"`}>${escape(node.title)}${has?`<span class="map-state" aria-hidden="true">${open?"−":"+"}</span>`:""}</button>${node.lesson?`<a href="${lessonHref(node.lesson)}">Open lesson ↗</a>`:""}</div>${has?`<ul id="${region}" ${open?"":"hidden"}>${node.children.map(mapMarkup).join("")}</ul>`:""}</li>`;
  }
  function outlineMarkup(node) {
    return `<li>${node.children.length?`<details data-outline="${node.id}" ${record.expanded.includes(node.id)?"open":""}><summary>${escape(node.title)}</summary><p>${escape(node.description)}</p>${node.lesson?`<a href="${lessonHref(node.lesson)}">Read this lesson</a>`:""}<ul>${node.children.map(outlineMarkup).join("")}</ul></details>`:`<strong>${escape(node.title)}</strong><p>${escape(node.description)}</p><a href="${lessonHref(node.lesson)}">Read this lesson</a>`}</li>`;
  }
  let mapLayout=0, selectedNode="root", fitMapOnLayout=false, previewLesson=null;
  function inspectMapNode(id) {
    const node=mapNodes.get(id);selectedNode=id;
    for(const el of $("map-world").querySelectorAll("[data-map-id]"))el.dataset.selected=String(el.dataset.mapId===id);
    if(previewLesson!==(node.lesson??null)||!$("map-inspector").querySelector("[data-selected-title]")) {
      dispose($("map-inspector"));
      $("map-inspector").innerHTML='<h3 data-selected-title></h3><div data-selected-description></div><div class="map-experiment-stage"></div>';
      previewLesson=node.lesson??null;
      if(node.lesson) {
        const diagram=diagrams.find(d=>d.lesson===node.lesson&&d.kind!=="gallery");
        $("map-inspector").querySelector(".map-experiment-stage").append(modelSection(diagram));
      }
    }
    $("map-inspector").querySelector("[data-selected-title]").textContent=node.title;
    $("map-inspector").querySelector("[data-selected-description]").innerHTML=`<p>${escape(node.description)}</p>${node.lesson?`<a href="${lessonHref(node.lesson)}">Open the full lesson and explanation</a>`:"<p class='muted'>Expand a branch, then select a concept to experiment with its diagram here. Map exploration is not lesson completion.</p>"}`;
    $("map-experiment").hidden=!node.lesson;
  }
  function layoutMap() {
    const world=$("map-world"), elements=new Map([...world.querySelectorAll("[data-map-id]")].map(el=>[el.dataset.mapId,el]));
    const sizes=new Map([...elements].map(([id,el])=>[id,{w:el.offsetWidth,h:el.offsetHeight}]));
    const children=node=>record.expanded.includes(node.id)?node.children:[];
    const span=node=>Math.max(sizes.get(node.id).h,children(node).reduce((s,ch)=>s+span(ch),0)+Math.max(0,children(node).length-1)*20);
    const depth=node=>children(node).length?1+Math.max(...children(node).map(depth)):0;
    const branches=children(root), left=branches.find(n=>n.id==="part1"),right=branches.find(n=>n.id==="part2");
    const ld=left?depth(left)+1:0, rd=right?depth(right)+1:0;
    const width=(ld+rd)*280+320,height=Math.max(420,left?span(left)+64:0,right?span(right)+64:0),center=ld*280+160;
    const positions=new Map();
    function place(node,side,level,top) {
      const s=sizes.get(node.id), cy=top+span(node)/2,cx=center+side*level*280;
      positions.set(node.id,{x:cx-s.w/2,y:cy-s.h/2,cx,cy,w:s.w,h:s.h,side});
      const cs=children(node);let childTop=cy-(cs.reduce((n,ch)=>n+span(ch),0)+Math.max(0,cs.length-1)*20)/2;
      for(const ch of cs){place(ch,side,level+1,childTop);childTop+=span(ch)+20;}
    }
    const rs=sizes.get("root");positions.set("root",{x:center-rs.w/2,y:height/2-rs.h/2,cx:center,cy:height/2,w:rs.w,h:rs.h,side:0});
    if(left)place(left,-1,1,(height-span(left))/2);if(right)place(right,1,1,(height-span(right))/2);
    let connectors="";
    for(const [id,p] of positions) {
      const el=elements.get(id);el.style.left=`${p.x}px`;el.style.top=`${p.y}px`;
      const color=p.side===-1?"#1f4e5f":p.side===1?"#9c3d2d":"#8a5300",soft=p.side===1?"#faece9":"#eaf2f5";
      el.style.setProperty("--branch-color",color);el.style.setProperty("--branch-soft",soft);
      const parent=mapNodes.get(id).parent;if(!parent||!positions.has(parent))continue;
      const q=positions.get(parent),x1=p.side<0?q.x:q.x+q.w,x2=p.side<0?p.x+p.w:p.x,middle=(x1+x2)/2;
      connectors+=`<path d="M${x1} ${q.cy} C${middle} ${q.cy},${middle} ${p.cy},${x2} ${p.cy}" fill="none" stroke="${color}" stroke-opacity=".45" stroke-width="${id.startsWith("part")?3:1.6}"/>`;
    }
    world.querySelector(".map-connectors")?.remove();
    world.insertAdjacentHTML("afterbegin",`<svg class="map-connectors" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" aria-hidden="true">${connectors}</svg>`);
    world.style.width=`${width}px`;world.style.height=`${height}px`;
    if(fitMapOnLayout){const vp=$("map-viewport");scale=Math.max(.04,Math.min(1,(vp.clientWidth-32)/width,(vp.clientHeight-32)/height));fitMapOnLayout=false;}
    $("map-spacer").style.width=`${Math.ceil(width*scale)}px`;$("map-spacer").style.height=`${Math.ceil(height*scale)}px`;world.style.transform=`scale(${scale})`;$("zoom-label").textContent=`${Math.round(scale*100)}%`;
  }
  function scheduleMapLayout() {
    cancelAnimationFrame(mapLayout);mapLayout=requestAnimationFrame(()=>{
      if(activeView!=="map")return;
      layoutMap();
    });
  }
  function renderMap(keepOutline=false) {
    const focused=document.activeElement?.dataset.expand, left=$("map-viewport").scrollLeft, top=$("map-viewport").scrollTop;
    $("map-world").innerHTML=`<ul class="map-tree">${mapMarkup(root)}</ul>`;
    if(!keepOutline)$("map-outline").innerHTML=`<ul class="outline-tree">${outlineMarkup(root)}</ul>`;
    for(const b of $("map-world").querySelectorAll("[data-expand]"))b.onclick=()=>{inspectMapNode(b.dataset.expand);toggleBranch(b.dataset.expand);};
    for(const b of $("map-world").querySelectorAll("[data-inspect]"))b.onclick=()=>inspectMapNode(b.dataset.inspect);
    if(!keepOutline)for(const d of $("map-outline").querySelectorAll("[data-outline]"))d.addEventListener("toggle",()=>{
      const id=d.dataset.outline;if(d.open!==record.expanded.includes(id)){if(d.open)record.expanded.push(id);else record.expanded=record.expanded.filter(x=>x!==id);save();renderMap(true);}
    });
    if(focused)$("map-world").querySelector(`[data-expand="${CSS.escape(focused)}"]`)?.focus({preventScroll:true});
    inspectMapNode(mapNodes.has(selectedNode)?selectedNode:"root");
    scheduleMapLayout();$("map-viewport").scrollTo(left,top);
  }
  function toggleBranch(id,forced) {
    const has=record.expanded.includes(id), open=forced??!has;
    if(open&&!has)record.expanded.push(id);if(!open&&has)record.expanded=record.expanded.filter(x=>x!==id);save();renderMap();
  }
  $("map-world").addEventListener("keydown",e=>{
    const button=e.target.closest("[data-expand],[data-inspect]");if(!button)return;
    const id=button.dataset.expand??button.dataset.inspect,node=mapNodes.get(id), buttons=[...$("map-world").querySelectorAll("[data-expand],[data-inspect]")].filter(b=>b.getClientRects().length);
    if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();buttons[Math.max(0,Math.min(buttons.length-1,buttons.indexOf(button)+(e.key==="ArrowDown"?1:-1)))]?.focus();}
    if(e.key==="ArrowRight"&&node.children.length){e.preventDefault();if(!record.expanded.includes(id))toggleBranch(id,true);else $("map-world").querySelector(`[data-expand="${CSS.escape(node.children[0]?.id??"")}"],[data-inspect="${CSS.escape(node.children[0]?.id??"")}"]`)?.focus();}
    if(e.key==="ArrowLeft"){e.preventDefault();if(record.expanded.includes(id))toggleBranch(id,false);else if(node.parent)$("map-world").querySelector(`[data-expand="${CSS.escape(node.parent)}"]`)?.focus();}
  });
  $("map-expand").onclick=()=>{record.expanded=[...mapNodes.values()].filter(n=>n.children.length).map(n=>n.id);save();renderMap();};
  $("map-collapse").onclick=()=>{record.expanded=[];save();renderMap();};
  $("map-overview").onclick=()=>{record.expanded=[...mapNodes.values()].filter(n=>n.children.length&&!n.id.startsWith("concept-")).map(n=>n.id);save();renderMap();};
  $("map-themes").onclick=()=>{record.expanded=["root","part1","part2"];selectedNode="root";fitMapOnLayout=true;save();renderMap();$("map-viewport").scrollTo(0,0);};
  $("map-experiment").onclick=()=>$("map-inspector").scrollIntoView({block:"start"});
  function zoom(next) {
    fitMapOnLayout=false;
    const vp=$("map-viewport"),old=scale;scale=Math.min(2,Math.max(.04,next));scheduleMapLayout();
    requestAnimationFrame(()=>vp.scrollTo((vp.scrollLeft+vp.clientWidth/2)*scale/old-vp.clientWidth/2,(vp.scrollTop+vp.clientHeight/2)*scale/old-vp.clientHeight/2));
  }
  $("zoom-in").onclick=()=>zoom(scale*1.25);$("zoom-out").onclick=()=>zoom(scale/1.25);$("zoom-reset").onclick=()=>zoom(1);
  $("zoom-fit").onclick=()=>{
    fitMapOnLayout=true;scheduleMapLayout();$("map-viewport").scrollTo(0,0);
  };
  let pan=null;
  $("map-viewport").addEventListener("pointerdown",e=>{
    if(e.pointerType!=="mouse"||e.button!==0||e.target.closest("button,a,input"))return;
    const vp=$("map-viewport");pan={x:e.clientX,y:e.clientY,left:vp.scrollLeft,top:vp.scrollTop};vp.setPointerCapture(e.pointerId);vp.classList.add("is-panning");
  });
  $("map-viewport").addEventListener("pointermove",e=>{if(pan){$("map-viewport").scrollTo(pan.left+pan.x-e.clientX,pan.top+pan.y-e.clientY);e.preventDefault();}});
  for(const event of ["pointerup","pointercancel","lostpointercapture"])$("map-viewport").addEventListener(event,()=>{pan=null;$("map-viewport").classList.remove("is-panning");});
  function fullMap(enabled) {document.body.classList.toggle("map-fullwindow",enabled);$("map-fullscreen").textContent=enabled?"Exit full-window map":"Full-window map";$("map-fullscreen").setAttribute("aria-pressed",String(enabled));scheduleMapLayout();}
  $("map-fullscreen").onclick=()=>fullMap(!document.body.classList.contains("map-fullwindow"));
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("diagram-dialog").open&&document.body.classList.contains("map-fullwindow")){fullMap(false);$("map-fullscreen").focus();}});
  new ResizeObserver(scheduleMapLayout).observe($("map-viewport"));

  function renderCoverage() {
    $("coverage-content").innerHTML=`<p><strong>Delivered:</strong> ${lessons.length} lessons with models and hidden-answer self-checks, an expandable map and equivalent readable outline, and ${diagrams.length} models. The three uploads contribute ${DBI.p1.concepts.length}+${DBI.p2.concepts.length} concepts and ${diagrams.filter(d=>d.kind==="gallery").length} atlas entries; the atlas's displayed “34” placeholder was incorrect.</p><p><strong>Evidence:</strong> The supplied first-edition book PDF was used for chapter/topic and figure-subject comparisons. It remains private and is not embedded. Chapters 1–14 plus Part I and II conclusions are represented; the six themes are editorial learning groups. The added material uses original explanations and schematic examples, not scanned book pages.</p><h3>Quality analysis and changes</h3><p>The supplied guides have substantial explanation, misconceptions, deeper notes and working controls. Weaknesses were disconnected parts, an unmerged atlas, host-only progress storage, overconfident attribution, thin core-mechanism coverage and misleading figure/guarantee labels.</p><p>Added treatments cover byte encodings/checksum collisions, fanout, B-link splits/overflow/compression, CoW root publication, ARIES redo/undo, isolation/deadlock, buffered variant/locality, compaction retention, clocks, partial-write quorum anomalies/CRDTs, prepared 2PC recovery, Paxos ballot recovery and Raft commit/fencing.</p><p>Corrections distinguish quorum intersection from linearizability, suspicion from crash probability, pinning from dirtiness, grace periods from safe tombstone removal, and TT.after(s) from a fixed wait. PACELC spelling, a linearizable sample read, an inconsistent merge trace and witness/data-quorum claims were repaired. Existing diagram views and control modes remain separate.</p><h3>Chapter coverage</h3><div class="table-scroll"><table class="coverage-table"><thead><tr><th>Chapter / conclusion</th><th>Teaching destinations</th><th>Models</th></tr></thead><tbody>${chapters.map(ch=>{
      const cs=lessons.filter(c=>c.chapter===ch.id);
      return `<tr><td>${escape(ch.code)}: ${escape(ch.title)}</td><td>${cs.length?cs.map(c=>`<a href="${lessonHref(c.id)}">${escape(c.title)}</a>`).join("<br>"):`<a href="${lessonHref(ch.id==="part1_conc"?"t1c4":"x12")}">Cross-theme synthesis</a>`}</td><td><a href="#diagrams/${ch.id}">${diagrams.filter(d=>d.chapter===ch.id).length} models</a></td></tr>`;
    }).join("")}</tbody></table></div><h3>Sources actually consulted</h3><ul><li>Supplied first-edition book and three independent HTML companions; core-topic/figure association checks, not a line-by-line certification of the book.</li><li><a href="https://www.databass.dev/">Author's book overview</a> — intended scope and storage/distributed structure.</li><li><a href="https://www.postgresql.org/docs/current/storage-page-layout.html">PostgreSQL page layout</a> — page size, headers and item-identifier stability.</li><li><a href="https://www.postgresql.org/docs/current/wal-intro.html">PostgreSQL WAL</a> — WAL-before-data and redo; not a claim PostgreSQL uses this ARIES undo model.</li><li><a href="https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html">Cassandra tombstones</a> — grace, compaction coverage and repair constraints; consulted “latest” documentation was prerelease.</li><li><a href="https://docs.datastax.com/en/cassandra-oss/3.x/cassandra/architecture/archDataDistributeFailDetect.html">DataStax Cassandra 3.x failure detection</a> — historical accrual detection and policy sensitivity, not current defaults.</li><li><a href="https://dbmsmusings.blogspot.com/2010/04/problems-with-cap-and-yahoos-little.html">Abadi's PACELC article</a> — original terminology and partition/normal-operation trade-offs.</li><li><a href="https://lamport.azurewebsites.net/pubs/paxos-simple.pdf">Paxos Made Simple, §2</a> — preserve highest accepted value; persistent acceptor state.</li><li><a href="https://www.usenix.org/system/files/conference/osdi12/osdi12-final-16.pdf">Spanner OSDI paper, §§3–4</a> — TrueTime and commit-wait/replicated decision rules.</li><li><a href="https://raft.github.io/raft.pdf">Raft paper, §§5.2–5.4</a> — election/log safety and current-term commitment.</li></ul><h3>Figure provenance and coverage limits</h3><p>Every supplied atlas item has a stable source-to-output ID and a lesson destination below. A matching subject association does not mean an exact reproduction: all graphics are independent schematics, often simplified or composite. Several supplied number labels were wrong; those are corrected or explicitly marked editorial. Advanced variants, implementation/version claims and the book's entire bibliography are not independently certified. The models are not production algorithms or measured benchmarks.</p><details><summary>All ${diagrams.filter(d=>d.kind==="gallery").length} atlas mappings and corrected references</summary><div class="table-scroll"><table class="coverage-table"><thead><tr><th>Source renderer</th><th>Reference status</th><th>Destination</th></tr></thead><tbody>${diagrams.filter(d=>d.kind==="gallery").map(d=>`<tr><td><code>${d.model}</code></td><td>${escape(d.reference)}</td><td><a href="#diagrams/${d.chapter}">${escape(d.title)}</a> · <a href="${lessonHref(d.lesson)}">lesson</a></td></tr>`).join("")}</tbody></table></div></details><p class="muted">Raw HTML inputs are retained unchanged in the repository's excluded authoring-source directory. Rebuild with <code>python3 scripts/build-database-internals.py</code>, then the library/navigation builders. No PDF or external fonts are needed for rebuilding or offline reading.</p>`;
  }
  $("export-progress").onclick=()=>{
    const blob=new Blob([JSON.stringify(record,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="database-internals-reading.json";a.click();URL.revokeObjectURL(url);$("record-notice").textContent="Reading record exported.";
  };
  $("import-progress").onchange=async e=>{
    try {
      const file=e.target.files[0];if(!file)return;if(file.size>65536)throw new Error("Record exceeds 64 KiB");
      const incoming=validateRecord(JSON.parse(await file.text()));record=incoming;save();$("record-notice").textContent="Reading record imported.";if(activeView==="map")renderMap();
    } catch(error){$("record-notice").textContent=`Import rejected: ${error.message}. Your existing record was retained.`;}
    e.target.value="";
  };
  let resetArmed=false;
  $("reset-progress").onclick=()=>{
    if(!resetArmed){resetArmed=true;$("reset-progress").textContent="Confirm reset of this reading record";$("record-notice").textContent="Click again to confirm. Other books and the original uploads are not affected.";return;}
    record=fresh();save();resetArmed=false;$("reset-progress").textContent="Reset this companion’s record";$("record-notice").textContent="This companion’s reading record was reset.";
  };
  function route() {
    if($("diagram-dialog").open)closeDialog();
    const [view,arg]=location.hash.slice(1).split("/");
    const next=view==="lesson"||view==="read"?"read":["map","diagrams","glossary","coverage"].includes(view)?view:!view?"map":activeView;
    if(next!=="map")fullMap(false);
    if(activeView==="read")dispose($("lesson"));
    if(activeView==="diagrams")dispose($("diagram-list"));
    if(activeView==="map"&&next!=="map"){dispose($("map-inspector"));previewLesson=null;}
    activeView=next;
    for(const v of ["read","map","diagrams","glossary","coverage"])$(v).hidden=v!==next;
    for(const a of document.querySelectorAll("[data-view]")){if(a.dataset.view===next)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");}
    if(next==="read"){
      if(view==="lesson"&&byId.has(arg??"")) {
        renderLesson(arg);
        requestAnimationFrame(()=>{
          const heading=$("lesson").querySelector("h2");
          heading.focus({preventScroll:true});heading.scrollIntoView({block:"start"});
        });
      } else renderWelcome();
    }
    if(next==="map"){fitMapOnLayout=true;renderMap();}
    if(next==="diagrams"){if(chapters.some(c=>c.id===arg))$("diagram-chapter").value=arg;renderDiagrams();}
    if(next==="glossary")renderGlossary();
    if(next==="coverage"){
      renderCoverage();
      const summary=document.createElement("p");summary.className="teaching-note";
      summary.textContent=`Interaction upgrade: ${playbackCount} process/trace models have Step, Play, Pause, Previous and Reset; ${diagrams.length-playbackCount} use live inputs. Guided steps show explicit snapshots; live models recompute outcomes. Exploring a diagram is not proof of mastery.`;
      $("coverage-content").prepend(summary);
    }
  }
  window.addEventListener("hashchange",route);
  DBI.test={route,lessons,diagrams,mapNodes,models,getRecord:()=>structuredClone(record),validateRecord,updateModel};
  route();updateProgress();
})();
