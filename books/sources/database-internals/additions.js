DBI.enhancements = [
  {
    id: "x1", themeId: 1, chapter: "ch3", title: "Binary encodings, checksums and fanout",
    prereq: "Slotted pages and high-fanout B-trees",
    fit: "Turn a logical key into a portable byte representation, then derive how its width changes the number of children that fit in a page.",
    explanation: [
      "A file outlives the process that created it. An integer therefore needs an explicit width, byte order and interpretation, not the machine's native object layout. For example, unsigned 258 is [1, 2] in two-byte big-endian form and [2, 1] in little-endian form. A reader using the wrong byte order interprets [1, 2] as 513. A format version tells the decoder which contract to apply.",
      "A checksum detects accidental byte corruption; it neither repairs the bytes nor proves that a structurally valid page belongs to the correct transaction. Production algorithms and coverage differ. This model deliberately uses a small additive checksum to expose collisions: different data can have the same sum. It is not a recommendation to use that checksum in a database.",
      "For an illustrative internal page of B bytes, header H, separator width K and pointer width P, F children occupy H + (F−1)K + FP bytes. Thus F = floor((B−H+K)/(K+P)). Larger keys reduce fanout; prefix compression can improve it but adds decoding and update work. Leaf record capacity is separate, so a fixed claim of three page reads cannot follow from fanout alone."
    ],
    example: "With B=4096, H=64, K=16 and P=8, the internal page fits 168 child pointers. If K grows to 64, it fits only 56. The slider changes this actual capacity calculation.",
    misconception: "Checksums are not cryptographic authenticity checks, and a B-tree page is not necessarily the hardware's physical write unit.",
    why: "Encoding mistakes create unreadable upgrades; wide separators and oversized values change I/O and cache behavior before the query optimizer sees them.",
    quiz: [{q:"Why can a checksum pass after decoding with the wrong byte order?",a:"The bytes are unchanged; their interpretation is wrong. Versioning and an explicit encoding contract address a different failure from corruption."},{q:"Why does prefix compression not make every point lookup cheaper?",a:"It saves bytes and can raise fanout, but decoding costs CPU and may require reconstructing neighboring prefixes. Cached workloads can favor simpler encodings."}],
    deeper: ["Physical blocks, filesystem blocks and database pages are distinct units. Durable flushes and torn-page handling depend on the engine and device contract.", "Heap slot IDs may stay stable while cells move; a sorted B-tree pointer array is a different indirection contract. Do not assume its positional index is a permanent row identity."],
    source: "PostgreSQL page-layout documentation; book Chapters 2–3",
    exercise: "Derive capacity when K=32, then flip one byte and try a checksum-preserving two-byte change. Explain which failure each experiment detects.",
    acceptance: "Show the capacity arithmetic and a collision example; distinguish byte integrity, schema interpretation and logical validity."
  },
  {
    id: "x2", themeId: 2, chapter: "ch4", title: "B-link splits, overflow and prefix compression",
    prereq: "B-tree lookup, splits and page formats",
    fit: "Show how an index remains searchable while a split has reached the sibling pages but has not yet reached their parent.",
    explanation: [
      "Suppose a parent still directs key 75 to a leaf containing keys below 100. A concurrent split moves keys 50–99 into a new right sibling. Publishing a right link and a high-key boundary lets a reader detect that 75 is outside the left page's range and follow the sibling link, even before the parent separator is installed. This is a B-link idea, not permission to reorder arbitrary durable writes.",
      "A complete implementation coordinates latches or validation, publication order, recovery and eventually the parent's routing information. Sibling redistribution can delay a split when a neighbor has room; B* variants distribute occupancy across siblings rather than blindly splitting every full node in half. These choices trade structural work for occupancy and concurrency complexity.",
      "Large values may live in overflow pages, leaving a short reference in the leaf. That keeps routing pages compact but makes one logical read follow several physical pages. Prefix compression instead saves repeated key prefixes inside an index. It affects space and decoding, not the fundamental ordering of keys."
    ],
    example: "Search for 75 before and after the delayed parent update. Then inspect a 10 KiB value using 4 KiB illustrative payload pages: one leaf reference plus three overflow pages, before cache effects.",
    misconception: "A stale parent does not mean a reader may return a wrong key; it needs an explicit safe traversal mechanism. Overflow is not free space.",
    why: "These mechanisms explain why page splits need more than a textbook array operation and why a compact index can still incur expensive payload reads.",
    quiz: [{q:"What must a reader check before following the split page's right link?",a:"Its search key must be beyond that page's high-key boundary, using the engine's boundary convention and concurrency validation."},{q:"When is overflow storage a poor fit?",a:"When a workload repeatedly needs the entire large value: indirection, extra reads and cache churn may dominate the compact leaf benefit."}],
    deeper: ["The diagrams use upper-exclusive ranges; real implementations may use different high-key comparisons.", "Compression and bulk loading have workload-specific costs. Bulk loading presorted data avoids repeated insert/split work but is not a substitute for incremental update handling."],
    source: "Book Chapter 4",
    exercise: "Repeat the split trace for a key on each side of 50. Explain why publishing a parent pointer before the new child is readable would be unsafe.",
    acceptance: "Trace both lookup paths and name the publication/recovery assumptions."
  },
  {
    id: "x3", themeId: 2, chapter: "ch6", title: "Copy-on-write roots and snapshot lifetime",
    prereq: "B-tree paths and immutable pages",
    fit: "Derive snapshot isolation from immutable paths and a carefully published new root, rather than from the phrase 'lock-free reads'.",
    explanation: [
      "A reader starts with root R0. Updating a leaf creates L1 rather than overwriting L0; the writer then copies the ancestors whose child pointers changed. Unchanged subtrees are shared. The reader can still traverse R0 while a new reader eventually starts at R1.",
      "The writer must make the new pages durable before publishing the root according to the engine's atomic root/metadata protocol. A crash before publication leaves the old root authoritative; a crash after a durable publication exposes the new snapshot. Copy-on-write removes one class of reader/writer conflict, not every source of locking or durability complexity.",
      "Reclaiming old pages is the other half of the design. An old page cannot be recycled while an active reader can still reach it. Long-running snapshots therefore retain space and increase garbage-collection pressure. Updating a hot leaf repeatedly may copy an entire ancestor path each time, motivating buffering and write batching."
    ],
    example: "The stepper keeps R0→A0→L0 reachable by an old reader while R1→A1→L1 is built. Release the old snapshot before reclaiming its unique pages.",
    misconception: "An immutable page is not automatically durable, and publishing a new root does not immediately free the previous version.",
    why: "This connects the clean snapshot abstraction to write amplification, metadata atomicity and operational space retention.",
    quiz: [{q:"Which pages can two snapshots safely share?",a:"Unchanged immutable subtrees; changed leaf-to-root paths need distinct versions."},{q:"Why can one slow reader increase storage usage?",a:"Its root still reaches older versions that reclamation cannot reuse safely."}],
    deeper: ["Crash-atomic root publication is engine-specific; this is a protocol walkthrough, not a storage-device simulator."],
    source: "Book Chapter 6",
    exercise: "Predict the reachable pages after each step, then try reclaiming with the old reader active and again after releasing it.",
    acceptance: "Never reclaim an actively reachable page; distinguish durable pages from the durable root."
  },
  {
    id: "x4", themeId: 3, chapter: "ch5", title: "ARIES: repeat history, then undo",
    prereq: "WAL, buffer pools, transaction commit and log sequence numbers",
    fit: "Recover a crash with both committed updates missing from disk and uncommitted updates already present on disk.",
    explanation: [
      "STEAL lets an uncommitted dirty page reach disk; NO-FORCE lets a committed transaction finish without flushing every data page. Together they make normal execution faster but require recovery to undo losers and redo missing history. The WAL-before-data rule makes both operations possible.",
      "ARIES analysis reconstructs transaction status and the dirty-page table from the checkpoint and subsequent log. Redo starts at the earliest relevant recLSN and repeats history, including loser updates when needed. For a candidate record, the page's pageLSN and dirty-page metadata help decide whether the update is already present; redo is not 'apply every committed transaction blindly'.",
      "Undo follows loser transactions' previous-record chains in reverse. Each undo action writes a compensation log record (CLR) describing the compensation and where undo should continue. CLRs are redoable but are not themselves undone, allowing recovery to resume safely if it crashes again. The model shows one loser and one winner, not the full ARIES algorithm."
    ],
    example: "Log 10: T1 sets page A to 8. Log 20: T2 sets B to 9. Log 30: T1 commits. At the crash, A is still 1 on disk while uncommitted B=9 was flushed. Recovery must redo A and undo B.",
    misconception: "WAL does not mean every dirty frame is pinned or that a transaction's commit makes its log immediately discardable.",
    why: "The hardest crash states contain both missing committed data and present uncommitted data. A single 'restore latest snapshot' animation misses that distinction.",
    quiz: [{q:"Why can redo include a loser update?",a:"ARIES repeats the recorded history before undoing losers, including dependencies and physiological changes needed to reconstruct that history."},{q:"What survives a second crash during undo?",a:"The durable CLR, whose redo reapplies the compensation and whose undoNextLSN guides the remaining undo."}],
    deeper: ["This general ARIES model should not be presented as PostgreSQL's literal undo architecture.", "Log retention also depends on checkpoints, backups, replication and other consumers; flushing one example page is not a universal log-truncation permission."],
    source: "Book Chapter 5, Recovery / ARIES; PostgreSQL WAL documentation for WAL-before-data",
    exercise: "Step analysis→redo→undo, compare A and B to their initial/committed values, and explain what a repeated redo should do.",
    acceptance: "A=8, B=initial 2; redo skips already applied updates using pageLSN; loser undo has a CLR."
  },
  {
    id: "x5", themeId: 3, chapter: "ch5", title: "Isolation schedules, write skew and deadlock",
    prereq: "Transaction snapshots, reads, writes and logical locks",
    fit: "Separate a semantic anomaly from a scheduling deadlock and from a short-lived physical latch.",
    explanation: [
      "An application invariant may depend on multiple rows. Two schedulers read a snapshot with worker A and B both available; each disables a different worker after checking that the other remains available. Snapshot isolation sees no same-row write conflict, so both can commit and leave no available worker. Serializable execution must reject or order this dangerous combination.",
      "Locks prevent conflicting operations by waiting, but waiting can form a cycle. If T1 holds A and needs B while T2 holds B and needs A, the wait-for graph has T1→T2→T1. A detector can abort one participant; a global lock order can prevent the cycle. Aborting is not an application failure if retries are part of the contract.",
      "A latch protects an in-memory structure during a short operation; a logical lock protects a transactional resource. Replacing transactional isolation with page latches is incorrect. Conversely, holding a page latch across a long disk wait can stall an entire subtree without solving any application-level write skew."
    ],
    example: "Compare the two-worker snapshot schedule with a serial schedule. Then form and break a two-resource lock cycle.",
    misconception: "No dirty reads does not imply serializability, and deadlock prevention is not the same as anomaly prevention.",
    why: "This makes isolation guarantees observable through a concrete invariant instead of a ladder of labels.",
    quiz: [{q:"Why do disjoint writes still conflict logically?",a:"Each write invalidates a fact read by the other transaction; the cross-row invariant creates a dependency cycle."},{q:"How does acquiring A before B in every transaction help?",a:"It prevents a transaction holding B while waiting for A, eliminating this cycle; other workloads still need appropriate ordering/retry policies."}],
    deeper: ["Serializable implementations may use locking, validation or dependency tracking; not all materialize the same locks."],
    source: "Book Chapter 5, isolation and concurrency control",
    exercise: "Predict both final worker states. Construct the wait-for graph, then abort T2 or enforce a lock order and explain the difference.",
    acceptance: "Snapshot mode breaks the invariant; serial mode retains one worker; the deadlock cycle disappears after releasing a victim's locks."
  },
  {
    id: "x6", themeId: 2, chapter: "ch6", title: "Buffered variants and cache-oblivious locality",
    prereq: "B-tree lookup, immutable runs and mapping-table deltas",
    fit: "Show actual differences in update placement and memory layout instead of merely changing a variant's name or color.",
    explanation: [
      "Lazy updates postpone rewriting a base page; reads must combine the base with pending changes. FD-trees buffer in a small mutable head tree before cascading into sorted levels. Bw-trees prepend immutable deltas through a logical-page mapping table and later consolidate. These all move work off one path and onto another; they are not interchangeable implementations.",
      "For cache locality, a tree's logical shape and its linear memory order are different. Breadth-first layout stores one whole level at a time. A van Emde Boas layout recursively groups upper and lower subtrees so a root-to-leaf traversal can encounter useful nodes together across multiple block scales, without hardcoding one block size.",
      "The model uses a complete 15-node binary tree and counts distinct illustrative four-node blocks touched by a specific path. This demonstrates locality, not an empirical cache-miss rate or a proof of every cache-oblivious bound. Modern engines also pay decoding, allocation, synchronization and reclamation costs."
    ],
    example: "Compare BFS [1,2,3,4,…] with recursive vEB [1,2,3,4,8,9,5,10,11,6,12,13,7,14,15] along path 1→2→4→8.",
    misconception: "Calling a layout cache-oblivious does not mean every path fits one block or that updates have no reorganization cost.",
    why: "This fills the thin FD/cache-oblivious coverage while connecting variant selection to the workload that pays for deferred maintenance.",
    quiz: [{q:"Where does deferred update work reappear?",a:"In read reconciliation, consolidation/merges, memory use or background flushes; buffering changes when and where work happens."},{q:"Why must locality be compared for an actual traversal?",a:"A list of node numbers alone says little; accesses and block boundaries determine which regions are touched."}],
    deeper: ["The linear order is an educational static layout. Dynamic cache-oblivious data structures need additional balancing and layout-maintenance mechanisms."],
    source: "Book Chapter 6",
    exercise: "Compare blocks touched along 1→2→4→8 and 1→3→7→15, then decide which variant suits repeated updates to one hot key.",
    acceptance: "Compute distinct blocks for each traversal and name at least one read-side cost of buffering."
  },
  {
    id: "x7", themeId: 3, chapter: "ch7", title: "Compaction selection and safe deletion",
    prereq: "LSM versions, SSTables, tombstones and snapshots",
    fit: "Make file selection and retention conditions visible: a tombstone is not safe to discard just because a timer expired.",
    explanation: [
      "A flush produces a new immutable run. Size-tiered compaction combines similarly sized runs, often retaining multiple overlapping runs for a key. Leveled compaction organizes nonoverlapping key ranges within deeper levels and must include destination files overlapping the selected range. That usually reduces read/space amplification at the cost of rewriting data. The exact costs depend on workload and policy.",
      "Suppose L0 contains delete(k, seq=9), L1 contains k=old at sequence 4, and L2 still contains k=older at sequence 1. Merging only L0 and L1 cannot safely drop the delete: L2 could then make k appear again. An active snapshot also needs the versions visible at its read sequence. Local compaction must respect both older-version coverage and snapshot visibility.",
      "Replication adds another boundary. An offline replica may still hold the old value. Cassandra's grace period gives repair time to carry the delete, but elapsed time alone does not prove every replica learned it. Compaction coverage, repair policy and outage duration all matter. The switches are explicit assumptions in a teaching model, not Cassandra configuration instructions."
    ],
    example: "Select only the upper levels, then include L2, release the old snapshot and confirm replicas repaired before purging. Observe which guard still requires the marker.",
    misconception: "Bottommost placement or grace expiry alone is not a universal tombstone-purge rule.",
    why: "Data resurrection and compaction stalls are caused by information crossing file, snapshot and replica boundaries—not by the tombstone's name.",
    quiz: [{q:"Why must a leveled compaction include overlapping destination files?",a:"To reconcile all versions in the affected range and preserve the level's nonoverlap invariant."},{q:"Why can old values return after deleting both the value and marker locally?",a:"An unmerged file or disconnected replica can still contain the old version; without the marker the system no longer knows it was deleted."}],
    deeper: ["Range tombstones delete intervals and can overlap multiple files; readers and compactions must track their coverage along the key scan.", "Bloom filters reduce point-read work but have construction and memory costs. Leveled vs tiered selection is independent of the correctness guards shown here."],
    source: "Book Chapter 7; Apache Cassandra tombstone deletion documentation",
    exercise: "Try all guard combinations. Describe a case with no local older version but an unrepaired replica.",
    acceptance: "Purge only when all model guards hold; explain the separate local and distributed resurrection risks."
  },
  {
    id: "x8", themeId: 4, chapter: "ch8", title: "Lamport clocks and vector clocks",
    prereq: "Processes, messages and physical-clock uncertainty",
    fit: "Distinguish causal order from a convenient total ordering of timestamps.",
    explanation: [
      "Lamport clocks increment on a local event and set the receive clock to max(local, message)+1. If event a causally precedes b, then L(a)<L(b). The converse is false: two unrelated events can have different logical timestamps. A node-ID tie-breaker produces a total order, not evidence that the earlier event caused the later one.",
      "A vector clock records one counter per process. Local events increment the process's own component; a receive merges componentwise maxima and increments the receiver. A vector strictly below another componentwise indicates a causal predecessor. Incomparable vectors expose concurrency and may require retaining siblings rather than overwriting one as 'older'.",
      "Physical time is useful for expiration and measurement but needs a clock uncertainty model for cross-node ordering. Logical metadata instead costs space and comparison work; fixed vectors become expensive with changing membership. Dotted versions and compressed causal containers refine the representation without eliminating the causal bookkeeping."
    ],
    example: "A local event produces A=[1,0] and B's independent local event produces B=[0,1]. After B receives A's message, B becomes [1,2]; the first two events were concurrent.",
    misconception: "A higher scalar timestamp proves neither causality nor a later real-time event.",
    why: "This supports the book's causal consistency, bitmap version vectors, reconciliation and coordination-avoidance topics.",
    quiz: [{q:"Are [2,0] and [1,3] causally ordered?",a:"No. Each is larger in one component, so neither dominates the other."},{q:"Why increment after merging a received vector?",a:"The receive itself is a new event, causally after the transmitted history and the receiver's previous events."}],
    deeper: ["Clocks record observed history; they do not guarantee delivery, prevent duplicate effects or replace a commit protocol."],
    source: "Book Chapters 8, 11–12",
    exercise: "Create independent events, send A→B and compare the saved sent vector with B's current vector. Repeat a local B event.",
    acceptance: "Identify an incomparable pair and a strict causal predecessor using all vector components."
  },
  {
    id: "x9", themeId: 5, chapter: "ch11", title: "Quorum anomalies and a live G-counter",
    prereq: "Read/write quorum sets and consistency models",
    fit: "Test a counterexample to 'R+W>N implies linearizability', then merge a data type whose correctness does not rely on choosing the latest scalar value.",
    explanation: [
      "With a fixed replica set, completed W-ack writes and R-response reads intersect when R+W>N. This is a set property. It says nothing by itself about concurrent writes, interrupted writes, how versions are ordered or what a read makes durable. Witness voting and sloppy quorums also cannot be treated as ordinary full-data replica sets.",
      "In N=3, W=2, R=2, an incomplete write of v1 reaches A only. A read of A+B returns v1 after version reconciliation. A later read of B+C returns v0. Since the first read completed before the second started and there is no intervening write, those observations violate linearizability. A complete atomic-register protocol needs additional read/write-back and ordering rules; read repair alone is not a general proof.",
      "For a state-based grow-only counter, each replica owns one component. A increments only component A, B only component B. Merge takes componentwise max and the value is the sum. Replaying the same merge does not double count because max is idempotent. This model permits only increments; decrements need a different construction, and counters cannot enforce arbitrary uniqueness or balance invariants."
    ],
    example: "Step the partial-write/read schedule, then switch to counters, increment independently and merge twice. Observe convergence without additive double counting.",
    misconception: "Equal quorum sizes, matching digests or the word CRDT do not make arbitrary transactions linearizable.",
    why: "A concrete failed history and a concrete convergent merge make the distinction between ordering and reconciliation testable.",
    quiz: [{q:"Why is the partially completed write relevant even though it had no W acknowledgments?",a:"Reads may observe it. Returning it and then returning the older state creates a history that must still satisfy the advertised contract."},{q:"Why merge maxima rather than add the two replica totals?",a:"Their states can already contain shared increments; adding totals counts shared history twice."}],
    deeper: ["Operation-based CRDTs need their own delivery and deduplication assumptions. State-based merge's associativity, commutativity and idempotence are not the same as an operation protocol's contract."],
    source: "Book Chapter 11; independent illustrative quorum counterexample",
    exercise: "Trace which replica set each read contacts. In counter mode, merge twice and prove the second merge changes nothing.",
    acceptance: "Name the real-time read-order violation and demonstrate idempotent componentwise merge."
  },
  {
    id: "x10", themeId: 6, chapter: "ch13", title: "2PC prepared uncertainty and recovery",
    prereq: "Local durable logs and atomic transactions",
    fit: "Give a prepared participant the information it actually has after a coordinator failure.",
    explanation: [
      "Before voting yes, a participant durably records enough information to commit later and enters prepared state. The coordinator can choose commit only after the required yes votes, and must durably record its decision before advertising it. Participants learn the outcome and release their resources.",
      "If the coordinator disappears after preparation, a participant cannot simply use its timeout to abort: the coordinator might already have sent a durable commit to another participant. Some termination cases permit learning an abort or an existing decision from peers, but a set of only uncertain prepared participants can remain blocked.",
      "Replicating the coordinator's decision log lets a surviving quorum recover a decision despite a minority crash. It does not guarantee availability when that quorum is unreachable or when necessary participant information is unavailable. Three-phase commit adds an intermediate state under stronger synchrony/failure assumptions; those assumptions cannot be transplanted into arbitrary asynchronous partitions."
    ],
    example: "Crash before decision, or crash after logging commit but before delivery. Restore access to the decision log and see how the same prepared states resolve differently.",
    misconception: "A 'yes' vote is not a commit, and a quorum-replicated coordinator does not make every multi-shard transaction nonblocking.",
    why: "This connects durable local recovery to distributed uncertainty and explains why decision logs—not timeout optimism—matter.",
    quiz: [{q:"What fact distinguishes the two crash scenarios?",a:"Whether a durable global commit decision exists. Prepared participants alone cannot infer it."},{q:"What remains unavailable with a replicated decision log?",a:"Progress when its quorum or required participants cannot be reached; replication only covers the failures its assumptions tolerate."}],
    deeper: ["Prepared-state cleanup needs transaction identifiers and recoverable decision records. Exactly-once retries are a separate application/protocol problem."],
    source: "Book Chapter 13; Spanner primary paper §§4.1–4.2",
    exercise: "Run both crashes and attempt recovery without the decision log. Explain why local abort could conflict with a decision already delivered elsewhere.",
    acceptance: "Keep uncertain participants prepared; resolve commit only from durable decision evidence."
  },
  {
    id: "x11", themeId: 6, chapter: "ch14", title: "Paxos ballot recovery preserves a value",
    prereq: "Prepare/promise, accept/accepted and majority intersection",
    fit: "Use the data returned by promises rather than treating leader election as permission to overwrite an earlier value.",
    explanation: [
      "Acceptors remember their highest promised ballot and their last accepted ballot/value. A promise at ballot 8 refuses future requests below 8 and reports any earlier accepted proposal. That state must survive crashes in the crash-recovery model.",
      "After a prepare quorum responds, the proposer selects the value with the highest accepted ballot in those replies; it may choose its own value only if no reply reports an accepted value. A value accepted by one node need not already be chosen, yet preserving the returned value is essential because the proposer cannot safely rule out a previous chosen quorum from its local observation alone.",
      "A value is chosen when the accept phase satisfies the protocol's quorum requirement, not merely when a proposer announces victory. Multi-Paxos amortizes prepare across slots under a stable leader, but a replacement still must recover relevant accepted values. Flexible Paxos changes quorum families while preserving cross-phase intersection; fast/leaderless variants add their own conflict and recovery conditions."
    ],
    example: "At prepare ballot 8, replies are A:(5, red), B:(7, blue), C:none. The proposer must carry blue at ballot 8 even if it originally wanted green.",
    misconception: "A new ballot number is not a new empty state machine, and every accepted proposal is not automatically a chosen value.",
    why: "This exposes the preservation invariant hidden by a simple two-arrow round-trip diagram.",
    quiz: [{q:"Which value follows from replies at accepted ballots 5 and 7?",a:"The value at 7, the highest accepted ballot in the prepare quorum."},{q:"What if every reply reports no accepted value?",a:"The proposer can propose its own value, subject to unique ballots and the accept/quorum rules."}],
    deeper: ["A learner may lag after a value is chosen. Choice and knowledge of choice are different states."],
    source: "Book Chapter 14; Lamport, Paxos Made Simple §2",
    exercise: "Switch between existing acceptance and no prior acceptance, then step prepare→select→accept. Explain why forgetting an acceptor's persistent promise is unsafe.",
    acceptance: "Never overwrite the highest reported accepted value; distinguish accepted, chosen and learned."
  },
  {
    id: "x12", themeId: 6, chapter: "ch14", title: "Raft commitment, election safety and fencing",
    prereq: "Raft terms, logs, majorities and AppendEntries",
    fit: "Connect the current-term commit restriction to leader replacement, and separate consensus safety from external side-effect fencing.",
    explanation: [
      "A Raft leader directly advances commitment by counting a majority only for an entry from its current term. A current-term committed entry indirectly commits its preceding prefix. An old-term entry merely present on a majority may still be overwritten in the book/paper's counterexample; replication count alone is not the decision rule.",
      "A voter compares the candidate's last log term first, then its last index when terms tie, and grants at most one vote per term. On receiving a higher-term RPC, even an old leader updates its term and steps down. An isolated old leader may still believe it leads until it hears that evidence, but it cannot form a conflicting successful quorum.",
      "External actions are another boundary. A stale worker may send a file write or payment after losing leadership. A storage service can reject an outdated fencing token only if it enforces a monotonically increasing epoch under the appropriate authority. Raft term numbers are not automatically a fencing API for unrelated services. The illustrative token check models that separate receiver-side contract."
    ],
    example: "At current term 4, compare an entry from term 2 with an entry from term 4 at three of five replicas. Then deliver a term-5 RPC and test an old token against a receiver requiring epoch 5.",
    misconception: "A timeout does not instantly notify every former leader, and majority replication of any entry is not sufficient for Raft's direct commit rule.",
    why: "This fills the protocol-safety and application-side-effect gap between the supplied role diagram and a real failure analysis.",
    quiz: [{q:"What allows an old prefix to become committed?",a:"Commitment of a current-term entry after it, relying on Raft's log matching and election rules."},{q:"Why must fencing be enforced at the external receiver?",a:"The stale sender can still execute; only the receiver rejecting an obsolete authority prevents that side effect."}],
    deeper: ["PBFT's 3f+1 and 2f+1 certificate geometry addresses Byzantine equivocation, a different failure model. Authentication and view-change certificates remain necessary; a majority-like label alone proves nothing."],
    source: "Book Chapter 14; Raft primary paper §§5.2–5.4",
    exercise: "Try old/current-term entries, two vs three acknowledgments, higher-term discovery and stale/current fencing tokens.",
    acceptance: "Do not directly commit the old-term entry; step down on a higher term; reject a token below the receiver's required epoch."
  }
];

