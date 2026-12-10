# Bubble Wash Kingdom — project instructions

A brand-new Unity mobile water-slide adventure: a fluffy hot-pink mascot slides through the inside
of one enormous magical washing machine. These instructions come only from the owner's brief
(`Docs/ProjectBrief.md`) and the approved Google Flow video `25982.mp4`.

## Owner standing rules (2026-11-27, follow in every session)
- OWNER 2026-12-09 ~20:30 CONTINUOUS INTERIOR SHELL (NEWEST; every account; verbatim Captures/agents/_shared/OWNER_BRIEF_1209_2030_continuous_interior_shell.txt): stop tiling
  copies of the whole Zetta 794 arch segment; Blender builds ONE continuous smooth curved inward-facing interior tunnel shell (wall thickness, clean purple material, no exposed
  exterior / gaps / overlapping rings / distorted walls / construction edges); 794 = separate decor only (gold arches, bulbs, vents, neon stars) attached to the shell; checked
  from the real gameplay camera; protected TEST SECTION first vs his f228 / f252 before extending; progress + gameplay preserved; only within his authorized allowance.
- OWNER 2026-12-09 PERMANENT PROJECT HANDOFF REQUIREMENT (NEWEST; every account; verbatim Captures/agents/_shared/OWNER_BRIEF_1209_*_permanent_handoff.txt): keep
  1_FOR_MY_OTHER_CLAUDE_ACCOUNT_continue_here.md + 2_FOR_CHATGPT_catch_up.zip (Downloads) complete at every meaningful construction checkpoint and before a session ends (latest scenes,
  progress, references, Zetta models / textures / materials / shaders, specialists, plugins, MCP, scripts, tools, configs, instructions, comparisons, Play Mode results, decisions,
  failed methods, remaining tasks, exact next steps; no credentials); portable history in project files (ChatHistory/ exports + Captures/handoff/ZETTA_PIPELINE_INDEX_1209.md);
  never interrupt running construction; never authorize construction beyond his approvals. Zetta pipeline index: Captures/handoff/ZETTA_PIPELINE_INDEX_1209.md.
- OWNER 2026-12-08 ~20:59 IMPROVED METHOD FOR THE NEXT AUTHORIZED PASS (NEWEST; every account, agent and specialist; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_2059_next_pass_improved_blender_methods.txt):
  change the METHOD instead of repeating a pass with the same techniques: foam = Metaballs / Geometry Nodes (soft connected cushions); tunnel, golden arch,
  vent slots, pipes, repeated details = Geometry Nodes (instances along curves, editable parameters); glossy purple walls + rich gold = Principled BSDF
  clear coat / metallic + bevelled edges; glass tubes + vivid liquids = transmission + volume absorption; reflections, light, shadows, depth = Cycles +
  light linking. Reuse existing geometry / scripts / materials; a method that repeatedly failed is replaced, not repeated; the four specialists aim at
  substantial visible gains (>= 7-8/10 first, then his exact scenery); no installs (Material Maker / Krita are not on this PC and not needed), no lengthy
  investigations or re-preparation; applies from the NEXT authorized pass (his budget GO first). His Kling scenery stays the authority: nothing different,
  redesigned, simplified or 'better'.
- OWNER 2026-12-08 ~17:05 END-OF-USAGE HANDOFF (NEWEST standing rule; every account; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_1705_end_of_usage_handoff.txt):
  FREE local backup (no AI credits) = the ONE autosave loop rebuilds every 5 minutes, via Captures/handoff/make_send_files.sh, the organized folder
  C:/Users/josia/Downloads/BWK_HANDOFF_FOLDER (= 2_FOR_CHATGPT_catch_up.zip; 00_READ_FIRST order: state/ newest STATE blocks + AUTO_STATUS + RUNS.json +
  owner briefs, instructions/ CLAUDE.md + NEXT_ACCOUNT_PROMPT.md, memory/ decisions + failed attempts + solutions, references/REFERENCE_LOCATIONS.txt,
  progress/ worker notes + changed files, screens/ his Kling f120 + newest sheets, chat/ transcripts) + the continue md. USAGE MONITOR (lightweight):
  the lead reads get_usage before every substantial operation and at every workflow / agent completion - no idle polling (usage cannot grow while
  nothing runs); only while background work runs AND the 5-hour window is >= 75 %, ONE temporary session cron every 10 minutes does get_usage only
  and is deleted when the work ends. At ~90 % (5-hour OR weekly): final STATE block (exact next steps, active agents + responsibilities, unfinished
  tasks, errors / solutions), then bash Captures/handoff/make_send_files.sh once (wait until no autosave rebuild runs - two at once collide), send the
  continue md + the zip in chat, start no new work. No AI-written summaries before that; never extra paid usage or credit purchases without his OK.
- OWNER 2026-12-08 ~15:55 PRESERVE GLASS TEST 2 + STOP AT THIS CHECKPOINT (NEWEST; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_1555_preserve_g2_stop_checkpoint.txt):
  glass test 2 is NOT approved as finished, but its gains are kept (OR glass geometry, bronze-gold collar, upper liquid / blob placement =
  Captures/kling_1208/k1/PROTECTED_g2_or_tube_test2.blend + G2_REUSE_NOTE.md) together with K1c, K1e and every protected file. ~15 pp for one unfinished
  object was unacceptable: the next authorized session reuses the saved scripts + Blender files DIRECTLY (no extensive re-planning, context loading or
  repeated investigations). His exact approved Kling scenery stays the visual authority (every background object, material, colour, reflection, decorative
  detail; no redesign / simplification / substitution); the original 5 s Kling cinematic + seamless interactive Unity gameplay goal stay. Development
  STOPPED (pause flag Captures/agents/OWNER_PAUSE_ALL_DEVELOPMENT.txt) until he authorizes continuation; no reconstruction or render before that.
- OWNER 2026-12-08 ~15:45 HANDOFF FILES IN CHAT EVERY 5 MINUTES AGAIN (NEWEST; reverses his ~15:05 stop; his words: "do this file into the chat
  automatically every 5 minutes ... can you do it for ChatGPT too? But make them both separate. for my other Claude account that has credits, and for
  the ChatGPT"): every lead session keeps ONE session cron CronCreate '2-59/5 * * * *' (CronList first, never two) that sends
  C:/Users/josia/Downloads/1_FOR_MY_OTHER_CLAUDE_ACCOUNT_continue_here.md and 2_FOR_CHATGPT_catch_up.zip SEPARATELY (two SendUserFile calls) + get_usage;
  at >= 90 % of the 5-hour window one last send, then it deletes itself. He accepted the cost (about 0.5-1 point of the 5-hour window per send).
  Never interrupt running specialists / sessions for it.
- OWNER 2026-12-08 ~15:45 ACCELERATED OBJECT-BY-OBJECT RECONSTRUCTION (NEWEST working method for the Kling opening; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_1519_accelerated_object_by_object.txt): no more repeated
  full-frame renders - reconstruct his exact Kling scenery object by object (glass tubes + liquids + bubbles, hot-pink banks, water, foam, violet tunnel,
  vents, neon stars, machinery, every small decoration), extra reference angles from his original MP4 (FFmpeg), Cycles with targeted RENDER REGIONS
  for materials / transparency, per-object overlays / silhouettes / colour samples / difference maps (numbers never above his eye); keep gains,
  reject regressions; Blender MCP / video-to-blender / skills where useful; Aura + Unity MCP only once Unity is authorized; no reinstalls, extra
  agents, purchases or credits without his OK; K1 foundation (Captures/kling_1208/k1/PROTECTED_k1c_foundation.blend) + approved work preserved;
  every pass still gets his budget GO first (current scope K1 only).
- OWNER 2026-12-08 ~15:05 HANDOFF FILES (NEWEST; supersedes the 11:10 'both files in chat every 5 minutes' bullet below; verbatim in
  Captures/agents/_shared/OWNER_BRIEF_1208_1505_k1c_correction_no_5min_sends.txt): keep the ONE local 5-minute autosave (backups + both files rebuilt
  in Downloads) but send NOTHING into the chat every 5 minutes - NO send cron in any session; send the two handoff files (separately) only at
  meaningful checkpoints, when he asks, or before the account reaches its usage limit. Kling V2 K1: lighting / emission / bloom correction K1c done
  15:05 (Captures/kling_1208/k1/K1c_THREE_WAY_SHEET.jpg); K2 / K3 / M1 / Unity still only after his approval.
- OWNER 2026-12-08 ~14:05-14:20 KLING V2 OPENING (NEWEST; every account, agent and specialist; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_1430_kling_v2_strict_directive.txt
  + OWNER_BRIEF_1208_1405_kling_package_00_STRICT_CLAUDE_PROMPT.txt; package Reference/KlingOpening_1208/ (private)): his ORIGINAL Kling video 20261208_130537793.mp4
  (1920x1080, 24 fps, 289 frames, 12.04 s; SHA-256 0485822...0991; NOT on this PC yet - only the REFERENCE_PROXY.mp4, preliminary review only) = the primary visual
  authority for the new Level 1 opening: frames 000-119 (0-4.958 s) play UNCHANGED as the beginning of the level (media clock, audio in sync), at exactly 5.000 s
  the video stops for good and real interactive Unity gameplay starts, matched to frame 120 (no freeze, black, loading, replay, snap or video pretending to be
  gameplay); frames 120-288 = only the blueprint for real 3D scenery (match 6-12 s on a deterministic hands-off run; player input overrides once live).
  BLENDER MANDATORY (Blender, Blender MCP, video-to-blender, project skills; real geometry / curved route, no camera / lean / projection tricks); reuse the
  existing intro (BWKIntroCinematic / BWKStartCameraHandover / BWKIntroInstaller), runner, cameras, AutopilotBrain - no duplicate systems; the same GENUINE 3D
  controllable mascot (not a sprite). Exact 16:9 reference mode kept; portrait framing only after HIS approval (proposal P1 / P2 sent 14:35). ORDER: 1 read-only
  audit (DONE 14:35: Captures/kling_1208/audit/KLING_V2_STEP1_READONLY_AUDIT.md) -> 2 his approval -> 3 Blender reconstruction + comparisons (passes K1 f120,
  K2 6-8 s, K3 9-12 s, M1 mascot; <= 2 low-res renders each; not clearly closer -> stop) -> 4 his approval -> 5 Unity integration + 5.000 s hand-over in a NEW
  scene copy -> 6 real interactive Play Mode tests -> 7 recordings, comparisons, usage report, handoff files. No paid credits, uploads, extra workflows or
  agents without his explicit OK; s8 / s9 / IMAGE2 work stays protected (Kling controls the new opening; conflicts raised, never silently undone). Ultimate
  goal ~5 min of live gameplay after the 5 s intro, only after the source-visible section is accepted. Missing from him (14:35): 05_ACCEPTANCE_TESTS.txt + the original MP4.
- OWNER 2026-12-08 ~11:10 BOTH HANDOFF FILES IN THE CHAT EVERY 5 MINUTES (NEWEST; supersedes 'milestones only' of 12-07 20:40 / 12-08 08:12 /
  10:04; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_1110_files_in_chat_every_5min.txt): in every lead session ONE session cron CronCreate '2-59/5 * * * *' (CronList first, never two) sends
  C:/Users/josia/Downloads/1_FOR_MY_OTHER_CLAUDE_ACCOUNT_continue_here.md and 2_FOR_CHATGPT_catch_up.zip SEPARATELY (two SendUserFile calls; the ONE
  autosave loop rebuilds both every 5 minutes incl. the full chat history); at >= 90 % of the 5-hour window it sends once more and deletes itself
  (protects the running pass). Purpose: when an account runs out of credits he continues on his other Claude account (or ChatGPT) exactly where
  he left off - the next lead resumes from the newest STATE block + RUNS.json and re-creates the cron.
- OWNER 2026-12-08 ~10:04 S8 STRICT CONTINUATION (NEWEST; every account, agent and specialist; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_1004_s8_strict_continuation.txt; his annotated
  8-item guide Captures/owner_uploads_1208/s8_guide_1004/BWK_s8_priority_visual_guide.png = IMAGE2 | s7; numeric QC always on the unmarked IMAGE2): continue exactly; the
  prepared s8 Blender pass (Captures/handoff/workflows_294159bc/bwk-s8-visual-correction.js) runs ONCE (status / usage / heavy lock / autosave checked first; running -> never interrupt; done -> show
  its outputs; cut -> resume once). The FIRST preview shows whole-screen progress: near arch + right wall + vents / seams (shape, never camera
  yaw / route), both broad glossy hot-pink banks + embedded gold strips, jewel-blue water + his cyan-white chevrons, rich violet materials +
  rose-gold bulbs + controlled glow; then window + sock fitted JOINTLY (the rim-only fit failed), tubes, stars, foam / bubbles / coins, all
  clear of lanes / jumps / camera. Related structures fitted jointly (bounded scipy least_squares, offline via uv, when useful), cheap projected
  checks before renders, <= 3 low-res renders per pass, first meaningful checkpoint within ~15 pp of the usage window, failed changes rolled
  back. Proof = IMAGE2 | round 6 | s7 | s8 (v7/S8_FOUR_WAY_SHEET.jpg) + close-ups + regional numbers + regressions, Blender labelled as
  Blender. Unity (bwk-v7-unity-copy.js, then with the s8 assets) ON HOLD until HE approves the s8 scenery; not substantially closer ->
  preserve, name the limitation + the best alternative, no automatic new round; mascot deferred; the same standard for every future section.
- OWNER 2026-12-08 ~07:50-07:54 STRICT DIRECTIVE - COMPLETE APPROVED TUNNEL RECREATION + MEASURED REFERENCE QC (NEWEST; every account,
  agent and specialist; applies to the tunnel AND EVERY FUTURE SECTION; verbatim Captures/agents/_shared/OWNER_BRIEF_1208_0750_reference_qc_workflow.txt,
  OWNER_BRIEF_1208_0752_straight_answer_biggest_first.txt, OWNER_BRIEF_1208_0754_STRICT_complete_tunnel_recreation.txt): his approved image = the
  EXACT visual blueprint (never "inspired by", never an interpretation / redesign / substitution / resize / recolour). BIGGEST differences first:
  the naturally curved tunnel + the ACTUAL curved gameplay route and waterway (never just tilting walls or moving the camera - test the real curve
  in a PROTECTED COPY of the Unity scene with gameplay working), width / height / depth / proportions, broad rounded glossy pink platforms, rich
  blue water + ripples + reflections, camera perspective + composition, purple wall colours / materials / lighting; THEN every small detail
  (rainbow window + gold frame + curled ornaments, sock, both glass tubes, every star, rose-gold arches + bulbs, vents + seams + cables, coins,
  foam, iridescent bubbles, pink banks + embedded gold light, cyan-white arrows, reflections / shadows / textures). MEASURE, never guess: his
  coordinate grid + 15-item package, Tools/qc/bwk_qc.py (regions Tools/qc/regions_tunnel_img2.json) + Tools/qc/tunnel_structure.py (waterway
  path, 50 % overlay, edge overlay, big-area colours), Pixelmatch / OpenCV / scikit-image at the matched camera; cheap low-res local previews
  before full renders or Unity work. Protect credits + progress: no restart, no rebuild of finished assets, no unnecessary agents, no paid
  generation without his OK, never cancel / steer running work (save new rules, apply at the next checkpoint); a method that cannot reach his
  accuracy -> stop, name the limitation + a better method BEFORE spending more. Proof at every meaningful checkpoint: his original | previous |
  improved + the measured comparison (+ real Play Mode stills / recordings once integrated); never "complete" before HIS approval; mascot
  deferred until the scenery is satisfactory.
- OWNER 2026-12-07 ~18:30 STRICT DIRECTIVE - OPENING TUNNEL INTERIOR RECONSTRUCTION (NEWEST; every account / specialist; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1207_1830_tunnel_interior_reconstruction.txt; his images Captures/owner_uploads_1207/tunnel_interior_1830/: IMAGE1 =
  his existing opening + the approved phone framing, IMAGE2 = THE construction reference for the tunnel interior, private copy
  Reference/tunnel_interior_1207/TUNNEL_INTERIOR_REFERENCE_owner_1830.png): the tunnel his mascot travels through at the very beginning must match
  IMAGE2 as closely as technically possible - a correction of the EXISTING opening tunnel (never a new level / scene / location). Keep the latest
  verified build, the new phone camera framing, his mascot + the genuine 3D mascot work, controls / jumps / lanes / collisions; no restart, no
  duplicate agents; recoverable backup before integrating. Tunnel in Blender (existing tunnel geometry where practical = TunnelV7 of
  Captures/tunnel3d_1207): continuous rounded dimensional lavender / violet / blue-purple walls, genuine recessed black oval vents, smooth curved
  panels with subtle seams + rounded edges, thick gold + rose-gold bands with individual warm bulbs, reflections / depth / soft shadows, curvature
  following the waterway; REMOVE the thin pink outline rings, over-bright white rings and flat purple surfaces; never a simplistic ring stack.
  Every IMAGE2 detail: yellow ceiling stars, pink wall stars, cyan stars (hollow neon shapes, soft coloured spill); LEFT washing-machine window (thick
  gold round frame, rainbow interior, gold fasteners / ornaments, purple sock with dark-blue cuff / heel / toe + pale pink stripe, white foam below +
  floating foam); curved transparent liquid tubes (pink + cyan liquid, bubbles, foam at the liquid line, thick gold collars + fittings, liquid
  motion); wide rich blue waterway + big glowing cyan-white arrows + ripples / reflections; broad glossy pink platforms on both sides (rounded edges,
  thickness, warm gold reflections, curvature); white foam clusters both sides; iridescent bubbles; bevelled gold coins (paw print where his art has
  it); splashes. Details outside the opening view appear naturally as he travels. Controlled bloom, real roughness / reflections / contact shadows;
  no over-saturated purple, harsh neon, flat textures, cheap geometry. Method: Blender procedural (Geometry Nodes, Curve to Mesh, Instance on
  Points), ONE accurate master section verified first, then repeated along the EXISTING route; shared materials + reusable stars / bulbs / coins /
  foam / tubes; Context7 / official docs when useful; no purchases / paid credits. Judged through the REAL phone gameplay camera (close framing
  kept, no clipping / intersections, mascot over the waterway, smooth Android). Proof: IMAGE2 | Blender tunnel; IMAGE2 | Unity tunnel; a
  character-free Unity inspection render; real portrait Play Mode screenshots with his mascot; a gameplay recording entering + travelling through
  the tunnel; full inventory of IMAGE2 objects + status; remaining mismatches; Pixelmatch / OpenCV / scikit-image / overlays at matching framing,
  nothing manipulated; ONE continuous playable opening; never a background picture; not finished before HIS approval of the real mobile gameplay.
- OWNER 2026-12-07 ~17:15 STRICT MASTER DIRECTIVE (still binding; its P2 tunnel target is refined by the 18:30 IMAGE2 directive; binding for the lead, every specialist, every background task and every later account /
  session; verbatim Captures/agents/_shared/OWNER_BRIEF_1207_1715_STRICT_MASTER_DIRECTIVE.txt): finish the EXISTING opening as a RECONSTRUCTION of his approved
  2.83 s frame 68 (same character, scenery, composition, colours, proportions, materials, atmosphere, depth, light; never a redesign). Protect progress
  (continue it604, no restarts / duplicates, backups before integration, ONE Unity scene writer, specialists prepare separately). Priority 1 = the REAL
  mobile gameplay camera (his framing / size / position, close framing during play, smooth jumps + lane changes, never inside the mascot / brush / tunnel,
  intro -> gameplay transition, several Android portrait aspect ratios; never hide problems behind the evaluation camera). Priority 2 = the WHOLE tunnel
  as genuine dimensional Blender geometry (rounded blue-violet shell, recessed dark slots, thick gold bands with embedded warm bulbs, his stars, soft
  reflections; remove pink outline rings / harsh neon / flat surfaces; clearance + collisions kept). Priority 3 = finish the genuine 3D mascot of run
  bwk-mascot3d-f68 (no duplicate builder; layered rig = protected switchable backup; rounded body, connected limbs, fur, knit ribs + stripe, pom, soles +
  toe beans, face where his refs show it; no inflated images, no seams, no baked lighting that fights Unity; skeleton + natural paddling / bob / lean /
  jump / pom motion / water contact; test variant until he approves). Then EVERY visible area: waterway (width / length / direction / rich blue, less cyan,
  reflections, arrows, big white splashes), both broad glossy pink platforms, the round fluffy brush + pink machinery + gold pipe + bubbles + foam + towels,
  the big right paw coin (front-facing) + the edge-on left coin, no coin overlapping him, palette / soft + contact shadows / reflections, no excess bloom.
  Tools must WORK (functional tests), no installs / duplicates, no Unity + Blender at once. Each round: real Play Mode screenshot at his framing, 50 %
  overlay, Pixelmatch, OpenCV + scikit-image, his frame-68 regions, biggest gaps -> causes -> fixes -> gameplay check; never manipulate screenshots or
  scores; change the method when corrections fail. No paid credits / purchases; save + hand off before the usage limit; verify any auto-resume before
  claiming it. Acceptance list (section 11) before "finished"; nothing promoted / replaced without his visual approval; ONE scene only.
- OWNER 2026-12-07 ~15:30 HIS EXACT APPROVED SCREEN = VIDEO FRAME 80 (NEWEST; every account; verbatim Captures/agents/_shared/
  OWNER_BRIEF_1207_1530_exact_approved_screen_frame80.txt): "I want them to look like my exact approved screen ... the original one ... make it look
  exactly like that one" + his upload = Reference/approved_video_frames_1206/06_golden_tunnel_rear_b_f0080_t03.333s.png (frame 80, 3.333 s,
  pixel-identical) -> the NEW BEGINNING's seam / first live frame targets FRAME 80 (not frame 68): his video 0 -> 3.333 s = the intro, live play
  starts at frame 80, landscape AND phone matched to it. "use ... Blender or the other plugins or connectors ... do all of them if you have to" -
  free tools first; paid generation / uploads of his art still only after his explicit yes on the exact job + cost. Build state: newest STATE block.
- OWNER 2026-12-07 ~14:40 + 14:50 NEW START POINT = HIS CHOSEN NEW BEGINNING (14:50: "I want this to be my new beginning"; build waits for his go; NEWEST; every account; verbatim Captures/agents/_shared/
  OWNER_BRIEF_1207_1440_new_start_point_2p83s.txt): he is considering starting the PLAYABLE game at his approved video frame 68 (2.83 s, rear view
  at the golden door = Reference/approved_video_frames_1206/05_golden_tunnel_rear_a_f0068_t02.833s.png), with his Google Flow video as the
  cinematic before it and a seamless transition into real Unity gameplay (character position, camera, scenery, colours, materials, light).
  The lead's evaluation + proposed approach: Captures/umodeler_1207/newstart_2p83/NEW_START_2p83s_EVALUATION.md. NOTHING is implemented before
  his explicit approval; preserve all previous work + checkpoints (it422), never restart or delete anything. Until he decides, Pass 5
  (Captures/umodeler_1207/pass5_proposal/PASS5_PROPOSAL.md) is on hold too.
- OWNER 2026-12-07 ~13:30 NEW-ACCOUNT MASTER CONTINUATION + ACCELERATED VISUAL RECONSTRUCTION (MANDATORY STANDING RULE for EVERY account,
  agent and specialist; verbatim Captures/agents/_shared/OWNER_BRIEF_1207_1330_new_account_master_continuation.txt; keeps 13:16 + 12:45 + 11:05):
  continue exactly where the last account stopped (no restart, no repeated work, no reading of unnecessary history); FIRST recover the latest pass
  result (never interrupt a productive job) and verify the newest scores instead of assuming them (pre-pass-4: ~6.6 landscape / ~5.5 portrait);
  reuse the persistent connectors (no reinstall / duplicates, minimal usage; name exactly which connector needs his sign-in). NEXT = ONE coordinated
  MAJOR correction pass over the ENTIRE opening with GENUINELY DIFFERENT methods where earlier ones failed (never a bigger workflow of old failed
  experiments), aimed at the 3 root causes: INACCURATE SHAPES (geometry, silhouettes, proportions, positions), WASHED-OUT LOOK (per-object materials,
  colours, textures, reflections, light toward his rich saturated luminous art - no global lighting passes), INCOMPLETE PORTRAIT SCENERY (empty walls,
  missing background, composition - from his approved references). His approved screenshot + the relevant frames of his Google Flow video = final
  authority; EVERY visible element counts (character + hat + posture + movement, golden entrance + bevels + bulbs, violet-blue tunnel + slots + gold
  bands, turquoise water + wavelets + froth + splashes + reflections, both pink rails, brush, towels, pink / purple machinery, cyan pipes + gold fittings,
  foam, bubbles, coins, gems, foreground + background, all materials / proportions / colours / light / depth, the complete portrait gameplay look).
  The lead PRESENTS the pass, its genuinely different methods and a STRICT USAGE BUDGET and gets HIS AUTHORIZATION BEFORE it starts; milestones
  7.5 -> 8 -> 8.5 landscape AND portrait, honest scores; a method that cannot give a substantial gain -> stop and name the technical limitation BEFORE
  spending. Evidence: his original | previous Unity gameplay | new Unity gameplay, real portrait Play Mode screenshots, detailed comparisons, genuine
  footage, separate landscape / portrait scores, remaining gaps + resources used (standalone renders, imports, technical success are NOT proof).
  Protect his character, gameplay, controls, collisions, collectibles, camera, it422 and every successful version; no purchases, external generation
  credits or uploads of his artwork without his OK; exactly ONE autosave loop; send the complete updated MD continuation file BEFORE the account nears
  its usage limit. Scope: the ENTIRE very beginning only (no middle / end / other levels; no restart, redesign or replacement of his game).
