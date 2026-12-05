DBI.interactions = (() => {
  const playing=new Set(), manifest=new Map();
  const cells=(...items)=>items.map(lines=>({lines}));
  const frame=(label,note,patch={},data=null,actions=[])=>({label,note,patch,data,actions});
  const phases=(key,values,notes,type="process")=>({type,configure:()=>values.map((value,i)=>frame(typeof value==="number"?`State ${i+1}`:String(value),notes[i],{[key]:value}))});
  const sequence=(selectors,notes,type="process")=>({type,legacy:true,configure:()=>selectors.map((selector,i)=>frame(`State ${i+1}`,notes[i],{},null,selector?[{click:selector}]:[]))});
  const compare={type:"comparison"};
  const nativeBW={type:"process",replay:true,configure:()=>[
    frame("Base","Read the immutable base; no pending edits."),
    frame("Delete delta","Prepend delete(k08); the visible read no longer includes k08.",{},null,[{action:"bwPrepend"}]),
    frame("CAS race","Writer A installs k15; writer B's stale-head CAS fails.",{},null,[{action:"bwRace"}]),
    frame("Next delta","A further insert becomes visible without overwriting the base.",{},null,[{action:"bwPrepend"}]),
    frame("Consolidate","Merge actual deltas into a new base without changing the visible keys.",{},null,[{action:"bwConsolidate"}])
  ]};
  const nativeLog={type:"trace",replay:true,configure:()=>[
    frame("Index","The index identifies the latest stored offsets."),
    frame("Append","Append a newer k1 value, then point the index at its new offset.",{},null,[{action:"logUpdate"}]),
    frame("Read","Follow the current index; the older k1 record is not returned.",{},null,[{action:"logRead"}]),
    frame("Collect","Keep latest records, relocate them and rewrite their index offsets.",{},null,[{action:"logCollect"}])
  ]};
  const pipeline=(key,values)=>({type:"trace",configure:()=>[
    frame("Request","A client asks for key 101.",key?{[key]:values[0]}:{},cells(["Request","GET key 101"],["Plan","Not built"],["Result","Pending"])),
    frame("Transport","Transport receives the request; no page has been read.",key?{[key]:values[1]}:{},cells(["Request","Received"],["Plan","Not built"],["Result","Pending"])),
    frame("Plan","The query processor builds a key-lookup plan.",key?{[key]:values[2]}:{},cells(["Request","Parsed"],["Plan","Lookup key 101"],["Result","Pending"])),
    frame("Execute","Execution asks the storage engine for the key.",key?{[key]:values[3]}:{},cells(["Request","Executing"],["Plan","Page lookup issued"],["Result","Pending"])),
    frame("Storage","Storage resolves the leaf record; the result can now be returned.",key?{[key]:values[4]}:{},cells(["Request","Complete"],["Plan","Leaf record found"],["Result","101 → Alice"]))
  ]});
  const p1={
    dbms_arch:{...pipeline(null,[]),legacy:true,configure:()=>pipeline(null,[]).configure().slice(1).map((f,i)=>({...f,actions:[{click:`[data-role="layer-btns"] button:nth-child(${i+1})`}]}))},
    hw_constraints:compare,layouts_fig:compare,three_vars:compare,
    slotted_page:{...sequence([null,'[data-act="insert"]','[data-act="delete"]','[data-act="compact"]'],["Inspect the initial live cells and free bytes.","Insert a variable-size record; a new pointer consumes space.","Delete a live cell; its old bytes become a fragmented gap.","Compact live cells; remove dead space without changing their logical keys."]),editable:true},
    btree_ops:{type:"process",configure:api=>api.state.mode==="layout"?[]:api.state.mode==="merge"?[0,1,2].map((step,i)=>frame(["Underflow","Copy","Remove"][i],["A merge is possible because the combined keys fit.","Copy the right keys and demote the parent separator under structural protection.","Remove the empty right page; an empty root can collapse." ][i],{step})):
      [0,1,2,3].map((step,i)=>frame(["Full leaf","Overflow","Split leaf","Parent update"][i],["The leaf contains [10,22,35] and is full.","Inserting 48 overflows the three-key leaf.","Move [35,48] right; no leaf record is lost.","Copy separator 35 into the parent and retain the right leaf link."][i],{step}))},
    vacuum_fig:sequence(['[data-act="frag"]','[data-act="vac"]'],["Separate free gaps cannot fit the proposed larger cell.","Packing live cells creates one contiguous free region."]),
    wiredtiger_fig:sequence(['[data-act="clean"]','[data-act="dirty"]','[data-act="reconcile"]'],["The clean page reflects its base image.","A newer k2 value enters the update buffer; reads reconcile it with the base.","Reconciliation writes a new disk image containing the newer value."]),
    bw_tree:nativeBW,
    lsm_merge:sequence([null,'[data-act="next"]','[data-act="next"]','[data-act="next"]'],["Read sorted iterator heads.","Emit the smallest key and advance only its iterator.","Resolve same-key versions; retain the newer delete marker.","Finish the merged output, keeping deletion evidence while older versions can remain."]),
    bloom_rum:compare,unordered_lsm:nativeLog,
    buffer_wal:{...sequence(['[data-act="reset"]','[data-act="sync"]','[data-act="flush"]'],["Dirty page A is not yet safe to flush.","Persist its WAL first; the page may still remain dirty.","Persist page A, then it can be evicted; other log consumers can still retain WAL."]),editable:true},
    latch_crab:sequence(['[data-role="btns"] button:nth-child(1)','[data-role="btns"] button:nth-child(2)','[data-role="btns"] button:nth-child(3)'],["Hold root and child latches during handoff.","The safe internal child cannot propagate a split: release the root.","Latch the safe leaf, release its parent and perform the insert."])
  };
  const p2={
    "4.1":{type:"process",configure:api=>{
      const m=api.state.linkMode,delivered=m==="fair"?"[1,3]":m==="stubborn"?"[1,3,2,2]":m==="fifo"?"[1,2,3]":"[1,3,2]";
      return [
        frame("Queued","The sender has messages 1,2,3; the receiver has none.",{linkStep:0},cells(["Sender queue","1,2,3"],["In transit","None"],["Delivered","[]"])),
        frame("First delivery","Message 1 is delivered.",{linkStep:1},cells(["Sender queue","2,3"],["In transit","m1 arrived"],["Delivered","[1]"])),
        frame("Loss / reordering","Message 2 is lost while 3 can arrive; FIFO buffers 3 instead of delivering it early.",{linkStep:2},cells(["Sender queue","m2 unresolved"],["In transit","m2 lost; m3 arrives"],["Delivered",m==="fifo"?"[1], buffer [3]":"[1,3]"])),
        frame("Retry / dedup","The selected link rule determines whether retries, duplicates and ordering are handled.",{linkStep:3},cells(["Sender",m==="fair"?"No retry in this trace":"Retry m2"],["Receiver rule",m],["Delivered",delivered]))
      ];
    }},
    "4.2":{type:"process",configure:api=>api.state.genMode==="flp"?[
      frame("Silence","Both a crash and a delayed reply produce the same finite observation.",{genStep:0},cells(["Monitor","1 s elapsed; 0 replies"],["Case A","Peer crashed"],["Case B","Reply delayed"])),
      frame("Longer silence","Waiting longer still does not prove a crash without timing assumptions.",{genStep:1},cells(["Monitor","10 s elapsed; 0 replies"],["Case A","Peer crashed"],["Case B","Reply delayed"]))
    ]:phases("genStep",[0,1,2,3],["Neither general knows the other's intent.","B receives the order; A cannot know that.","A receives B's ACK; B cannot know that.","An ACK of the ACK merely moves the remaining uncertainty."]).configure()},
    "4.3":{type:"process",configure:api=>[0,1,2].map((probeStep,i)=>frame(["Direct ping","Ask peers","Peer replies"][i],["The direct A↔D timeout raises suspicion, not proof.","Ask B and C to probe through independent paths.","Replies show D reachable via those paths; missing replies still do not prove a crash."][i],{probeStep,outsourceMode:i===0?"direct":"outsourced"},cells(["Monitor A",i===0?"Suspects D":i===1?"Requests B,C probes":"Receives peer evidence"],["Peers B,C",i<2?"Pending":"D reachable"],["Target D","Alive in this link-fault example"])))},
    "4.4":compare,
    "4.5":{type:"process",configure:api=>phases("bullyStep",api.state.bullyMode==="failover"?[0,1,2]:[0,1,2,3],api.state.bullyMode==="failover"?["Leader 6 fails.","Contact designated alternative 5.","5 replies and announces leadership."]:["Leader 6 fails.","3 contacts higher ranks.","5 receives evidence and no reply from 6.","5 announces leadership to the lower ranks."]).configure()},
    "4.6":{type:"process",configure:api=>api.state.ringMode==="invite"?[
      frame("Groups","Two independent groups currently have leaders.",{invitationStep:0},cells(["G1","P1,P2,P3"],["G2","P4,P5"],["Merged group","None"])),
      frame("Invitation","G1 sends a merge invitation; membership has not changed yet.",{invitationStep:1},cells(["G1","Invites G2"],["G2","Considering"],["Merged group","Pending"])),
      frame("Accepted","A new membership view combines the accepted groups.",{invitationStep:2},cells(["G1","Old view"],["G2","Old view"],["G3","P1,P2,P3,P4,P5"]))
    ]:phases("ringStep",[0,1,2,3,4],["P2 starts an election token.","P3 adds its identity.","P5 adds its identity; failed P6 is skipped.","Live P1 also receives and forwards the token.","The token returns; maximum live rank 5 is announced."]).configure()},
    "5.1":compare,"5.2":compare,"5.3":compare,
    "5.4":{type:"process",configure:api=>{
      const mode=api.state.antiMode;
      return [0,1,2,3].map((repairStep,i)=>frame(["Read / write","Compare","Resolve","Repair / replay"][i],
        mode==="hinted"?["The target replica is unavailable.","Store a bounded hint on a reachable node.","The target recovers and the hint is replayed.","The recovered replica now reflects v3; expired/missing hints still need repair."][i]:
        mode==="read_repair"?["Request one value and peer digests.","A digest mismatch requires full version information.","Reconcile v1 and v2 using the stated version policy.","Write v2 to the stale replica; merely reading did not repair it."][i]:
        ["Request a value and compact peer digests.","Matching encoded digests indicate agreement, subject to collisions.","The coordinator can return the value without additional payload reads.","No mismatched replica needs a repair in this example."][i],
        {repairStep},cells(["Coordinator",i===0?"Requests pending":i===1?(mode==="hinted"?"Hint stored":mode==="read_repair"?"Digests mismatch":"Digests match"):mode==="hinted"?"Replays v3":"Returns v2"],["Replica R1","v2"],["Replica R3",mode==="hinted"?(i<2?"Unavailable":i===2?"Recovered; replay pending":"v3 applied"):mode==="read_repair"&&i<3?"v1":"v2"],["Client / repair",mode==="hinted"?(i===3?"Replay complete":"Original ack not modeled"):i<2?"Reply pending":i===2?"v2 reply sent":"v2 reply received"])));
    }},
    "5.5":{type:"process",configure:api=>api.state.merkleTab==="bvv"?[
      frame("Gap","Dot 4 is missing even though dot 5 has arrived.",{bvvSeen:[1,2,3,5]}),
      frame("Out of order","Dot 7 arrives; missing 4 and 6 still prevent a contiguous base.",{bvvSeen:[1,2,3,5,7]}),
      frame("Close first gap","Receiving 4 advances the base through already-seen 5.",{bvvSeen:[1,2,3,4,5,7]}),
      frame("Close second gap","Receiving 6 advances through already-seen 7; no duplicate event is added.",{bvvSeen:[1,2,3,4,5,6,7]})
    ]:(api.state.bucketValue??9)===[1,2,3,4][api.state.merkleBad??2]?[
      frame("Compare roots","The encoded bucket values already agree.",{merkleRepaired:false,merkleStep:0}),
      frame("Skip repair","No differing bucket exists in this example, so no value transfer is needed.",{merkleStep:1},cells(["Replica values","Already equal"],["Transferred buckets","0"]))
    ]:[
      frame("Compare roots","Compare hashes built from matching bucket encodings.",{merkleRepaired:false,merkleStep:0}),
      frame("Descend","Only the differing branch needs further comparison.",{merkleRepaired:false,merkleStep:1},cells(["Branch to inspect",(api.state.merkleBad??2)<2?"Left":"Right"],["Other branch","Matches; skip"])),
      frame("Find bucket","Compare the differing leaf's actual value, not only its highlight.",{merkleRepaired:false,merkleStep:2},cells(["Replica A",String([1,2,3,4][api.state.merkleBad??2])],["Replica B",String(api.state.bucketValue??9)])),
      frame("Repair","Replace only the differing value; computed roots now match.",{merkleRepaired:true,merkleStep:3})
    ]},
    "5.6":{type:"process",configure:api=>api.state.gossipMode==="plumtree"?[
      frame("Tree push","Send payloads down eager tree links.",{plumStep:0},cells(["Received payload","N1,N2,N3,N4"],["Broken edge","N3 → N5"],["Missing","N5"])),
      frame("Lazy notice","An IHave announces the missing payload through a backup path.",{plumStep:1},cells(["N5","Receives IHave"],["Payload at N5","Still absent"])),
      frame("Graft","Pull the missing payload and mend the eager path.",{plumStep:2},cells(["N5","Payload received"],["Recovery edge","Graft / eager restored"]))
    ]:phases("gossipRound",[0,1,2,3],["Only N1 knows the update.","N1 sends to two peers; N2 and N3 learn it.","Newly informed peers forward; N4 and N5 learn it.","N6 receives the update; redundant paths add resilience, not a delivery deadline."]).configure()},
    "6.1":{type:"process",configure:api=>{
      const sc=api.state.tpcScenario;
      return [0,1,2,3].map((tpcStep,i)=>frame(["Begin","Prepare","Decision / failure","Resolve / wait"][i],
        sc==="coord_crash"?["Participants start working.","Both durably prepare and vote yes.","The coordinator disappears before its decision is learned.","Uncertain participants retain resources until a valid decision can be recovered."][i]:
        sc==="cohort_crash"?["Participants start working.","Both durably prepare.","C2 crashes after preparation; the coordinator records commit.","C2 recovers and consults the durable decision before applying commit."][i]:
        sc==="tpc3_split"?["3PC assumes stronger timing/failure conditions.","An intermediate precommit reaches only one partition.","Timeout-based decisions can diverge when those assumptions fail.","Commit on one side and abort on the other breaks atomicity."][i]:
        ["Participants start working.","Both durably prepare before voting yes.","The coordinator durably records commit before sending it.","Participants learn commit, apply it and release their resources."][i],
        {tpcStep},cells(["Coordinator",i<2?"No decision":sc==="coord_crash"||sc==="tpc3_split"?"Unreachable / partitioned":"Commit record"],["C1",i===0?"Active":i===1?(sc==="tpc3_split"?"Precommitted":"Prepared"):i===3&&sc!=="coord_crash"?"Committed":"Prepared / wait"],["C2",i===0?"Active":i===1?(sc==="tpc3_split"?"Waiting for precommit":"Prepared"):sc==="cohort_crash"&&i===2?"Crashed":i===3&&sc==="tpc3_split"?"Aborted":i===3&&sc!=="coord_crash"?"Committed":"Prepared / wait"])));
    }},
    "6.2":{type:"process",configure:api=>api.state.calvinTab==="spanner"?[100,100+api.state.trueTimeEps,100+2*api.state.trueTimeEps,101+2*api.state.trueTimeEps].map((time,i)=>frame(["Assign","Wait","Equality","Definitely past"][i],["Choose s at the initial interval's latest endpoint.","The earliest possible time is still before s.","earliest = s: the strict TT.after(s) condition is still false.","earliest > s: commit visibility may proceed."][i],{trueTimeNow:time})):
      phases("calvinStep",[0,1,2,3],["Order the transaction inputs.","Replicate the same input order.","Apply the first deterministic command at both replicas.","Apply the second command; both replicas reach the same value."]).configure()},
    "6.3":{type:"process",configure:api=>api.state.hashTab==="perc"?[
      frame("Start","The client obtains a start timestamp and buffers writes.",{percolatorStep:0},cells(["Primary","Unlocked"],["Secondaries","Unlocked"])),
      frame("Prewrite","Store primary/secondary locks and tentative values.",{percolatorStep:1},cells(["Primary","Locked, tentative v2"],["Secondaries","Point to primary"])),
      frame("Primary commit","Commit the primary record at a commit timestamp; it becomes the decision anchor.",{percolatorStep:2},cells(["Primary","Committed @20"],["Secondaries","Still locked"])),
      frame("Finish / recover","Secondaries learn the primary decision and can complete even after client failure.",{percolatorStep:3},cells(["Primary","Committed @20"],["Secondaries","Committed @20"]))
    ]:[frame("Old owners","Keys are assigned on the three-node ring.",{hashNodes:3,ringStep:0}),frame("Plan movement","Register D and identify which owners change before copying their keys.",{hashNodes:4,ringStep:1}),frame("New owners","The affected interval now belongs to D; unrelated keys keep their owners.",{hashNodes:4,ringStep:2})]},
    "6.4":{type:"process",configure:()=>[
      frame("Discovery","Recovery evidence selects the leader prefix and a new epoch.",{zabPhase:"discovery"},cells(["Leader","Epoch 3; prefix [a,b]"],["Follower F2","[a]"],["Follower F3","[a,c*] (*uncommitted)"])),
      frame("Synchronize","Align followers to the recovered prefix; discard only conflicting uncommitted suffixes.",{zabPhase:"sync"},cells(["Leader","Epoch 3; prefix [a,b]"],["Follower F2","[a,b]"],["Follower F3","[a,b]"])),
      frame("Broadcast","A new entry is acknowledged by the voting majority and committed in order.",{zabPhase:"broadcast"},cells(["Leader","[a,b,x=9], committed"],["Follower F2","[a,b,x=9], ACK"],["Follower F3","[a,b], catching up"]))
    ]},
    "6.5":{type:"process",configure:api=>{
      const v=api.state.paxosVariant;
      const common=[
        frame("Prepare","A higher ballot requests promises and any prior accepted values.",{paxosStep:0},cells(["Proposer","Ballot 8; wants green"],["Acceptors","Prepare pending"])),
        frame("Promise","The highest accepted reply is (7,blue), so the proposer must preserve blue.",{paxosStep:1},cells(["Proposer","Must select blue"],["Replies","(5,red),(7,blue),none"])),
        frame("Accept","Send (8,blue); acceptors reject proposals below their promises.",{paxosStep:2},cells(["Proposer","Accept(8,blue)"],["Acceptors","Accepting blue"])),
        frame("Chosen","The accept quorum chooses blue; learning the choice is a separate step.",{paxosStep:3},cells(["Accept quorum","Reached"],["Chosen value","blue"]))
      ];
      if(v==="multi")return common.slice(1).map((f,i)=>i===0?{...f,label:"Stable leader",note:"A prior prepare established the leader ballot and recovered accepted values."}:f);
      if(v==="fast"||v==="epaxos")return [
        frame("Propose","Send a command/dependencies to the protocol's required quorum.",{paxosStep:0},cells(["Command","x += 1"],["Fast-path evidence","Pending"])),
        frame("Compare evidence","Matching values/dependencies permit a fast path; conflicts require recovery.",{paxosStep:1},cells(["Evidence","Matching in this trace"],["Conflicting history","Would need slow path"])),
        frame("Decide","A valid fast-path certificate decides the command; quorum rules are protocol-specific.",{paxosStep:2},cells(["Command","Decided under assumed certificate"],["Recovery","Not needed in this example"]))
      ];
      return common;
    }},
    "6.6":{type:"process",configure:api=>api.state.raftMode==="pbft"?[
      frame("Pre-prepare","Validate an authenticated proposal for a view and sequence.",{pbftPhase:0},cells(["Proposal","x=9, view 2, seq 1"],["Prepared","No"])),
      frame("Prepare","Collect a valid pre-prepare and matching backup prepares.",{pbftPhase:1},cells(["Prepare evidence","2 matching backups (f=1)"],["Prepared","Yes"])),
      frame("Commit","After preparation, collect three matching commits before ordered execution.",{pbftPhase:2},cells(["Commit evidence","3 matching commits"],["Execution","x=9"]))
    ]:phases("raftStep",[0,1,2],["An up-to-date candidate wins a voting majority in term 2.","AppendEntries copies the current-term entry to followers.","The current-term entry reaches a majority and can advance commitIndex."]).configure()}
  };
  const gallery={
    fig1_1:pipeline("f11_node",["client","transport","processor","execution","storage"]),
    fig1_2:compare,fig1_3:compare,fig1_4:compare,
    fig1_5:{type:"trace",configure:api=>api.state.f15_mode==="nonclustered"?[
      frame("Index","Find key 101 in the ordered index.",{indexStep:0},cells(["Index entry","101 → offset 0x400"],["Record","Not loaded"])),
      frame("Heap","Follow the stored offset into the heap.",{indexStep:1},cells(["Heap offset","0x400"],["Record","101, Alice, NY"])),
      frame("Return","Return the loaded row; moving it requires repairing dependent references.",{indexStep:2},cells(["Result","Alice, NY"],["I/O path","Index → heap"]))
    ]:[frame("Leaf","The ordered index leaf stores the complete row.",{indexStep:0},cells(["Leaf key","101"],["Leaf payload","Alice, NY"])),frame("Return","No separate heap lookup is required in this index-organized example.",{indexStep:1},cells(["Result","Alice, NY"],["I/O path","Index leaf"]))]},
    fig1_6:{type:"trace",configure:api=>[
      frame("Secondary","Look up the email in the secondary index.",{indexStep:0},cells(["Secondary key","alice@db.io"],["Reference",api.state.f16_mode==="b"?"Primary key 101":"Offset 0x400"])),
      ...(api.state.f16_mode==="b"?[frame("Primary","Resolve primary key 101 to the current record location.",{indexStep:1},cells(["Primary index","101 → 0x400"],["Record","Pending"]))]:[]),
      frame("Record","Follow the resolved location and read the record.",{indexStep:2},cells(["Offset","0x400"],["Result","101, Alice"]))
    ]},
    fig2_6:{type:"trace",configure:api=>api.state.f26_paged===false?[
      frame("Root","Fetch scattered root 50.",{lookupStep:0},cells(["Read 1","50"],["Next key","25"])),
      frame("Child","Fetch the separate node 25.",{lookupStep:1},cells(["Read 2","25"],["Next key","10"])),
      frame("Leaf","Fetch node 10: three separate node reads in this placement.",{lookupStep:2},cells(["Read 3","10"],["Result","Found"]))
    ]:[frame("First page","One page contains root 50 and its child 25.",{lookupStep:0},cells(["Page 1","50,25,75"],["Next page","2"])),frame("Second page","Page 2 contains key 10: two page reads for this placement.",{lookupStep:1},cells(["Page 2","10,35"],["Result","Found"]))]},
    fig2_7:compare,
    fig2_9:{type:"trace",configure:()=>[
      frame("Root","Search 8: the root separator sends it left.",{f29_layer:"root"},cells(["Search","8"],["Root","8 < 30 → left"])),
      frame("Internal","The internal separator sends 8 to the left leaf.",{f29_layer:"internal"},cells(["Search","8"],["Internal","8 < 10 → left leaf"])),
      frame("Leaf","Find record 8 in the leaf's sorted entries.",{f29_layer:"leaf"},cells(["Leaf","5,8,10"],["Result","8 → value"]))
    ]},
    fig2_14:phases("f214_step",[1,2,3],["A child is underfull and redistribution cannot resolve it.","Copy the right keys and demote the separator into the left nonleaf.","Remove the empty right pointer/page; preserve the routing key ranges."]),
    fig3_6:phases("f36_cells",[1,3,5],["One cell needs one slot and its payload.","Two more inserts consume slots and payload space.","Further inserts shrink the contiguous free region."]),
    fig3_9:compare,
    fig4_1:{type:"trace",configure:()=>[
      frame("Validate","Check the page's format/magic before interpreting its pointers.",{f41_fld:"magic"},cells(["Page read","Header accepted"],["Search","key 175"])),
      frame("High key","The key exceeds this example's high boundary 100.",{f41_fld:"high"},cells(["Search","175"],["Current range","below 100"])),
      frame("Sibling","Follow the published right-sibling link rather than trusting a stale parent.",{f41_fld:"sib"},cells(["Next range","[100,200)"],["Search","175"])),
      frame("Found","The right page contains the key; the high-key/link mechanism preserved lookup.",{f41_fld:"high"},cells(["Right page","key 175"],["Result","Found"]))
    ]},
    fig4_2:{type:"trace",configure:api=>{
      const pages=Math.ceil((api.state.payloadKiB??10)/4);
      return [frame("Leaf","The leaf contains an overflow reference, not the entire payload.",{overflowStep:0},cells(["Leaf","Overflow pointer"],["Read payload","0 KiB"])),...Array.from({length:pages},(_,i)=>frame(`Page ${i+1}`,"Follow the next page and append its payload bytes.",{overflowStep:i+1},cells([`Overflow page ${i+1}`,`${Math.min(4,(api.state.payloadKiB??10)-i*4)} KiB`],["Read payload",`${Math.min((i+1)*4,api.state.payloadKiB??10)} KiB`])))]
    }},
    fig5_1:phases("f51_phase",["dirty","flush","evict"],["The cached page has changed; its WAL record must precede its data write.","Persist WAL, then safely write the dirty data page.","The clean, unpinned frame can be replaced."]),
    fig5_4:{type:"process",configure:api=>[0,1,2].map((historyStep,i)=>frame(["Read","First commit","Second decision"][i],["Two transactions consider a cross-row invariant.","T1 sets x=0.","Snapshot isolation can allow y=0 too; serial order observes x=0 and preserves y=1."][i],{historyStep},cells(["T1",i?"Committed x=0":"Reads x=1,y=1"],["T2",i===2?(api.state.f54_mode==="skew"?"Committed y=0":"Keeps y=1"):"Considers update"],["Final invariant",i===2&&api.state.f54_mode==="skew"?"x+y=0: broken":"x+y≥1"])) )},
    fig5_9:phases("f59_step",[1,2,3],["Latch the root while finding the child.","Latch the safe internal node, then release the root.","Latch the safe leaf, then release the internal node."]),
    fig6_1:nativeBW,fig6_2:compare,
    fig7_3:phases("f73_flushes",[0,1,2,3],["The active table has not yet produced a disk run.","Switch/flush an immutable table while a new active table accepts writes.","A second flush adds another immutable run.","A third run exists; reads and compaction must reconcile versions across runs."]),
    fig7_4:phases("f74_step",[1,2,3,4],["Keep one current head per sorted iterator in the heap.","Emit k1 and advance its iterator.","Resolve the two k2 versions; retain v4 and advance their heads.","Emit k3; both iterators and the heap are exhausted."]),
    fig7_16:compare,figI_1:compare,
    fig8_1:{type:"trace",configure:api=>[
      frame("Request","A sends a write; it has not yet learned the result.",{messageStep:0},cells(["Sender A","Waiting"],["Server B","x=0"])),
      frame("Execute","B executes the write; execution and acknowledgment are separate events.",{messageStep:1},cells(["Sender A","Still waiting"],["Server B","x=9"])),
      frame("Response",api.state.f81_net==="lost"?"The ACK is lost; A is uncertain even though B changed state.":"A receives the ACK and learns that B executed the write.",{messageStep:2},cells(["Sender A",api.state.f81_net==="lost"?"Outcome unknown":"Success received"],["Server B","x=9"]))
    ]},
    fig8_2:compare,
    fig9_1:{type:"process",configure:api=>[0,1,2].map((probeStep,i)=>frame(["Suspect","Probe peers","Observe"][i],["A direct timeout raises suspicion.","B and C try independent routes to D.","Responses or continued silence are evidence, not a perfect failure oracle."][i],{probeStep},cells(["A",i?"Peer probes":"Direct timeout"],["B,C",i<2?"Pending":api.state.f91_fault==="crash"?"No replies":"Reach D"],["D",api.state.f91_fault==="crash"?"Crashed in selected scenario":"Alive; direct link failed"])))},
    fig9_2:compare,
    fig10_2:phases("f102_step",["a","b","c"],["3 contacts designated alternative 5 after 6 fails.","5 responds that it is alive.","5 announces its leadership to the cluster."]),
    fig11_5:compare,fig11_6:compare,
    fig12_1:{type:"process",configure:api=>{
      const mode=api.state.f121_mode??"c",sets=mode==="a"?["S","S,A,B,C,D","S,A,B,C,D"]:mode==="b"?["S","S,A","S,A,B","S,A,B,C,D"]:["S","S,A,B","S,A,B,C,D"];
      return sets.map((set,i)=>frame(`Stage ${i}`,i===0?"Only the sender has the update.":mode==="a"?"The sender directly contacts recipients.":mode==="b"?"A planned pairwise exchange repairs another peer.":"Informed peers forward the update along additional paths.",{spreadStep:i},cells(["Method",mode==="a"?"Broadcast":mode==="b"?"Anti-entropy":"Gossip"],["Informed (toy nodes)",set],["Uninformed",["S","A","B","C","D"].filter(n=>!set.split(",").includes(n)).join(", ")||"None"])));
    }},
    fig13_1:{type:"process",configure:api=>[0,1,2].map((commitStep,i)=>frame(["Begin","Votes","Decision"][i],["Participants begin local work.","Record preparation before a yes vote; one no vote forces abort.","Durably record the global outcome before participants apply it."][i],{commitStep},cells(["Coordinator",i<2?"Pending":api.state.f131_out==="abort"?"ABORT logged":"COMMIT logged"],["Cohorts",i===0?"Working":i===1?(api.state.f131_out==="abort"?"Yes / No":"Yes / Yes"):(api.state.f131_out==="abort"?"Aborted":"Committed")])))},
    fig13_2:{type:"process",configure:()=>[frame("Old ring","Keys use the existing three-node mapping.",{f132_four:false,ringStep:0}),frame("Movement plan","Add D and identify its changed owner interval.",{f132_four:true,ringStep:1}),frame("New mapping","Only keys whose owner changed move to D.",{f132_four:true,ringStep:2})]},
    fig14_1:{type:"process",configure:api=>api.state.f141_multi===false?[
      frame("Prepare","A new ballot requests promises and previous acceptances.",{paxosStep:0},cells(["Ballot","8"],["Promise evidence","Pending"])),
      frame("Select","Preserve the highest previously accepted value returned by the quorum.",{paxosStep:1},cells(["Highest acceptance","(7,blue)"],["Selected","blue"])),
      frame("Accept","A valid accept quorum chooses (8,blue).",{paxosStep:2},cells(["Accept quorum","Reached"],["Chosen","blue"]))
    ]:[frame("Leader ready","A stable leader has already prepared its ballot and recovered accepted slots.",{paxosStep:0},cells(["Prepare","Previously completed"],["Next slot","Pending"])),frame("Replicate","The leader proposes the next slot under that ballot.",{paxosStep:1},cells(["Slot","x=9"],["Accept quorum","Pending"])),frame("Chosen","The accept quorum chooses the slot without repeating prepare.",{paxosStep:2},cells(["Slot","x=9 chosen"],["Prepare","Amortized"]))]},
    fig14_2:{type:"process",configure:()=>[
      frame("Follower","A follower waits in term 2.",{f142_role:"follower"},cells(["Term","2"],["Role","Follower"],["Log","[T1:a=1]"])),
      frame("Candidate","A timeout starts a new term and requests votes.",{f142_role:"candidate"},cells(["Term","3"],["Vote requests","Sent"],["Log","[T1:a=1]"])),
      frame("Leader","An up-to-date candidate receives a voting majority.",{f142_role:"leader"},cells(["Term","3"],["Voting majority","Reached"],["Log","[T1:a=1]"])),
      frame("Replicate / commit","A current-term entry reaches a majority and can become committed.",{f142_role:"leader"},cells(["Term","3"],["Replicated entry","T3:x=9"],["commitIndex","2"]))
    ]},
    fig14_3:{type:"process",configure:()=>[
      frame("Pre-prepare","Validate the authenticated proposal before accepting prepare evidence.",{pbftPhase:0,matching:1,prepareVotes:0}),
      frame("First prepare","One matching backup prepare is not enough for f=1.",{pbftPhase:1,matching:1,prepareVotes:1}),
      frame("Prepared","A valid pre-prepare plus two matching backup prepares reaches preparation.",{pbftPhase:1,matching:2,prepareVotes:2}),
      frame("First commit","After preparation, one commit message is still insufficient.",{pbftPhase:2,matching:1,prepareVotes:2}),
      frame("Commit certificate","Three matching authenticated commits permit ordered execution.",{pbftPhase:2,matching:3,prepareVotes:2})
    ]},
    figII_1:{type:"trace",configure:()=>[
      frame("Local log","A proposed update first has recoverable local state.",{fII1_layer:"node"},cells(["Local WAL","Proposal logged"],["Replicas","Pending"],["Client","Waiting"])),
      frame("Replicate","Send the proposal to the replica group.",{fII1_layer:"cluster"},cells(["Local WAL","Logged"],["Replicas","Receiving"],["Client","Waiting"])),
      frame("Agree","The protocol's required quorum agrees on the operation's position.",{fII1_layer:"cluster"},cells(["Replication","Quorum reached"],["Ordering","Decided"],["Client","Waiting for apply"])),
      frame("Apply","Apply the decided command to local storage and return its outcome.",{fII1_layer:"both"},cells(["Storage","k101=Alice applied"],["Ordering","Committed"],["Client","Result returned"]))
    ]}
  };
  const added={
    x1:compare,
    x2:{type:"process",configure:api=>Array.from({length:api.state.mode===1?4:3},(_,step)=>frame(`State ${step+1}`,api.state.mode===0?["Search uses the current leaf range.","A sibling/high key is published before the parent catches up.","The parent now routes directly to the new sibling."][step]:api.state.mode===1?["Read the leaf's overflow reference.","Load the first payload page.","Load the second payload page.","Load the final partial payload page."][step]:["The full keys repeat the same prefix.","Extract the shared prefix once.","Encode suffixes; reconstruct keys on read." ][step],{step}))},
    x3:phases("step",[0,1,2,3],["A reader retains the old root.","Copy and persist the changed leaf-to-root path.","Publish the new durable root for new readers.","Reclaim only when no active old reader can reach the old unique pages."]),
    x4:phases("step",[0,1,2,3],["Crash leaves a missing winner update and an already-flushed loser update.","Analysis reconstructs winners, losers and dirty-page metadata.","Redo repeats missing history; pageLSN avoids duplicate application.","Undo the loser and log a redoable compensation record."]),
    x5:{type:"process",configure:api=>phases("step",[0,1,2],api.state.mode===2?["T1 holds A while T2 holds B.","T1 waits for B and T2 waits for A: a cycle forms.","Abort T2, release B and let T1 proceed."]:api.state.mode===1?["T1 reads both available workers.","T1 commits A=0.","T2 sees A=0 and keeps B=1, preserving availability."]:["Both transactions read A=1 and B=1 in one snapshot.","T1 sets A=0 based on the snapshot's B=1.","T2 also sets B=0 from its old snapshot: the invariant breaks."]).configure()},
    x6:compare,x7:compare,
    x8:{type:"trace",configure:()=>[
      frame("Initial","Neither process has performed an event.",{a:[0,0],b:[0,0],la:0,lb:0,sent:null}),
      frame("A event","A increments only its own component.",{a:[1,0],b:[0,0],la:1,lb:0,sent:null}),
      frame("B event","B's independent event is concurrent with A's.",{a:[1,0],b:[0,1],la:1,lb:1,sent:null}),
      frame("Message","B merges A's sent vector, then counts the receive event.",{a:[1,0],b:[1,2],la:1,lb:2,sent:[1,0]})
    ]},
    x9:{type:"process",configure:api=>api.state.mode===1?[]:phases("step",[0,1,2,3],["All replicas start at v0.","A partial write reaches A only.","The first read returns v1 without making it durable on its read quorum.","A later read returns v0: the completed-read reversal is not linearizable."]).configure()},
    x10:phases("step",[0,1,2,3],["Begin local transaction work.","Participants prepare durably before voting.","The coordinator becomes unreachable.","Recover the logged decision, or remain uncertain if no decision is recovered."]),
    x11:phases("step",[0,1,2],["Collect durable promise/acceptance replies.","Select the highest reported accepted value, or a fresh value only if none exists.","A valid accept quorum chooses the proposal."]),
    x12:compare
  };
  function definition(diagram) {
    const table=diagram.kind==="gallery"?gallery:diagram.source==="p1"?p1:diagram.source==="p2"?p2:added;
    const result=table[diagram.model];
    if(!result)throw new Error(`Missing interaction contract: ${diagram.id}`);
    return result;
  }
  function register(diagrams) {
    manifest.clear();
    for(const diagram of diagrams) {
      if(manifest.has(diagram.id))throw new Error(`Duplicate interaction contract: ${diagram.id}`);
      manifest.set(diagram.id,{id:diagram.id,type:definition(diagram).type});
    }
    return [...manifest.values()];
  }
  function comparisonPanel(api,root) {
    const id=api.diagram.model,source=api.diagram.source;
    const mode=id==="hw_constraints"?"hardware":["fig1_3","fig1_4"].includes(id)?"family":["layouts_fig","fig1_2"].includes(id)?"layout":id==="three_vars"?"variables":id==="fig7_16"?"runs":id==="fig8_2"?"synchrony":null;
    if(!mode){root.innerHTML='<span class="interaction-label">Change an input or comparison mode and inspect the computed outcome below.</span>';return {refresh(){},dispose(){}};}
    const s={amount:mode==="hardware"?16:["runs","family"].includes(mode)?3:4,offset:0,projection:1,flushed:false,compacted:false,delay:50};
    const prefix=api.prefix;
    root.innerHTML=`<div class="comparison-controls">${["hardware","layout","runs","family"].includes(mode)?`<label for="${prefix}-amount">${mode==="hardware"?"Requested bytes":mode==="runs"?"Sorted runs":mode==="family"?"Requested entries":"Toy rows"} <input id="${prefix}-amount" data-amount type="range" min="1" max="${mode==="hardware"?64:mode==="runs"?4:mode==="family"?3:8}" value="${s.amount}"></label>`:""}${mode==="hardware"?`<label for="${prefix}-offset">Start offset <input id="${prefix}-offset" data-offset type="range" min="0" max="4095" value="0"></label>`:mode==="layout"?`<button type="button" data-projection>Read one field / all fields</button>`:mode==="family"?"":mode==="variables"?'<button type="button" data-flush>Compare before / after flush</button>':mode==="runs"?'<button type="button" data-compact>Compare compacted / separate runs</button>':`<label for="${prefix}-delay">Observed delay (ms)<input id="${prefix}-delay" data-delay type="range" min="10" max="200" value="50"></label>`}</div><div data-computed></div>`;
    function refresh() {
      let data,note;
      if(mode==="hardware"){
        const selected=api.host.querySelector(".viz-btn.is-active")?.textContent??"",ram=selected.includes("RAM"),pages=Math.ceil((s.offset+s.amount)/4096);
        data=cells(["Request",`${s.amount} bytes @${s.offset}`],["Transfer",ram?`${s.amount} addressed bytes`:`${pages} logical block(s)`,ram?"No disk block required":`${pages*4096} block bytes`]);
        note="4-KiB logical blocks are a teaching assumption; this counts transfer units, not measured device latency.";
      } else if(mode==="layout"){
        const selected=source==="p1"?api.host.querySelector("[data-mode].is-active")?.dataset.mode:api.state?.f12_mode??"both";
        const needed=s.amount*s.projection,rowLoaded=s.amount*3,columnLoaded=needed;
        data=selected==="wide"?cells(["Toy row keys",String(s.amount)],["Requested qualifiers",String(s.projection),`${needed} latest-version cells`],["Family files",s.projection===1?"contents only":"contents + anchors"]):cells(["Requested",`${s.amount} rows × ${s.projection} fields`,`${needed} useful cells`],["Row layout",`${rowLoaded} cells loaded`],["Column layout",`${columnLoaded} cells loaded`]);
        note=selected==="wide"?"Latest-version toy cells are grouped by families; this is not an analytical column scan or a physical-I/O measurement.":`Toy three-field rows, no cache/compression. Selected ${selected}.`;
      } else if(mode==="family"){
        const contents=id==="fig1_3"?(api.state.f13_fam??"contents")==="contents":(api.state.family??0)===0;
        const entries=contents?["html@t9","html@t8","html@t6"]:["cnnsi.com@t9","my.look.ca@t8"];
        data=cells(["Row key","com.cnn.www"],["Family",contents?"contents":"anchor"],["Returned entries",...entries.slice(0,s.amount),`${Math.max(0,s.amount-entries.length)} requested entries absent`]);
        note="Read the selected family's available cells; sparse anchors and timestamped contents are not analytical column projections.";
      } else if(mode==="variables"){
        const flag=name=>api.host.querySelector(`[data-var="${name}"]`)?.classList.contains("is-active")??false,buffer=flag("buf"),immutable=flag("imm"),ordered=flag("ord"),persisted=!buffer||s.flushed;
        data=cells(["Update buffer",buffer&&!s.flushed?"k1=v2 pending":"Empty"],["Stored versions",persisted?(immutable?"k1=v1; k1=v2":"k1=v2 overwrites v1"):"k1=v1"],["Key access",ordered?"Ordered keys":"Unordered keys"]);
        note="Buffering changes when v2 reaches storage; immutability changes whether v1 remains; ordering changes the access path.";
      } else if(mode==="runs"){
        data=cells(["Point miss",`${s.compacted?1:s.amount} run probes`],["Stored versions",`${s.compacted?3:3*s.amount} records`],["Compaction work",s.compacted?`Read ${3*s.amount}, write 3`:"Not performed"]);
        note="Each toy run updates the same three keys; compaction keeps their latest versions. Counts are logical records/probes, not SSD amplification benchmarks.";
      } else {
        const selected=api.state?.synchrony??1;
        data=cells(["Delay",`${s.delay} ms`],["Assumption",["Known bound 100 ms","Bound only after stabilization","No delay bound"][selected]],["Conclusion",selected===0?(s.delay>100?"Timing assumption violated":"Within assumed bound"):selected===1?"Need eventual stability for progress":"Silence cannot prove a crash"]);
        note="Changing the timing model changes valid conclusions, not whether the hidden peer has actually crashed.";
      }
      root.querySelector("[data-computed]").innerHTML=DBI.interactiveModels.boxes(data,"Computed comparison outcome")+`<p class="flow-note">${note}</p>`;
    }
    for(const [attr,key] of [["amount","amount"],["offset","offset"],["delay","delay"]])root.querySelector(`[data-${attr}]`)?.addEventListener("input",e=>{s[key]=Number(e.target.value);refresh();});
    root.querySelector("[data-projection]")?.addEventListener("click",()=>{s.projection=s.projection===1?3:1;refresh();});
    root.querySelector("[data-flush]")?.addEventListener("click",()=>{s.flushed=!s.flushed;refresh();});
    root.querySelector("[data-compact]")?.addEventListener("click",()=>{s.compacted=!s.compacted;refresh();});
    refresh();return {refresh,dispose(){}};
  }
  function attach(api,root) {
    const def=definition(api.diagram);
    if(def.type==="comparison"){
      root.dataset.interactionType="comparison";
      return comparisonPanel(api,root);
    }
    let list=[],index=0,timer=null,generation=0,speed=1100,disposed=false,applying=false,custom=false,automatic=false;
    let liveAncestor=null;
    root.dataset.interactionType=def.type;
    api.host.closest(".model-section")?.classList.add("has-player-reset");
    root.innerHTML=`<div class="playback-controls" role="group" aria-label="${def.type==="trace"?"Trace":"Walkthrough"} controls"><span class="interaction-label">${def.type==="trace"?"Request trace":"Guided steps"}</span><button type="button" data-playback="previous">Previous</button><button type="button" data-playback="next">Step →</button><button type="button" data-playback="play" aria-pressed="false">Play</button><button type="button" data-playback="reset">Reset</button><label for="${api.prefix}-speed">Pace <select id="${api.prefix}-speed" data-speed><option value="1800">Slow</option><option value="1100" selected>Normal</option><option value="500">Fast</option></select></label><output data-frame></output><button type="button" data-reference aria-pressed="false" hidden>Show reference schematic</button></div><p class="flow-note" data-note aria-live="polite"></p><div class="flow-state" data-flow-state></div>`;
    const previous=root.querySelector('[data-playback="previous"]'),next=root.querySelector('[data-playback="next"]'),play=root.querySelector('[data-playback="play"]'),readout=root.querySelector("[data-frame]"),note=root.querySelector("[data-note]"),state=root.querySelector("[data-flow-state]");
    function write() {
      if(disposed)return;
      const f=list[index];previous.disabled=!custom&&index===0;next.disabled=!f||(!custom&&index===list.length-1);play.disabled=!f;
      previous.hidden=!f;next.hidden=!f;play.hidden=!f;
      root.querySelector("[data-speed]").closest("label").hidden=!f;
      root.querySelector(".interaction-label").textContent=!f?"Live inputs":def.type==="trace"?"Request trace":"Guided steps";
      const running=timer!==null||automatic;
      liveAncestor=api.host.closest("#map-inspector")??liveAncestor;
      play.textContent=running?"Pause":"Play";play.setAttribute("aria-pressed",String(running));
      note.setAttribute("aria-live",running?"off":"polite");
      if(liveAncestor)liveAncestor.setAttribute("aria-live",running?"off":"polite");
      readout.textContent=custom?"Custom input — paused":f?`${index+1}/${list.length} · ${f.label}`:"Input-driven comparison";
      const outcome=api.diagram.source==="added"&&["x3","x4","x9","x10"].includes(api.diagram.model)&&!custom?api.host.querySelector(".model-readout"):null;
      note.textContent=outcome?outcome.textContent:custom?"The diagram recomputes from your inputs. Step restarts the guided example.":f?f.note:"Use this mode's inputs; a timed sequence would not help explain this comparison.";
      api.host.classList.toggle("caption-copied",Boolean(outcome));
      api.host.classList.toggle("has-guided-steps",Boolean(f));
      state.innerHTML=!custom&&f?.data?DBI.interactiveModels.boxes(f.data,"Current walkthrough state"):"";
      api.host.classList.toggle("has-live-trace",!custom&&Boolean(f?.data));
      root.querySelector("[data-reference]").hidden=custom||!f?.data;
    }
    function pause() {
      generation++;if(timer!==null)clearTimeout(timer);timer=null;playing.delete(handle);write();
    }
    function rebuild() {
      list=def.configure(api);
      if(list.some(f=>!f.label||!f.note))throw new Error(`Invalid walkthrough frame: ${api.diagram.id}`);
      index=Math.max(0,Math.min(index,list.length-1));write();
    }
    function apply(nextIndex) {
      pause();if(disposed)return;
      custom=false;
      index=Math.min(list.length-1,Math.max(0,nextIndex));if(!list[index])return;
      applying=true;
      try {
        if(def.legacy||def.replay){
          api.resetContent();
          for(const f of list.slice(0,index+1)) {
            if(Object.keys(f.patch).length)api.setState(f.patch);
            for(const command of f.actions){if(command.click)api.click(command.click);else api.act(command.action,...(command.args??[]));}
          }
        } else {
          api.setState(list[index].patch);
          for(const command of list[index].actions){if(command.click)api.click(command.click);else api.act(command.action,...(command.args??[]));}
        }
        api.render();write();
      } finally {applying=false;}
    }
    function schedule(token) {
      timer=setTimeout(()=>{
        if(disposed||token!==generation)return;
        if(!api.host.isConnected||!api.host.getClientRects().length||document.hidden){pause();return;}
        automatic=true;
        try {
          const nextIndex=index+1;
          apply(nextIndex);
          if(index<list.length-1)start();else pause();
        } finally {automatic=false;write();}
      },speed);write();
    }
    function start() {
      if(disposed||document.hidden||list.length<2)return;
      pause();if(custom||index===list.length-1)apply(0);
      const token=++generation;playing.add(handle);schedule(token);
    }
    const handle={
      get applying(){return applying;},
      get snapshot(){return {type:def.type,index,frames:list.map(f=>({label:f.label,note:f.note})),playing:timer!==null,disposed};},
      pause,
      refresh(element){
        if(disposed||applying)return;
        pause();const signature=list.map(f=>f.label).join("|");rebuild();
        if(signature!==list.map(f=>f.label).join("|")) {
          index=0;
          if(list.length){apply(0);return;}
        }
        const samePatch=f=>Object.keys(f.patch).length>0&&Object.entries(f.patch).every(([key,value])=>JSON.stringify(api.state[key])===JSON.stringify(value));
        let matched=Boolean(list[index]&&samePatch(list[index]));
        if(!list[index]||!samePatch(list[index])) {
          const match=list.findIndex(samePatch);
          if(match>=0){index=match;matched=true;}
        }
        if(element) {
          const button=element.closest?.("button,g[onclick]");
          const matches=list.flatMap((f,i)=>f.actions.some(command=>command.click?api.host.querySelector(command.click)===button:button?.getAttribute("onclick")?.includes(`'${command.action}'`))?[i]:[]);
          if(matches.length){index=matches.includes(index+1)?index+1:matches.length>1&&index===list.length-1?0:matches[0];matched=true;}
          if(def.legacy&&button?.dataset.act==="prev"){index=Math.max(0,index-1);matched=true;}
        }
        if((def.replay||def.editable)&&element)custom=true;
        else if(element?.closest?.("button,input,select,g[onclick]"))custom=!matched&&list.length>0;
        else if(matched)custom=false;
        write();
      },
      step:()=>apply(custom?0:index+1),
      jump:apply,
      dispose(){if(disposed)return;pause();disposed=true;},
      play:start
    };
    previous.onclick=()=>apply(custom?0:index-1);next.onclick=()=>apply(custom?0:index+1);
    play.onclick=()=>timer===null?start():pause();
    root.querySelector('[data-playback="reset"]').onclick=()=>{pause();api.resetModel();};
    root.querySelector("[data-speed]").onchange=e=>{const resume=timer!==null;pause();speed=Number(e.target.value);if(resume)start();};
    root.querySelector("[data-reference]").onclick=e=>{
      pause();
      const shown=api.host.classList.toggle("show-reference");
      e.target.setAttribute("aria-pressed",String(shown));e.target.textContent=shown?"Hide reference schematic":"Show reference schematic";
    };
    rebuild();apply(0);return handle;
  }
  document.addEventListener("visibilitychange",()=>{if(document.hidden)for(const player of [...playing])player.pause();});
  return {register,attach,manifest,playing,definition};
})();