DBI.chapterPractice = {
  ch1: ["Choose a layout for a telemetry service that inserts full records but scans only two numeric fields daily. Compare row, column and wide-column designs.", "Account for bytes read, write locality, index indirection and compression rather than citing an engine name."],
  ch2: ["Trace insertion into a full leaf with a full parent; then delete enough keys to require redistribution or merging.", "Update separators and sibling links, distinguish leaf separator copying from internal separator movement, and explain a root-height change."],
  ch3: ["Serialize one integer in both byte orders, then insert/delete/compact variable-sized cells without changing their logical keys.", "Distinguish physical offsets from references and show both total free space and the largest contiguous gap."],
  ch4: ["A split moves key 75 right but leaves the parent stale. Trace the lookup, then evaluate storing a large value inline versus overflow.", "Use the high key/right link and count leaf plus overflow reads; explain prefix-compression CPU cost."],
  ch5: ["Recover a winner whose page was not flushed and a loser whose page was flushed. Separately draw a two-lock wait cycle.", "Keep WAL-before-data, redo/undo and lock/latch roles distinct; resolve the loser without discarding the winner."],
  ch6: ["Compare a workload repeatedly updating one key with a workload scanning ordered keys while retaining a long snapshot.", "Explain where each variant buffers work, how reads reconcile it and which versions cannot yet be reclaimed."],
  ch7: ["Delete a key while an older value exists in a deeper run and a replica is offline. Plan compaction and repair.", "Retain a deletion marker until the relevant file, snapshot and replica conditions are safe; compare leveled/tiered costs."],
  ch8: ["A write executes but its reply is lost. Draw two indistinguishable client histories and propose a safe retry contract.", "Separate delivery from execution, durable deduplication from TCP and causal clocks from physical time."],
  ch9: ["A GC pause delays heartbeats without killing the node. Compare a fixed timeout, adaptive suspicion and peer probes.", "State false-positive vs detection-delay costs; do not claim silence proves a crash."],
  ch10: ["Partition an election ring so an old leader remains alive. Explain which nodes can believe they lead and which actions need fencing.", "Name synchrony/reachability assumptions and distinguish elected identity from safe authority to mutate data."],
  ch11: ["Produce a read history that fails linearizability despite R+W>N, then merge concurrent counter increments twice.", "Identify the replica sets, the real-time violation and why componentwise max prevents double counting."],
  ch12: ["Choose repair for a hot key, a cold shard and a node returning after a long outage. Trace a Merkle mismatch.", "Explain why digest equality is conditional, why hints expire and why gossip requires a connected live overlay."],
  ch13: ["Crash a coordinator after prepared votes both before and after durable commit. Compare recovery with Calvin/Spanner/Percolator.", "Do not infer a decision from timeout; name the sequencing, clock or primary-lock assumptions of each alternative."],
  ch14: ["Replace a proposer/leader with prior accepted/logged values, then explain what changes under Byzantine faults.", "Preserve Paxos's highest accepted value, enforce Raft's current-term commit rule and distinguish PBFT certificate intersection."]
};