- OWNER 2026-12-07 ~13:16 MANDATORY ACCELERATED VISUAL IMPROVEMENT DIRECTIVE (EVERY account, agent and specialist; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1207_1316_accelerated_visual_improvement.txt; keeps the 11:05 scope lock): ~6.6 after many passes is too slow: NO more passes that gain only 0.1-0.2 - the next milestone is a SUBSTANTIAL step toward 7.5 in BOTH landscape and portrait. Reuse the existing audits (no re-investigation), fix the ROOT CAUSES of the largest remaining differences, correct related scenery / geometry / materials / textures / effects TOGETHER in coordinated groups that visibly improve the WHOLE screen (character, tunnel, golden entrance, machinery, brush, water, foam, towels, rails, pipes, coins, gems, bubbles, background, light, reflections, colours, materials - never one or two objects only); a CLEARLY DIFFERENT method wherever earlier ones repeatedly failed; strongest tools / specialists per correction; no unnecessary research, long reports, redundant workflows or tests of insignificant changes; a STRICT USAGE BUDGET set BEFORE beginning (no speculative experiments). Proof: his original | previous | new Unity gameplay screens + genuine portrait gameplay footage, landscape and portrait assessed separately, no exaggerated scores. Method cannot give substantial progress -> STOP before consuming more credits and name the specific technical limitation. Scope: the ENTIRE very beginning only; preserve gameplay, his character, successful corrections, protected checkpoints; no restart / redesign / later sections; his authorization + resource protection rules stay (pause between passes, no credits without his OK).
- OWNER 2026-12-07 ~12:45 PERSISTENT CONNECTORS (standing; every account; verbatim Captures/agents/_shared/OWNER_BRIEF_1207_1245_persistent_connectors.txt):
  switching Claude accounts must NOT mean setting connectors up again. Every connector lives in this PC's own Claude Code config (user scope
  ~/.claude.json, project-local makesplat, user plugins, project skills) and is listed secret-free in Tools/connectors/connectors.json. Each new
  session gets a light check automatically (SessionStart hook in .claude/settings.json -> bash Tools/connectors/verify_connectors.sh --hook); run it
  by hand any time, --live only while no Unity / Blender job runs. A missing entry -> uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py (dry run), then
  --apply (backs up first, only adds missing entries through `claude mcp add-json`, never changes or duplicates existing ones). NEVER reinstall
  tools, re-add servers, copy tokens between accounts, store keys in project files or spend credits for this; sign-ins are the owner's (/mcp ->
  <server> -> Authenticate on the official provider page; machine-level, they survive account switches). Details: section 'Connectors' below.
- OWNER 2026-12-07 ~11:05 MANDATORY SCOPE LOCK = ORIGINAL APPROVED OPENING SCREEN ONLY (NEWEST STANDING INSTRUCTION; EVERY Claude account, agent,
  specialist, plugin and connector; verbatim Captures/agents/_shared/OWNER_BRIEF_1207_1110_scope_lock_entire_opening.txt; his attached image
  Captures/owner_uploads_1207/scope_lock_1110/APPROVED_opening_owner_upload_1110.png = pixel-identical to the HIS frame
  Reference/approved_video_frames_1206/00_opening_exact_f0000_t00.000s.png): his exact approved opening = the ONLY section to work on now.
  SUBSTANTIAL, immediately noticeable improvements across the ENTIRE opening scene, not small single-object tweaks: his pink character (purple knitted
  hat, fur, posture, movement), the whole golden entrance + violet-blue tunnel, rich turquoise water / glowing arrows / reflections / waves / splashes,
  both glossy pink rails, the fluffy pink / white / cyan brush, all folded towels, the pink + purple machinery, gold fittings + glowing cyan pipes,
  soft white foam + iridescent bubbles, gold paw coins + purple gems, every background decoration; all colours, textures, materials, lighting,
  proportions, shapes, positions, depth; the ACTUAL portrait mobile composition. Coordinate Aura, Marso, UModeler X, Unity, Blender, Pixelmatch,
  OpenCV, scikit-image + relevant plugins, each where strongest; no repeated failed methods, no credits on insignificant gains. Never the middle / end
  of the game, no new sections / levels, no redesign, no restart; preserve his character, gameplay and protected checkpoints; independently find
  everything missing / inaccurate; his credit + authorization rules stay (the pause between his GOs stays); keep gains, revert regressions. PROOF =
  his approved screen beside actual Unity Play Mode screenshots + detailed close-ups + genuine portrait gameplay footage; 7.5 -> 8 -> 8.5 SEPARATELY
  landscape and portrait; never claim completion from modelling, generation or small numbers; the ENTIRE approved opening first, nothing beyond it
  before his personal approval.
- OWNER 2026-12-07 ~08:50 MASTER PACKAGE Aura + Marso + UModeler X (NEWEST execution directive; read FIRST:
  Captures/owner_uploads_1207/complete_aura_marso_umx_0850/zip_a/00_SEND_TO_CLAUDIA.md, then 01 Aura / 02 Marso / 03 tool routing + visuals 08-11):
  opening only, his approved frame = sole authority, 7.5 -> 8 -> 8.5 separately landscape + portrait; one lead, one Unity writer; setup checks are
  NOT permission to resume paused work, an authorized pass is finished safely (never interrupted / duplicated); Aura = read-only inspection first,
  then only lead-assigned edits in the isolated scene (no Autopilot / premium subagents / generators); Marso = at most one quoted, owner-approved
  material job, allowance 0; priorities tunnel -> water -> foam -> portrait (never the it582 / it583 header); one concise tool table; no
  5-minute chat sending unless he asks; send the continue MD + ChatGPT zip separately before switching accounts.
- OWNER 2026-12-07 ~08:40 MARSO + AURA SETUP, AUTHORIZATION ORDER (NEWEST; verbatim Captures/agents/_shared/OWNER_BRIEF_1207_0840_marso_aura_setup.txt):
  complete + verify Marso (OAuth: HE signs in via /mcp -> marso -> Authenticate and enters his API key on the official Marso page; verify only with
  free get_account / get_credits / get_preferences) and AuraForUnity (Windows Unity build, NOT Unreal; aura-unity stdio MCP = Aura's Settings ->
  MCP Configuration block; Unity side = his 'Install Aura plugin' click + Editor 'MCP For Unity' window, ONLY while no Unity job runs) WITHOUT
  interrupting existing development, spending credits, uploading artwork, purchasing, or removing / disabling / reinstalling any integration
  (Marso, Aura, UModeler X + skill, Unity CLI, Blender, Pixelmatch / OpenCV / scikit-image, Tripo, Meshy, Scenario, OTOY, MakeSplat, World Labs,
  CellCog, GitHub plugins, custom connectors). Confirm authentication + connectivity BEFORE starting additional development; then, on his go,
  continue from it584 (rebuild + verify the it584 test scene with his character in real Play Mode), biggest gains first: tunnel, turquoise water,
  organic foam, materials, portrait scenery - never the rejected it582 / it583 upper machinery. 7.5 -> 8 -> 8.5 SEPARATELY for landscape and
  portrait; his frame beside real Unity gameplay screenshots + genuine footage; opening only; pause + authorization rules stay. Aura tools that
  spend credits / use Tripo (generate_images, edit_images, generate_model_from_text / _image, rig_model_from_mesh, generate_audio / music_clip):
  never without his explicit OK.
- OWNER 2026-12-07 ~06:30 RECONSTRUCTION PACKAGE (NEWEST execution directive; verbatim Captures/owner_uploads_1207/reconstruction_package/zip/
  00_SEND_TO_CLAUDIA.md + 02_TOOL_TASKS.md + annotated visuals/ A01-A12 and portrait 1-8): opening only, his approved frame = sole authority,
  >= 8.5 landscape AND portrait; keep ALL existing plugins / connectors; UModeler X for geometry, Marso only after his approval of one exact
  job (crop, model, cost, privacy, success criterion); one bounded test at a time, revert if not better; Play Mode proof per substantial gain;
  no credits / uploads / installs without his OK; never repeat failed methods; stop rule stays.
- OWNER 2026-12-07 ~05:25 / 05:35 UMODELER X SETUP (DONE 06:13; verbatim Captures/agents/_shared/OWNER_BRIEF_1207_0525_umodeler_x_setup.txt): purpose =
  compare his approved opening with the current Unity opening and build / insert the missing scenery with UModeler X, FIRST SCENE ONLY, existing
  progress + checkpoints preserved, no money / generation credits. UModeler X 1.5.0+f3 INSTALLED 2026-12-07 05:55 (owner yes 05:35; free, no account): package com.tripolygon.umodeler-x =
  file:../UModelerXPackages/com.tripolygon.umodeler-x-1.5.0+f3.tgz (19 MB; installed by its Hub Assets/UModelerX-Hub, UModelerXHub-1.0.5.unitypackage).
  Driven through the EXISTING Unity CLI / unity-editor-mcp (Pipeline group "global"): unity command global umx_scene_validate | umx_scene_apply |
  umx_scene_dump | umx_hotspot_apply --script "$(cat file)"; grammar .claude/skills/umodelerx/references/scene-script.md (AI Agent Skill, also
  .agents/skills/umodelerx). Windowless Editor (unity open <project> --batchmode): FIRST run unity command script eval --code
  'UnityEditor.EditorWindow.GetWindow<UnityEditor.SceneView>()' - without a Scene view every umx_scene_apply fails "Line 1: Object reference not
  set". Verified 06:15 in an unsaved empty scene (sphere / box + child cylinder created with params, dumped, discarded). NEVER call
  umx_picoberry_* (PicoBerry AI generation = paid credits). The 5-min autosave pushed UModelerXPackages/*.tgz + Assets/UModelerX-Hub to the public
  repo (commits 5c12ebf 05:47, 9145175 05:59). Recovery: Captures/umodeler_1207/backup/ (manifest + lock before the install).
  Building with it waits for his go (the 05:07 STOP flag stays until he says so).
- OWNER 2026-12-07 ~05:09 STOP EVERYTHING (NEWEST; EVERY ACCOUNT, SESSION, SPECIALIST AND WORKFLOW; his words "Stop everything. Don't waste my credits"): ALL Bubble Wash
  Kingdom development is STOPPED again - no workflow, agent, Unity / Blender run, generation, session cron or wake-up (the 5-minute continue-file
  cron included); pause flag Captures/agents/OWNER_PAUSE_ALL_DEVELOPMENT.txt SET (heavy_lock refuses runs); the cut best-of pass wf_f8a5173c-b60
  (it570 / it571 quick passes on disk, no Play Mode proof) is NOT relaunched; only HE restarts work in chat (the lead then removes the flag and
  quotes his words in a STATE block); the ONE local autosave loop keeps saving (no credits).
- OWNER 2026-12-06 ~21:25 STRICT APPROVED SCENE RECONSTRUCTION + CREDIT PROTECTION DIRECTIVE (NEWEST; EVERY ACCOUNT, SESSION, SPECIALIST AND
  WORKFLOW; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_2125_strict_reconstruction_credit_protection.txt, his comparison his | Unity Play Mode |
  phone start Captures/owner_uploads_1206/brief_2125/) = his WRITTEN AUTHORIZATION to resume opening development (the 13:45 pause is lifted for this
  work; the stop rule, scope lock, one-word yes / no and no-waste credit rules stay): make the beginning of his EXISTING game match his approved
  opening as closely as technically possible - reconstruction, NOT redesign; his approved screen = final authority; independently find EVERY
  missing / inaccurate / inferior detail (never dismiss differences as camera differences; no concept images). Protect the project: read handoffs
  first, never restart or revert to rejected versions, never interrupt productive Unity / Blender jobs, recoverable checkpoint before significant
  changes, isolated test scene before any merge, one heavy process + ONE Unity scene writer at a time; preserve movement, controls, jumping,
  collisions, animations, collectibles and the gameplay camera. TOOLS: Pixelmatch (or an equivalent local tool) for difference maps, region / crop
  comparisons and version tracking (supporting evidence, never an automatic art score); IvanMurzak Unity-MCP only if it beats the existing Unity CLI
  + editor scripts (check Unity 6.3 compatibility first, no duplicate tools); Blender MCP / Blender Python for genuine editable assets (towels,
  machine parts, brush fibres, foam, character refinements, mobile optimisation), free local modelling first, premium generators / paid routing
  avoided; local Python / OpenCV / Pillow / scikit-image style colour sampling, colour difference, alignment, SSIM and before / after reports;
  Mitsuba 3 only if Unity + Blender cannot reach a specific light / material AND the PC can run it. CREDITS (Tripo / Meshy allowed where he
  authorized, strictly): 1 inspect existing assets 2 does it exist 3 would colour / material / texture / geometry / light fix it 4 free local fix
  5 reusable resources 6 generation only when genuinely necessary; before EVERY generation document the asset, why it cannot be repaired, free
  alternatives considered, the exact approved crop, intended shape / proportions / materials, estimated cost, expected gain, and check account /
  balance / cost; never buy credits / subscriptions / plugins, never regenerate without fixing the cause, never whole environments, no
  objective-less experiments, no automatic plugin spending, nothing for other levels; 2 failed generations on one asset -> stop + report; keep the
  CREDIT LEDGER Captures/agents/_shared/CREDIT_LEDGER.md (balances, generations, costs, accepted into the game or not). His named corrections
  (NOT the full list): pink control machine (richer deeper pink, gloss, gold display trim, cyan shirt icon, yellow + blue buttons, towels + foam,
  contours); FOLDED TOWELS above the golden tunnel (real folded fabric, pink + pale blue layers, rounded edges, thickness, soft terry, position,
  foam - never a rectangular block); his pink mascot preserved and improved (fur colour / density, body, arms / feet / tail, posture + movement,
  purple ribbed hat, lavender-white stripe, pom, light / shadow, water contact; never a different character); brush (dense fluffy radial fibres,
  pink / pale white / turquoise bands, rounded CYLINDER, gold axle + purple fittings, rotation); golden entrance (rounded rim, warm gold, bulbs,
  purple inner rings, perforated walls, yellow / cyan stars, blue-violet depth, VISIBLE TUNNEL CURVATURE, light transitions, towels + foam above);
  water + rails (rich turquoise-blue, moving ripples, glints, organic splashes, cyan arrows, glossy pink rails with warm gold / pink highlights; no
  over-bright cyan / white); foam / bubbles / decor (organic foam, translucent iridescent bubbles, cyan pipes + gold fittings, paw prints, coins,
  gems, background machinery, every decorative detail); lighting per object / material, never global saturation / brightness. REPEATABLE QC LOOP:
  his screenshot -> actual Unity capture -> matching region crops -> Pixelmatch -> causes -> corrections -> biggest first -> free local fixes -> new
  capture -> compare -> regressions -> repeat (a separate consistent comparison camera is fine; the gameplay camera is never changed for a
  comparison; no manipulated screenshots, hidden defects or image substitutes). AI specialists only where they add value, coordinated, no
  duplicates. VISUAL AUDIT = inventory of every significant visible object (his crop, Unity crop, Unity object / asset, deficiencies, correction,
  local tools?, credits needed?, status, before / after; never complete because it exists). PROOF: full-screen original vs current, numbered
  close-ups, difference maps, real Play Mode + mobile screenshots, gameplay recordings, completed / remaining list, credit records, latest
  checkpoint; scores explained with evidence, no invented percentages; minimum 8.5/10, goal = the closest achievable match. Opening + its
  immediately adjacent gameplay ONLY.
- OWNER 2026-12-06 ~14:05 MANDATORY EXACT VISUAL RECONSTRUCTION = FINAL STANDING ORDER (was NEWEST until 21:25; supersedes all previous development instructions;
  EVERY ACCOUNT, SESSION, AGENT, SPECIALIST AND WORKFLOW; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_1405_exact_visual_reconstruction_24_items.txt;
  the 13:45 PAUSE + STOP RULE below stays in force): the ONLY target = the ENTIRE approved opening screen as a virtually 100 % identical, genuinely
  playable visual twin (no interpretation / redesign / simplified recreation); nothing else of the game. His 24 mandatory corrections: 1 water
  (irregular ripples, reflections, sparkles, white froth, depth; never just a recolour) 2 arrows (trace his chevron silhouettes, soft luminous
  edges) 3 rails (rounded glossy candy pink, gradients, white highlights, gold reflections; both sides independently) 4 golden arch (one smooth
  sculpted bevelled arch with embedded warm bulbs, not stacked rings) 5 tunnel interior (purple / violet / magenta / electric-blue sections, warm
  gold light rings, winding passage, endpoint not over-bright) 6 vent slots 7 pink ceiling symbol + yellow / cyan neon stars 8 brush (thousands of
  fine soft bristles, blended colours, cylindrical fluffy silhouette; KEEP the existing brush until an accurate method is authorized; no credits)
  9 brush axle + hub + lavender connector 10 foam (whipped overlapping clouds, lavender shadows, his arrangements) 11 iridescent bubbles
  12 splashes / droplets (thin arcs; verified in real Play Mode) 13 coins 14 gems 15 left pink machinery 16 shirt display + buttons 17 gold pipes
  18 cyan background pipes 19 towels 20 right purple machinery 21 background walls (no empty flat areas) 22 HIS layered character kept (never a 3D
  stand-in) 23 whole composition 24 the real portrait opening with the same richness (never claim Android device verification from PC renders).
  METHOD: his artwork = precise blueprint - trace silhouettes, measure proportions, sample colours (accounting for light), compare shapes, match
  materials / textures, RECONSTRUCT inaccurate geometry instead of repeatedly adjusting lighting (lighting alone is NOT sufficient), aligned
  overlays + close-ups; never 'corrected' because a script ran. ZERO paid generation credits without his permission, minimal usage, no unnecessary
  agents / workflows, no repetitive experiments, no lengthy reports / research, no restarts, preserve every checkpoint, nothing installed or
  purchased. PROOF: approved | previous Unity | corrected Unity + matching close-ups + real Play Mode with his character; no mockups, no inflated
  scores. Stay PAUSED until he explicitly authorizes the next work; never resume the same unsuccessful approach without demonstrating a
  substantially better method; his quality unreachable within his resources -> stop, preserve, tell him directly. 14:06: the ONE authorized
  lighting / material test (it520 = it514 + light / gloss / reflections / bloom only) gave NO substantial improvement -> stopped, not kept; never
  repeat lighting-only passes.
- OWNER 2026-12-06 ~13:45 PERMANENT PAUSE + ONE-WORD YES / NO + STOP RULE (PAUSE LIFTED for the opening reconstruction by his written 21:25 directive; stop rule, yes / no and credit rules stay; MANDATORY FOR EVERY ACCOUNT, SESSION, SPECIALIST, AGENT AND
  WORKFLOW; OVERRIDES every rule below that says continue / autonomous / never wait / use the credits; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_1345_PAUSE_yes_no_permanent_stop_rule.txt, his comparison approved | it506 | it510 in
  Captures/owner_uploads_1206/pause_1345/): ALL DEVELOPMENT IS PAUSED until HE explicitly authorizes it in chat - no workflow, specialist, Unity /
  Blender run, generation, session cron or wake-up (flag Captures/agents/OWNER_PAUSE_ALL_DEVELOPMENT.txt; Tools/heavy_lock.sh refuses every Unity /
  Blender run while it exists; only the lead removes it, after quoting his written authorization in a STATE block); the ONE autosave loop keeps
  saving (no credits). His question - can we deliver his EXACT approved opening as a virtually 100 % identical, genuinely playable Unity twin
  within his resources? - was answered NO by the lead (12-06 ~13:50). If he authorizes work: ONLY the very beginning shown in his approved image
  (no other part of the game, no later Level One sections); no switching between tasks or development directions; no credits on insignificant
  improvements or repetitive experiments; never rebuild or destroy completed work; NO generation credits (Meshy / Tripo / any) without his explicit
  permission (supersedes the 06:50 full authorization); never make him repeat instructions; never lower his visual expectations; never inaccurate
  previews or exaggerated progress. PERMANENT STOP RULE: the moment ANY session / specialist realizes his requested visual quality cannot be
  achieved -> stop development immediately, save progress safely, tell him plainly; no further experiments, never consume the rest of his credits
  on unsuccessful methods, never wait until the allowance runs out before admitting the problem. Yes / no questions get the one word he asks for
  (no wishy-washy answers, excuses or lengthy explanations). He will stop using Claude for this project if these rules are disregarded again.
- OWNER 2026-12-06 ~12:30 NEWEST PRIORITY PASS (EVERY ACCOUNT AND SPECIALIST; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_1230_opening_priority_pass.txt;
  keeps the 10:00 scope lock + 09:45 / 09:40 / 09:05): opening scene ONLY; compare his approved original | current render + phone start | close-up
  sheets | current Play Mode, then fix IN ORDER: 1 WATER (glowing turquoise / cyan, not flat blue, NO grid look, luminous flow) 2 TUNNEL mouth /
  interior (lit slot / vent rows, neon ceiling-symbol feeling, richer / deeper / brighter) 3 FOAM (soft whipped cloud foam, not round lumpy blobs; white
  + soft lavender shading) 4 PORTAL RIM (keep the amber, reduce the thickness, his shape) 5 PHONE START VIEW (major failure: not simplified / blocky /
  empty / flat / off-model); no coin / gem / rail / polish work first; start from the latest best, keep closer changes, revert worse ones, a method
  failing twice -> switch methods; character previews ONLY his real layered character in real Play Mode, else scenery-only; no questions, no
  filler. OUTPUT: landscape comparison, phone start comparison, close-up sheet, real Play Mode opening frames, blunt verdict (landscape score,
  phone score, improved, still wrong). STOP RULE: no real visible improvement in the top 5 -> stop experimental passes and say so clearly.
- OWNER 2026-12-06 ~10:00 NEWEST SCOPE LOCK (EVERY ACCOUNT AND SPECIALIST; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_1000_scope_exact_opening_only.txt;
  he re-sent his approved opening image): the ONLY development target is the EXACT approved opening image - every specialist reconstructs only the elements
  VISIBLE in it (landscape framing) and the actual mobile opening (the phone start view of that same scene); NO development time or generation credits on later
  tunnel sections or other parts of Level One (driving / testing movement through them is allowed); compare -> correct -> verify the WHOLE opening until
  landscape AND mobile >= 8.5; substantial corrections first, completed improvements preserved, productive opening work never interrupted; nothing beyond
  the opening until HE approves it.
- OWNER 2026-12-06 ~09:45 NEWEST MANDATORY AUTONOMOUS EXECUTION RULE (EVERY ACCOUNT AND SPECIALIST; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_0945_autonomous_execution_rule.txt; keeps 09:40 / 09:05 / 08:42 / 08:25): WE are responsible for independently
  completing the visual reconstruction of the VERY BEGINNING; his approved screen + Google Flow video = final authority. Continuous loop: examine his original
  -> compare with the actual Unity result -> identify every significant mismatch -> correct -> render -> inspect again; a technically successful change that
  still looks wrong is NOT done - keep correcting without asking him what to improve (references + all 122 rows are ours to use). >= 8.5 for BOTH landscape and
  the playable portrait opening. Biggest differences first across the whole opening (scenery, water, lighting, reflections, textures, foam, bubbles,
  machinery, tunnel, colours, proportions, composition); strongest specialists on separate portions; an INDEPENDENT visual inspector checks the actual Unity
  results. No routine approval between successful passes; never stop productive work to wait for him; keep sending real visual progress + continuation
  files automatically. Never repeat failing methods, no purchases, no experiments without visible gain; a method failing repeatedly -> change approach and
  move to other areas; overall progress stalls -> save everything and report the blocker before spending more. Layered character kept (natural movement fixes
  only), brush paused, working game protected; completion only when genuine Unity screenshots + gameplay footage show the standard; he approves.
- OWNER 2026-12-06 ~09:40 NEWEST MANDATORY (EVERY ACCOUNT AND SPECIALIST; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_0940_autonomous_visual_inspection_stop_rule.txt;
  keeps 09:05 / 08:42 / 08:25): use OUR OWN visual analysis - never rely on him to point out obvious differences; make the RIGHT visual changes, inspect the
  actual Unity result, recognise what is still wrong, correct it efficiently; after the integration: the BIGGEST differences across the whole opening
  (actual mobile scenery, water, natural splashes, lighting, tunnel, foam, bubbles, overall richness), SEVERAL areas corrected together per grouped pass,
  no usage on minor single details; the strongest visual inspection specialist compares the actual Unity screenshots with his approved Google Flow video +
  original artwork, we reject inferior results ourselves and keep genuine gains; >= 8.5 landscape AND mobile, no inflated scores, no early completion, he
  approves. Autonomous within a controlled budget, existing assets first, no purchases, no unnecessary generations. STOP RULE: two consecutive grouped
  correction passes without a meaningful visual improvement -> stop experimenting, keep the best results and name what needs a fundamentally different approach.
- OWNER 2026-12-06 ~09:05 NEWEST STRICT MASTER CONTINUATION + EXECUTION ORDER (EVERY ACCOUNT AND SPECIALIST; SUPERSEDES ALL EARLIER CONTINUATION PROMPTS;
  verbatim Captures/agents/_shared/OWNER_BRIEF_1206_0905_strict_master_continuation.md; keeps 08:42 / 08:25 / 08:18 / 08:15 / 06:50): the first deliverable is the
  INTEGRATED playable opening, not a plan - resume the saved it495 (= it493 + foam + towels) quick pass run_fast 495 -> run_sh_chain 495 -> run_rig ->
  run_play_rig w1_final (one integrator, ONE Unity writer; never restart the wave, regenerate foam / towels or reapply patches blindly); SEND the actual
  integrated landscape + portrait screenshots with his character beside his approved original + the previous Unity version AS SOON AS they exist (never
  withheld for a video / table / report), then real Play Mode footage; save assets, config, images + the exact next action at every milestone. Then the
  BIGGEST visible differences across the whole opening (unfinished portrait walls / floor / background, water colour + reflection, arrow thickness, rail /
  edge highlights, natural splashes, cloud foam placement, clear iridescent bubbles, tunnel depth + gold light, console, towels, stars, pipes, coins, gems);
  small star / button / gem / trim tweaks only in a later grouped polish pass; a focused pass is compared ONCE and kept only if visibly closer; a failing
  method is never repeated unchanged; a slow item -> save the best, mark the difference, move on; no generation credits for colour / light / position /
  scale / material; Meshy / Tripo only for genuinely necessary new assets AFTER the integrated baseline (no purchases, no brush, no mascot rebuild), credits
  logged per asset (estimates marked); check usage before heavy work. Acceptance = visual >= 8.5 for landscape AND portrait SEPARATELY (never averaged), all
  122 rows PASS / PARTIAL MATCH / FAIL / NOT TESTED (paused brush rows honest), editor portrait preview != Android device test; protect it422 + gameplay,
  isolated test scene Scenes/Private/BWK_Opening_SpriteHybridTest.unity, no merge without his approval; a missing file / patch -> name it exactly; short
  factual updates; HE decides approval.
- OWNER 2026-12-06 ~08:42 NEWEST MANDATORY STANDING INSTRUCTION (EVERY ACCOUNT AND SPECIALIST; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_0842_level1_blueprint_video.txt; permanent references
  Reference/level1_blueprint_1206/ = his approved video 26720.mp4 + approved opening + character front views + video sheet 7.5-15 s, README.md there): his
  approved Google Flow video + approved images = the FINAL VISUAL BLUEPRINT for ALL of Level One (no redesign / reinterpretation / 'inspired by'), brought to
  life as a genuine playable mobile game; CURRENT SCOPE = the VERY BEGINNING of Level One only (no later sections yet); the real portrait mobile opening and
  the landscape comparison BOTH >= 8.5 by eye; keep the layered character, only necessary movement corrections (swim, steer, turn, jump, water contact), no
  credits on him; specialists spread over the whole opening, brush paused, all 122 rows, Meshy / Tripo / Blender / Unity used intelligently; evidence =
  genuine Unity screenshots + gameplay recordings beside his references, nothing called correct without it; Unity comparison images = progress, not design.
- OWNER 2026-12-06 ~08:25 NEWEST MANDATORY STANDING RULE (EVERY ACCOUNT AND AI SPECIALIST; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_0825_mobile_opening_also_85.txt): the >= 8.5/10
  VISUAL target applies to BOTH the landscape opening comparison AND the ACTUAL PLAYABLE MOBILE (portrait) opening (never 8.5 landscape with a 5/10 phone
  screen); his approved image + video = the references; adapt the composition to portrait without losing his design; fix the empty purple background,
  unfinished walls, hard-edged white foam slabs, exposed flat pink floor and every other unfinished area the phone camera sees so they read as natural
  extensions of his scenery; his character moves naturally (swimming, turning, posture, water contact); all 122 rows applied to the playable opening;
  proof = his original | corrected landscape | actual portrait mobile opening | real gameplay footage, landscape and mobile scored SEPARATELY (both >= 8.5);
  very beginning of the game only; brush paused; no single object / repeated experiment eats the time.
- OWNER 2026-12-06 ~08:18 NEWEST (every account + specialist; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_0818_keep_layered_character.txt): KEEP the
  current LAYERED pink character (closer to his original than his 3D model); only the necessary posture / swimming / turning / water-contact improvements,
  no credits on rebuilding the mascot; most specialist effort on substantial scenery improvements across the whole opening (all 122 rows), brush paused,
  no single task delays the rest; continue productive work; proof = actual corrected Unity screens across the entire opening.
- OWNER 2026-12-06 ~08:15 NEWEST STANDING RULE (EVERY ACCOUNT AND AI SPECIALIST; WHOLE SCREEN IN 3 STAGES, EFFICIENT RESOURCES; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_0815_distribute_stages_efficiency.txt; keeps 06:50 credits / 06:40 whole scene / 07:05 brush PAUSED / rows 113-122):
  specialists spread across the WHOLE 122-row screen at the same time where practical, never hours, reasoning or credits on one object; Stage 1 = the
  major visible improvements across the screen -> Stage 2 = colour / texture / size / shape / position / angle / light -> Stage 3 = small details + the full
  122-row check (never stuck in Stage 3 while Stage 1 is open); a slow or repeatedly failing item: save its progress, better approach, move on; existing
  assets first, Meshy / Tripo only for new models existing assets / Blender cannot give (never for colour, light, position, material), credits logged per
  asset, a visually failed generation never repeated the same way; technical results are never presented as visual ones; >= 8.5 (prefer 9+) by eye; proof =
  genuine Unity approved | previous | corrected across MANY areas; mascot: only a brief 3D-vs-layered check (no project); never restart productive work.
- OWNER 2026-12-06 ~06:50 NEWEST STANDING RULE (EVERY ACCOUNT AND AI SPECIALIST; SUPERSEDES the 05:50 / 06:35 / table-file credit restrictions for
  existing Meshy + Tripo credits; verbatim Captures/agents/_shared/OWNER_BRIEF_1206_0650_meshy_tripo_full_authorization.txt; MASTER CHECKLIST = his 112-row table Captures/agents/_shared/OWNER_MASTER_TABLE_1206_0650_112rows.txt + rows 113-122
  Captures/agents/_shared/OWNER_MASTER_TABLE_ADDENDUM_1206_0715.txt (07:15: arrows, slide edges, rails, coin face phase, gems, foam, bubbles, machine, splash, upper star)):
  full authorization to use ALL existing Meshy and Tripo credits without asking per generation (never buy credits / subscriptions); highest-quality
  models + strongest specialists; Meshy AND Tripo compared, keep the closer VISUAL match; specialists assigned to different portions so the WHOLE
  screen improves; >= 8.5 (prefer 9+) visual similarity; every one of the 112 rows followed, nothing skipped; intelligent use (fix the reason a method
  failed before repeating it; keep only real visual gains); proceed with the full reconstruction; protect it422 + gameplay; proof = genuine Unity
  approved | previous | corrected (his character on the rig) + close-ups; log actual credits per attempt. The 06:40 whole-scene + 06:35 evidence rules stay.
- OWNER 2026-12-06 ~06:40 MANDATORY MASTER DIRECTIVE (NEWEST, EVERY ACCOUNT AND EVERY AI SPECIALIST; WHOLE-SCENE VISUAL MATCH; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_0640_whole_scene_master_directive.txt; keeps 06:35 credit control + 05:50): the ENTIRE approved opening matched visually as ONE scene (>= 8.5/10 VISUAL similarity),
  never one asset in isolation; strict item-by-item verification of the FULL screen against his original - approved | current Unity | corrected,
  PASS / PARTIAL MATCH / FAIL / NOT TESTED, small details included, no lenient or false approvals (present / generated / working != matching).
  One whole-scene correction plan ordered by visible impact: character rear + water contact, brush, foam clouds, towel stacks, entrance ring + tunnel
  mouth, tunnel wall light + stars / neon, water lane + chevrons, rails, bubbles, console, pipes, then coins / gems - re-checking the whole image each
  time. Proof = real Unity screenshots WITH his character (never placeholder / mockups): approved | previous | corrected + close-up + full scene;
  failures called FAIL plainly. Credits: reuse paid models first, 5-point proposal + his yes before any spend, no automatic retries. No visual
  regressions, no technical / process talk unless it changes the screen; HE decides completion. Present the full comparison + remaining
  corrections for his approval before any additional work.
- OWNER 2026-12-06 ~06:35 PERMANENT STANDING RULE (NEWEST, EVERY ACCOUNT; INDIVIDUAL VISUAL VERIFICATION + CREDIT CONTROL; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_0635_individual_visual_verification_credit_control.txt): target >= 8.5/10 VISUAL similarity (side by side nearly identical, not pixel-perfect). Per item verify colour, shape, size,
  proportions, texture, softness, material, reflections, brightness, position, quality; generated / imported / technically passing != passed - if it
  LOOKS different it failed. BEFORE ANY TRIPO CREDIT on an asset show him (1) the object in his original (2) the same object in current Unity (3) the
  visible differences (4) the proposed resource / method (5) expected credit cost + why it beats earlier failed attempts, then WAIT for his yes. Every
  authorized correction = 3 real images (approved | previous Unity | corrected Unity) + an enlarged close-up of the object + the whole opening. A failed
  generation: stop, show it, explain the visible problem, ask again (never auto-retry). Reuse existing / already generated models before spending.
  Applies individually to: character, knitted hat, pom-pom, brush, gold mount, golden entrance, visible tunnel, neon stars, water, chevrons, rails,
  splashes, foam, bubbles, console, shirt display, buttons, towels, cyan pipes, gold fittings, right machine, paw coins, gems, lighting, shadows,
  every other visible detail; his 05:15 full checklist = master reference, no item skipped or called correct without shown evidence. No correction,
  workflow, research or generation without his explicit approval.
- OWNER 2026-12-06 ~05:50 (NEWEST, every account; VISUAL SIMILARITY ONLY + NO NEW WORK WITHOUT HIS OK; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_0550_visual_only_no_new_work.txt): his >= 8.5 target = what he SEES beside his approved original, never
  measurements / statistics / gameplay scores; start NO workflow, experiment, generation, research or new task and spend NO Tripo credits without his
  explicit approval; never interrupt running work, save + protect progress, but launch nothing afterwards; show him his original beside the actual
  current Unity opening WITH his pink character (rig test scene) and let HIM decide the next work; no unnecessary reports.
- OWNER 2026-12-06 ~05:15 (NEWEST, every account; FULL OPENING RECONSTRUCTION + MASTER VERIFICATION TABLE; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1206_0515_full_opening_prompt.txt; keeps 20:20 Tripo authorization): his approved opening = the only design authority;
  every item compared + corrected (character + hat incl. rig artefacts, composition, brush + gold mount, golden entrance, visible tunnel, water, chevrons,
  rails, splash, foam, bubbles, console, towels, cyan pipes, gold fittings, right machine, coins, gems, stars, lighting); per mismatch choose existing
  asset / Tripo (his credits, verify the account, never buy, fix the underlying cause before regenerating, multi-angle check) / Blender / material /
  shader / particles / placement and actually integrate it in the Unity TEST scene; specialists concurrent, ONE Unity integrator; after each major
  correction approved | previous Unity | corrected Unity Play Mode + close-ups (labelled; never mockups / Blender-only); MASTER TABLE per item (approved
  crop, current, corrected, mismatch, severity, fix, tool, status PASS / PARTIAL MATCH / FAIL / NOT TESTED); real Play Mode footage + measured perf
  (Android untested); subjective /10 kept apart from measurements; save work, protect the last working version, no merge before his approval.
- OWNER 2026-12-05 ~20:20 (NEWEST, every account; TRIPO CREDITS AUTHORIZED FOR THE OPENING SCENERY + HIS ASSET PACK; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_2020_tripo_scenery_completion.txt, pack Captures/owner_uploads_1205/asset_pack_2022/ (00_READ_FIRST_Claudia.txt,
  03_asset_manifest.json, comparison_cards/, approved_crops/)): lifts the 13:00 no-credits rule for SCENERY - use his Tripo Studio credits without asking per
  generation, never buy credits / subscriptions; his approved crops as image-to-3D inputs (one isolated object per image, never the comparison card, never
  the whole opening as one mesh); HD textured models first, optimized for mobile after matching. Order: A brush roller (isolated roller, keep the gold
  bracket, rotation + pivot) B golden entrance (keep passage + colliders; bevel rim, bigger warm bulbs, emissive, reflection probe) C foam clumps (Tripo /
  metaballs) + Fresnel bubbles + Unity water / particle splashes reacting to his motion D console, shirt display, cyan pipes, gold, rails, stars, gems,
  coins. Specialists prepare concurrently, ONE Unity integrator; after each major correction approved | real Unity opening (matching camera) + close-ups +
  remaining differences; never Blender-only / mockups as proof; deliver saved, usable progress tonight (separate test scene, it422 protected, no merge
  before his OK); preserve his pink character, its articulated rig, gameplay, collisions, camera; opening only.
- OWNER 2026-12-05 ~18:50 + 18:55 (NEWEST, every account; FINISH HIS EXACT APPROVED OPENING TONIGHT + 12-CROP REFERENCE KIT; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_1850_finish_opening_tonight.txt, kit Captures/owner_uploads_1205/reference_kit_1855/ (00_READ_FIRST_Claudia_Instructions.txt,
  01_Approved_Original.png = Reference/approved_opening_screen_1536.png, 12 numbered crops + reference_manifest.json boxes)): the very beginning only (visible
  tunnel mouth, nothing deeper, no other level); 1 the large fluffy overhead pink / white / cyan brush roller 2 pink machinery, shirt display, glowing cyan pipes,
  gold fittings 3 golden entrance (size, placement, materials, light) 4 turquoise water, glossy pink rails, realistic foam, reflections 5 his mascot's appearance
  kept while correcting posture + natural swimming (articulated rig; never a rigid image as the final) 6 overall richness / composition / proportions / detail.
  AI specialists prepare corrections concurrently, ONE Unity writer at a time; implementation, not research; no redesign. Proof: per crop his crop | the real
  Unity crop at the locked camera (PASS / NEEDS FIX / NOT MATCHED + the next fix; Captures/opening_1205/make_kit_sheet.py), a continuous native 1080x1920 Play
  Mode video (slide / swim, lane changes, jump / landing, shadow, water, occlusion), transition events, errors, collisions, frame time (PC; Android untested);
  never 'complete' before every element is compared + gameplay verified; no purchases / credits; separate test scene, no merge before his approval.
  ADDITION ~19:25 (verbatim Captures/agents/_shared/OWNER_BRIEF_1205_1925_exact_character_design_lock.txt): his approved opening image = the DESIGN LOCK;
  the pink character in it is THE character at the beginning - no redesign, replacement, substitute version or different interpretation; match him in
  appearance AND motion as closely as technically possible, moving naturally inside the real 3D environment; nothing later until this opening is correct.
- OWNER 2026-12-05 ~17:30 + 16:56 (every account; NATURAL ARTICULATED MOTION FOR HIS MASCOT IN THE REAL 3D ENVIRONMENT; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_1730_articulated_motion.txt + OWNER_BRIEF_1205_1656_natural_movement_real_3d.txt): his appearance is liked, the motion
  is not ("a static image being transported"): posture + alignment to the slide, arms / feet animated independently (swim / kick), body rotation, weight shift,
  gentle bounce, secondary pom motion, response to curves / lane changes / jumps / landings, splash + shadow synced to the body, no riding on / clipping through
  the pink rails, never one rigid flat image (layered articulated 2.5D rig or his art projected on an animated depth mesh); 16:56: real 3D environment, isolated
  mascot only (no background / rectangle edges), real movement body + collisions, objects pass in front / behind, shadows / splashes / contact, no floating /
  clipping / flat edges / sudden appearance changes, camera never restricted to hide problems, hybrid with his existing 3D mascot if 2.5D fails at any angle;
  continuous Play Mode recording; camera / design / environment unchanged; no replacement before his OK; no purchases / Tripo credits.
- OWNER 2026-12-05 ~15:48 (every account; OPENING MASCOT 2.5D HYBRID TEST = HIS APPROVED ART AS THE VISIBLE MASCOT; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_1548_2p5d_sprite_hybrid_test.txt, his 3 refs Captures/sprite_hybrid_1205/refs/): approved opening
  scene only; no restart / redesign / purchases / paid plugins / human specialists / Tripo credits. Test whether HIS actual approved pink mascot
  artwork (the highest-resolution approved standalone = Captures/meshy_1205/src/APPROVED_standalone_mascot_0547.png, never a fake upscale) can be
  the visible character in the existing 3D opening: clean RGBA sprite (soft fur edges, no white halo, no baked background / floor shadow /
  scenery / water; his pink, deep violet ribbed knit, pale lavender-white stripe, fluffy purple pom, proportions) on a WORLD-SPACE quad
  parented to the existing movement root (3D movement logic + colliders kept, only the visible mascot mesh hidden, a simple switch back to 3D,
  never a screen overlay) in an isolated test scene; match camera orientation, scale, foot pivot, soft contact shadow, water interaction,
  sorting / occlusion; original baked shading first (no double lighting); restrained breathing; never mirror the back, never a visible edge-on
  plane, never distort the hat or change the approved camera; if the camera / turning exposes flatness -> stop, keep the 3D fallback, name the
  failing shot (multi-angle hybrid only without purchases). Proof: his approved opening beside the actual Unity PLAY MODE result at the matching
  camera, timing and mobile resolution + a mascot close-up, the complete opening recorded (camera, movement, collisions, water contact,
  shadows, occlusion, lane changes / jumps), artefact check (halo, clipping, floating, sliding, flat edges, sorting, lighting, fur loss),
  performance vs the 3D mascot (PC numbers; Android untested unless really tested); keep originals + the last working checkpoint; NOT merged
  into the working game before HIS approval. Small reversible test, not a research exercise. Work: Captures/sprite_hybrid_1205/.
- OWNER 2026-12-05 ~13:35 (every account; FINISH TR1 = HIS TRIPO MASCOT, CLOSEST TO HIS ORIGINAL, UNITY PROOF + MOBILE CHECK; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_1335_tr1_soft_fur_hat_geometry_unity_proof.txt; keeps 13:00): continue with TR1, no other character, no
  Tripo credits, no browser; PRESERVE the detailed knitted hat geometry; match his soft DIRECTIONAL pink fur, fluffy RADIAL pom, DEEP VIOLET hat,
  LAVENDER-WHITE knitted stripe, body proportions and ARM LENGTH; fur genuinely soft and fluffy (never grainy, sandy, plastic or painted on); the
  goal is as close as possible to HIS original, not just better than MG1; show the actual Unity render at the locked opening camera beside his
  original WITH the complete opening-screen comparison AND a mascot close-up; the working Unity version (it422) stays until the replacement is
  visually verified AND tested for mobile performance (PC numbers; an Android device test needs Android Build Support + a device).
- OWNER 2026-12-05 ~13:00 (NEWEST, every account; PINK CHARACTER ONLY - NO TRIPO CREDITS, NO NEW GENERATIONS, NO BROWSING OF OTHER ASSETS;
  verbatim Captures/agents/_shared/OWNER_BRIEF_1205_1300_pink_character_only_no_credits.txt; narrows 12:20): the 'pink furry creature 3d model' in his
  Tripo account IS the GLB he attached (Downloads/pink furry creature 3d model.glb) - work from THAT file; spend no Tripo (or other) credits, start no
  generations (the lead's brush / foam suggestions are dropped), stop browsing his Tripo account or other models; look only at the pink character.
- OWNER 2026-12-05 ~12:20 (NEWEST, every account; TRIPO 3D = STUDIO MCP + HIS TRIPO MASCOT GLB AS HIGH-RES MASTER, CREDITS ONLY AFTER HIS OK;
  verbatim Captures/agents/_shared/OWNER_BRIEF_1205_1220_tripo_mcp_glb_mascot.txt; keeps 10:50 / 09:30 / 07:40): connect the official Tripo Studio MCP
  (https://msapi.tripo3d.ai/mcp, OAuth with his Tripo account, 4,000 Studio credits; user MCP 'tripo' added to ~/.claude.json 12-05 12:36, HE signs in
  via /mcp) and use Tripo wherever it improves the APPROVED OPENING SCREEN only (mascot, laundry machines, environment, decorations; isolate single
  objects from his approved screenshot as inputs). BEFORE spending any credits tell him which assets + estimated credit costs; no unnecessary generations
  or repeated attempts. His Tripo mascot GLB (Downloads/pink furry creature 3d model.glb: one mesh 4.87 M tris / 2.69 M verts, one material, 4K
  basecolor + rm + normal, no rig) = a potential HIGH-RES MASTER, not a rebuild: Blender optimizes the geometry, bakes the detail, makes the pink fur +
  purple knit hat softer, Unity-compatible version; his identity / proportions / appearance kept; compare at the same camera + lighting beside his
  approved original; the working mascot (protected it422) is NOT replaced until the new one is tested and clearly better. Preserve everything already
  correct in Unity; Blender + Unity refine / assemble / integrate; opening scene only.
- OWNER 2026-12-05 ~10:50 (NEWEST, every account; SHELLFURURP = ONE CONTROLLED FUR TEST, LESS CLAUDE USAGE; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_1050_shellfurURP_test.txt; keeps 09:30 / 07:40 / 07:35 / 07:30): evaluate the free ShellFurURP
  (github.com/jiaozi158/ShellFurURP, MIT; geometry-shader + multi-pass shell fur, PlushyToy demo, performance option) against the hair-card approach;
  never interrupt running work; after it, test it on a DUPLICATE of the existing mascot body (never the protected original) with his approved pink at the
  real Unity opening camera AND mobile-game resolution; clearly better -> continue with it, otherwise STOP (no hours forcing it); less usage: no duplicate
  agents, repeated full-project scans, excessive reports or repeated experiments; automated local tests; Sonnet for routine work; geometry, protected
  checkpoints, original artwork and the approved design untouched; closest visual twin, no redesign; no purchases without his approval.
- OWNER 2026-12-05 ~09:30 (NEWEST, every account; REFERENCE PROJECTION + AUTOMATED UNITY VARIANTS, FEWER TOKENS; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0930_reference_projection_variants.txt; keeps 07:40 / 07:35 / 07:30): keep MG1 + the running corrections
  (no regeneration, no restart); transfer his approved colours + visible surface detail onto the existing model by reference projection where
  appropriate (de-lit, LOCAL ONLY in Art/Projected/), genuine 3D fur / knit / radial pom kept (no flat picture); automate small material / fur-shader
  variations, render them in Unity at the locked camera, rank them against his original by numbers; priorities = his pink, natural fur direction, soft
  purple pom, knit stitches, silhouette; no repetitive commentary, duplicate diagnoses or failed full rebuilds; installed / free tools first, no
  purchases; finish and show the actual Unity comparison; closest possible duplicate of his design lock.
- OWNER 2026-12-05 ~07:40 (every account; FULL RESPONSIBILITY - FINISH THE PINK MASCOT, STOP ASKING ABOUT TECHNICAL STEPS; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0740_full_responsibility_finish_mascot.txt; keeps 07:35 + 07:30): any tools (Blender, built-in fur tools,
  free plugins; Bystedt's free hair-card tool fetched with his permission -> Captures/tools_dl/bystedt_haircards_1205/); design lock = his FINAL approved
  image, no redesign; fix plush fur (body, arms, feet, tail), fluffy purple pom, knitted hat texture, pale lavender-white stripe; diagnose, choose the
  most effective solution, finish; it must look correct in the actual UNITY game; protected checkpoints + original design kept; no paid purchase without
  his approval; handle the work yourself, show the real Unity result beside his approved character + what still needs fixing; no more trial and error.
- OWNER 2026-12-05 ~07:35 (NEWEST, every account; FREE FUR TOOLS FIRST, NO PURCHASES; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0735_free_fur_tools_first.txt; keeps 07:30): before buying Cardify or any fur plugin, try Blender's built-in
  Quick Fur / Hair Curves tools and evaluate Daniel Bystedt's free "Hair Cards from Curves" setup; design locked; diagnose the speckles first, then a
  small soft dense plush test at the real Unity camera resolution; if it works apply it to the existing pink mascot and the pom; all approved geometry
  and checkpoints kept; no unnecessary full rebuilds, no purchases.
- OWNER 2026-12-05 ~07:30 (NEWEST, every account; FUR: DIAGNOSE -> SMALL UNITY TEST PATCH -> APPLY -> SAME-ANGLE UNITY PROOF; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0730_fur_diagnose_test_patch_first.txt; keeps 06:52 + 06:15): no more hours of fur experiments; his
  standalone design is FINAL and LOCKED (Meshy geometry, proportions, arms, feet, tail, hat shape, positioning kept). 1 diagnose the dark speckles first
  (strand direction / back faces / excessive shadows / dark material values / fibres smaller than a pixel in Unity) - no guessing, no failed methods
  2 mobile plush: approved pink, a soft detailed base material + groomed fibre clusters or textured hair cards only where needed; continuous, dense,
  soft, fluffy AT THE REAL UNITY GAME-CAMERA RESOLUTION (never sand, dots or stiff spikes) 3 pom = his soft purple radial fibres, fullness, texture;
  stripe = clean pale white-lavender knit with raised stitches, hat proportions kept 4 a SMALL body-fur test with the intended Unity shader at game
  resolution FIRST; success -> body, limbs, feet, tail; failure -> exact cause, never another full reconstruction 5 final proof = his standalone image
  beside a real Unity render from the SAME camera angle; never "fixed" from a Blender preview; originals + protected checkpoints untouched; continue
  running work, never restart it.
- OWNER 2026-12-05 ~06:52 (NEWEST, every account; FINISH THE CURRENT CORRECTION, NO TRIAL-AND-ERROR, ONE REAL UNITY RENDER FIRST; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0652_finish_one_unity_render.txt; keeps 06:15): standalone image = exact design lock; keep the existing body,
  hat, arms, feet, tail (no redesign / rebuild); only 1 pink body + arms + feet + tail = his dense soft plush fur 2 pom genuinely fluffy, soft radial
  fibres, no stiff spikes 3 RECONSTRUCT the pale white-lavender knitted stripe with clean material boundaries, no white bleeding onto the body. Check the
  fur really renders in UNITY; before more experiments show him ONE real Unity render beside his approved original; anything still wrong -> find its
  EXACT cause before another correction; never repeat failed methods; preserve his design, checkpoints and all improvements; fewer tests, less waste.
- OWNER 2026-12-05 ~06:15 (NEWEST, every account; FINISH HIS NEW MESHY GLB IN BLENDER, NOTHING REDESIGNED; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0615_meshy_glb_blender_finish.txt): Meshy cannot add real fur or repair the white bleeding, so finish his
  EXISTING Meshy GLB (Fixed_Stripe, copy Captures/meshy_1205/src/, original untouched) in Blender: 1 dense soft pink plush fur like his image 2 no white
  streaks on the pink body, white-lavender ONLY on the hat stripe 3 keep the purple beanie, thick ribbing, exact proportions 4 genuinely fluffy pom with
  soft radial fibres 5 keep round body, little arms, two visible feet, small round tail 6 fur + materials beautiful in the Unity MOBILE game. His
  STANDALONE image (Captures/meshy_1205/src/APPROVED_standalone_mascot_0547.png = the Meshy input) is the FINAL DESIGN LOCK; efficient, keep whatever
  already matches; show approved | finished UNITY render before replacing the current mascot (05:40 hold + 05:43 efficiency rules still apply).
- OWNER 2026-12-05 ~05:43 (NEWEST, every account; SMARTER, FASTER PROCESS, SAME QUALITY; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0600_efficiency.txt; binding rules Captures/agents/_shared/EFFICIENCY_RULES.md): he waited ~2 hours per
  mascot improvement - work far more efficiently without lowering quality: 1 keep what already looks right, part-level edits only (no whole-mascot
  rebuilds); 2 fast Blender previews before a full Unity render; 3 fix related problems together in one focused pass; 4 lightweight checks during
  development, full Unity gameplay verification only at important checkpoints; 5 never repeat failed approaches, reuse what worked; 6 one heavy
  process at a time, memory + disk under control; 7 show approved vs the NEWEST UNITY render each round, and if a method brings no meaningful gain,
  explain and change approach. Mascot: preserve the MU2 knitted hat; correct soft pink fur, radial pom, body shape, feet, tail; verify in Unity
  before replacing a protected version. Goal: the whole approved opening nearly identical, as efficiently as possible.
- OWNER 2026-12-05 ~05:40 (NEWEST, every account; MU2 = CANDIDATE ONLY, NO REPLACEMENT YET; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1205_0545_mu2_keep_knit_no_replace.txt): "MU2 is getting closer, especially the knitted hat, but please
  don't approve or replace the existing mascot yet." Keep the improved V-stitch knit; body = his dense, soft pink plush fur; pom fibres softer and
  naturally radial; fix the small feet (CLEARLY VISIBLE and NATURALLY ATTACHED like his), tail, arm and body silhouette; then show MU2 inside the
  actual Unity opening beside his approved mascot and it435, keeping per part whichever is visually closest without losing earlier gains. OWNER HOLD:
  Captures/agents/OWNER_HOLD_NO_SAVE.txt makes Captures/step1_1130/build/run_checkpoint.sh refuse to save (quick passes only) until HE approves a
  version; the protected v4 (it422) stays the game's mascot; only the lead removes the hold, after his approval.
- OWNER 2026-12-04 ~19:50 (NEWEST, every account; THE NEW MASCOT = A CLONE OF HIS APPROVED MASCOT; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1204_1950_mascot_clone.txt): "make it exactly like pretty much a clone of the mascot, pink mascot of
  the original [approved] screen ... like the fur and everything" + correction "Approved, not blue". The Meshy-based mascot (MU1+) must match
  HIS mascot in Reference/approved_opening_screen_1536.png at the locked camera part by part (fur, colours, hat ribs, stripe, pom, limbs,
  tail, size, position); "closer than v4" is only the first gate - keep refining (Blender shape / groom, Unity materials / light) with
  measured per-part gaps until it is a near-clone or a named blocker stops it; never call it identical unless the side-by-side shows it.
- OWNER 2026-12-04 ~18:24 (every account; HIS MESHY MASCOT -> FAITHFUL RECONSTRUCTION IN BLENDER; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1204_1824_meshy_mascot_fix.txt; model copy Captures/meshy_1204/ultra_fluffy/src/ (3.2 M tris, one mesh,
  no rig)): the Meshy model is only a starting point, his approved screenshot is the authority: fine dense pink plush fur with a fluffy
  silhouette (not clay, not spikes), deep-purple ribbed knit hat (real yarn, wide brim, white-lavender stripe), big radial pom, small arms /
  feet / tail, his proportions / position; separate regions + materials, groomed fibres reproduced mobile-friendly (no flat-texture-only bald
  silhouette, no stiff fibres / noisy shells); preserve the source, optimized game mesh + normal maps; never overwrite the current mascot
  before it is verified; test in the real Unity opening at the approved camera; show approved | new with close-ups. Mascot only, opening only.
  Prepared job: Captures/handoff/workflows_04ccd128/scripts/bwk-04cc-mascot-mu1.js (Blender MU1 -> Unity candidate -> inspector); starts
  after the 17:51 four-fix pass is saved + checked (lead unlocks 'mascot v4 body (it357)' for the Unity phase).
- OWNER 2026-12-04 ~17:51 (every account; FOUR CORRECTIONS AS ONE FOCUSED VISUAL PASS; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1204_1751_four_corrections_coin_machine_tunnel_water.txt, his sheet Captures/owner_uploads_1204/brief_1751/;
  keeps 16:36 + 17:03): 1 the big foreground paw COIN near the purple gem (exact on-screen position, size, rotation, perspective,
  thickness, raised paw, polished gold + reflections - fix the 3D transform / geometry, not only colour) 2 the left pink MACHINE's gold
  hardware (gold frame of the cyan shirt display: rounded bevels, thickness, polished warm gold, highlights / shadows / reflections; nearby
  gold pipe joints + mounting hardware) 3 the complete purple-blue TUNNEL interior (violet-purple + cobalt-blue glossy curved surfaces,
  luminous ceiling details, soft decorative light, warm rings, depth, glowing distant centre; no pink bands, not flat) 4 turquoise WATER
  + ARROWS + SPLASHES (rich transparent-looking turquoise, sparkling highlights, flowing, reflections, natural splashes; his broad
  cyan-white arrows' exact shape / size / perspective / spacing / glow). Measure positions / sizes / colours on approved vs real Unity at
  the same resolution, fix the actual objects / materials (Blender or Unity), from the latest verified checkpoint; no long reports; then
  show approved | corrected Unity + numbered arrows on what changed and what still differs; never 'fixed' without real Unity proof;
  part of matching the ENTIRE opening, not the end. Lead 04ccd128 folded 1-4 into the running pass 1A (LEAD_DIRECTIVE_NOW.txt 17:55).
- OWNER 2026-12-04 ~16:36 (NEWEST, every account; FAITHFUL RECONSTRUCTION OF HIS WHOLE APPROVED PICTURE, 9 AREAS, GROUPED PASSES + ONE ZIP;
  verbatim Captures/agents/_shared/OWNER_BRIEF_1204_1636_full_opening_reconstruction_9_areas.txt, his sheet = the 10:47 GUIDE1 again
  Captures/owner_uploads_1204/brief_1636/; keeps 10:47 + 09:58 + 08:53): not "prettier" - correct every actual difference individually until
  the playable Unity opening is as close as technically possible: 1 portal + tunnel (size, position, shape, curvature, interior surfaces,
  decorations, perspective; deep winding luminous violet / purple / sapphire, not circular / rigid / repetitive) 2 water + slide (shape, flow,
  colour, reflections, arrow geometry, rail curvature, splashes) 3 foam (soft connected irregular whipped clusters, not balls) 4 mascot
  (silhouette, scale, position, softness, fur, knit, pom, limbs, pose, splashes = the same character) 5 brush (fibre softness, fullness, band
  widths, colours, shape, gold hub, lavender collar, exact position) 6 machines / arch / pipes / towels (proportions, placement, colours,
  materials, reflections) 7 coins / gems / bubbles one by one 8 lighting / overall (one cohesive luminous soft scene, not hard / flat /
  plastic) 9 the WHOLE COMPOSITION (framing, perspective, relative sizes, spacing) matters most. Work in C:\Users\josia\thanksgiving (verify
  first); NEVER modify Antigravity's separate copy C:\Users\josia\BWK_agy_opening_copy (its it394 = understanding only) [that copy was DELETED 12-07 ~19:25 with the owner's 'Yes' to free disk space]; protect all progress
  + a recovery point before major changes; Blender = shapes, Unity = materials / shaders / composition / light / render; group related
  corrections + quick previews, no needless rebuilding, never skip gameplay / Unity verification; per significant mismatch: what differs /
  what it should be / the exact change / did the whole screen improve; biggest first; after the FIRST MAJOR CORRECTION PASS a full-resolution
  approved | actual Unity SBS + numbered arrows on the remaining problems + close-ups, ALL images in ONE ZIP; opening only; never "finished"
  before his approval. Lead f9f4f11f: recovery point Captures/backups/vr_s1/RECOVERY_1650_before_pass1/; register Captures/vr_s1/lead_f9f4/.
  ADDITION ~17:03 (verbatim OWNER_BRIEF_1204_1703_verify_biggest_first_3to5.txt): verify the biggest mismatches yourself and say if anything
  is even bigger; the first 3-5 highest-impact fixes only (brush, portal rim + warm bulbs, tunnel colours / roof too pink -> violet-blue,
  water + arrows + rails, whipped foam, overall light), no tiny details; after the next major pass a side-by-side APPROVED | current
  PROTECTED Unity | NEW Unity with arrows on the remaining major differences + plainly what improved / what is still wrong.
- OWNER 2026-12-04 ~10:47 (every account; HIS 8-ITEM VISUAL GUIDES = DIRECT RECONSTRUCTION INSTRUCTIONS; verbatim + the 8 items transcribed
  Captures/agents/_shared/OWNER_BRIEF_1204_1047_eight_item_visual_guides.txt, sheets Captures/owner_uploads_1204/guides_1050/; keeps 09:58): 1 brush
  (long radial tuft clusters, rounded bands, fuller cyan / thick white, gold hub kept) 2 cyan tube (thicker luminous bend, joints, bloom) 3 gold
  portal (warm separate rim bulbs, rich rounded gold, not blown-out white) 4 tunnel (violet-blue ceiling, NOT the pink band, softer markings,
  white-violet end; owner 10:34 Captures/agents/_shared/OWNER_BRIEF_1204_1034_tunnel_pink_band.txt) 5 water + arrows + rails 6 foam (whipped
  irregular layers, not spheres) 7 mascot + splash 8 coins / gems / bubbles. Per item: shape / silhouette / fibre construction / curvature wrong
  -> Blender rebuild (never keep recolouring wrong geometry); colour / glow / reflections / water / light -> Unity; verify with a REAL Unity
  screenshot beside the approved original; show BEFORE / AFTER Unity with the corrected asset HIGHLIGHTED; biggest first; keep the improved
  tunnel rings AND his warm portal bulbs; never interrupt running specialists (lead directive channel Captures/agents/LEAD_DIRECTIVE_NOW.txt,
  printed at the end of run_fast.sh / run_checkpoint.sh); no broad audits; opening only. Queue: Captures/vr_s1/lead_a903/NEXT_CORRECTIONS_1050.md.
- OWNER 2026-12-04 ~09:58 (every account; STOP REPEATING FAILED METHODS, ONE MAJOR VISIBLE FIX AT A TIME, STRICT ACCEPTANCE; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1204_0958_stop_repeating_one_major_fix.txt; keeps 08:53 as the 15-area checklist + 06:10 + 05:46): the very
  beginning opening ONLY; his approved original = the only authority; NO new general audit and no dozens of tiny corrections (the differences are
  documented: the it367 lens + critic findings Captures/vr_s1/audit_0853/final/_INPUT_lenses_critic*.json = the checklist); ONE major visual
  correction at a time, biggest first. BRUSH (critical): his = dense, long, soft, INDIVIDUALLY VISIBLE fluffy fibres radiating from the gold hub,
  saturated pink / turquoise-blue / substantial white bands; the disc construction AND the it370-it372 fur-shell cotton-candy look are NOT
  acceptable; build the correct GEOMETRY in Blender, render it in Unity; a method that cannot reach it -> say WHY + the best alternative
  construction, no endless variations, no new expensive test series without his OK. PORTAL + TUNNEL (critical): warm illuminated gold rim,
  integrated small bulbs, rich purple-and-blue depth, illuminated rings, detailed surfaces, glowing far centre - judged INSIDE Unity (a Blender
  preview is never finished). Then white whipped-cloud foam, sparkling turquoise water, bright cyan arrows, pink rails, the overall soft luminous
  look; preserve the mascot gains and every area already closer. STRICT ACCEPTANCE: approved | the ACTUAL Unity opening from the identical camera
  + close-ups of the changed object; visibly closer in shape, proportions, colour, texture, material AND lighting, else never saved over the
  protected version; never success from scores / gameplay tests / Blender previews / specialist opinions alone. No installs, Meshy, new
  specialists or unrelated changes.
- OWNER 2026-12-04 ~08:53 (every account; ENTIRE OPENING = TWIN, 15 AREAS + INDEPENDENT FULL AUDIT + READ-ONLY VISUAL INSPECTOR; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1204_0853_entire_opening_twin_15_areas.txt, his 2 attached sheets Captures/owner_uploads_1204/brief_0853/;
  keeps 06:10 + 05:46): the very beginning opening ONLY (rules 1-3: nothing later until HE authorizes). His approved image = the authority vs the
  latest REAL Unity opening at the identical locked camera / framing / resolution; audit the FULL image and find the discrepancies HE has not named.
  His 15 areas: 1 thick luminous rounded cyan TUBE / ARCH behind the brush (+ its gold connections) 2 BRUSH = a genuine dense fluffy roller (Blender
  body + fibre clusters + gold hardware, fur / microfibre that renders in Unity; never repeat a failed technique) 3 gold PORTAL (thickness, reflections,
  warm bulbs with soft warm halos, not harsh white) + TUNNEL (violet / magenta / cobalt, concentric lit rings, stars, wall details, depth, bright far
  centre, slide path) 4 ARROWS (broad luminous cyan-white, soft edges, his shape / spacing) + turquoise WATER (sparkle, flow) + glossy candy-pink RAILS
  5 FOAM = whipped irregular white clouds with lavender shadows (both sides, portal, machine top, background) + SPLASH = thick branching white streams +
  droplets + the TAIL stream 6 MASCOT as a whole (keep real gains, no endless hat passes) 7 MACHINE + cyan SHIRT icon (his blue tone, line thickness /
  glow, screen background, buttons, polished plastic) 8 soft rolled TOWELS, GOLD pipes / brackets / trim (incl. around the first yellow star and near
  the brush; remove wrong extras) 9 BUBBLES (the one near the brush first; clear glass + pink / cyan / blue / violet film) 10 STARS (shape, size,
  position, darker richer colours, outline, glow) 11 COINS (esp. the big right foreground coin: tilt + relief; paw relief rebuilt in Blender) 12 GEMS
  (facets, orientation, size, sparkle) 13 pink EXTERIOR + gold structure around the tunnel (paw column, pipes, base foam) 14 tunnel interior during
  the APPROACH (check real Unity gameplay frames) 15 OVERALL LIGHTING / tonemapping / bloom / materials / depth (rich, soft, cinematic - not flat or
  hard). Correct tool per problem (shape / relief / silhouette -> Blender; colour / glow / material -> Unity); no flat images or mockups. Priority:
  brush, overall lighting, portal, tunnel, foam, water. After EVERY major reconstruction: approved | REAL Unity opening (same camera) + numbered arrows
  on every remaining mismatch + close-ups of the changed assets + improved / still wrong / worse, CHECKED BY AN INDEPENDENT READ-ONLY VISUAL INSPECTOR
  before it is kept; compare with the original AND the best protected version; never claim success from gameplay passes / scores / agent votes; a
  repeatedly failing approach -> name the blocker + change approach; no regressions; protected checkpoints; no Meshy / purchases; one agent per asset
  / scene. Short updates (a long technical explanation only when a real blocker needs his decision).
- OWNER 2026-12-04 ~06:25 (every lead session): send him the compact continue file Captures/handoff/BWK_CONTINUE_HERE_LATEST.md (recent chat +
  newest status + paste-in prompt; rebuilt every 5 min by the autosave via Tools/continue_here_file.py) IN THE CHAT every 5 minutes with
  SendUserFile, via a session CronCreate job "*/5 * * * *" (session-only: create it again in every new lead session after CronList; never two).