DBI.makeAdded = function(id) {
  const state = {
    mode: 0, step: 0, keyBytes: 16, endian: "big", corrupt: false, collision: false,
    reader: true, snapshot: true, covered: false, repaired: false, grace: false,
    a: [0, 0], b: [0, 0], la: 0, lb: 0, sent: null,
    currentEntry: false, acks: 3, higher: false, token: 4, prior: true, logged: false
  };
  const controls = (labels, key="mode") => labels.map((label,i) => `<button type="button" aria-pressed="${state[key]===i}" onclick="DBI.modelAction(this,'set','${key}',${i})">${label}</button>`).join("");
  const toggle = (key,label) => `<button type="button" aria-pressed="${state[key]}" onclick="DBI.modelAction(this,'toggle','${key}')">${label}: ${state[key] ? "yes" : "no"}</button>`;
  const steps = n => `<button type="button" ${state.step===0?"disabled":""} onclick="DBI.modelAction(this,'step',-1,${n})">Previous state</button><output>State ${state.step+1}/${n}</output><button type="button" ${state.step===n-1?"disabled":""} onclick="DBI.modelAction(this,'step',1,${n})">Next state</button>`;
  const esc = value => String(value).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll('"',"&quot;");
  const box = (x,y,w,lines,kind="svg-box-white") => `<rect x="${x}" y="${y}" width="${w}" height="${lines.length*24+24}" class="${kind}"/>${lines.map((line,i)=>`<text x="${x+w/2}" y="${y+28+i*24}" text-anchor="middle" class="svg-title">${esc(line)}</text>`).join("")}`;
  const arrow = (x1,y1,x2,y2) => `<path d="M${x1} ${y1} L${x2} ${y2}" class="svg-arrow-blue"/>`;
  const svg = (title,body,h=240) => `<div class="model-scroll"><svg viewBox="0 0 760 ${h}" role="img" aria-label="${esc(title)}">${body}</svg></div>`;
  return {state, render() {
    let c="", v="", note="";
    if (id==="x1") {
      const f = Math.floor((4096-64+state.keyBytes)/(state.keyBytes+8));
      let bytes = state.endian==="big" ? [1,2] : [2,1];
      if(state.corrupt) bytes[0]++;
      if(state.collision) {bytes[0]++;bytes[1]--;}
      const decoded = state.endian==="big" ? bytes[0]*256+bytes[1] : bytes[1]*256+bytes[0];
      c = `<label for="key-width">Separator bytes: <output>${state.keyBytes}</output></label><input id="key-width" type="range" min="8" max="64" step="8" value="${state.keyBytes}" oninput="DBI.modelAction(this,'set','keyBytes',Number(this.value))"><button type="button" onclick="DBI.modelAction(this,'endian')">Byte order: ${state.endian}</button>${toggle("corrupt","Flip one byte")}${toggle("collision","Checksum collision")}`;
      v = svg("Encoding integrity and internal-page fanout",box(20,20,330,["Stored bytes",bytes.join(" "),`Decoded: ${decoded}`,`Toy checksum: ${bytes[0]+bytes[1]} (expected 3)`])+box(390,20,350,["Internal page capacity","B=4096, H=64, P=8",`K=${state.keyBytes} → F=${f} children`,"H + (F−1)K + FP ≤ B"]));
      note = `Checksum ${bytes[0]+bytes[1]===3?"passes":"fails"}; decoded value ${decoded===258?"matches":"differs from"} 258. A checksum-preserving change demonstrates a collision, not a valid record. Capacity assumes fixed separator/pointer widths and excludes leaf payloads.`;
    } else if(id==="x2") {
      c=controls(["Delayed parent split","Overflow lookup","Prefix compression"])+steps(state.mode===1?4:3);
      if(state.mode===0) {
        const moved=state.step>=1;
        v=svg("Search key 75 through a B-link split",box(230,10,300,[state.step<2?"Parent still points to left":"Parent routes 75 to right"])+arrow(380,58,moved&&state.step===2?560:190,100)+box(30,100,320,[moved?"Left [0,50), high key 50":"Left [0,100), high key 100",moved?"75 ≥ 50: follow right":"75 belongs here"])+box(410,100,320,[moved?"Right [50,100)":"Right not yet allocated","Search key: 75"])+(moved?arrow(350,137,410,137):""));
        note="State 1: no split. State 2: right sibling/high key published, parent delayed. State 3: parent catches up. The reader checks the upper-exclusive boundary; latching/validation and crash publication are abstracted.";
      } else if(state.mode===1) {
        const accumulated=Math.min(state.step*4,10);
        v=svg("Overflow-page traversal",box(20,30,170,["Leaf reference","10 KiB value"],state.step===0?"svg-box-accent":"svg-box-white")+arrow(190,66,210,66)+box(210,30,170,["Overflow 1","4 KiB payload"],state.step===1?"svg-box-accent":"svg-box-white")+arrow(380,66,400,66)+box(400,30,160,["Overflow 2","4 KiB payload"],state.step===2?"svg-box-accent":"svg-box-white")+arrow(560,66,580,66)+box(580,30,160,["Overflow 3","2 KiB payload"],state.step===3?"svg-box-accent":"svg-box-white")+box(220,140,320,["Payload accumulated",`${accumulated} KiB of 10 KiB`],"svg-box-green"));
        note=`Read ${state.step+1}/4: ${state.step===0?"follow the leaf reference":`load overflow page ${state.step}`}. The client has accumulated ${accumulated} KiB; headers and caching are simplified.`;
      } else {
        v=svg("Prefix-compressed separators",box(20,30,330,["Original keys","tenant/42/apple","tenant/42/banana","tenant/42/cherry"],state.step===0?"svg-box-accent":"svg-box-white")+arrow(350,80,400,80)+box(410,30,330,state.step===0?["No encoding yet"]:state.step===1?["Extract prefix: tenant/42/","Now encode the suffixes"]:["Shared prefix: tenant/42/","Suffix: apple","Suffix: banana","Suffix: cherry"],"svg-box-accent"));
        note=["Three keys repeat the same prefix: 47 UTF-8 payload bytes.","Store the shared 10-byte prefix once, instead of three times.","Prefix + suffixes total 27 payload bytes, excluding metadata. Reading requires reconstructing keys; space savings cost decoding work."][state.step];
      }
    } else if(id==="x3") {
      c=steps(4)+toggle("reader","Old reader active");
      const newRoot=state.step>=2, safe=state.step===3&&!state.reader;
      v=svg("Immutable paths and root publication",box(20,15,320,["Reader snapshot R0","A0 → L0",safe?"Old unique pages reclaimable":"Old unique pages retained"],"svg-box-purple")+box(420,15,320,[state.step===0?"Writer not started":newRoot?"New root R1 published":"Copied path not published",state.step===0?"":"A1 → L1",state.step<2?"Old root remains authoritative":"New readers use R1"],"svg-box-accent"));
      note=["Old reader holds R0. No new version is published.","Write L1 and copied ancestors A1/R1 durably; a crash here still opens R0.","Publish the new durable root using the engine's atomic metadata protocol.","Reclamation is allowed only after no active reader can reach the old unique pages."][state.step]+(state.step===3&&state.reader?" Reclamation BLOCKED by the old reader.":"");
    } else if(id==="x4") {
      c=steps(4);
      const a=state.step>=2?8:1, b=state.step>=3?2:9;
      v=svg("ARIES winner redo and loser undo",box(20,10,350,["Durable WAL","10: T1 A 1→8","20: T2 B 2→9","30: T1 COMMIT",state.step===3?"40: CLR undo T2 B→2":"T2 has no commit"])+box(420,10,320,["Disk pages",`A=${a}; pageLSN=${state.step>=2?10:0}`,`B=${b}; pageLSN=${state.step===3?40:20}`,state.step>=1?"Winner: T1; loser: T2":"Transaction status not rebuilt"]),180);
      note=["Crash: committed A was not flushed; uncommitted B was flushed (STEAL/NO-FORCE).","Analysis rebuilds transactions and dirty-page metadata. T1 committed; T2 is a loser.","Redo repeats history: A's missing LSN 10 update is applied; B's LSN 20 is already present and skipped.","Undo loser T2 and log CLR 40. A=8 survives; B=2. A second crash can redo the compensation without undoing the CLR."][state.step];
    } else if(id==="x5") {
      c=controls(["Snapshot write skew","Serializable order","Lock deadlock"])+steps(3);
      if(state.mode===2) {
        v=svg("Wait-for graph cycle",box(40,30,280,["T1 holds A",state.step<2?"T1 needs B":"T1 proceeds"])+box(440,30,280,[state.step<2?"T2 holds B":"T2 aborted; B released",state.step<2?"T2 needs A":"Retry with ordered locks"])+(state.step===1?arrow(320,75,440,75)+arrow(440,95,320,95):""));
        note=state.step===0?"Two transactions hold different resources.":state.step===1?"T1 waits for T2; T2 waits for T1. A wait-for cycle exists.":"Aborting a victim releases its locks. A retry or global acquisition order is a separate policy.";
      } else {
        const serial=state.mode===1;
        v=svg("Two-worker availability invariant",box(40,30,300,["T1 sees A=1, B=1",state.step>=1?"T1 sets A=0":"T1 plans to disable A"])+box(420,30,300,[serial&&state.step>=1?"T2 sees A=0, B=1":"T2 sees A=1, B=1",state.step===2?(serial?"T2 keeps B=1":"T2 sets B=0"):"T2 considers disabling B"]));
        note=state.step===2?(serial?"Final A=0, B=1: serial execution preserves A+B≥1.":"Final A=0, B=0: disjoint writes commit under SI and violate A+B≥1."):"Reads determine whether each transaction believes another worker remains available.";
      }
    } else if(id==="x6") {
      c=controls(["Lazy/FD/Bw update placement","BFS layout","vEB layout"])+steps(2);
      if(state.mode===0) {
        v=svg("Deferred update costs by variant",box(10,20,235,["Lazy tree","Base k=4",state.step?"Buffer: k=9":"Buffer: empty"])+box(263,20,235,["FD-tree","Sorted levels: k=4",state.step?"Head tree: k=9":"Head tree: empty"])+box(516,20,234,["Bw-tree","Base k=4",state.step?"Head → delta k=9":"Head → base"]));
        note=state.step?"Write k=9 lands in different update structures. Reads must combine the old base with the newer buffered/head/delta value; consolidation or merges pay the deferred work.":"Initial read returns k=4. Advance to write k=9 without immediately rewriting the base.";
      } else {
        const order=state.mode===1?Array.from({length:15},(_,i)=>i+1):[1,2,3,4,8,9,5,10,11,6,12,13,7,14,15];
        const path=state.step===0?[1,2,4,8]:[1,3,7,15];
        const blocks=new Set(path.map(n=>Math.floor(order.indexOf(n)/4))).size;
        v=svg("Linear tree layout and blocks touched",order.map((n,i)=>box(15+(i%8)*92,20+Math.floor(i/8)*85,86,[`Node ${n}`,`Block ${Math.floor(i/4)}`],path.includes(n)?"svg-box-accent":"svg-box-white")).join(""));
        note=`Path ${path.join("→")} touches ${blocks} distinct four-node teaching blocks. The order changes, not the tree's search semantics; real cache effects are not measured here.`;
      }
    } else if(id==="x7") {
      c=controls(["Leveled range selection","Tiered range selection"])+toggle("covered","All older versions included")+toggle("snapshot","Old snapshot active")+toggle("repaired","Replicas repaired")+toggle("grace","Grace elapsed");
      const purge=state.covered&&!state.snapshot&&state.repaired&&state.grace;
      v=svg("Overlapping files and deletion retention",box(10,15,240,["L0 / new run","[a,z] delete(k)@9","Selected"])+box(260,15,240,["L1 / middle run","[a,m] k=old@4","Overlaps selected range"])+box(510,15,240,["L2 / old run","[h,z] k=older@1",state.covered?"Included":"NOT included"],state.covered?"svg-box-green":"svg-box-red"));
      note=`${state.mode===0?"Leveled: select overlapping destination ranges to restore nonoverlap.":"Tiered: similarly sized overlapping runs can be merged; more runs may remain."} Tombstone purge ${purge?"ALLOWED by all explicit model assumptions":"BLOCKED"}: older coverage=${state.covered}, old snapshot=${state.snapshot}, repaired=${state.repaired}, grace elapsed=${state.grace}. Active snapshots need older-version retention; repair/grace are separate distributed guards.`;
    } else if(id==="x8") {
      c=`<button type="button" onclick="DBI.modelAction(this,'clockA')">Local event A</button><button type="button" onclick="DBI.modelAction(this,'clockB')">Local event B</button><button type="button" onclick="DBI.modelAction(this,'send')">Send A → B</button>`;
      const less=(a,b)=>a.every((x,i)=>x<=b[i])&&a.some((x,i)=>x<b[i]);
      const relation=less(state.a,state.b)?"A precedes B":less(state.b,state.a)?"B precedes A":state.a.join()===state.b.join()?"Equal observed vectors":"Concurrent / incomparable";
      v=svg("Causal and scalar clocks",box(25,30,300,["Process A",`Lamport ${state.la}`,`Vector [${state.a}]`])+arrow(325,80,425,80)+box(425,30,310,["Process B",`Lamport ${state.lb}`,`Vector [${state.b}]`]));
      note=`Current vectors: ${relation}.${state.sent?` Saved sent vector [${state.sent}] is merged at B before B increments its own counter.`:" Independent local events can be concurrent even when scalar clocks differ."}`;
    } else if(id==="x9") {
      c=controls(["Partial-write read history","Live G-counter"]);
      if(state.mode===0) {
        c+=steps(4);
        v=svg("Intersecting quorums and a read-order anomaly",box(20,20,230,["A",state.step>=1?"v1 (partial write)":"v0"])+box(265,20,230,["B","v0"])+box(510,20,230,["C","v0"])+box(120,125,520,[state.step===2?"Read 1 A+B → v1":state.step===3?"Read 2 B+C → v0":"N=3, W=2, R=2"]));
        note=["Initial replicas all have v0.","A write reaches A only and remains incomplete; no W-ack success.","Read 1 completes after seeing A's newer v1. No write-back is modeled.","Later Read 2 returns v0. With no intervening write, the completed-read reversal violates linearizability despite R+W>N."][state.step];
      } else {
        c+=`<button type="button" onclick="DBI.modelAction(this,'incA')">Increment A</button><button type="button" onclick="DBI.modelAction(this,'incB')">Increment B</button><button type="button" onclick="DBI.modelAction(this,'merge')">Merge both replicas</button>`;
        v=svg("State-based G-counter convergence",box(20,30,300,["Replica A",`Components [${state.a}]`,`Value ${state.a.reduce((a,b)=>a+b,0)}`])+arrow(320,90,425,90)+box(425,30,310,["Replica B",`Components [${state.b}]`,`Value ${state.b.reduce((a,b)=>a+b,0)}`]));
        note="A owns component 0; B owns component 1. Merge is elementwise max, never sum of totals. Repeating a merge without increments leaves both states unchanged.";
      }
    } else if(id==="x10") {
      c=toggle("logged","Commit logged before crash")+steps(4);
      const decision=state.step===3&&state.logged;
      v=svg("Prepared participants and durable decision recovery",box(15,20,230,["Coordinator",state.step>=2?"CRASHED":state.step>=1&&state.logged?"COMMIT after yes votes":"No durable decision"])+box(265,20,230,["Participant A",state.step===0?"Active":decision?"COMMIT":"PREPARED / uncertain"])+box(515,20,230,["Participant B",state.step===0?"Active":decision?"COMMIT":"PREPARED / uncertain"]));
      note=["Participants begin a transaction.","Both durably prepare and vote yes. They cannot infer the final global decision from their votes.","Coordinator is unreachable. Timeout alone cannot authorize a unilateral abort.",state.logged?"Decision-log access restored: learn durable commit, apply it, release resources.":"No decision has been recovered: remain uncertain. Recovery must reconstruct a valid decision; it cannot invent commit or abort."][state.step];
    } else if(id==="x11") {
      c=toggle("prior","Prior accepted values exist")+steps(3);
      const val=state.prior?"blue":"green";
      v=svg("Prepare replies constrain the new proposal",box(10,15,230,["Acceptor A",state.prior?"Accepted (5, red)":"No accepted value","Promise ballot 8"])+box(265,15,230,["Acceptor B",state.prior?"Accepted (7, blue)":"No accepted value","Promise ballot 8"])+box(520,15,230,["Acceptor C","No accepted value","Promise ballot 8"])+box(130,130,500,[state.step===0?"Proposer wanted green":`Ballot 8 must propose ${val}`,state.step===2?`Majority accepts ${val} → chosen`:"Read highest accepted ballot in quorum"]));
      note=state.prior?"Highest returned acceptance is ballot 7, blue. Preserve blue even if green was the proposer's preference. Promises and acceptances are durable.":"No reply reports a previous acceptance, so green may be proposed. It is chosen only after the accept quorum succeeds.";
    } else if(id==="x12") {
      c=toggle("currentEntry","Entry from current term 4")+`<label for="raft-acks">Replicas holding entry: ${state.acks}/5</label><input id="raft-acks" type="range" min="1" max="5" value="${state.acks}" oninput="DBI.modelAction(this,'set','acks',Number(this.value))">`+toggle("higher","Received term-5 RPC")+`<button type="button" onclick="DBI.modelAction(this,'set','token',${state.token===4?5:4})">Fencing token: ${state.token}</button>`;
      const commit=state.currentEntry&&state.acks>=3&&!state.higher;
      v=svg("Current-term commit and receiver-side fencing",box(20,20,340,[state.higher?"Follower, term 5":"Leader, term 4",`Entry term ${state.currentEntry?4:2}`,`${state.acks}/5 replicas`,commit?"Direct commit permitted":"Do NOT directly commit"])+box(410,20,330,["External receiver","Required epoch 5",`Token ${state.token}`,state.token<5?"REJECT stale authority":"ACCEPT current authority"]));
      note="The commit decision models a current-term entry and a reachable majority; a higher-term RPC forces step-down. An old-term entry needs current-term prefix commitment, not this direct count. The external fencing check is a separate enforced contract.";
    } else throw new Error(`Unknown added model ${id}`);
    return `<div class="model-inputs">${c}</div>${v}<p class="model-readout">${note}</p>`;
  }};
};