- OWNER 2026-12-04 ~06:10 (NEWEST, every account; BIG DIFFERENCES FIRST, NO CREDITS ON TINY CORRECTIONS; verbatim
  Captures/agents/_shared/OWNER_BRIEF_0610_big_differences_first.txt; keeps 05:46): once the running mascot correction finishes safely, PROTECT
  the best version and STOP adjusting minor mascot details unless something is substantially wrong. Next, in this order of visual size: REBUILD
  the large pink / turquoise / white washing BRUSH (thick, dense, fluffy like his); the huge golden PORTAL (warm lighting, glowing rim); the rich
  purple-blue TUNNEL with its bright glowing distant centre; FOAM balls -> soft white whipped clouds; then turquoise water, pink rails, glowing
  arrows, bubbles and OVERALL LIGHTING (soft, rich, colourful, magical). Blender rebuilds the artwork where necessary, Unity renders. NEVER a
  usage window on hat stripes / coin edges / buttons / small details while major objects still look different. After each MAJOR correction:
  approved | the actual updated Unity opening - a BIG noticeable whole-image improvement, not lists of small adjustments or scores. A major asset
  that cannot be recreated accurately -> explain the specific blocker, no repeated experiments. Opening ONLY until he personally authorizes more.
- OWNER 2026-12-04 ~05:46 (every account; OPENING = TWIN OF HIS PROOF SCREEN, BLENDER REBUILD PER ASSET; verbatim
  Captures/agents/_shared/OWNER_BRIEF_0546_opening_twin_blender_rebuild.txt, his sheet Captures/owner_uploads_1204/twin_0550/): the very beginning
  opening screen ONLY (no later part / other scene unless he says so); his approved image = the absolute authority - same composition, camera
  framing, object placement, mascot silhouette + fur, knitted hat + pom, brush texture + colours, portal rim + bulbs, violet tunnel glow + bright
  far core, foam, splash, rails, water + arrows, bubbles, machine / sign / buttons / towels / pipes, coins + gems. No broad technical work or
  general tuning only: a part that does not match is REBUILT / RESHAPED IN BLENDER and brought into Unity; Unity only places, lights, shades and
  renders the opening shot. After EVERY pass: approved | current Unity opening from the exact same camera + ONLY "improved / still wrong / worse".
  Never "finished" until it looks like a twin; if blocked, name the exact visual asset blocking progress and whether it must be rebuilt.
- OWNER 2026-12-03 ~22:45 (every account; MASCOT v2 KEPT, CORRECT THE REST; verbatim Captures/agents/_shared/OWNER_BRIEF_2245_mascot_corrections.txt):
  it332's v2 mascot is visually better than it299 (rounder body, pom placement) - PRESERVE it (PROTECTED_it332 / it333), but it is NOT final.
  Correct in the actual Unity artwork: pom properly round + fluffy; the tall ribbed purple knitted hat + thick white stripe; pink body size +
  dense soft plush fur; tail smaller + reshaped like his; the thick white branching water splash; arm + feet. Gameplay video: the mascot rides
  near the RIGHT edge of the slide -> make its positioning natural WITHOUT changing the approved opening camera (measured 12-03: the v2 parts
  sit 0.4-0.7 m right / 0.4-0.8 m behind the v5 position = an artefact of fitting along the oblique compare-camera ray). No other scenery
  redesign, no restart, no credits on unrelated work; keep protected versions safe; show approved | corrected Unity opening; keep only
  changes that visibly improve the match. Ultimate goal: the ENTIRE opening nearly identical to his approved original.
- OWNER 2026-12-03 ~17:05 (NEWEST, every account; VISUAL ONLY until HE approves; Captures/agents/_shared/OWNER_BRIEF_1705_visual_only.txt): work
  EXCLUSIVELY on the visible look of the approved opening (the approved image = the only target); no code / gameplay / tooling / research /
  route work; stop any nonvisual work at once (never mid-save). Progress = only what is visible in approved | Unity at the identical locked
  camera / crop / scale with numbered arrows + plain IMPROVED / STILL WRONG / WORSE after every visual pass; a change that is not visibly
  closer is reverted to the better protected version; a detail the tools cannot reach -> name the exact 3D artwork / replacement needed.
- OWNER 2026-12-03 ~17:00 (NEWEST, every account; PLAN APPROVED + STRICT STOPPING RULE; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1700_plan_approved_stopping_rule.txt; keeps 16:50 / 16:40 / 16:10): execute ASSET_PLAN_1655.md in order -
  pass D (it244 brush / bubbles / right foam / tunnel colour back, it265 gains kept) -> protected checkpoint -> A1 mascot (g03 + command-line
  Blender) -> A2 brush tuft roller (pink / cyan / white bands) -> A3 white foam clusters -> A4 thick gold portal + ~54 small bulbs + visible
  cobalt-violet tunnel light -> A5 thick branching white splash -> then every remaining visible detail (gem reflections, iridescent bubbles,
  glossy rails, paw coins, stars, machine + shirt icon, turquoise water, arrows, gold pipes, towels, ...). Real 3D reconstruction where the asset
  needs it (no approximate geometry / simple shader tweaks instead). LOCK + protect every area once it matches or is significantly closer
  (Captures/step1_1130/build/area_locks.json + check_locks.py). STOPPING RULE: if pass D and A1 do not give a clearly measurable AND visually
  convincing improvement -> STOP reconstruction passes and explain the technical blockers before spending more usage. No installs / purchases /
  Meshy credits without his authorization; never interrupt running work, overwrite PROTECTED_*, or touch later sections. Keep the continuation
  notes current so another account can resume from the newest protected checkpoint.
- OWNER 2026-12-03 ~16:50 (NEWEST, every account; UPDATE FORMAT + DIRECT ANSWER; verbatim Captures/agents/_shared/OWNER_BRIEF_1650_direct_answer_A_or_B.txt;
  keeps 16:40 + 16:10): goal = a near-copy of the approved opening proof screen (opening ONLY). EVERY meaningful update = (1) approved | current
  Unity side-by-side, (2) arrows / numbered callouts on what is still wrong, (3) a blunt list IMPROVED / STILL WRONG / WORSE, (4) the exact next
  fix pass. Check every area (mascot, brush, portal rim, inner tunnel, machine / sign / shirt / buttons, stars, foam, gems, rails, bubbles, coins,
  water + arrows) + towels, pipes, hardware, splashes, glow, highlights, depth - per area shape, size / proportions, placement, colour, material /
  texture, lighting / glow, highlights / reflections, composition. Never "good enough because it runs"; never keep a change that makes an area
  worse than a protected version; no summary without visual proof. Lead answer 16:55 (B -> A with custom assets): Captures/vr_s1/opening_8fix/
  ASSET_PLAN_1655.md = the agreed path (pass D -> mascot -> brush tuft roller -> foam clusters -> portal rim + bulbs / tunnel glow -> splash ->
  material batch -> final grade; each area LOCKED once it matches).
- OWNER 2026-12-03 ~16:40 (NEWEST, every account; CONTROLLED PATH TO COMPLETION; verbatim Captures/agents/_shared/OWNER_BRIEF_1640_controlled_path.txt;
  keeps 16:10): no more endless revision cycles. Pass D only in a FULL usage window (or a handed-off session on his other account), never two
  competing agents; Pass D = ONE focused regression-correction pass on protected it265 (restore the better it244 brush, bubbles, right-side foam,
  tunnel colouring; keep the real it265 gains; recover gem highlights + arrow glow; visible opening only) -> protected checkpoint -> real
  full-screen comparison. Then the g03 mascot with the WORKING command-line Blender workflow (never troubleshoot the GUI Blender connector),
  current mascot = fallback, tested from the approved opening camera. Then all 12 areas + every smaller detail vs the approved, shown with ARROWS
  (not numbers / gameplay reports). STOP adding tools, repeating research, unnecessary variations, changes that undo earlier gains. If major
  mismatches remain after this cycle: NO more small Unity tweaks - give him a concrete plan of the specific 3D models, textures, effects or
  professional artwork required (+ reusable existing assets). Money / credits only for visible progress. Opening only; never "finished" before the
  side-by-side justifies it. Ready scripts: Captures/handoff/workflows_c3f4/ (W1 pass D, W2 g03 mascot; README there).
- OWNER 2026-12-03 ~16:10 (NEWEST, every account; ENTIRE OPENING = 12 NUMBERED AREAS; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1610_entire_opening_12_items.txt, his sheet Captures/owner_uploads_1203/annotated_1610/; keeps 15:56 + 14:15
  + 13:38): the WHOLE approved opening image matters, NOT only the mascot - 1 mascot (body, hat, fur, foot, splash) 2 brush (fibre tufts, colour
  bands, gold hub) 3 portal (ring profile, bulbs) 4 inner tunnel (neon rings, cobalt / violet glow, depth) 5 machine (gold sign frame, shirt glow,
  buttons) 6 stars 7 foam (whipped white, not grey / rounded) 8 gems (facets, crystal highlights, positions) 9 pink rails (candy gloss, no pale
  striping) 10 bubbles (iridescence, rims, size, overlap) 11 paw coins (position, raised paw, gold shading) 12 water + arrows (flow reflections,
  saturation, arrow glow); plus towels, gold pipes, mounting hardware, splashes, foreground decorations. Per item check shape, proportions,
  position, colour, texture, material, highlights, lighting response. An item WORSE than a protected earlier version is never kept: identify
  the better asset / settings and preserve them. ORDER (15:56 + 16:10): finish the scenery stage -> save + PROTECT its verified checkpoint ->
  complete numbered approved-vs-Unity comparison -> g03 mascot rebuild with the command-line Blender workflow (v5 mascot = fallback, compare at
  the identical locked camera before replacing, O2 fur retuned) -> another FULL numbered opening comparison. Never interrupt the scenery
  specialist, no second heavy application, no unnecessary installs / reconnections; Meshy / Blender / Unity / procedural / shaders as best
  suited per object. Opening ONLY. Never call the opening finished because the mascot improved or Play Mode passed.
- OWNER 2026-12-03 ~14:15 (NEWEST, every account; MESHY MASCOT SERIES; verbatim Captures/agents/_shared/OWNER_BRIEF_1415_meshy_mascot_series.txt;
  14:05 Captures/agents/_shared/OWNER_1405_meshy_credits_ok.txt): use up to his whole Meshy GENERAL balance (~3,002) on a CONTROLLED, judged
  series for the opening mascot ONLY - meshy-7.1 Ultra 2k / 4k geometry + meshy-7 4K / 8K textures, T2.5 + N1 for clean playable topology,
  multi-image ONLY from genuine original-video views (never fictional angles as footage), separate editable body / hat / pom / limb parts,
  auto-split / remesh / retexture as useful; NO purchases, top-ups, upgrades or payment-method charges; Agent Credits only if verified usable
  (the API balance excludes them). Fix the structure (no invented face / extra limbs; rear-left view, round body + underside, small arm, tail
  puff, foot, ribbed knit hat with curved crown + thick cuff + pale stripe, large airy violet pom); fur = a Unity-compatible fur solution on the
  Meshy body (never smooth plastic, scale patterns, long strands or painted fur). Measure at the locked opening camera; never replace the mascot
  before it is visibly closer in the real Unity opening; optimized game mesh; save GLB / FBX / textures; show approved vs new from the identical
  opening camera + close-ups (body, hat, fur, pom, arm, tail, foot); save assets + checkpoint before going further. Mascot at the very beginning ONLY.
- OWNER 2026-12-03 ~13:38 (every account; STRICT OPENING RECONSTRUCTION + MESHY; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1338_meshy_strict_opening.txt, his sheets Captures/owner_uploads_1203/meshy_brief_1338/zip/ = NINE
  numbered details 1 machine / cyan shirt 2 brush 3 gold portal 4 stars / tunnel 5 mascot / hat / plush 6 splash 7 gems / coins 8 rails / water
  9 foam / bubbles + mascot sheet items 1 pom high + airy 2 curved taller crown (no slouchy cuff) 3 short soft individual fibres 4 arm stub not
  protruding 5 tail puff + jet 6 round bottom + small plain foot 7 thick white branching splash; keeps 12:00 + 12:43 + 10:00): opening screen
  ONLY; read-only review first (his "current Unity" = the it244 compare render, verified by pixel match); never overwrite it221 / it228 / it234 /
  later protected checkpoints, never revert to an older character because it is easier. MESHY (his Premier account): official remote MCP
  https://mcp.meshy.ai/mcp (user config "meshy", added 13:45) or the official CLI meshy-cli (OAuth sign-in done by the owner; never ask for an
  API key); confirm balance + library + which credits apply BEFORE spending; ONE controlled candidate first (object, model, credit cost, why it
  beats correcting the existing asset) with his OK; Meshy only where suitable (mascot base shape, maybe the machine housing) - NOT bubbles,
  water, neon, repeated bulbs, thousands of fibres (procedural / shaders there); inputs = isolated crops of the APPROVED original (never the
  whole screen, never the Unity render); GLB / FBX + textures + source crops in an organized folder separate from checkpoints; preview +
  compare before import; never replace the working mascot unless the candidate demonstrably improves the approved-camera comparison and keeps
  the movement. Measure silhouette / placement in px at the same scale; test colours through Unity light (never paste screen RGB). Final
  evidence: saved checkpoint, numbered-arrow SBS, close-ups mascot / brush / portal / machine / rails / foam / bubbles / gems / coins, real
  opening Play Mode clip, per numbered difference FIXED / PARTIALLY CORRECTED / UNCHANGED / WORSE, which asset came from Meshy, which was
  retained, which materials / shaders changed, what still prevents a closer match.
- OWNER 2026-12-03 ~12:00 (every account; OPENING SCREEN ONLY = 8 NUMBERED FIXES from his two annotated comparisons; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1200_opening_8_numbered_fixes.txt, images Captures/owner_uploads_1203/annotated_1200/; keeps 10:00):
  1 pink washing machine (rounded toy housing, polished gold trim, crisp bright cyan shirt outline in its dark display, yellow + blue buttons)
  2 roller (extremely dense soft radial fibres in distinct pink / cyan / white bands; decide geometry vs groom -> Unity fur cards vs material,
  no arbitrary variation) 3 gold portal (thick rounded glossy rim, modelled bevels + PBR gold, warm bulbs, tunnel depth with glowing rings;
  never bloom-only) 4 the visible neon stars (crisp outlines, saturated cyan + yellow, soft glow, his positions; add none) 5 purple gem
  (custom sharply faceted crystal mesh + glossy material, his facets / scale / orientation / placement; brighter != fixed) 6 glossy rounded
  candy-pink rails (cross-section, roughness, highlights; water + arrows stay readable) 7 foam = irregular overlapping soft clusters (not a row
  of spheres) + transparent iridescent bubbles at his positions / sizes 8 mascot (round plush ball, soft irregular fur, hat fit, light pom ON
  top, short furry arm, tail puff + jet, visible foot, organic branching splash; real mesh / fur / hat changes, say so if a technique cannot).
  Read-only assessment of the real compare-camera assets FIRST, smallest effective method per item, no competing speculative agents, protect
  it221 + it228 + a NEW working checkpoint, no camera / crop / scale change, opening Play Mode only. Report: approved | Unity SBS with NUMBERED
  ARROWS on the remaining mismatches + mascot close-up (body, fur, hat, pom, arm, tail, foot, splash) + improved / still wrong / worse +
  checkpoint path + real Play Mode opening clip. NEVER beyond the very beginning of the game until he says so.
  ADDITION ~12:43 (verbatim OWNER_BRIEF_1243_everything_must_match.txt; he re-sent the same approved screen): EVERY visible detail must match -
  the mascot exactly, the brush / roller colours + fibre texture + SIZE, coins / diamonds / bubbles at the SAME spots, the water, the tunnel;
  answer him plainly whether it looks identical (yes / no) and fix whatever causes each difference (assessment ASSESS_8.md top section).
- OWNER 2026-12-03 ~10:00 (every account; CRITICAL SCOPE CORRECTION = THE APPROVED OPENING SCREEN ONLY; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1000_opening_only_critical.txt; the re-sent original Captures/owner_uploads_1203/opening_only_1003/
  APPROVED_opening_owner_upload_1003.png = the same picture as Reference/approved_opening_screen_1536.png, sharper): work ONLY on what the approved
  opening image shows (mascot, splash, water + arrows, pink rails, gold portal + the VISIBLE tunnel entrance, roller, pink machinery + shirt icon,
  pipes, coins / gems / foam / bubbles IN that frame); NOT the route, deeper tunnel, distant ribs, later collectibles / jumps, finish, celebration,
  other scenes. it221 + it228 = protected working versions, NEVER the artistic authority; new separate checkpoint for the opening reconstruction.
  Gameplay results are NOT visual evidence; focused opening Play Mode test only (full route only if a change can materially affect the wider game).
  Order: 1 body silhouette (real geometry: large round plush ball, volume on the left, round underside above the water, body : hat relation, the approved
  size / position; no global stretch / scale) 2 pink plush fur (soft dense clumped fine fibres at the opening distance; if the shell shader /
  grooming cannot do it SAY SO and use a better asset / rendering approach; no parameter-only "progress") 3 hat + pom (knit ribs, stripe, curved
  crown, pom clearly ON TOP; never flatten / hide it for clearance - explain + safest fix instead) 4 arm / tail + jet / foot, no gaps / dark bits /
  spikes 5 branching curved splash + froth visible in real Play Mode 6 roller 7 portal + visible tunnel light 8 foam / bubbles / composition (6-8 only
  after the mascot is substantially corrected; no brightness / saturation pushes, no new decorations). Locked-camera side-by-side BEFORE editing,
  largest structural mismatch first, re-render the same camera, diagnose if no visible gain; one proven approach at a time; inspect source assets +
  confirm the fix can work BEFORE major edits; stop when a method clearly fails. Acceptance: original | Unity opening, close-ups body + fur and hat /
  pom / arm / tail / foot / splash, real Play Mode opening clip, improved / still-differs report, checkpoint path; judged ONLY by visible similarity.
- OWNER 2026-12-03 ~08:15 (every account; ONE FOCUSED MASCOT CORRECTION PASS on saved it221 BEFORE Batch 2; verbatim
  Captures/agents/_shared/OWNER_BRIEF_0815_focused_mascot_pass.txt; prepared workflow Captures/handoff/workflows_74fc/bwk-mascot-m1.js): his approved
  video + opening screenshots = sole authority, match HIS character (no reinterpretation). it221 = protected checkpoint, changes in a separate working
  copy, gameplay never damaged. Order: 1 arm join gap -> short furry naturally connected stub; 2 body larger, rounder, fuller toward the left, rounded
  underside visible above the water; 3 hat toward the upper-left of the body (his size, shape, white stripe, tilt) + lighter airier pom; 4 softer fur
  with irregular clumps (no stiff vertical streaks); 5 readable furry tail puff + small water jet, small visible foot; 6 splash = soft branching white
  froth from the EXISTING effects (no dots, no transparent sheets); 7 the 2 mm tunnel clearance at ~40-80 m: only the geometry clearance needed,
  colliders + route kept. NOT: Batch 2, whole-scene rebuild, mascot redesign, speculative variants, opening-camera change, roller experiments (b9
  stays, b11 reference only). Proof: approved | Unity at the same framing + scale; close-ups arm join / tail / foot / fur / pom; opening + full route
  (collectibles, jumps, camera, finish, clearance); short real Play Mode video; remaining differences stated, never called finished early. Then Batch 2.