// Retain each supplied schematic; add an input/state treatment where its source
// offered only a static visual. These additions are explicitly illustrative.
DBI.adaptGallery = function(id, rendered, state) {
  const button=(key,value,label)=>`<button type="button" aria-pressed="${state[key]===value}" onclick="DBI.modelAction(this,'set','${key}',${value})">${label}</button>`;
  const range=(key,label,min,max,value,step=1)=>`<label for="${key}">${label}: ${value}</label><input id="${key}" type="range" min="${min}" max="${max}" step="${step}" value="${value}" oninput="DBI.modelAction(this,'set','${key}',Number(this.value))">`;
  if(id==="fig1_4") {
    const family=state.family??0;
    rendered.controls=button("family",0,"Read contents family")+button("family",1,"Read anchor family");
    rendered.visual=rendered.visual.replaceAll(family===0?'class="svg-box-accent"':'class="svg-box-purple"','class="svg-box-green"');
    rendered.inspectorNote=family===0?"Fetching contents reads its own file group; anchor payloads need not be loaded.":"Fetching anchor qualifiers reads the anchor file group; contents snapshots need not be loaded.";
  } else if(id==="fig2_7") {
    const fanout=state.fanout??2;
    rendered.controls=range("fanout","Illustrative internal fanout",2,128,fanout);
    const leaves=1024,levels=Math.ceil(Math.log(leaves)/Math.log(fanout));
    rendered.visual+=`<div class="overflow-chain" aria-label="Idealized lookup path"><span>Root</span>${Array.from({length:Math.max(0,levels-1)},(_,i)=>`<span>→ Routing ${i+1}</span>`).join("")}<span>→ Leaf</span></div>`;
    rendered.inspectorNote=`For 1,024 leaf pages, fanout ${fanout} needs at least ${levels} full routing levels in this idealized tree. Real occupancy, leaf capacity and cache effects differ.`;
  } else if(id==="fig3_9") {
    const bytes=state.cellBytes??40, fits48=bytes<=48,fits60=bytes<=60;
    rendered.controls=range("cellBytes","New cell bytes",16,80,bytes,4);
    rendered.visual=rendered.visual.replace('x="140" y="38" width="90" height="48" class="svg-box-red"',`x="140" y="38" width="90" height="48" class="${fits48?"svg-box-green":"svg-box-red"}"`)
      .replace('x="390" y="38" width="110" height="48" class="svg-box-red"',`x="390" y="38" width="110" height="48" class="${fits60?"svg-box-green":"svg-box-red"}"`);
    rendered.inspectorNote=fits48?`${bytes} bytes fit in either gap. Reuse a suitable segment.`:fits60?`${bytes} bytes fit only in the 60-byte gap.`:`${bytes} bytes fit in neither gap, despite 108 total free bytes. Compact or use another page.`;
    rendered.visual+=DBI.interactiveModels.boxes([{lines:["Requested cell",`${bytes} bytes`]},{lines:["Allocation result",fits48?"48-byte gap can fit":fits60?"Only 60-byte gap can fit":"No contiguous gap fits",`Total free: 108 bytes`],kind:fits48||fits60?"svg-box-green":"svg-box-red"}],"Computed fragmented-page fit");
  } else if(id==="fig4_2") {
    const kib=state.payloadKiB??10,pages=Math.ceil(kib/4);
    rendered.controls=range("payloadKiB","Value size (KiB)",1,16,kib);
    rendered.visual+=`<div class="overflow-chain" aria-label="Computed overflow chain"><span>Leaf reference</span>${Array.from({length:pages},(_,i)=>`<span>→ Page ${i+1}: ${Math.min(4,kib-i*4)} KiB</span>`).join("")}</div>`;
    rendered.inspectorNote=`${kib} KiB uses ${pages} illustrative 4-KiB payload pages plus the leaf reference. The retained schematic above shows the structure, not this exact count; headers/cache effects are excluded.`;
  } else if(id==="fig8_2") {
    const mode=state.synchrony??1;
    rendered.controls=["Synchronous","Partially synchronous","Asynchronous"].map((label,i)=>button("synchrony",i,label)).join("");
    const xs=[20,267,515];
    rendered.visual=rendered.visual.replace(new RegExp(`x="${xs[mode]}" y="24" width="\\d+" height="126" class="[^"]+"`),`x="${xs[mode]}" y="24" width="${mode===1?226:225}" height="126" class="svg-box-accent"`);
    rendered.inspectorNote=["Known timing bounds support deadline reasoning. A missed bound violates the assumed model.","Eventual stability can support consensus liveness after an unknown stabilization time; safety must still hold during instability.","No finite silence proves a crash. FLP rules out guaranteed deterministic consensus termination in every asynchronous run with one possible crash."][mode];
  } else if(id==="fig14_3") {
    const phase=state.pbftPhase??0,votes=state.matching??1;
    const prepares=phase===1?votes:state.prepareVotes??0,commits=phase===2?votes:0,prepared=prepares>=2,execute=prepared&&commits>=3;
    rendered.controls=["Pre-prepare","Prepare","Commit"].map((label,i)=>button("pbftPhase",i,label)).join("")+(phase?range("matching","Distinct matching senders",1,3,votes):"");
    rendered.visual=`<div class="overflow-chain" aria-label="PBFT stage">${["Pre-prepare","Prepare","Commit"].map((label,i)=>`<span class="${i===phase?"is-current":""}">${label}</span>`).join(" → ")}</div>`+rendered.visual;
    rendered.visual+=DBI.interactiveModels.boxes([{lines:["Backup prepares",`${prepares} / 2 required`,prepared?"Prepared certificate":"Not prepared"],kind:prepared?"svg-box-green":"svg-box-white"},{lines:["Matching commits",`${commits} / 3 required`,execute?"Execute x=9":"Do not execute"],kind:execute?"svg-box-green":"svg-box-white"}],"PBFT evidence and execution state");
    rendered.inspectorNote=phase===0?"Primary proposes a digest for a view/sequence; replicas validate the request and authentication. No execution yet.":phase===1?`For f=1, preparation needs a valid pre-prepare and 2 matching backup prepares. ${prepared?"Enough modeled prepare evidence; do not execute yet.":"Still waiting for matching prepares."}`:`After preparation, wait for 3 matching commits. ${execute?"Commit certificate reached; ordered execution may proceed.":"Both preparation and sufficient commit evidence are required."} Same-view/sequence and authentication checks are assumed.`;
  }
  return rendered;
};