- OWNER 2026-12-03 ~06:05 (every account; FOUR CRITICAL VISUAL REFERENCES = strict 3D production references; verbatim
  Captures/agents/_shared/OWNER_BRIEF_0605_four_critical_reference_pack.txt + his CLAUDIA_READ_FIRST (copy OWNER_0605_CLAUDIA_READ_FIRST_four_critical.md),
  package Captures/owner_uploads_1203/four_critical_0605/ (slide-1..4 = approved crop | Unity it201 crop + checklists, crops/*_APPROVED / *_UNITY_it201.png);
  keeps 22:53 + 21:40 + 20:57 + 18:09): four areas, each with a DECISION RECORD (GameObject / source file; observed mismatch; confirmed cause; minimum edit;
  Blender or Unity; checkpoint; real render proof; gameplay clearance; ACCEPT / STILL DIFFERENT / BLOCKED): 1 MASCOT = the WHOLE character, MOST IMPORTANT
  the overall BODY SHAPE + FUR, not only the hat (round plush orb leaning left, visible body size below the hat, longer soft directional fur instead of
  velvet, knitted hat that wraps the head without dominating, airy round pom attached on top, tail puff, tiny feet, small furry arm, swimming pose, airy
  broken splash - no opaque / glass sheets; no whole-character scaling to solve clearance) + 2 ROLLER (correct the EXISTING Blender fibre geometry: soft
  feathery tapered tufts, pastel pink / pale cyan / creamy white bands, rounded full cylinder, gold mechanism + spin + mascot clearance kept) = ONE coupled
  integration gate (hat / pom vs roller); then 3 GOLD DOOR + TUNNEL (thick rounded warm gold rim, bright warm bulbs, violet -> cobalt drum, dark vents,
  glowing stars, receding gold rings, small intense far white core; real meshes / lights, never a flat backdrop; route + it186+ extension intact) and 4
  FOREGROUND (turquoise water with fine directional shimmer - no white web in MOTION, luminous aqua chevrons, glossy hot-pink rails without the pale /
  yellow strip, organic soft white foam (not grey spheres), pearly bubbles (not huge glass balls), broken frothy splash, faceted violet gems, embossed paw
  coins last). Inspect mesh / Blender source / material / shader / light / animation first; smallest effective correction to the real editable 3D; no
  flat images, no needless rebuilds, never duplicate an active specialist (mark OWNED). One Unity integrator + at most one isolated Blender builder;
  small versioned checkpoints; a failed focused iteration = keep the isolated work, report cause + next action (no 7 more variants). After EACH batch:
  approved reference | newest saved Unity | matched side-by-side + 50 % overlay | the reference crops as checklists | second 3D angle | real opening
  Play Mode video | standard + full-route tests; per area APPROVED TARGET / LATEST SAVED UNITY / CORRECTED / STILL DIFFERS / ASSET PATHS / GAMEPLAY TEST /
  STATUS; a Blender preview = PREVIEW ONLY until integrated in Unity. MATCHED only with visual evidence; HE approves; credits efficiently; goal = a
  completed opening screen, not endless experimental versions. ADDENDUM ~06:52 (verbatim at the end of the same brief file): finish Batch 1 without
  more experiments; judge the mascot as the WHOLE character (SAME character as his screen? body + hat + fur + arm + tail + feet + pose together), not by
  single-part gains; remaining: rounder tilted body with more fur below the hat, furry arm stub, tail at his position, visible feet, soft fluffy (not
  combed) fur, branching frothy splash; roller = ONE real Unity A/B b9 vs b11, keep the closer; opening + full-route tests; ONE saved side-by-side.
- OWNER 2026-12-02 ~22:53 (every account; OPENING-SCREEN VISUAL ACCEPTANCE GATE; verbatim
  Captures/agents/_shared/OWNER_BRIEF_2253_opening_screen_gate.txt; keeps 21:40 + 20:57 + 18:09): his approved original opening screen (re-sent 22:45,
  = Reference/approved_opening_screen_1536.png) stays one of the HIGHEST priorities and is a SEPARATE mandatory quality gate - a passing full-route
  gameplay test never means the opening is matched; he wants BOTH (complete playable game AND an opening that genuinely looks like his original, the
  WHOLE screen, not just the same objects). After the running work safely finishes (never interrupt / duplicate / overwrite it): a dedicated
  OPENING-SCREEN MATCH PASS on the latest verified checkpoint - match comparison camera / FOV / framing / mascot pose FIRST (full-res original, never
  stretched crops), find the exact meshes / materials / textures / shaders / light / animation causing each visible difference, correct the largest
  PROVEN mismatches with the existing 3D assets, new editable 3D only where the audit proves it. Mascot: apparent size, fur length, round tilted body,
  hat-to-body ratio, fluffy pom, small arm, tail puff, feet, splashing posture. Roller: pastel colours AND soft feathery fibres, rounded full shape, band
  proportions, placement (never approve right colours on a stiff brush). Doorway: sculpted polished gold rim, warm bulbs, deep violet / cobalt tunnel,
  receding glowing gold rings. Water / rails: turquoise flowing highlights, soft luminous aqua arrows, deep glossy hot-pink + violet. Environment:
  rounded pink cabinet, glowing shirt icon, towels, cyan arch, connected gold machinery, soft white foam, pearly bubbles. Light: calibrated softness,
  plush fibres, glossy reflections, pastel vibrancy, depth (never just brighter). Proof each pass: 1 his original unchanged | 2 latest Unity opening at
  matched framing | 3 aligned 50 % overlay | 4 close-ups mascot / roller / doorway / water / rails / foam | 5 real opening gameplay recording in motion |
  6 list of what matches + what still differs. Meaningful visual matching, no speculative experiments.
- OWNER 2026-12-02 ~21:40 (every account; MASTER VISUAL VERIFICATION + CORRECTION CHECKLIST it182; verbatim
  Captures/agents/_shared/OWNER_BRIEF_2140_master_visual_checklist.txt = THE quality-control list until he approves; keeps 20:57 + 18:09): finish the
  read-only audit first, confirm exclusive Unity ownership, then fix. Three separate judgments per object: VISUAL MATCH / FUNCTIONAL SAFETY / MOBILE
  PERFORMANCE. FIRST technical priority = the FULL GAMEPLAY ROUTE (video leaves finished scenery ~85 m, water ends ~94 m, white-pink washout): find the
  INTENDED endpoint from scene + design docs, inspect water / rail ends / every tunnel segment past 85 m / materials / far clip, decide endpoint vs gap
  vs unfinished extension, fix that specific issue (no invented extra gameplay), full-length test + real video with no unfinished scenery. Then tunnel
  depth (no bloom / saturation pushes), roller fibres (soft, varied, rounded tips; modify existing geometry), water GRID (find the exact pass / texture /
  UV; judge in MOVING gameplay), arrows, rails, mascot proportions (no whole-character scaling / random fur noise), splash, foam, bubbles, coins / gems,
  machinery only where proven, light. Per object report = OBJECT / REFERENCE / CURRENT PROBLEM / ROOT CAUSE (else NOT VERIFIED) / CORRECTIVE ACTION /
  RESULT (before + after real Unity) / STATUS / GAMEPLAY / REMAINING GAP; label every test result by its length + route + checkpoint (never mix the
  short 13-coin segment with the long 32-coin video). Never call the opening finished before his FINAL ACCEPTANCE list incl. his own approval.
- OWNER 2026-12-02 ~20:57 (every account; FULL APPROVED-OPENING RECONSTRUCTION + REAL 3D ARTWORK; verbatim
  Captures/agents/_shared/OWNER_BRIEF_2057_full_approved_reconstruction_assets.txt; keeps the 18:09 batch order + proof rules below): his ORIGINAL
  approved screen is the constant reference for EVERYTHING (same colours, textures, shapes, proportions, light - never "prettier than the last Unity").
  CREATE or improve the real editable 3D artwork wherever the comparison proves it is needed: ROLLER pastel pink / powder-cyan / THICK soft white bands,
  rounded fluffy silhouette, dense soft tips (texture + silhouette, not only colour), safe clearance above the pom without shrinking the mascot;
  TUNNEL magenta-violet + darker cobalt + black vents + yellow / cyan stars + warm gold rings shrinking into a concentrated white far glow (less pale
  lilac, deeper blue, keep the door clearance); WATER bright turquoise, fine sparkle, flowing highlights, no white web, aqua arrows integrated, one
  continuous flow between the rails into the door; RAILS glossy hot pink with lavender / violet highlights + only occasional warm gold; MASCOT round
  tilted plush body, longer soft directional fur (not velvet), tail puff, tiny feet, furry arm, rounded hat + diagonal pale stripe, airy pom, apparent
  size; SPLASH broken airy translucent strands + droplets + froth (no solid chunks / glass ribbons), mobile-safe; FOAM bright white soft mounds with
  lavender shading (not shiny balls; lower right + the oversized lower-left bubbles); BUBBLES pearly pink / lavender / cyan / rainbow; then cabinet,
  gold-bordered cyan shirt display, buttons, towels, thick glowing cyan arch, violet machinery, gold pipes + railing, right casing + paw emblem,
  faceted violet gems, polished coins with clean raised paws; LIGHT soft cinematic, gentle reflections, glow, soft shadows, depth (no blind colour
  copying into shaders). Inspect existing assets first (no duplicates / needless rebuilds). Per major object: approved crop | Unity crop | exact
  difference | causing mesh / material | needed change; a new / revised asset = versioned editable Blender model + materials + preview from the
  matching camera, then shown integrated in Unity; proof only from the real game (no AI pictures). Match the comparison camera (framing, FOV, mascot
  position, angle) BEFORE changing proportions; full-resolution aligned crops, never stretched. Preserve every checkpoint / model / shader / script;
  a failed gameplay test keeps the useful isolated asset changes -> diagnose + repair, never restart. Per batch: original | newest saved Unity |
  aligned side-by-side | 50 % overlay | close-ups | second camera | genuine Play Mode video (opening, roller, door, tunnel) + mascot / jump clearance,
  pickups, camera, landings; MATCHED / IMPROVED BUT STILL DIFFERENT / NOT VERIFIED / BLOCKED with the exact remaining differences.
- OWNER 2026-12-02 ~18:09 (every account; STRICT SOURCE-LOCKED RECOVERY ORDER, supersedes the 17:59 batch order; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1810_strict_source_locked_recovery.txt + package Captures/owner_uploads_1202/strict_recovery_it142/
  (READ_FIRST + 10 images; their Unity crops were cut from the lead's 1200-px composite ~100 px too high and stretched to 2.11:1 = colours valid,
  shapes / positions must be judged on the native 1536x864 matched-camera frames)): reconstruct HIS ORIGINAL screen, not a nicer Unity screen.
  ROLLER = MANDATORY (soft pastel pink / creamy white / pale cyan, dense soft rounded fibres, band pattern / thickness / length / outline as
  approved; existing model first, rebuild only parts that cannot reach it; gold mechanism, animation, clearance kept). After the running
  mascot / splash work: BATCH A door + tunnel depth + gold rings + lighting (real geometry / material layering, never bloom-only; hat clearance
  in jumps) -> BATCH B roller + turquoise water + glowing arrows + glossy pink rails (no continuous yellow strip) -> BATCH C foam + bubbles +
  reflections + machinery (no unnecessary rebuilds) -> BATCH D coins, gems, towels, details. One Unity editor of the live scene + at most one
  isolated Blender / material specialist; before changing an object record GameObject + mesh, Blender source, material + shader, mismatch, fix
  type, mobile safety, owner, verification. Each batch: unchanged original | latest saved Unity | side-by-side | 50 % overlay | close-up | second
  3D angle | change list | still-not-matching list | gameplay verification | checkpoint only after tests pass; a REAL 10-15 s Play Mode video
  (opening with roller + door, water path, tunnel) + stills from it; status per item MATCHED / IMPROVED BUT STILL DIFFERENT / NOT VERIFIED /
  BLOCKED; never a similarity % or an 8.5 claim; no future Google Flow concepts; mobile frame time = BLOCKED until Android build + device exist.
- OWNER 2026-12-02 ~17:59 (every account; ROLLER BACK ON THE LIST + WHOLE-SCREEN PRIORITY ORDER; verbatim
  Captures/agents/_shared/OWNER_BRIEF_1800_roller_back_priority_order.txt): let the running mascot / splash merge finish (never interrupt it), then
  batches in this order: 1 golden doorway + deep violet-blue tunnel with glowing gold rings -> 2 turquoise water, glowing arrows, the most obvious
  rail differences -> 3 white foam + iridescent bubbles -> 4 roller colours + softness -> 5 coins, gems, remaining machinery. ROLLER (lifts the
  15:15 "no more roller work" for appearance only, NO rebuild): strong red-pink fibres -> the original's soft pastel pink, bright blue -> pale
  turquoise / cyan, soft white stripes, fuller / fluffier / less pointed fibres on the EXISTING model, keep its geometry, gold mount and gameplay
  clearance; colours / texture measured on his approved screenshot only (no other reference). It may be PREPARED in Blender alongside, but only
  ONE helper integrates into the live Unity scene. Few specialists, no wasted credits. Every batch: verified saved checkpoint + Play Mode + his
  original beside the new Unity result. Goal = the WHOLE opening screen, not one small item while big scenery still differs.
- OWNER 2026-12-02 ~17:25 (every account; MATCH THE ORIGINAL MASCOT; verbatim Captures/agents/_shared/OWNER_BRIEF_1725_match_original_mascot.txt):
  let running work finish, then match his ORIGINAL approved mascot - not just better than it132: 1 pom-pom = full round fluffy plush ball sitting
  naturally ABOVE the hat (not squashed); 2 hat = no bell flare: rounded crown, ribbing, folded brim, diagonal pale-lavender stripe (overall shape first);
  3 body = round, soft, furry, naturally tilted in the water (proportions, swimming angle, arm, tail, little feet, waterline; keep animation + controls);
  4 splashes = natural flowing water sprays wrapping around him (real meshes / particles / materials, mobile-safe); THEN 5 golden tunnel interior
  (deeper violet / cobalt, layered lit rings) + turquoise water. Proof each time: unchanged original mascot | Unity mascot at the matching camera |
  side-by-side hat / pom / fur / splash | full portrait gameplay screenshot | Play Mode video (swim, jump, collisions, collectibles, camera) | exact
  remaining differences. Never call the mascot finished because it beats it132; preserve all saved work.
- OWNER 2026-12-02 ~15:15 (every account; ONLY THE 10 FIXES, BIGGEST FIRST; verbatim + targets Captures/agents/_shared/OWNER_BRIEF_1515_ten_fixes_only.txt): work ONLY on these, in this
  order: 1 water (wavy sideways light streaks + deep blue troughs, keep the 5 arrows) -> 2 foam piles (glossy white puffs, left bank behind the rail, bottom-left pile, bottom-right piles) -> 3 mascot (lighter soft fur, round body, round dome hat without flare, bigger higher pom-pom, big white splash) -> 4 tunnel (gloss + sparkles, bright white far light, wider warm gold rings) -> 5 gold door (broad warm peach-gold band + big warm bulbs, keep clearance) -> 6 bubbles (pearly pink-violet, white rims, no doubles, add the small ones) -> 7 back wall + cyan arch (soft glowing haze, thicker brighter arch) -> 8 rails (thin white shine streaks, hue 327, warm band near the door) -> 9 cabinet + towels (gloss, ribbed terry) -> 10 coin + gem (flat raised paw coin, faceted gem, NEW files).
  Nothing else until they are done (the running roller b7 integration finishes, then no more roller work). One Unity driver / one agent at a time;
  after each pass original | Unity + overlay + second 3D angle + Play Mode + PASS / NEEDS WORK per item; never claim a score.
- OWNER 2026-12-02 13:33 (NEWEST, every account; COMPLETE APPROVED 3D ARTWORK REQUIREMENTS + 35-ITEM ASSET REGISTER; verbatim order Captures/agents/_shared/
  OWNER_BRIEF_1333_approved_3d_artwork_35_assets.txt, package Captures/owner_uploads_1202/approved_3d_artwork_1333/zip/): same target as 13:14 (approved original only);
  use the 35-item register as the modelling checklist; first deliverable = the 35-asset reality audit (ASSET_AUDIT_35.csv: status + real Unity objects / files); no new
  meshes unless the existing ones cannot reach the reference; finish active work before any additional builder; one agent edits the live Unity scene at a time;
  palette swatches are screen colours, not PBR base colours; group-level checkpoints with rollback + proofs incl. second 3D angle and Play Mode jumps.
- OWNER 2026-12-02 13:14 (every account; STRICT VISUAL MATCH ORDER; verbatim Captures/agents/_shared/OWNER_BRIEF_1314_strict_visual_match_order.txt,
  package Captures/owner_uploads_1202/strict_redo_1330/): he does NOT want credits wasted (no duplicate work, no tiny polish while big areas differ). Target = his
  ORIGINAL approved screen only (image 1); image 2 = Unity it116 = to be corrected. Order: P0 door / jump safety verified, P1 gold doorway + violet / cobalt
  drum (real geometry, shells, rings, materials, lighting - not just saturation / bloom), P2 water + arrows + both pink rails as ONE continuous waterway, P3
  fluffy roller, P4 cabinet + cyan arch + gold railing + right paw machine, P5 mascot / foam / bubbles / coins / gems / light. Audit existing assets first
  (correct / geometry / material / new), never rebuild good ones. After each meaningful pass: his 10 proofs; never claim 8.5/10 without his approval.
- OWNER 2026-12-02 ~11:31 (every account; STRICT it111 SOURCE-LOCKED RECONSTRUCTION ORDER; verbatim plan
  Captures/agents/_shared/OWNER_BRIEF_1131_strict_it111_reference_locked.txt, full package (6-page PPTX, ZIP, boards)
  Captures/owner_uploads_1202/strict_it111_1131/): his ORIGINAL approved screen is the ONLY artistic authority - match its shapes,
  proportions, colours, materials, fibre density, machinery, waterway, light and composition; no own interpretation, no invented "after"
  render. Do not interrupt / duplicate the active door-clearance work; P0 door: if clearance can be solved by invisible collision /
  gameplay geometry instead of visibly reshaping the top, prefer that when safe and gameplay-correct (never shrink the mascot / hat).
  Then: P1 tunnel (violet/cobalt walls + dark elongated slots, multiple luminous gold bulb rings with thin magenta edges shrinking in
  perspective, thin yellow + cyan OUTLINE stars, small brilliant far light), P2 water / chevrons / both rails as ONE route (fine varied
  caustics, not white web lines; no dark / pale strip on the right rail), P3 roller (clean pink-cyan-white bands, soft coherent fibre
  volume, not shredded hair; no extra pass on single bristles), P4 cyan arch + back wall, P5 right paw machine, P6 rounded console,
  P7 foam / bubbles / coins / gems, P8 mascot / splash, P9 light. Each pass: 10 fixed regions, CURRENT -> TARGET -> REUSED ASSET ->
  MINIMUM CHANGE -> VERIFIED DIFFERENCE -> PLAY TEST, the 3 largest first. Proof = his 10-point list (checkpoint id + changed files,
  original | Unity with mascot, scenery-only pair, REGISTERED 50 % overlay, close-ups, second 3D angle, Play Mode through the portal,
  max-jump / landing / camera / collisions / coin-gem counts / 0 errors, PASS / NEEDS WORK table for the 10 regions); never claim 8.5/10.
- OWNER 2026-12-02 ~10:00 (every account; GOOGLE FLOW FUTURE WORLD = PLANNING ONLY; verbatim Captures/agents/_shared/
  OWNER_BRIEF_1000_googleflow_future_world.txt + _STANDING.md, pack Captures/owner_uploads_1202/googleflow_future_1000/, plan
  Captures/handoff/FUTURE_WORLD_GOOGLEFLOW_PLAN_1202.md): the owner makes the intro cinematic (girl throws the mascot into the washer,
  spin, release toward a turquoise slide) in GOOGLE FLOW. Do NOT build the girl, throw, spin drum, release chute, left spiral slide,
  facade / logo, extra level or a new camera in Unity, and assign no specialists to them; never stop the approved-opening work for it.
  The wide image is a FUTURE CONCEPT only - never change the entrance composition to resemble it; the approved opening WITH mascot
  stays the authority. Junctions J01-J05 are UNVERIFIED (no invented coordinates); the Flow -> Unity cut is planned later against the
  FINAL Flow clip (gates M01-M07). Only keep the planning note current.
- OWNER 2026-12-02 ~07:30 (every account; STANDING ACCEPTANCE CHECKLIST, verbatim Captures/agents/_shared/OWNER_BRIEF_0730_strict_visual_3d_asset_checklist.md,
  tracker OWNER_0730_REAL_3D_ASSET_TRACKER.csv, boards + sources Captures/owner_uploads_1202/strict_it101_0730/zip/): the approved original WITH mascot is the
  final art authority; same recognizable entrance as real editable 3D, not an alternative world. Order: verify state (DONE / RUNNING / QUEUED /
  UNVERIFIED) -> finish it102 + evidence -> inspect + integrate DOOR v3 (double gold rim, 3-4 violet/cobalt layers, magenta lips, slots; grow rims
  OUTWARD, verify jump clearance incl. the orange star ~9.5 cm inside the keep-out) -> ROLLER v3 (horizontal cylinder, tuft bands, lavender collar,
  gold hub + arm) -> waterway + both pink rails as ONE continuous path through the door, aqua arrows integrated (not floating) -> thick cyan arch,
  rounded pink console + towels, right housing -> foam / bubbles / coins / gems / light. Each pass: the THREE largest locked-camera gaps; revert
  a fix that does not improve the comparison. Proof per checkpoint: id + changed paths + prior save intact, original unchanged, Unity scenery-only
  + with mascot, side-by-side + registered 50 % overlay (camera / FOV / aspect stated), second angle, real Play Mode video (honest pass / fail,
  error count, jump clearance), short diff; histograms / overlays are tools, never an 8.5/10 claim.
- OWNER 2026-12-02 ~07:20 (every account): after EVERY finished task / pass, automatically post a copy-paste summary for ChatGPT
  (a ```text block: goal, done + measured numbers, running now, still different, next) and send the key images (evidence sheet
  approved vs Unity + overlay, the relevant crops / builder sheets) with SendUserFile - without being asked, and never stop running
  tasks, Unity / Blender jobs or specialists for it.
- OWNER 2026-12-02 ~05:51 (NEWEST, every account; verbatim Captures/agents/_shared/OWNER_BRIEF_0551_whole_opening_world.txt): after it99
  (keep the drum v3 tunnel + working gameplay) make the whole opening ONE rich washing-machine world, in this order: back-wall machinery
  (deep violet layers, big glowing cyan arch, polished-gold railing, curved pipes, machine structures) -> thicker dimensional gold door +
  layered violet/cobalt tunnel depth (keep the it99 perforation / colour) -> waterway sweep + continuous glossy pink rails + long light
  streaks + cyan arrows through the door -> roller orientation / proportions / dense pink fibres / gold support -> soft irregular foam +
  connecting light / reflections. No tiny polish while the background differs; continue from it99 or a newer verified checkpoint; proof =
  Unity screenshot beside his approved screen + aligned overlay + real gameplay view + second 3D angle; never call the match complete early.
  Continue text after the 12-02 06:47 stop: Captures/handoff/BWK_CONTINUE_PROMPT_it100_1202.txt (copy in Downloads).
- OWNER 2026-12-01 ~21:50 (every account; verbatim prompt Captures/agents/_shared/OWNER_BRIEF_2150_strict_visual_match_it86.md,
  ZIP Captures/owner_uploads_1201/strict_it86_2150/): STRICT VISUAL MATCH of the opening (first 3 s). Each significant pass: locked
  1536x864 compare camera, Unity SCENERY-ONLY render (mascot hidden for comparison only) beside his scenery-only frame + aligned 50 %
  overlay, the 3 largest structural gaps fixed in real 3D; show original | scenery-only Unity | side-by-side | overlay | Unity with mascot
  | Play Mode clip | second 3D angle + what changed / still differs. Pass 1 = door + violet/cobalt slotted drum proportions, ONE continuous
  waterway + both pink rails + flush chevrons on one path, roller as a long pink/white/cyan cylinder with a connected gold arm + hub;
  Pass 2 = materials / moving water / light; Pass 3 = foam, fibres, bubbles, coins, gems. Original WITH mascot = final authority.
- OWNER 2026-11-30 ~23:35 (NEWEST, every account): NEVER ask the owner for a score or whether it is 8/10. Compare his approved frame with the Unity render yourself, list the biggest gaps, fix them and keep going until it honestly reaches at least 8/10; then show the evidence (original | Unity | 50 % overlay, Play Mode recording, second 3D view) without a score question. Never interrupt running agents / tasks. Ready-to-paste continuation: Captures/handoff/BWK_CONTINUE_PROMPT_OPENING_it41.md (copy in Downloads; it32 and older superseded 12-01 09:10).
- OWNER 2026-11-30 ~18:50 - CONTROLLING NOV 30 VISUAL DECISION = OLD-SCENE LOCKOUT (NEWEST; verbatim private CLAUDIA_SEND_THIS_FIRST.txt in
  Captures/owner_reset_1130/pack/; backup of this file before the change: Captures/handoff/backups/CLAUDE_md_before_lockout_1130.md). For
  VISUALS it supersedes every "transform / reuse / preserve the EXISTING scene / no rebuild / reuse working geometry / keep the Splat2Mesh
  machinery" wording below (marked [VISUALS superseded ...] on the 11-30 15:20, 11-29 17:54, 11-29 10:05 and 11-27 23:33 bullets).
  - "Preserve / reuse" applies ONLY to working GAMEPLAY (runner, mascot rig + animations, collisions, lane changes, jump / swim, camera
    rig, coins / gems, HUD) and to successful assets that pass a direct crop comparison against the video. Rejecting the scenery never
    authorizes deleting the game.
  - REJECTED as a visual source (read-only technical references + backups only, never a template): Scenes/Private/S2v1_Test_bezi01.unity
    and its copies, and the 11-26/27 auto-built environment (Hall_00, Slide_00, Tunnel_00, MouthWall, the old corridor).
  - New visual work goes ONLY in Scenes/Private/BWK_VideoRebuild_S1.unity: created from an EMPTY scene plus an explicit gameplay
    allow-list (never a copy of bezi01 or of Level01_RainbowRush environment roots), checked by a deny-list guard
    (Assets/BubbleWashKingdom/Scripts/Editor/VideoRebuildGuard.cs, added with the new scene) that blocks saving while inherited scenery or
    MuralFaceCamera / video-mural objects are present. If the check fails: STOP, no cosmetic pass.
  - Never run the old visual installers for it: Captures/claudia_1130/cl2_entrance.cs, cl3_curve.cs, cl4_pass1.cs,
    Captures/full_video_v1/fv1_*.cs, SceneBuilder.BuildAllBatch, S2ArtPass. If one is called indirectly, STOP and report the caller.
  - The original 15 s video (4K master Reference/video4k/Bubble_Wash_Kingdom_4K.mp4 + its frames) defines art, shapes, placement,
    proportion, materials, water and lighting. ChatGPT Build 01 primitives are not replacement art; camera-facing pictures, video walls
    and splats are not final geometry.
  - Gates (no self-approved scores): A = original vs new scene side by side + 50 % overlay at 0 / 1 / 3 s (door centre / diameter <= 5 %,
    slide + rail edges <= 5 % at 60 / 75 / 90 % image height, roller / console boxes <= 8 %, vanishing point <= 3 %; anything not
    measurable = unverified); B = SEPARATE art-quality gate (full-frame detail, real plush / knit, dimensional water + splashes, soft foam,
    warm gold reflections, deep blue-violet tunnel, atmosphere, density; basic shapes with matched outlines FAIL); C = grey untextured
    scene + a three-quarter view as 3D proof, report any visual tricks; D = only after a visual pass, real gameplay with the unchanged
    portrait camera, collisions + collectibles, Android unverified until tested on a device; E = the owner decides - never claim a match
    because objects exist or coins were collected.
  - Never overwrite Level01_RainbowRush.unity or bezi01; no spending, trials or subscriptions without an itemised quote and his yes.
  - Fact 2026-11-30: the Codex app was uninstalled ~16:20 at the owner's request; Unity work for this rebuild goes through the Claudia
    session (15:20 rule), so the 06:15 "Codex drives Unity" bullet is history.
- OWNER 2026-11-30 ~17:55 (refines 17:40): "NO FLAT IMAGE SUBSTITUTES FOR 3D MACHINERY" - the camera-facing console picture is
  NOT an acceptable finished asset; scenery / machinery must be genuine editable 3D (reuse existing models first). A video-image panel
  may only appear as a clearly labelled TEMPORARY stand-in, never claimed finished. Visual match to the whole approved 4K recording stays
  the goal ("a real 3D game that increasingly resembles that original - not beautiful images pasted over incomplete geometry").
  Gameplay camera unchanged without his approval; protected copies only; proof = reference | Unity, 5-10 s gameplay clip, a second
  viewpoint showing the 3D, improved + still-not-matching lists. (17:40 note kept for history: video crops are allowed only as private
  reference / temporary stand-ins, files in gitignored folders.)
- [VISUALS superseded by the 11-30 18:50 lockout rule above; gameplay / recovery parts still apply] OWNER 2026-11-30 ~15:20 (verbatim private Captures/agents/_shared/OWNER_BRIEF_1520_claudia_mandatory_reconstruction.txt; package
  Reference/claudia_strict_1130/): MANDATORY VISUAL RECONSTRUCTION brief (to Claudia; the same pack also goes to Codex + Antigravity): match
  the WHOLE approved video scene by scene inside the EXISTING playable game - arrows 01-28 + groups 01A-01E / 02-12, asset crops A01-A10,
  GATES 0-5; reuse working geometry, real editable 3D only, portrait rear-follow camera kept (front / angled frames = mascot references
  only), gameplay + Android compatibility kept. ONE development agent edits the project at a time: queue while another works, checkpoint +
  handoff when switching. Claudia's tasks need Unity, so Claudia drives Unity at the next safe checkpoint (after Antigravity's 15:00 bezi01
  pass has closed Unity; the 06:15 "Codex drives Unity" assignment yields for that turn). Proof = same-aspect original-vs-Unity PNG pairs +
  the real mobile gameplay view + a continuous Play Mode MP4 < 20,000,000 bytes + PASS / FAIL / UNKNOWN per numbered item; never PASS from a
  self-score; measure on a real device before claiming Android readiness. Owner ~15:15 also asked for a blunt yes / no on 8.5-9 "twins"
  across the whole video without hiring.
- OWNER 2026-11-30 ~06:20 (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_0620_six_screens_visual_only.txt): the six approved
  target screens Captures/agents/_shared/owner_screens_1130/screen_1..6.jpg (= video 14.00 / 7.50 / 3.00 / 4.00 / 1.50 / 0.00 s) - the game must
  look "pretty much identical", >= 8.5/10, VISUAL POLISH over technical concerns. Priority: (1) the pink character as in screen_2 (fur, face,
  knit beanie with a yellow star patch, pom-pom), (2) neon stars, (3) water, (4) socks / rainbow porthole, (5) the machine on the left, (6) the
  glass tubes in the corner, (7) the purple machine, (8) water + white foam, (9) the glossy pink rails. Codex integrates in Unity; Claude
  builds polished assets outside Unity (Captures/assets_1130/).
- OWNER 2026-11-30 ~06:40 (NEWEST): "save everything ... for Codex, Claudia, my other Claude account that has credits, and Google Antigravity (and
  maybe ChatGPT) ... every 5 minutes ... download in the chat". DONE: Tools/agent_handoffs.py, called by Tools/recovery_checkpoint.py in every
  5-minute autosave cycle, writes Captures/handoff/agents/HANDOFF_FOR_{CODEX,CLAUDE_NEXT_ACCOUNT,ANTIGRAVITY,CHATGPT}.md + ALL_AGENTS_HANDOFF.md,
  mirrored to C:/Users/josia/Downloads/BWK_Handoffs/ and Downloads/BWK_ALL_AGENTS_HANDOFF.md. Keep it running; never stop specialists for it.
- OWNER 2026-11-30 ~06:15 (NEWEST, answer to "Which agent should drive the Unity project?"): "Codex drives Unity". Claude does NOT open the
  Unity Editor, run batchmode / script.eval / renders / Play Mode or edit Unity scenes / assets while this stands - Codex (OpenAI agent, its scene
  Scenes/Private/BubbleWash_PortraitReview.unity) owns Unity. Claude may help outside Unity only when the owner asks (never a heavy Blender job
  while a Codex Unity job runs). Handoff for Codex: Captures/handoff/FOR_CODEX_FROM_CLAUDE_1130.md (copy Downloads/FOR_CODEX_FROM_CLAUDE.md).
- OWNER 2026-11-29 ~21:15 + 21:28 (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_2115_dcc_mcp_bridge_uberwater.txt): the approved
  screen is the 10/10 target (8 is NOT completion); his "original approved screen" = the 3.00 s rear tunnel frame (Reference/frames4k_720/
  f_03.00s.png, pixel-identical to his 21:28 upload) - judge every change on it too. Tools: DCC MCP Blender (MIT, PRIMARY; installed 0.2.30 as
  a Blender 5.3 extension, headless bootstrap + client Tools/dcc_mcp.py) for mesh repair / UV / bake / render; Uber Stylized Water (MIT, Unity 6
  URP shader in Assets/Shaders/Uber Stylized Water/) for water / foam / refraction; Agent Bridge for Unity SKIPPED (duplicates the Unity CLI +
  Pipeline; needs .NET 10 SDK ~1 GB). Fix fragmented geometry / UV bleeding / washed-out colour / proportions / water / metal / tunnel / mascot;
  genuine editable textured 3D, animated mascot, gameplay + Android preserved; S1 then S2; previews + Play Mode videos; no rebuild, no spending.
- [VISUALS superseded by the 11-30 18:50 lockout rule above; gameplay / recovery parts still apply] OWNER 2026-11-29 ~17:54 (verbatim private Captures/agents/_shared/OWNER_BRIEF_1754_s1s2_8_whole_screen.txt): the S1 gameplay
  video is ~6.5/10 -> push S1, then S2, to >= 8/10 as WHOLE SCREENS; keep the Splat2Mesh machinery (bezi01 root EchoS1Set_1129). Corrections:
  realistic flowing turquoise-blue water + translucent curved splash sheets + natural foam / droplets (no white stick splashes); remove the
  washed-out pastel look (rich vibrant colour, contrast, depth, controlled cinematic glow); tunnel = deep cobalt-blue + purple perforated metal,
  luminous violet bands, reflective gold rings, distant blue glow; slimmer glossy HOT-PINK rails; better metal reflections / textures /
  placement around the Splat2Mesh sections; mascot = premium plush fur, realistic knitted hat, proportions, natural (seated) swimming motion.
  Focused specialists without duplication / laptop overload; previews every few minutes; prove in real Play Mode; no main-game merge
  without approval; no rebuild; gameplay preserved.
- OWNER 2026-11-29 ~13:45 + ~13:55 (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_1345_conclude_echo2_lines_s1s2.txt +
  OWNER_BRIEF_1355_gsplat_blender_nodes_plugin.txt): the Echo-2 GLB is REJECTED (never re-test / convert / repair it); S1 + S2 artistic
  production toward an honest 8/10 each - deep glossy blue / purple tunnel materials, premium gold rings + machinery, natural flowing water +
  connected splashes, fluffy mascot + roller textures, rich cinematic light + reflections, accurate environmental proportions; no excessive
  diagnostics / repeated sheets / failed experiments, no rebuild, no spending. PRIORITY when its data exists: the project skill
  gaussian-splat-to-blender-nodes (World to World Mapping) on his ORIGINAL Echo-2 environment (PLY + calibrated views) for editable textured
  S1 scenery - test ONE S1 region first, keep only a visible gain. Keep NEXT_ACCOUNT_START.md + the prompt current at all times.
  OWNER ~14:45 MANDATORY ACCEPTANCE for that reconstruction (verbatim private OWNER_BRIEF_1445_w2w_acceptance_requirements.txt): real editable
  textured 3D geometry + materials in Unity, never flat images / backgrounds / video / Gaussian splats as final scenery; mascot stays a separate
  animated character; running, swimming, jumping, lane changes, collectibles, collisions, Android compatibility and the natural follow camera
  preserved; scenery consistent moving forward, sideways and around turns; water / bubbles / foam / machinery animated where appropriate;
  PROOF = real Play Mode + a gameplay VIDEO of continuous movement through it; >= 8/10 vs the originals without sacrificing gameplay.
- OWNER 2026-11-29 ~11:50 CORRECTION (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_1155_S1_spatial_composition.txt): the ENTIRE
  spatial composition must match, not single machines - correct real 3D geometry / proportions: oversized pink rail, slide width + curvature,
  machinery proportions, golden doorway size, mascot scale, depth, cinematic light; one integrated composition; no new camera calibration.
- OWNER 2026-11-29 ~11:10 PERMANENT - SINGLE S1 PRODUCTION ASSIGNMENT + STOP TECHNICAL PREPARATION (NEWEST; verbatim private
  Captures/agents/_shared/OWNER_BRIEF_1110_S1_single_production_assignment.txt): ONE coordinated artistic production of the WHOLE S1 hall to the
  original 0.00 / 1.00 s frames (specialists by expertise toward ONE result, Opus 5.5 Max), genuine 8/10 at equivalent framing, then the
  portrait gameplay camera + continuous play; then the same method for S2. Art production, not engineering: no camera math / measurements /
  diagnostics / evaluation scripts unless needed for an immediate visible improvement; never change the gameplay camera; no near-identical
  screenshots or repeated explanations; if the method fails keep the best and name the real blocker. Team brief S1_PRODUCTION_BRIEF_1129.md.
- [VISUALS superseded by the 11-30 18:50 lockout rule above; gameplay / recovery parts still apply] OWNER 2026-11-29 ~10:05 PERMANENT - COMPLETE VISUAL COMPOSITION (NEWEST; verbatim private
  Captures/agents/_shared/OWNER_BRIEF_1005_complete_composition.txt): after the running specialist assignments, treat S1 and S2 as complete,
  coordinated 3D artistic compositions - environmental architecture, scenery density, machinery placement, asset quality, proportions,
  spatial depth, metallic materials, cinematic lighting, reflections, shadows, plush mascot and water working TOGETHER; match the overall
  appearance / atmosphere / composition of the whole approved screen, not single objects or colours. Real interactive 3D only (no static
  image / video / projection / background substitute). Compare the complete scene at EQUIVALENT framing + aspect ratio (matched 16:9 views)
  while preserving the portrait gameplay camera and testing continuous gameplay. Substantial transformations over cosmetics; reuse strong
  assets, replace only inferior ones, no full rebuild, no failed methods. S1 + S2 exclusively until both >= 8/10, then toward 9+.
- OWNER 2026-11-29 ~09:45 PERMANENT FOCUS RULE - ONE OR TWO SCREENS AT A TIME (NEWEST; verbatim private
  Captures/agents/_shared/OWNER_BRIEF_0945_focus_two_screens.txt): never improve all screens at once; work on only 1-2 screens until each
  genuinely reaches >= 8/10 vs its original approved frame ("TWO excellent screens beat several partial ones"). Active focus (lead decision
  09:50): S2 (3.00 s) first, then S1 (0.0-2.0 s hall = the same continuous rear shot, so mascot / water / splash / foam / roller / gold door
  carry over). Inside them: major visual systems first (mascot, tunnel materials + geometry, water, splashes, foam, major machinery, cinematic
  light), polish only after. Strongest models / specialists by expertise, honest ratings, no repeated failed experiments / duplicated work /
  excessive diagnostics, never lower quality to save credits; keep working independently until the enforced limit (no extra charges).
  System checks stay lightweight and never interrupt specialists, Unity, Blender or the autosave; delete nothing that is not clearly
  disposable (never project files, artwork, assets, backups, recovery files, chats, plugins, specialist data, handoff files) - ask first.
- OWNER 2026-11-29 ~08:55 PERMANENT DEVELOPMENT PRIORITY - MAJOR VISUAL IMPROVEMENTS FIRST (NEWEST; verbatim private
  Captures/agents/_shared/OWNER_BRIEF_0855_major_visual_first.txt): always work on the LARGEST, most noticeable differences between the Unity
  game and the approved Google Flow screens first, ranked by their actual visual impact on each screen: (1) the entire water system - water
  quality, reflections, splashes, foam; (2) the premium mascot - appearance, fur, proportions, face, swimming pose; (3) the complete tunnel
  scenery - architecture, geometry, materials; (4) large machinery, fluffy rollers, illuminated golden frames, major environment assets;
  (5) cinematic lighting, reflections, shadows, depth. No credits on small decorations, minor tweaks, repetitive diagnostics or nearly
  invisible changes while major gaps remain; every step must be immediately noticeable in PREVIOUS | IMPROVED | ORIGINAL sheets. Target
  >= 9/10, never claimed without visual proof. Resource checks stay minimal (only to prevent crashes / data loss / unsafe memory pressure;
  one heavy local job at a time when RAM is short); no computer-optimization projects, no Windows / process changes, never interrupt
  specialists or the autosave; strongest models / agents / tools, no quality downgrade to save credits, no money.
- OWNER 2026-11-29 ~08:15 (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_0815_official_screens_direct_3d.txt): the approved
  Google Flow screens ARE the final game designs - translate them into playable editable 3D in the EXISTING Unity game, no redesign; prefer
  whole-scene / automated generation where viable; free resources only; verify hardware / storage / licence before installing; test the
  strongest viable approach on ONE screen first, Unity vs original, honest differences. Tool verdicts: STATE 08:15 2026-11-29.
- OWNER 2026-11-29 06:41 + ~07:00 (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_0641_S45_neural4d_kit.md +
  OWNER_BRIEF_0705_neural4d_api_splash_priorities.txt): ONE bounded S4-S5 pass from his kit (Captures/s45_neural4d_kit_1129/src/), proven by a same-camera
  Unity before / after vs 7.00 + 7.50 s + a rear gameplay shot; priorities = mascot face, detailed laundry window, metallic walls, sculpted pink rails,
  flowing water, curved white splash crowns as animated 3D geometry + particle droplets (Mantaflow = unsuccessful, never rescue it). Neural4D only via its
  documented direct API with his replacement key from NEURAL4D_API_KEY (never printed / stored in files), first ONE non-generation auth check
  (Captures/neural4d_1129/n4d_auth_check.sh); no purchase, upload or generation without his go; max ONE generation (the laundry window) on free credits.
- OWNER 2026-11-28 ~21:10 (verbatim private Captures/agents/_shared/OWNER_BRIEF_2110_S3_silver_mascot_pose.txt): working ONE SCREEN AT A
  TIME is fine. S3 must be a WHITE-SILVER drum like the original (not pink-purple), and the mascot must look like the original front shots - sitting
  upright on his bottom, legs forward with soles visible, arms raised, eyes visible under the hat; target ~8/10. Mascot pose changes stay versioned in
  the protected test scene (AnimatorOverrideController in Art/BeziTest/Mascot/) and pass the acceptance gate before any build.
- OWNER 2026-11-28 ~20:42 STRICT S4-S5 DIRECTIVE ( verbatim private Captures/agents/_shared/OWNER_BRIEF_2042_S4S5_strict_reconstruction.txt): 12-point
  reconstruction of the WHOLE 7.00-7.50 s composition (porthole, cyan + pink liquid glass tubes, panels, perforations, rings, stars, rails, water,
  feet splashes, foam, local light, composition incl. collectible proportions) with fresh dimensional editable meshes - never thin neon / primitives /
  flat textures; 7.5-8.0 next then 8.5-10; the same standard for EVERY section; preserve gameplay.
- OWNER 2026-11-28 ~19:25 PERMANENT CLARIFICATION (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_1925_every_section.txt; TEMPLATE
  item 00000000000000000): the ENTIRE original approved Google Flow video is the blueprint for EVERY scene of the game from beginning to end -
  the actual scenery, architecture, machinery, obstacles, water, lighting, character movements and transitions of EACH section must match the
  CORRESPONDING original footage exactly or as closely as technically achievable. Not just the artistic style, and NOT S2 only: EVERY scenery
  section must INDIVIDUALLY reach 8.5-10/10 visual similarity in genuine interactive Unity gameplay (score and report each section separately
  against its own original frames). Continue active specialists without interruption; no additional spending.
- OWNER 2026-11-28 ~19:30 FULL-VIDEO BLUEPRINT PACK (PERMANENT; made by ChatGPT from the approved video): private
  Reference/blueprint_chatgpt_1128/BWK_Visual_Blueprint/ = READ_FIRST_CLAUDE.md (copy Captures/agents/_shared/BLUEPRINT_FULLVIDEO_1128_READ_FIRST.md),
  frames/F01-F30 (0.0-14.5 s, 1280x720), annotated/P01-P06 plates, manifest.json. Plates -> game sections: P01 0-2 s hall = S1 (14-40 m),
  P02 2.5-3 s threshold = S2, P03 3.5-6 s perforated drum = S3, P04 6.5-8.5 s laundry-window transition = S4-S5, P05 9-11.5 s rainbow laundry
  chamber = S6, P06 12-14.5 s golden destination = S7. Use its per-plate build + proof requirements, a per-plate asset checklist (keep / refine /
  replace, owner agent, candidate path) and per-plate status (not started / in production / render verified / gameplay verified / owner
  approved); separate scores per plate (geometry, materials / lighting, water / foam, props, mascot, overall). Never use frames as textures.
- OWNER 2026-11-28 ~19:00 PERMANENT (NEWEST; verbatim private Captures/agents/_shared/OWNER_BRIEF_1900_entire_game_computer_use.md + master
  file BWK_MASTER_CONTINUATION_1900.md; TEMPLATE item 0000000000000000). (a) The ENTIRE original approved Google Flow video (Downloads/25982.mp4,
  4K export Reference/video4k/) is the blueprint for the ENTIRE game: every scene, tunnel, chamber, transition, machine, brush, obstacle,
  texture, reflection, lighting, water effect and character appearance matched exactly or as closely as technically achievable, as genuine
  interactive 3D in Unity (not merely similar scenery); 8.0 next, then 8.5-10 for EVERY section; strongest models + parallel production
  specialists + Video to Blender + Bezi + Unity; quality and speed over credit conservation; no real money, no unnecessary research, no
  repeated failed methods; preserve gameplay, important files, productive specialists, the recovery system; show actual Unity gameplay.
  (b) PERMANENT COMPUTER-USE AUTHORIZATION: computer use / desktop automation / Windows commands whenever necessary (operate + configure
  apps, install + enable useful authorized FREE plugins / skills / connectors, troubleshoot, close unnecessary apps / background processes,
  remove verified unnecessary files / unused apps, monitor RAM + disk, safe preventative cleanup); aim for 15-25 GB free disk and 2 GB free
  RAM when safely achievable; never interrupt productive specialists, active tasks or the autosave; protect projects, personal files,
  credentials, backups, required software, Windows system files + security protections; routine safe operations need no repeated asking;
  ASK before irreversible or uncertain deletions, security changes or purchases; lightweight automated commands, no screenshot loops or
  lengthy maintenance investigations.
- OWNER 2026-11-28 ~13:17 AUTHORIZATION (NEWEST; lifts the 13:20 pause for these two tests only; verbatim private
  Captures/agents/_shared/OWNER_BRIEF_1317_rodin_worldgen_mira_scene.txt): two PARALLEL investigations + controlled tests, ONE lead
  coordinates, each result reported on its own as soon as it is ready. (A) Hyper3D Rodin WorldGen (hyper3d.ai/features/worldgen): latest
  Complete Scene generation, Agentic Mode, CLI, integrations; check the owner's EXISTING account + credits; browser automation or a
  supported integration; generate from the exact approved Google Flow scenery only if no real money is needed; ask the owner only for
  authentication or upload consent. (B) Mira-Scene (github.com/VAST-AI-Research/Mira-Scene): editable 3D scene reconstruction - model
  availability, licence, GPU needs, free hosted execution, Unity-compatible mesh export; no big installs before compatibility is proven.
  Working dirs Captures/hyper3d_1128/ and Captures/mirascene_1128/. Needs real textured 3D geometry, accurate proportions, machinery,
  stars, brushes, an independently animated character; actual previews vs the original, 8.5/10 minimum incl. continuous camera movement.
  No repeat of failed technologies, no manual scenery reconstruction, no purchases; main game, protected scenes, checkpoints, ONE autosave kept.
  OWNER ~13:35 CONSENT + CLARIFICATION (verbatim appended to the same brief file): uploads of the necessary approved 4K Google Flow
  frames are authorized IF the terms protect his ownership + privacy and need no money. Both tools must reconstruct the ENTIRE approved
  screen automatically as one complete 3D environment (tunnel architecture, machinery, gold rings, stars, rails, foam, colours,
  lighting, textures, depth) - never isolated objects; the 3.00 s frame is authoritative; investigate multi-frame input (overlapping
  original frames: Reference/frames4k_shot0/ = 14 4K frames 0.00-3.25 s of the continuous rear shot); the pink character stays
  independently animated and travels through the environment in Unity; complete scenery previews from both technologies.
- OWNER 2026-11-28 ~13:20 DECISION (NEWEST, PAUSED): the single-image Marble 2 Draft method (OTOY) is REJECTED for this game - soft, ~6/10 at the best view, blurs 2-4 units forward, re-proportions the scene, not editable (log: Captures/otoy_1128/OTOY_TEST_LOG.md; world + sheets kept there and in Downloads/BWK_OTOY_Marble2_world_1128). Do NOT install UnitySplats, generate another world or spend the remaining 54 OTOY credits; never repeat single-image world generation. Requirement: genuine, editable, interactive 3D matching the approved Google Flow artwork at 8.5/10+ THROUGHOUT continuous gameplay. Everything is PAUSED until the owner approves a genuinely different approach.
- OWNER 2026-11-28 ~10:15 STRICT DIRECTIVE (NEWEST, supersedes the 10:05 stop for these four corrections only): ONE protected scenery correction pass on a copy of DRUM02 - (1) tunnel structure (size, opening proportions, curved architecture, thick purple structures, perforated panels, inner ring spacing), (2) glossy pink + purple rails, (3) neon stars at their actual positions / sizes / angles / shapes / glow, (4) fluffy pink + pale white bristle brush (upper left); previews after each correction; no shader / bloom / grading experiments, rebuild, specialists or workflows; stop if no substantial improvement. Progress: newest STATE block.
- OWNER 2026-11-28 10:05 STOP ORDER (NEWEST): DRUM02 (Scenes/Private/S2v1_Test_drum02.unity) is the BEST PROTECTED version but NOT approved as finished scenery; ARTISTIC DEVELOPMENT IS STOPPED until I approve a GENUINELY DIFFERENT production method - no further refinement, no repeat of the same shader / material adjustments, no agent, specialist, investigation or rendering experiment; keep everything and the automatic recovery system.
- OWNER 2026-11-28 08:29 STRICT - S2 RED-X TUNNEL ONLY (verbatim, private: Captures/agents/_shared/OWNER_BRIEF_0829_tunnel_only.md + red-X
  sheet OWNER_0829_redX_26846.webp; NEWEST, overrides every older assignment / automatic queue; TEMPLATE item 00): the ONLY artistic task is the
  upper perforated curved drum / arch above and around the gold bulb ring of the 3.00 s frame (google_flow_pack_1735 authoritative): saturated
  cobalt / electric-blue metallic ceiling + drum panels (darker violet sides kept), broad rounded glossy violet entrance band with pink-violet
  highlights (no thin neon strip), concentrated cyan / pink-violet / warm-gold reflections with dark between (no haze), recessed perforations,
  gold-ring depth (no redesign), nested arches as dimensional blue-violet metal (not uniform neon outlines). Proof = actual Unity render, existing
  portrait camera, sheet ORIGINAL | BEST BASELINE | NEW + region crop, honest region score (target 8.5+). Nothing else is touched (mascot, water,
  FX, coins, rails, roller, machinery, other sections, gameplay, camera, global light / post); protected test scene only. ONE pass + at most ONE
  targeted correction, then STOP and wait for approval; if no visible improvement: keep the best, state blocker + one free alternative, STOP. No
  new agents / workflows / teams / installs without approval. DEFERRED: art07 integration, critic revise, art05 integration, plugin update, groom,
  liquid sim.
- OWNER 2026-11-28 07:40 MANDATORY - FAST EXECUTION, NO WASTED CREDITS (verbatim, private: Captures/agents/_shared/
  OWNER_BRIEF_0745_fast_execution_live_editor.txt; TEMPLATE item R6): never interrupt / restart / duplicate running specialists; approved
  setup at the earliest safe gap without repeating checks / research / installs, verified once, then straight back to art. Priority = ONE
  genuinely impressive approved Unity scene (S2) at 8.5/10+ before expanding; actual visual improvements, not technical activity; frequent
  phone previews; say directly when something fails + recommend an evidence-backed better solution. Pipeline + live Editor DONE 07:39.
- OWNER 2026-11-28 07:10 MANDATORY PERMANENT - CONTINUATION REQUIREMENTS (verbatim, private: Captures/agents/_shared/
  OWNER_BRIEF_0710_continuation_requirements.txt; NEWEST, adds to 06:15; full wording in the TEMPLATE section "LATEST PERMANENT OWNER
  REQUIREMENTS" so every account gets it): (R1) every session start, after the ONE autosave check + the immediate checkpoint, verify
  `unity --version` (1.1.0), the Unity agent plugin (0.1.10 after the approved update), `unity status` (Pipeline / live Editor once
  configured), the four reference skills (available AND used) and the six annotated pages / 28 callouts; never reinstall or repeat setup.
  (R2) ~every 3 min of active approved art work send the newest ACTUAL preview with SendUserFile (approved reference next to the Unity
  render, the specialist, what visibly changed, what is next; reuse existing renders = the artists' PHONE_*.png sheets, no extra renders /
  duplicates / monitoring workflow; never call a Blender preview Unity; a rejected direction goes to its specialist at the next safe
  checkpoint). (R3) a missed / rejected preview: direct gap + cause + the strongest practical correction (a new free tool only if it adds a
  capability: link, demo, iGPU compatibility, license / cost, realistic gain; tested vs guess; else a better artistic method). (R4) at ~80 %
  usage: extra lightweight checkpoint + send BOTH the full ready-to-paste prompt text and the file Downloads/NEXT_ACCOUNT_PROMPT.md; refresh
  at later warnings; never stop approved work for the handoff. (R5) 8.5-10 desired (not guaranteed), visible 7.5-8 = the milestone.
- OWNER 2026-11-28 06:15 MANDATORY - APPROVAL BEFORE CREDITS (verbatim, private: Captures/agents/_shared/
  OWNER_BRIEF_0615_approval_art05_groom_skills.txt; NEWEST): never launch another experiment, programming task, agent or workflow
  without the owner's approval - first explain the specific artistic action, why it will visibly improve the game and the expected
  result. Priority = the scenery / background / tunnel appearance of the approved Google Flow video inside the EXISTING Unity game
  (the owner's annotated blueprint: Captures/agents/_shared/BLUEPRINT_ANNOTATED_1128.md). Approved queue (one improvement at a time,
  Unity before / after, reject anything worse, never repeat failed methods): selective art05 integration with a protected rollback,
  then Blender hair grooming, then liquid simulation. Scenery is not locked. Keep running work uninterrupted; queue only what conflicts.
  Say directly when a quality cannot be delivered instead of repeating unsuccessful attempts. No purchases, paid tools or hiring.
- [VISUALS superseded by the 11-30 18:50 lockout rule above; gameplay / recovery parts still apply] OWNER 2026-11-27 23:33 MANDATORY - STOP UNNECESSARY RECONSTRUCTION (verbatim, private:
  Captures/agents/_shared/OWNER_BRIEF_2333_stop_reconstruction.txt; NEWEST, governs every production decision): do NOT rebuild the game or
  reconstruct scenery from scratch (the Blender S2 Tunnel v1 reconstruction is NOT to be continued unless the owner asks). Transform the
  EXISTING Unity scene, assets, geometry, textures, materials and lighting to look like the approved Google Flow screen (= the blueprint;
  no redesign / reinterpretation) with the simplest effective reference-matching method: reference-driven art, existing textured assets,
  selective replacement of only what genuinely needs it, professional materials, texture baking, cinematic lighting, VFX; Blender only
  where it is genuinely superior and cannot reasonably be done with the existing assets. Stop endless experiments with minor geometry,
  rings, stars and technical infrastructure; judge the WHOLE screen. No projection, static backgrounds, flat substitutes or video -
  genuine interactive 3D. Do not interrupt / duplicate specialists (complete + preserve their useful work). Preserve gameplay, camera,
  controls, collisions, animations, the recovery system; no spending. Target a visible 7.5-8/10 inside Unity, then 9+; show real results.
- OWNER 2026-11-27 23:11 MANDATORY, PERMANENT - ARTISTIC PRODUCTION FIRST (verbatim, private:
  Captures/agents/_shared/OWNER_BRIEF_2311_artistic_production_first.txt). This is an ARTISTIC PRODUCTION, not a programming
  assignment: the game already works; the job is to make it visually beautiful and match the approved Google Flow screens. Work like a
  professional 3D game art studio. Mandatory priorities: premium animated-movie-quality 3D scenery; rich purple / blue washing-machine
  interiors; luxurious gold machinery and detailed environment assets; cinematic lighting, reflections, shadows, atmosphere; natural
  water, bubbles, splashes; a genuinely soft, fluffy pink mascot with realistic fur and a knitted hat; accurate reproduction of the
  original screens. Prioritise reference matching, environment artistry, look development, materials, cinematic lighting, hair grooming,
  VFX with the strongest included models / skills / Blender / Unity tools. NO unnecessary scripts, diagnostic systems, extra workflows,
  repeated investigations or technical reports; technical work only when it directly supports a visible improvement; only introduce tools
  that directly improve the visuals (no setup / research projects). The UNITY game is the final product, Blender is a tool: transfer
  genuinely superior artwork into the protected Unity test scene (Scenes/Private/S2v1_Test.unity) instead of polishing Blender renders
  alone; keep whatever already looks better in Unity, reject inferior replacements. Target: a genuine 7.5-8/10 visual match INSIDE Unity,
  then 9/10+. Success = visible improvement in actual renders and interactive Unity gameplay - never tasks done, lines of code, tokens or
  agent counts. Never interrupt / duplicate specialists, never restart the project; preserve gameplay, camera, controls, animations,
  collisions; keep the ONE recovery system (no duplicate processes); no purchases / paid usage. Every task needs a clear artistic purpose.
- OWNER 2026-11-27 18:36 PERMANENT AUTOMATIC RECOVERY RULE (verbatim, private: Captures/agents/_shared/OWNER_RULE_1836_autosave_recovery_diagnostic.txt):
  at the START of every session verify that exactly ONE `Tools/autosave.sh 300` loop runs (never a duplicate; start one only if none
  runs) and make an immediate recovery checkpoint (a new STATE block in the private Captures/handoff/NEXT_ACCOUNT_START.md + one
  `Tools/export_chat.py` run) - never wait 5 minutes for the first save. The ONE loop then refreshes every 5 minutes: the local chat
  export, and (Tools/export_chat.py -> Tools/recovery_checkpoint.py) Captures/handoff/AUTO_STATUS.md (running specialists / workflow
  IDs, watchers, Unity / Blender jobs, builds, previews, owner sheets, modified files, chat backups, references, tools, the newest
  lead STATE block), the AUTO-STATUS block of NEXT_ACCOUNT_START.md and the complete ready-to-copy Captures/handoff/NEXT_ACCOUNT_PROMPT.md
  (rendered from NEXT_ACCOUNT_PROMPT_TEMPLATE.md, mirrored to C:\Users\josia\Downloads\NEXT_ACCOUNT_PROMPT.md). Leads register every
  workflow they launch in Captures/handoff/RUNS.json, keep writing STATE blocks with decisions / scores, edit the TEMPLATE (never the
  generated prompt) when priorities change, and on any usage warning run one extra lightweight checkpoint at once (new STATE block +
  `python -I Tools/recovery_checkpoint.py`). Never interrupt, cancel, restart or duplicate running specialists, workflows, watchers,
  Unity or Blender jobs; no quality reduction because usage is high; respect enforced limits. ChatGPT mascot diagnostic package
  (owner 18:36): Captures/diagnostic/Bubble_Wash_Kingdom_Mascot_Diagnostic.zip (< 30 MB, existing files only, no credentials / chats;
  copy in Downloads) - rebuild it the same way only when asked. NO ADDITIONAL MONEY, NO DUPLICATE AUTOSAVES, NO INTERRUPTING
  SPECIALISTS, NO REPEATED FAILED METHODS, NO WASTED CREDITS, QUALITY FIRST.
- OWNER 2026-11-27 12:36 STRICT PERMANENT USAGE AND QUALITY RULE (verbatim in Captures/agents/_shared/OWNER_RULE_1236_usage_quality.txt):
  never voluntarily stop, wrap up, pause development or reduce quality because usage reaches 61 / 75 / 85 / 90 / 95 / 99 % -
  continue productive development until 100 % of the included usage is exhausted or the enforced limit stops the work (usage is
  the owner's responsibility; producing the highest-quality game is ours). Strongest suitable models / reasoning, best
  specialists, skills, plugins, MCPs and integrations; Unity + Blender to their fullest. Continue unfinished specialist work and
  launch the next visual reconstruction tasks without waiting for a reset. Priority: golden hatch, fluffy washing roller,
  metallic tunnel walls, cinematic lighting, mascot, water, scenery (approved references + the closed Marble evaluation; no more
  Marble credits). Goal 9/10+ on ALL approved screens, genuine interactive 3D Android gameplay. Exactly ONE 5-minute autosave,
  safe GitHub sync, private conversation backups. No cash, paid usage, purchases or bypassing enforced limits.
- OWNER 2026-11-27 12:30 REAL 3D PROOF (verbatim Captures/agents/_shared/OWNER_BRIEF_1230_real3d_proof.txt): Marble = look target
  only; no flat image planes / background cards / billboards / placeholders for scenery; every S2 claim proven with the comparison
  sheet, 5-angle proof, neutral clay proof, mascot visible / hidden / alone, a Play Mode recording, a per-item geometry audit
  (Tools/owner_package.sh -> CaptureTools.S2ProofViewsBatch) and an honest score + short gap list.
- QUALITY FIRST, NOT CREDIT CONSERVATION: use the whole subscription allowance; never pick inferior methods, simplify 3D
  assets or compromise visual accuracy to save credits; rebuild inadequate assets properly. Do not voluntarily stop at
  72/80/85/90/95 % usage - keep working until the real limit (respect hardware stability, disk safety; no paid charges,
  no paid Fast Mode, no purchases). Multiple specialists may work concurrently when their files do not conflict; heavy
  Unity / Blender runs stay staggered through Tools/heavy_lock.sh.
- OWNER 2026-11-27 07:10 (permanent): never stop, pause, restart or interrupt running specialists, agents, workflows,
  Unity / Blender runs or background jobs to process a new message - fold new instructions into
  Captures/agents/LEAD_DIRECTIVES.md (printed to every specialist after each heavy run) and the pass args instead. Never
  choose weaker models / reasoning / tools / simplified assets to save usage; work until the REAL limit (no Fast Mode,
  no charges). Storage target: >= 30 GB free on C: if SAFELY achievable - owner-approved categories only (Logs/cleanup.log),
  one concise approval list for anything else; never delete unique personal or synced cloud files, Unity / Unity Hub,
  Blender, Claude, the Android SDK, this project, v4 / v5 mascots, references, checkpoints, chat history; never restart
  the laptop or close development apps. Exactly ONE 5-minute autosave with verified pushes; chat history LOCAL only.
- ONE SCREEN AT A TIME: S2 (video 3.00 s, golden tunnel entrance at the washing-machine door) until the owner has
  reviewed the improved S2 gameplay; aim 9/10+. Private plan: Captures/agents/_shared/S2_FOCUS_PLAN.md; the owner's
  annotated corrections: Reference/s2_corrections/.
- Gameplay: real interactive 3D; the pink mascot SITS UPRIGHT ON HIS BOTTOM while sliding, faces the travel direction,
  little feet forward, leans / tilts through curves, bounces gently with the water, reacts to jumps / landings / lane
  changes and always returns to the seated pose (never swims on his stomach or runs upright). The gameplay camera
  (portrait) always follows behind his back through every curve, climb and descent, banking smoothly - no cuts, no
  front views in normal play; only the existing destination celebration turns him to the player. The front-facing
  video shots are references for the character / scenery only. The matched comparison camera (R2) is for evaluation
  only - never change the gameplay perspective to improve a comparison score.
- Character (owner 2026-11-27 06:20): reconstruct the ACTUAL approved character (target 9/10+, honest scores) as a
  SEPARATE improved version next to v4 (v4 + skeleton + animations + materials stay the complete fallback); the owner
  reviews it in real gameplay before it replaces v4. Scene order: S2, then S1 after his review.
- Team (owner 2026-11-27 06:20): A character artist, B environment artist, C water / VFX, D cinematic graphics
  (metal / lighting), E character animation + camera; clear file ownership (bwk-screen-focus.js FILES), lead integrates;
  heavy Unity / Blender runs staggered (max 2 specialists active at once on this laptop).
- Exactly ONE five-minute autosave loop (`Tools/autosave.sh 300`); private references, chat history and credentials stay
  out of public GitHub (BWK_PUBLISH_CHAT=0 default). Never interrupt running specialists, builds or workflows; keep the
  private handoff (Captures/handoff/NEXT_ACCOUNT_START.md) updated so any authorized session can resume.
- OWNER 2026-11-27 09:20 (permanent, 15-section takeover brief; full text private in
  Captures/agents/_shared/OWNER_BRIEF_0920_15_sections.txt, condensed per specialist in Captures/agents/LEAD_DIRECTIVES.md):
  quality first with the strongest models / tools at ANY usage level until the enforced limit (no purchases, no paid Fast
  Mode, no extra charges, no hiring); a new account RECOVERS the newest state (handoff, workflow journals, the previous
  lead's transcript) and continues - never restarts finished work or interrupts surviving runs; all five specialists A-E
  stay in use, ~2 active at once, heavy runs staggered, no duplicate agents; S2 to 9/10+ before S1 / other scenes, honest
  scores only with visual evidence; no generic substitutes where the references show specific shapes / materials /
  arrangements. Character: improve v5 or a versioned successor, v4 (materials, skeleton, animations) stays the complete
  fallback; fix streaky fur, too-wide body, artificial knitting, spiky pom-pom; front / rear / side / three-quarter proof
  plus Unity gameplay proof. Opening camera: the first ~3.5 s must not make the mascot excessively large or hide the
  scenery. Verification package after each integration: reference | previous | latest (mascot visible + hidden, labelled),
  mascot turnaround, portrait gameplay screenshots, a full gameplay recording, test results, honest scores. Storage is
  settled at ~28.79 GB free - revisit only if it blocks development; never restart the laptop. Exactly ONE 5-minute
  autosave with verified pushes, no force-push / history rewrite, chat history and recovery notes LOCAL only.

## Current handoff (read first)
- 2026-12-06 08:14 (session 253fa86e = LEAD, owner's other account): 61d50895 hit its 5-hour limit 07:38 (wave 1 wf_0857832c-781 CUT; character rig
  + it489-it491 kept on disk). vr2_config restored to it422. RUNNING wf_dcd6b769-06e (wave 1b: scenery || foam -> towels -> integrate + Play Mode w1_final ->
  inspector). Newest STATE block: top of Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-12-05 19:10 (session ff434e3d = LEAD, owner's other account): 5576d2e7 hit its 5-hour limit 18:34 (its rig inspection wf_5189dac5-ee2 died
  at once; re-run as wf_27ba3c78-10f). OWNER 18:50 / 18:55 = finish the exact approved opening tonight with the 12-crop kit; RUNNING wf_229ae1d5-0f2 (brush ||
  scenery -> final + Play Mode -> verify). C: 91 MB -> 2.0 GB free (git lfs prune of already-pushed copies). Newest STATE block: top of
  Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-12-04 19:11 (session ea37e0c8 = LEAD): 04ccd128 hit its 5-hour limit (reset 22:10). it422 (= it396 + the big paw coin) passed the
  independent inspector and is PROTECTED (Captures/backups/vr_s1/PROTECTED_it422/), re-locked. RUNNING wf_190b1229-989 = the owner's Meshy
  mascot MU1 (Blender look -> build -> critic -> Unity candidate it430-it440 -> inspector). Newest STATE block: top of
  Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-12-04 17:36 (session 04ccd128 = LEAD, new Pro account): f9f4f11f hit its 5-hour limit at 17:15 (its pass 1A, brush r2 and
  layout register were cut). Autosave loop restarted (it had died), continue-file cron re-created. RUNNING: lead brush v7 r3 Blender
  build + wf_3ffc6754-4cd (PASS 1A re-run: Unity tunnel / portal + water / arrows / rails quick passes || Blender FoamV3). Protected =
  it396. Newest STATE block: top of Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-12-04 16:40 (session f9f4f11f = LEAD, owner's other account): a9037269 hit its WEEKLY limit at 16:27 (brush v7 cut after the
  Blender r1 bake, nothing in Unity). Protected + live = it396. OWNER 16:36 brief (rule above). Newest STATE block: top of
  Captures/handoff/NEXT_ACCOUNT_START.md; run registry Captures/handoff/RUNS.json.
- 2026-12-03 13:50 (session e9ee6041 = LEAD, owner's other account): continues the 13:25 handoff below + the owner's 13:38 brief (rule above).
  Read-only review Captures/vr_s1/opening_8fix/REVIEW_1338.md; scenery stage re-run from it250 (tags it251-it269); Meshy CLI meshy-cli 0.8.9
  installed (Node portable), sign-in by the owner (device code flow); MCP "meshy" in user config for new sessions. Newest STATE block: top
  of Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-12-03 13:25 (session 59698bc5 = LEAD, stopped by the owner who switched to his other account): CONTINUE FROM
  Captures/handoff/BWK_HANDOFF_1325_continue_here.md (copy in Downloads; paste text at its top). LIVE SAVED = it244 (mascot stage of the
  12:00 8-fix order); scenery PASS A quick pass it250 (not saved) = the start of the scenery stage; then the NEW mascot hat / pom / arm / foot /
  tail modelled from his picture (owner YES 13:23). Nothing running except the ONE autosave loop.
- 2026-11-28 08:31 (session 20325f06 = LEAD, new account, opened in C:/Users/josia/thanksgiving): previous lead 33f9a5ce stopped at 08:23 (usage
  limit); wf_c8e12ec3-060 dead with it (impl A / B / C returned, nothing to resume); art07 saved in the protected test scene = best baseline. OWNER
  08:29 TUNNEL-ONLY SCOPE LOCK (rule above). Newest state block: top of Captures/handoff/NEXT_ACCOUNT_START.md (STATE 08:31).
- 2026-11-28 07:15 (session 33f9a5ce = LEAD, new account (Pro), opened in C:/Users/josia/thanksgiving): the previous lead 470ca906 hit its
  5-hour limit at 06:57; its workflow wf_78dd5087-d10 died with it (A metal cut at 06:50 after bp_A_1..3; B / C never started). Lead
  renders A's last edit (bp_A_4) and relaunches ONCE only the unfinished domains (approved handoff (b)). Owner 07:10 continuation
  requirements R1-R5 above. Newest state block: top of Captures/handoff/NEXT_ACCOUNT_START.md (STATE 07:15).
- 2026-11-28 06:25 (session 470ca906 = LEAD): owner 06:00 annotated blueprint (6 pages, 28 arrows) -> workflow wf_78dd5087-d10
  (Tools/workflows/bwk-annotated-blueprint.js: A metal / B machinery / C water+light, asset-critic, one revise round) transforms the
  EXISTING scene in memory via the partial S2ArtPass tool (protected test scene only). Owner 06:15: approval rule above; helpers
  installed in .claude/skills (reference-look-calibration, source-part-segmentation, reference-analysis-validator, hair-groom); Unity CLI
  1.1.0, no live Editor connection. Newest state block: top of Captures/handoff/NEXT_ACCOUNT_START.md (STATE 06:25).
- 2026-11-28 00:30 (session 470ca906 = LEAD, new account, opened in C:/Users/josia/thanksgiving): lighting artist finished its S2 v1 pass
  once (run wf_ac218155-1b5; Unity mapping Captures/s2v1/NOTES_lighting.md). Owner 23:36 art pass on the EXISTING Unity scene:
  Assets/BubbleWashKingdom/Scripts/Editor/S2ArtPass.cs (in-memory, cloned materials only, cumulative steps splash / glow / depth /
  roller / walls / foam / bubbles; -bwkSave 1 -> protected Scenes/Private/S2v1_Test.unity) + metaball milk splash
  Tools/Blender/scripts/fx_splash_art_skel.py + build_fx_splash_art.py. Renders Captures/s2art/art0N/, owner sheets Captures/sections/
  OWNER_S2_art_pass_*.png. Main scene and shared .mat assets untouched. Newest state block: top of Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-11-27 19:05 (session 9e4e986e = LEAD, new account, opened in C:/Users/josia/thanksgiving): the previous account hit its 5-hour
  limit at 18:10 -> pass 10h + tunnel lane cut; relaunched ONCE as pass 10i run wf_0a7050be-d2e (Tools/workflows/bwk-s2-pass10i.js:
  character = seam-free rose groom bake -> SK_Mascot_v5 re-export -> Unity plush path; water = crowns at both feet; then Accept judge +
  skeptic) and tunnel lane run wf_a3b3ff1f-446 (Tools/workflows/bwk-s2-tunnel2b-r.js, levers L2-L5), GATE=1 watcher after_wave s2p10i.
  Live status: private Captures/handoff/AUTO_STATUS.md (auto every 5 min); ready-to-paste prompt Captures/handoff/NEXT_ACCOUNT_PROMPT.md
  (auto); newest lead STATE block at the top of Captures/handoff/NEXT_ACCOUNT_START.md.
- 2026-11-27 18:05 (session 6d001969 = LEAD, opened in C:/Users/josia/thanksgiving): ready-to-paste prompt for the next account =
  private `Captures/handoff/NEXT_ACCOUNT_PROMPT.md`. Running: S2 pass 10h run wf_48cc4b5b-713 (character = Blender groom + bake ->
  smooth plush mascot, water = crowns + flow; then an independent judge + skeptic Accept phase), tunnel 2b lead lane run
  wf_8d764f01-032 (one lever at a time, judged keep / revert), GATED watcher (GATE=1 after_wave s2p10h: no build, acceptance sheet
  only). Owner 17:35: NO full build with a new mascot before the acceptance sheet (Tools/mascot_owner_sheet.py --accept); owner 17:45:
  the original Google Flow pack Reference/google_flow_pack_1735/ is authoritative. Newest state block: top of
  `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 17:03 (session 15a68124 = LEAD): owner 16:55 = mascot FIRST (soft plush toy, no procedural fur), sent to the
  running pass 10g character agent; lead 2b redo step 1 (darker walls under the bloom knee) on disk, unreviewed; after_wave s2p10g
  armed. Newest state block: top of `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 16:45 (session 15a68124 = LEAD, new account, opened in C:/Users/josia/thanksgiving): pass 10f was CUT at ~16:28 (session
  ee862596 ended); lead reset the unreviewed p4 splash-crown placement (it covered the mascot), after_wave s2p10f is building
  lead_s2p10f (16:40); PASS 10g = resume of character + water, run wf_08237afa-aba (Tools/workflows/bwk-s2-pass10g.js), after_wave
  s2p10g armed. Lead next: owner sheet s2p10e | s2p10f, then tunnel step 2b redo (darker walls). Newest state block: top of
  `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 16:15 (session ee862596 = acting lead, opened in C:/Users/josia/thanksgiving): PASS 10f RUNNING = character (thick plush
  fur, knitted hat) + water (flowing water, translucent splashes), run wf_9d38984b-cfb (Tools/workflows/bwk-s2-pass10f.js), with
  after_wave s2p10f armed (automatic full build lead_s2p10f + stills + Play Mode when the wave ends). Tunnel step 2 kept (denser gold
  bulbs, neon rims); step 1 grade and step 2b brightening rejected / reverted; AI world generators rejected (private
  Captures/handoff/GENERATOR_TESTS_2026-11-27.md). ONE autosave loop. Newest state block: top of `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 13:58 (lead 5190fd9a, FIFTEENTH account, opened in C:/Users/josia/thanksgiving): newest build lead_s2p10 (Play Mode
  PASSED 13:44, baseline Captures/stills_s2p10); pass 10d (assets + metal) relaunched as run wf_0579c798-ca4 + after_wave s2p10d;
  Marble World 1 checked: every export is disabled on the Free plan (closed); lead camera first-frame fix (RunnerCameraRig.ForcedAspect);
  TRELLIS.2 splash test REJECTED (flat plate) -> new V6 milk crowns = the approved crown outline inflated in Blender
  (build_fx_crown_v6.py, private Art/Projected/FX/); pass 10d relaunched 14:05 as wf_60dc0310-561; heavy_lock / after_wave ignore an
  open Blender window (only --background counts), so the Blender MCP window can stay open. Newest state block: top of
  `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 09:35 (lead 72ca2928, ELEVENTH account, opened in C:/Users/josia/.unity): pass 7 water + metal done; the
  08:39 usage limit cut character / motion / assets -> after_wave build lead_s2p7 (09:20, Play Mode PASSED) = baseline
  Captures/stills_s2p7; pass 7 RESUMED as run wf_308eb7af-d9b (Tools/workflows/bwk-s2-pass7r.js, character + assets, then
  motion). Newest state block: top of `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 07:35 (lead cd16e551, TENTH account, opened in C:/Users/josia/.unity): S2 pass 7 run wf_3eb67e7b-0c4
  (Tools/workflows/bwk-s2-pass7.js); the game now uses the v5 mascot (AnimatorBuilder.UseMascotV5, v4 = fallback), the
  slide climbs after the door (S2RiseY), portrait camera 4.3 / 1.75; Play Mode recordings are now truly portrait-framed.
  Newest state block: top of `Captures/handoff/NEXT_ACCOUNT_START.md`.
- 2026-11-27 06:45 (lead 264e8266, ninth account): S2 pass 6 relaunched (run wf_e52ebd74-a3c) after the old account's
  limit; newest state block at the top of `Captures/handoff/NEXT_ACCOUNT_START.md`. Lead sessions may be opened in
  `C:\Users\josia\.unity` (their transcripts then live under `~/.claude/projects/C--Users-josia--unity/`; list them in
  `Tools/chat_extra_sessions.txt` so the autosave exports them locally).
- NEXT ACCOUNT START (2026-11-26 13:45): the private `Captures/handoff/NEXT_ACCOUNT_START.md` (state, private reference
  paths, the exact next steps) and the "Round 7 status" block at the top of `Docs/HANDOFF.md`.
- `Docs/HANDOFF.md` (2026-11-26 10:30): state, owner decisions, the measured asset-library + shot-matched set dressing
  method, the 8.25 s reconstruction test (prepared workflow `Tools/workflows/bwk-round6-shot0825.js`), mascot export fixes
  and the 7 section requirements (`Docs/VideoCoverageChecklist.md`). The opening cinematic is PAUSED (owner makes it).

## Independence (hard rule)
- This project is new and independent. Never open, read, copy or modify any previous game project
  (for example `C:\RainbowUnity`, `C:\Whirlwash`) or reuse their scenes, models, scripts, shaders,
  settings, designs, names or memories. The global pointer about "Rainbow Unity" does not apply here.
- Never use the video or its frames as backgrounds or textures pretending to be the game. Everything
  on screen is real 3D geometry, real materials, real particles, real animation.
  OWNER DECISION 2026-11-26 14:15 (exception): reference-derived detail MAY be transferred onto correctly shaped 3D
  geometry by Blender camera projection (UV Project modifier / multi-view projection) and baked into the model's own UV
  textures - never flat cards, backgrounds or video. Occluders (mascot, water, coins, splashes) are removed from those
  textures; an asset is rejected (conventional geometry + materials instead) if it looks blurry, stretched, seamed or
  flat from the gameplay camera. Such textures / models / test scenes contain reference pixels and stay LOCAL:
  `Assets/BubbleWashKingdom/Art/Projected/` and `Assets/BubbleWashKingdom/Scenes/Private/` (gitignored).

## Source of truth
- 2026-11-26: the owner sent a 4K export of the SAME video (3840x2160, 15 s, 24 fps, identical timing):
  `Reference/video4k/Bubble_Wash_Kingdom_4K.mp4`, full-res frames every 1 s in `Reference/frames4k/`, 1280x720 frames
  every 0.25 s in `Reference/frames4k_720/`, sheet `Reference/contact_sheet_4k.png`. Use the 4K frames for all detail
  matching; the hero comparison now uses `Reference/frames4k/f_03.00s.png`. Extract more with `Tools/extract_frames_blender.py`
  (no ffmpeg on this PC). The original 720p video stays at `C:\Users\josia\Downloads\25982.mp4`.
- `Reference/` (private, gitignored, never publish): frames every 0.25 s (`frames/`), named key frames
  (`key/`) and contact sheets. (A `VISUAL_ANALYSIS.md` art bible was planned but never written: compare
  against the frames directly.) The original video stays at `C:\Users\josia\Downloads\25982.mp4`.
- Hero gameplay screen = rear view inside the tunnel, target frame `Reference/frames/f_003.00s.png`. Every full
  build writes `Captures/compare/hero_vs_reference_{9x16,16x9}.png` (left reference, right real Unity render).
- The video is the single source of truth for art direction. Camera and gameplay corrections in the
  brief override it: **normal gameplay camera is behind and slightly above the mascot, who faces the
  direction of travel** (back of hat, pom-pom, fluffy back, tail puff and sole pads visible). Front-facing
  shots only for the opening or celebration.
- Reference 0.00-3.25 s is the target gameplay framing; 3.75-15 s supplies the tunnel, side chambers,
  neon stars, pipes and the golden light portal.
- Must include: purple perforated metallic drum walls, polished gold rings with warm marquee bulbs,
  cyan/pink/yellow neon stars, vibrant blue flowing water slide with glossy pink/rainbow rails, curved
  and downhill slides, glass pipes with glowing water, circular side chambers with swirling water and
  floating socks/laundry, pink/white/blue fluffy brush rollers, white foam banks and splashes, iridescent
  bubbles, gold paw-print coins, purple gems, glowing cyan chevron speed-boost arrows, reflections, soft
  shadows, bloom. Never: outdoor scenery, trees/grass, schools, gardens, castles, unrelated buildings.

## Scope and stages
- Level 1 has 12 proposed screens (see brief). Build and perfect only the section shown in the video
  first (Screens 04-06: Rainbow Rush, Rainbow Water Slide, Twisty Tunnel) until the owner approves it;
  then use its quality as the bar for the remaining screens.
- Quality target: 9/10 similarity to the video (allowing for the rear camera). Never claim a match
  without actual Unity screenshots compared against `Reference/` frames.

## Connectors (persistent across Claude accounts; owner 2026-12-07 ~12:45)
- Source of truth: Tools/connectors/connectors.json (no secrets; the repo is public). Status: Captures/handoff/connectors/STATUS_SHORT.md
  (+ CONNECTORS_STATUS.md, status.json), rewritten by every check. Check: bash Tools/connectors/verify_connectors.sh [--live | --hook];
  restore: uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py [--apply] [--add huggingface|cellcog] (any Python 3.8+, e.g. the Blender one).
- Machine-level = identical on every Claude account on this PC: MCP user scope (~/.claude.json): unity-editor-mcp (Unity CLI), blender (uvx
  mcp-for-blender), aura-unity (AuraForUnity), marso, tripo, meshy, otoy-studio, scenario (https://mcp.scenario.com/mcp; the bare domain answers
  HTTP 405); local scope (this folder): makesplat; user plugins: worldlabs (Atlas MCP), unity (33 skills), video-to-blender; desktop extension
  Blender (needs the BLENDER_PATH user env var); Unity packages UModeler X / com.unity.pipeline / MCP For Unity / Aura; project skills
  .claude/skills (+ .agents/skills/umodelerx), user skills tripo-studio-mcp + unity-pipeline; Pixelmatch (Tools/qc/node_modules), OpenCV +
  scikit-image (uv cache); GitHub = git + Git Credential Manager (no gh CLI); ~/.claude/settings.json env MCP_TIMEOUT=120000 (slow stdio servers
  get 2 min at start-up instead of 30 s, fewer manual reconnects on low RAM).
- Per Claude account only (cloud side; cannot be copied without duplicates; the game work does not depend on them): claude.ai connectors (Claude
  Docs, World Labs Atlas, 'assaaas' = the old Scenario custom connector, Context7, Hugging Face, ...) and account plugins (superpowers, context7,
  playwright, parallax-threejs, ...). Claude Code hides a claude.ai connector whose URL equals a configured server (precedence local > project >
  user > plugin > connector). 'assaaas' uses the bare Scenario domain, so after the owner signs in to 'scenario' he removes 'assaaas' on that
  account (otherwise Scenario shows twice there).
- Sign-ins (OAuth tokens in ~/.claude/.credentials.json, machine-level): only the owner, via /mcp -> <server> -> Authenticate. Open on 12-07
  12:57: meshy, scenario (plugin:worldlabs:worldlabs only when World Labs is needed). Never copy tokens, never ask for keys in chat.
- New session: read the hook's summary (or run the check); in the desktop app also call mcp__ccd_connectors__session_connectors_status once.
  aura-unity / blender 'failed' at start-up = low RAM, not a config problem -> owner /mcp -> Reconnect (never reinstall). Aura's Unity bridge
  works only while the Editor is open with Window -> MCP For Unity -> Stdio -> Start Session; the 'blender' server needs the Blender window with
  its add-on. Unity CLI 1.3.0 is available (1.1.0 installed): update only on the owner's yes.
- Backups of every config file before the 12-07 change: Captures/handoff/connectors/backups/20261207_125022/ (+ 20261207_125435/, and
  ~/.claude.json.bak_connectors_*). There was no project .mcp.json and none was created: machine-specific paths stay out of the public repo, and
  the same server in two scopes would only shadow itself.

## Toolchain
- Unity 6000.3.29f1 (6.3 LTS), URP 17.3, Shader Graph 17.3, Cinemachine 3.1.8, Splines 2.9.2,
  Input System 1.20.1, Recorder 5.1.8, Test Framework 1.6, Timeline 1.8. Windows Standalone module only
  (Android Build Support is not installed yet).
- Blender 5.3 (portable): `C:\Users\josia\Blender\blender-5.3.0-windows-x64\blender.exe`. Every asset is
  built from a script in `Tools/Blender/scripts/` (headless: `blender --background --factory-startup
  --python <script>`), exported as FBX to `Assets/BubbleWashKingdom/Art/Models/`, with a preview render in
  `Docs/AssetPreviews/`. Blender working files go to `Tools/Blender/work/` (gitignored).
- AI integrations (installed 2026-11-27 by lead 72ca2928 on the owner's request; check before reinstalling, avoid duplicates):
  Node.js 26.13.1 portable `C:\Users\josia\DevTools\node-v26.13.1-win-x64` + uv 0.13.10 `C:\Users\josia\DevTools\uv` (user
  PATH + `~/bin` shims for Git Bash: node, npm, npx, uv, uvx, worldlabs); World Labs CLI 0.6.0 (`worldlabs`, sign-in pending:
  the owner runs `worldlabs auth login` himself - the key goes only into its hidden prompt, never into chat). Claude Code
  plugins (user scope): `worldlabs@worldlabs` 0.2.2 (skills atlas-blender / atlas-flythrough / atlas-splats / worldlabs-cli
  + the hosted Atlas MCP `plugin:worldlabs:worldlabs`, sign in with /mcp in a new session) and `unity@anthropic-plugin-
  directory` 0.1.9-beta (33 skills, no MCP). Never run `worldlabs setup` / `worldlabs skills install` (duplicate skills) or
  `claude mcp add worldlabs` (the plugin already has it). User MCP servers in ~/.claude.json: `unity-editor-mcp` (Unity CLI
  1.1.0 since 2026-11-27 21:48, owner-approved self-update, previous binary kept as unity.exe.previous
  `C:\Users\josia\AppData\Local\Unity\bin\unity.exe mcp --tool-groups --cli-tools`; Editor tools need the Unity
  Pipeline package in this project + an open Editor - ADDED 2026-11-28 07:33 (owner-approved): com.unity.pipeline 1.0.1 in
  Packages/manifest.json; live Editor = `unity open "C:/Users/josia/thanksgiving" --batchmode` (windowless) -> `unity status` ready
  + the MCP Editor tools; close with `unity close "C:/Users/josia/thanksgiving"`; an open Editor blocks every batch run, so hold
  Tools/heavy_lock.sh with a "lead_" label while it is open (< 30 min) and never open it while artists' previews are queued) and `blender` (`uvx mcp-for-blender`, DISABLE_TELEMETRY=true; add-on
  blender_mcp v2.0 enabled in Blender 5.3 user prefs, localhost:9876, auto-starts only in the Blender GUI). Atlas Blender
  extension 0.1.4 (`bl_ext.user_default.worldlabs_atlas`, online access ON; key only in its own settings or WLT_API_KEY).
  Project Blender scripts run with --factory-startup, so these add-ons never affect builds. Meshy not installed (any
  generation needs a paid Pro plan). Atlas: uploading reference frames needs the owner's approval each time; results that
  contain reference pixels stay local (Art/Projected/, Scenes/Private/); investigation notes Captures/agents/_shared/
  ATLAS_INVESTIGATION_0945.md.
- Unity is still driven through batchmode by default
  (`Unity.exe -batchmode -projectPath C:\Users\josia\thanksgiving -executeMethod <Class.Method> -logFile <log> -quit`).
  Never run two Unity instances on this project at once.
- Windows Smart App Control must stay OFF on this PC; when it was on it blocked Unity's unsigned build
  DLLs (`Bee.*.dll`, Burst JIT DLLs).

## Build commands (batchmode, from the project root)
- Full rebuild (setup, textures, materials, model remap, animator, scene, stills). Run this after cloning:
  the bent/combined level meshes in Assets/BubbleWashKingdom/Generated are not in git.
  `Tools/unity_run.sh BubbleWash.EditorTools.SceneBuilder.BuildAllBatch build`
- Stills only: `Tools/unity_run.sh BubbleWash.EditorTools.CaptureTools.CaptureStillsBatch stills` -> `Captures/stills/`
- Hero + comparison only: `Tools/unity_run.sh BubbleWash.EditorTools.CaptureTools.HeroBatch hero`
- No-save agent preview (textures, materials, lighting/post + runner FX rebuilt in memory, hero capture):
  `Tools/unity_run.sh BubbleWash.EditorTools.CaptureTools.AgentPreviewBatch <log> -bwkOut Captures/agents/<name>`
- Play Mode test (autopilot run, MP4 + stills + rear-camera assertions + editor FPS) -> `Captures/playmode/`:
  `Unity.exe -batchmode -projectPath . -runTests -testPlatform PlayMode -testResults Captures/playmode/results.xml`
- Windows dev build for PC perf: `Tools/unity_run.sh BubbleWash.EditorTools.BuildTools.BuildWindowsDevBatch winbuild`
- Blender assets: `Tools/blender_run.sh Tools/Blender/scripts/build_<group>.py [log]`
- Every Unity / Blender run goes through `Tools/heavy_lock.sh` (unity_run.sh and blender_run.sh already do):
  one heavy process at a time on this laptop.

## Claude Unity Game Studio (selective, fresh-project manual copy)
- Only these specialists/skills were copied into `.claude/`: art-director, technical-artist, unity-shader-specialist,
  performance-analyst, qa-tester, level-designer; skills unity-performance, unity-lighting-vfx, unity-cinemachine,
  unity-graphics. Not installed: its hooks/statusline/settings, its template CLAUDE.md, its unity-mcp bridge.

## Machine limits (plan around them)
- Intel N150 (4 threads), 7.7 GB RAM, Intel iGPU, ~9 GB free disk. Run Unity and Blender one at a time,
  keep Library size in check, prefer short batchmode runs. Performance numbers measured here are PC
  numbers; anything not run on a physical Android device must be reported as untested.

## Parallel specialists (file ownership)
- Lead developer: scene assembly (`SceneBuilder.cs` core, full builds, scene saves), gameplay, camera rig, capture
  tools, tests, git. Domain code lives in partial files with one owner each:
  character = `MaterialLibrary.Character.cs`, `BWK_Fur` / `BWK_Character` shaders, mascot Blender scripts;
  water/VFX = `SceneBuilder.WaterFX.cs`, `MaterialLibrary.WaterFX.cs`, `BWK_Water` / `BWK_Soft` / `BWK_Glass`,
  `TextureGenerator.cs`, `SplashFX.cs`, `build_props.py`;
  environment = `SceneBuilder.Environment.cs`, `MaterialLibrary.Environment.cs`, `BWK_DrumWall` / `BWK_FlowGlow`,
  `build_track.py`, `build_machinery.py`;
  lighting = `SceneBuilder.Lighting.cs`, `MaterialLibrary.Lighting.cs`, `BWK_Gold` / `BWK_Emissive`, `BWKCommon.hlsl`,
  `Assets/Settings/*`. Agents never run the full build or save the scene.

## Code layout
- All game content lives under `Assets/BubbleWashKingdom/` (Art, Animation, Prefabs, Scenes, Scripts,
  Tests). Runtime code namespace `BubbleWash`, editor code `BubbleWash.EditorTools`.
- Shaders are hand-written URP HLSL in `Art/Shaders/` (deterministic and reviewable in text).
- Track geometry: Blender-authored straight modules bent along Unity Splines by `SplineMeshDeformer`.

## Git
- Local repo on `main`, remote `origin` = https://github.com/josiahscalia5-dev/holl (PUBLIC).
- Ask the owner before any push. Never force-push, rewrite history or delete branches.
- Owner-approved auto-save (2026-11-25): `Tools/autosave.sh 300` (run while a session is open) exports the chat as
  text (`Tools/export_chat.py` -> `ChatHistory/`, no images / tool outputs / system context, e-mails and tokens redacted;
  owner 2026-11-27 ~06:00: "keep private references, chat history and credentials excluded" -> chat history stays
  LOCAL, script default BWK_PUBLISH_CHAT=0 (it was published 11-26 20:03 -> 11-27 05:55; those older public commits keep
  it, history is never rewritten); BWK_PUBLISH_CHAT=1 only on the owner's explicit request) and pushes 5-minute snapshots of
  the working tree via the local branch `github-main` -> `origin/main`, built on `0c51785` and leaving out files that show
  the private reference video (`PRIVATE_PATHS`, e.g. `Docs/AssetPreviews/SK_Mascot_vs_reference.png`). Local `main` and
  checkpoint tags 4+ stay local (they contain that image); tags 0-3 are on GitHub. Never put reference frames in tracked
  files (comparison images belong in `Captures/`, which is gitignored).
- `Reference/`, `Captures/`, `Tools/Blender/work/`, `Library/`, `Temp/`, `Logs/`, `UserSettings/` stay out of git.
  Binary art (fbx, png, blend, audio) goes through Git LFS (`.gitattributes`).
- Commit meaningful checkpoints (tag `checkpoint-*`) before major changes.
