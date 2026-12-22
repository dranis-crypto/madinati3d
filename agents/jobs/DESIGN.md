# Madinati3D: Accounts, Online Sync and Jobs (Hospital First): Technical Design

Status: design + draft code only. Nothing in `/home/claude/godot/game` was modified.
Research date: 22 Dec 2026. Engine: Godot 4.8 (stable since 10 Dec 2026). Target: Android arm64, Arabic UI.

Drafts live in `/home/claude/agents/jobs/draft/`:

| File | Purpose |
|---|---|
| `jobs_data.gd` | Ranks, salaries, permissions, door→zone table, job points, beds, treatment cases (data only) |
| `jobs.gd` | Employment state, `has_perm()` / `is_staff()` / `can_lift()` / `door_allowed()`, duty, uniform, paycheck, offline save |
| `activities.gd` | Single-player NPC patients, treatment mini-game, ambulance + emergency calls |
| `jobs_hud.gd` | Draws into the existing `Hud` (same palette): job chip, money, context button, menus, treatment overlay, toasts, map markers, touch handling |
| `account.gd` | Nakama REST client: guest / sign-up / login / link / password reset / refresh / logout / RPC; stores only tokens (encrypted) |
| `login_ui.gd` | Start screens (Arabic, RTL): welcome, login, sign-up, reset (2 steps), character creation |
| `main_gd_hooks.patch` | Unified diff against the current `main.gd` with every Phase-1 hook (checked with `patch --dry-run`) |
| `server/nakama/src/main.ts` | Nakama TypeScript module: RPCs, server-side jobs/wallet, password reset, authoritative city match |
| `server/docker-compose.yml`, `.env.example`, `Caddyfile`, `nakama/local.yml`, `package.json`, `tsconfig.json` | One-VPS deployment (Nakama + PostgreSQL + Caddy HTTPS) |

All six `.gd` files parse with gdtoolkit's `gdparse` 4.8.0, a third-party parser (I did not run the engine). The patched `main.gd` parses up to an existing one-liner `…; for k in 4:` at original line 1117. Godot accepts that line; only the third-party parser rejects it. These are drafts, and the first real check is opening them in the editor.

---

## 0. What I found in the game (main.gd, 1367 lines)

| Thing | Where (current line numbers) | Notes for this design |
|---|---|---|
| `_ready()` | 131–152 | Tokyo branch: `tokyo()` 135 → `make_player()` 136 → `make_ui()` 138 → spawn 140–142 |
| `hospital()` | 289–323 | Model at `HOSP_POS = (28, 8.45, -150)` (193). Interiors `In_*`, slide doors `Door_L/R` |
| `POIS` (map icons) | 195 | Only the hospital so far |
| **`is_staff()` stub** | **332–333** | `return true`. Used by `lift_go` 349, `barrier_update` 365, `props_update` 409, `lift_menu_draw` 1076 |
| Lift | `LIFT_LEVELS` 327, `near_lift()` 335, `lift_go()` 346, menu draw 1064–1080, touch 1172–1175, 1193 | Bug: level 1 is labelled "الإدارة والطاقم" (staff) but only level −1 is gated (349, 1076) |
| Garage barrier | `barrier_update()` 360–367 | Opens for `is_staff()` within 9 m |
| Swing doors `SD_<id>_<A/B/S>_<n/p>` | `hospital_props()` 383–385, `props_update()` 402–406 | A/B/S = leaf type, **not** access. Doors have **no collision** (skipped in the else-branch 393), so a locked door also needs a blocker |
| Roll door (garage) | 386–390, 407–412 | Uses `is_staff()`, has its own collider |
| Player / avatar | `make_player()` 613, `CHARS` 633, `set_model()` 637–666, `dress()` 825 | Character button cycles `CHARS` (1190–1191) |
| Car | `car` 669, `make_car()` 691, `toggle_car()` 726, `drive()` 762 | main.gd drives exactly **one** `car` variable |
| Frame loops | `_physics_process()` 847, `_process()` 910 | Bug: `hosp_door_update/barrier_update/props_update` and the lift-menu check run in **both** (849–852 and 912–915), so door animation runs twice per frame. Keep them in one place |
| HUD | `class Hud` 936–1125, `_draw()` 1081, `minimap()` 1007, `full_map()` 1038, `poi_icon()` 984 | Custom-drawn, One-State-like circles: dark `Color(0.08,0.09,0.1,0.38)`, ring white 0.28, active gold `(1,0.78,0.25,0.55)`, menu teal `(0.16,0.45,0.55,0.85)`, locked grey. Arabic font `res://fonts/IBMPlexSansArabic-Bold.ttf` |
| Buttons | `btn_pos()` 1139–1153 | `"enter"` slot (vs.x−290, vs.y−330) is already context-sensitive (car / lift). `"act"` (1194) is unused ("fist: hit (later)") |
| Touch input | `_input()` 1165–1224 | Note: `_input` runs before GUI controls, so login screens must block it explicitly |
| project.godot | | `config/features "4.8","Mobile"`, mobile renderer, landscape (orientation 4), 1280×720 canvas_items/expand |
| export_presets.cfg | | Android arm64 only, `dz.madinati.alger`, v0.35 (code 35), **unsigned**, no Gradle build. A signed release key is needed before accounts go live (Play Store + so tokens stay valid across updates) |

Hospital positions read from the GLB files (hospital-local, used in `jobs_data.gd`):

- Reception sign `Sign_Recep` at (−6, 2.8, −1.5): reception desk point (−6, 0, 0.3).
- Treatment rooms R1–R3: stretchers at x = −17.8 / −10.8 / −3.8, z = −21.4, doors SD_2–4 at z = −17.5.
- ORs: tables (11.5, 0, −22), (18.4, 0, −22) behind double doors SD_7/SD_8, with `Sign_Op` above them.
- Ward beds (9.2, 0, −10), (13.1, 0, −10), doors SD_18–20.
- Ground-floor lockers at x 13–19, z 3.4 (locker room, SD_16/17). Point (16, 0, 1.6).
- Garage: ambulance bay `Road_ER` marking at x −7.6…−0.9, y −4.6, z −5…−3.5. `Sign_Staff` and the roll door are at x ≈ −34.
- Exterior ER bay: `Road_ER` x 26.5–33.5, z 21.8–25.2, with `Sign_ER` above it.
- First floor (y 3.9): offices SD_9–13, director's executive desk at (−15, 3.9, −11.3), gym through SD_14.

Points marked "calibrate" in `jobs_data.gd` should be confirmed once with the existing `--shot` test hook.

---

## 1. Recommendation: self-hosted **Nakama** (open source) on one small EU VPS

### 1.1 Comparison (checked Dec 2026)

| | Nakama OSS, self-hosted | Supabase | Godot high-level MP + own server | PlayFab | Firebase |
|---|---|---|---|---|---|
| Accounts | Built-in (email, device/guest, custom, social), bcrypt, sessions + refresh tokens | Built-in, includes password-reset e-mails | **Write it yourself** (hashing, DB, reset) | Built-in | Built-in |
| Password reset | **Not built-in.** Forum answers point to building your own ([forum](https://forum.heroiclabs.com/t/forgot-password-system/3008)). Drafted as 2 RPCs + e-mail API | Built-in, but the default mailer sends only 2 e-mails/hour per project, so custom SMTP is needed ([rate limits](https://supabase.com/docs/guides/auth/rate-limits.md)) | DIY | Built-in templates | Built-in |
| Realtime city sync | **Authoritative matches** with a tick-rate match loop, op codes, payloads under 1500 bytes ([docs](https://heroiclabs.com/docs/nakama/concepts/multiplayer/authoritative/llm.md)) | Realtime channels; Free: 200 peak connections, 2 M msgs/month ([pricing](https://supabase.com/pricing.md)). Message-metered, so 10 Hz positions are not viable | Best (full physics authority) | Multiplayer Servers are not available in Evaluation Mode | RTDB: 100 simultaneous connections on Spark ([pricing](https://firebase.google.com/pricing/?hl=en)) |
| Server authority / anti-cheat | Strong: wallet, storage with server-only write, RPCs, match validation | RLS + Postgres functions: good for data, weak for movement | Strongest | Cloud Script | Cloud Functions are not on Spark; Blaze plan needed |
| Godot 4 client | Official GDScript addon; 3.4.0 moved Godot 4 support to master ([releases](https://github.com/heroiclabs/nakama-godot/releases)). Not verified on 4.8, so the draft uses plain REST (no addon) | Community addon last pushed May 2024 ([ecosyste.ms](https://awesome.ecosyste.ms/projects/github.com%2Fsupabase-community%2Fgodot-engine.supabase)). REST is easy to call by hand | Built-in | No official Godot SDK found | Community plugins (Android plugin: Auth, Firestore, RTDB, Storage) ([plugin](https://syntaxerror247.github.io/GodotFirebaseAndroid)) |
| Free tier / cost | Software free. VPS from €5.49/mo (Hetzner CX23) | Free: 50k MAU, 500 MB DB, pauses after 1 week of inactivity. Pro from $25/mo | VPS cost only | Evaluation Mode capped at **1,000 lifetime accounts**. Foundation Mode is free only for Xbox titles ([AccelByte](https://accelbyte.io/blog/playfab-just-cut-its-free-tier-by-99.-heres-what-that-means-for-your-game), [Crux](https://crux.supercraft.host/blog/playfab-cut-free-tier-99-percent-foundation-mode-fix-2026/), both competitor blogs) | Spark free, Blaze pay-as-you-go |
| Managed option | Heroic Cloud: no public price, resource-based billing; support plans $2,000/mo and up ([pricing](https://heroiclabs.com/pricing), [Crux](https://crux.supercraft.host/blog/nakama-open-source-vs-managed-backend/)). Too expensive for now | Yes (that is the product) | — | — | — |
| Solo dev who only has a phone | Good: one `docker compose up` on a VPS that the AI assistant runs over SSH. Admin console through an SSH tunnel | Easiest dashboard, but a game server is still needed later | Most code to write and maintain | Weak fit | OK for data, weak for a city game |

### 1.2 Why Nakama

1. **One backend covers the whole roadmap**: accounts and guests, server-only storage, a **wallet with a ledger** (money), groups (the hospital as a faction, later its chat), chat, and authoritative realtime matches for the city. Supabase or Firebase would still need a separate game server once players see each other.
2. **Anti-cheat by design.** Money, rank, xp, duty and paychecks only change inside server code (`main.ts`). Storage objects are written with `permissionWrite: 0`, so a modified APK cannot edit them. The city match rejects impossible speeds and entry into staff zones (sends `CORRECT`).
3. **Cost.** €7–12/month until about 1,000 players (§1.4). Nakama has no per-user fees.
4. **Latency for Algeria.** Algerian traffic exits mainly through the Marseille cable landings. Marseille→Frankfurt averages **17 ms** ([hatsnet](https://hatsnet.io/docs/network/latency/pairs/mrs-fra-rtt.md)). With Algeria→Marseille added, I estimate **50–80 ms** to a German Hetzner DC. That is my estimate, not a measurement; measure from Algerian mobile networks (Mobilis/Djezzy/Ooredoo) in Phase 3. A 10 Hz roleplay game with interpolation plays fine at that latency. If measurements are bad, the same Docker setup moves unchanged to a French VPS (OVH/Scaleway).
5. **Arabic.** Login uses e-mail (no Arabic in credentials). Nakama usernames only reject control characters and `\t\n\r\f\v` ([forum, Jan 2026](https://forum.heroiclabs.com/t/misleading-error-message-no-spaces-but-spaces-are-actually-allowed-in-usernames/6498)). The **character name** is the Arabic identity: stored as typed, made unique through a *folded key* (harakat and tatweel removed; أ/إ/آ→ا, ى→ي, ة→ه), so lookalikes collide. Rules: 3–20 characters, Arabic or Latin letters, digits, spaces. It is copied to Nakama `display_name`, with `lang_tag = "ar"`.
6. **Phone battery and data.** Menus use REST (no open socket). The realtime socket is open only while in the online city. Snapshots are filtered to players within 150 m. The ping period is raised to 15 s. Estimate: JSON v1 is about 9 KB/s with 20 nearby players (~32 MB/hour); binary v2 (17-byte entries) is about 3–4 KB/s (~12 MB/hour). Disconnect after 60 s in background (`NOTIFICATION_APPLICATION_PAUSED`).

Godot's own high-level multiplayer stays an option for **Phase 7**: a headless Godot server for full car/physics authority that trusts Nakama session tokens. Nakama remains the accounts/economy layer, so nothing is thrown away.

### 1.3 Hosting choice
Hetzner Cloud, Nuremberg/Falkenstein (Germany). Prices since 15 Jun 2026, excluding VAT ([Hetzner](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/)): CX23 €5.49, CX33 €8.49, CX43 €15.99, CAX11 (ARM) €5.99. CX23 is 2 vCPU / 4 GB / 40 GB, IPv4 €0.50/month, 20 TB traffic included in the EU, backups about 20 % of the server price ([bitdoze](https://www.bitdoze.com/de/hetzner-cloud-guenstige-tarife/)). That page also reports CX types were *not orderable* in Sep–Oct 2026. Fallbacks: CAX11 (check the arm64 Nakama image tag first) or an equivalent OVH/Scaleway VPS. **Creating the Hetzner account, paying and buying a domain must be done by the developer**; the assistant cannot do it.

### 1.4 Monthly cost estimate
Assumptions: "players" = monthly active players; peak concurrent ≈ 10–15 %; each plays about 30 h/month; JSON sync v1.

| Players | Peak online | Setup | Est. €/month |
|---|---|---|---|
| **100** | ~10–20 | 1× CX23 (Nakama + Postgres + Caddy), backups, IPv4, domain (~€1/mo), e-mail API free tier | **≈ €8** |
| **1,000** | ~100–150 | 1× CX33, backups, nightly `pg_dump` to cheap storage | **≈ €12–15** |
| **10,000** | ~1,000–1,500 | Nakama on CX43 + Postgres on CX33, backups, 2 IPv4, off-site dumps; about 10 TB/month of traffic (inside the 20 TB included per server); possibly a paid e-mail tier. Add a 2nd shard server (+€16) if one city passes ~600–800 concurrent | **≈ €35–45**, **≈ €60** with 2 shards |

For comparison: Supabase would be $0 / $25 / $25 + overages for data, *plus* a game server for positions anyway. PlayFab Evaluation Mode stops at 1,000 accounts. Open-source Nakama runs on a single node (clustering is a Heroic Cloud/enterprise feature), so scaling means independent shard servers ("سيرفر 1، سيرفر 2"), which is common for RP games.

---

## 2. Accounts and save data

### 2.1 Account flow (`account.gd` + `login_ui.gd`)

```
App start ─► account.start()
   ├─ valid token in user://session.dat ─────────────► state_get ─► (character? ready : character creation)
   ├─ expired token, refresh token valid ─► refresh ──┘
   └─ none ─► Welcome screen
        ├─ تسجيل الدخول   : email + password ─► /v2/account/authenticate/email?create=false
        ├─ إنشاء حساب جديد : email + password×2 ─► (guest session? link email : authenticate/email?create=true)
        ├─ اللعب كضيف     : random install id ─► /v2/account/authenticate/device?create=true
        ├─ اللعب بدون إنترنت: single-player, local save only
        └─ نسيت كلمة المرور؟: request code (RPC pw_reset_request) ─► code + new password (RPC pw_reset_confirm) ─► auto login
```

Rules:
- **No password storage.** The password goes only over HTTPS to Nakama, which stores a bcrypt hash. The field is cleared after each request. `user://session.dat` holds only `{token, refresh_token, is_guest}`, encrypted with `FileAccess.open_encrypted_with_pass`. That is obfuscation; the real protection is short token life (2 h access, 30 d refresh) and server-side revocation (`/v2/session/logout`; all sessions revoked after a reset).
- **Guest → full account** keeps progress: `link/email` on the guest session. Guests see a reminder ("احفظ تقدّمك: أضف بريداً إلكترونياً") because uninstalling loses the random install id.
- **Password reset** (Nakama has none built in): `pw_reset_request` always answers "ok" (no account enumeration). It stores `sha256(code+email)` with a 15-minute expiry and 5 tries, and sends the 6-digit code through a transactional e-mail HTTP API (Brevo/Resend free tier; the key lives only in the server `.env`). `pw_reset_confirm` stores `nk.bcryptHash(new)` and calls `sessionLogout`. Rate limited to 3 requests/hour. The draft writes `users.password` with SQL; an alternative using only the public API is in the comment. Pick one and test it against the deployed Nakama version.
- Android needs HTTPS (cleartext is blocked), so Caddy provides Let's Encrypt in front of Nakama.
- Client-side checks (UX only, the server re-checks everything): e-mail format, password 8–128 characters.

### 2.2 Character creation
Arabic RTL screen: name (3–20), gender ذكر/أنثى (used for gendered rank names: ممرض/ممرضة, طبيب/طبيبة…), avatar السابق/التالي, previewed live on the player model via `set_model(CHARS[i])`. RPC `character_create` validates the name, reserves the folded key in `names` (create-only write, `version "*"`), writes `character/main`, sets `display_name`, and credits the 5,000 دج start money through the **wallet ledger**.

### 2.3 Data model (Nakama: built-in tables + storage collections)

| Store | Key / owner | Fields | Read / write |
|---|---|---|---|
| `users` (built-in) | user id | `id, username` (auto), `display_name` (= character name), `email`, `password` (bcrypt), device ids, `lang_tag "ar"`, `metadata {role: player/admin, banned_until}`, `wallet` | Server only (wallet: `walletUpdate` + ledger) |
| `wallet` (built-in) | user | `{ "dzd": int }` (later `"bank"`) + ledger entries `{reason: salary/patient/call/start_money/offline_import, rank, id}` | Server only |
| `character` / `main` | user | `name, name_key, gender (m/f), model (0–4), created_at, pos [x,y,z,yaw], level, playtime_s, v` | Public read, server write |
| `names` / `<name_key>` | system user | `user_id` | Server only (unique index) |
| `jobs` / `employment` | user | `job_id ("" / "hospital"), rank (−1…5), xp, on_duty, duty_active_s, hired_at, hired_by, warnings, stats {patients, calls, paychecks}` | Public read (others see your rank), server write |
| `audit` / `<uuid>` | system user | `actor, target, action (hire/quit/set_rank/fire/pw_reset), from, to, at` | Server only |
| `pw_reset` / `sha256(email)` | system user | `uid, code_hash, exp, tries` | Server only |
| `ratelimit` / `<action>` | user | `start, n` | Server only |
| `flags` / `imported` | user | `at` | Server only |
| Group `hospital` (phase 6) | — | Nakama group = faction chat + member list; rank stays in `employment` | — |
| Match state `city` (memory) | — | players `{pos, lastMove, inCar, emp, payAcc}`, patients, calls | — |

Single-player save `user://save_offline.json` (`jobs.to_dict()`): `v, job_id, rank, xp, on_duty, duty_active_s, money, female, stats`. Position and car come later.

### 2.4 Online vs offline
Offline progress is editable by anyone, so it is **never** trusted online. It can be imported once into a new online character with `import_offline_save`, clamped to ≤ 20,000 دج, rank ≤ مسعف, xp ≤ 150. After that the online character is separate.

---

## 3. Jobs system (hospital first)

### 3.1 Data model
- Static definitions: `jobs_data.gd` (client) mirrored in `main.ts` `RANKS` (server). Keep both in sync; later the server can send them in `state_get`.
- Per player: `employment` (above). One job at a time (`job_id`), so police/taxi etc. reuse the same model with their own data file.

### 3.2 Ranks

| Lvl | Rank (m / f) | Salary / paycheck | Reached by | Extra powers |
|---|---|---|---|---|
| 0 | مسعف متدرب / مسعفة متدربة | 600 دج | Applying at reception | Treatment rooms, staff areas, lift −1/1 on foot |
| 1 | مسعف / مسعفة | 900 | 100 xp (auto) | Garage for vehicles, **ambulance / mobile medical unit**, street calls |
| 2 | ممرض / ممرضة | 1200 | 300 xp (SP auto; online: chief/leader promotes) | Ward, lab, fractures, breathing cases |
| 3 | طبيب / طبيبة | 1800 | 800 xp (SP auto; online: promotion) | Operating rooms, offices, cardiac/surgery cases |
| 4 | رئيس الأطباء / رئيسة الأطباء | 2500 | 2000 xp (SP auto; online: leader) | Director's office; online: hire, promote up to below own rank |
| 5 | القائد / القائدة | 3200 | Appointed by game admins (one per server) | Online: fire, appoint chief |

Paycheck: every **600 s of active duty** (`PAY_INTERVAL`). The timer **pauses** after 180 s without movement or a finished task (AFK). Ending a shift drops the unfinished period. Online, the match loop pays through the wallet (client timer is display only).

### 3.3 Applying / hiring
- **Point "مكتب الاستقبال" (reception, the "become a paramedic" point)**: context button → menu: «التقدم لوظيفة: مسعف متدرب», «الرتب والرواتب», and once employed «سجلي في المستشفى», «الاستقالة».
- Single-player: hired instantly as trainee. Online v1: RPC `job_apply` hires instantly (no waiting for a human leader; rate limited, audited). Later the leader can switch the hospital to "applications" mode (queue in a `job_applications` collection).
- Promotions online: `staff_set_rank` (chief/leader; can't promote to own rank or above; only the leader fires; leader is admin-appointed). Everything goes to `audit`.

### 3.4 Duty and uniform
- **Point "غرفة الملابس - المناوبة"** (ground-floor lockers): «بدء المناوبة (ارتداء الزي)» / «إنهاء المناوبة». Online, `duty_set` asks the city match whether the player's last *accepted* position is at the lockers, so it can't be toggled from across the map.
- Uniform: `jobs.apply_uniform()` tints the avatar's clothing per rank (trainee light blue, paramedic dark blue, nurse green, doctor/chief white, leader dark suit). It is re-applied after `set_model()`. Later, real uniform avatars: check the Microsoft Rocketbox set (MIT, already used) for profession/medical avatars, or any CC0/CC-BY model, and swap the model path per rank.
- Sessions always start **off duty**.

### 3.5 Permissions: replacing `is_staff()`

`jobs.has_perm(p)` = employed and `rank ≥ PERM_MIN_RANK[p]`. "Duty permissions" (`ambulance`) also need `on_duty`.

| Place | Permission | Min rank |
|---|---|---|
| Lift floor 0 | — | everyone |
| Lift floor 1 (admin/staff), floor −1 (garage) on foot | `lift_1`, `lift_-1` | 0 |
| Swing doors: staff corridors, locker room, gym, garage corridor (SD_14–17, 21, 22) | `door_staff` | 0 |
| Treatment rooms (SD_1–4) | `door_treat` | 0 |
| Garage barrier + roll door **in a vehicle** | `garage` | 1 (on foot: any staff) |
| Mobile medical unit (ambulance) | `ambulance` (+ on duty) | 1 |
| Lab (SD_5–6), ward (SD_18–20) | `door_lab`, `door_ward` | 2 |
| Operating rooms (SD_7–8), offices (SD_10–13) | `door_or`, `door_admin` | 3 |
| Director's office (SD_9) | `door_chief` | 4 |
| Lobby → corridor (SD_0) | public | — |

Locked swing doors get an invisible blocker (`door_blocker()` in the patch), because the doors have no collision today. Online, the server also checks the staff zones (`STAFF_ZONES` boxes in `main.ts`) and sends a `CORRECT` back.

### 3.6 Job points
| Point | Hospital-local position | Who sees it | Actions |
|---|---|---|---|
| مكتب الاستقبال (become a paramedic) | (−6, 0, 0.3) | Everyone (green job pin on minimap + full map) | Apply / info / record / quit |
| غرفة الملابس - المناوبة | (16, 0, 1.6) | Employees | Duty on/off, uniform |
| الوحدة الطبية المتنقلة (mobile medical unit) | (−9, −4.6, −4.2), garage bay | Employees (usable from مسعف) | Take / return the ambulance; while taken, emergency calls arrive |

### 3.7 Activities (single-player first, then online)
**A. NPC patients (`activities.gd`)**: while on duty, a patient arrives every 60–120 s (max 2), on a free bed whose zone matches the case: R1–R3 (treat), ward beds, ORs. Toast + pulsing red cross on the map. At the bed, the context button «علاج المريض» opens the treatment overlay: the correct steps plus 1–2 wrong ones, shuffled. **Hold** each step 1.1 s in the right order. Each wrong tap costs 20 % of the reward. Cases are gated by rank (`CASES`: حمى، جرح، كسر، ضيق تنفس، ألم في الصدر، التهاب الزائدة). Reward: pay + xp; SP auto-promotion.

**B. Ambulance calls**: take the ambulance at the MMU point. The draft swaps `main.car` to a white placeholder Logan with a red light bar; Phase 2 replaces this with a vehicles array. Every 90–200 s a call appears at a random street point 150–550 m away (ray test like `tokyo_spawn()`), with a red card «نداء: حادث سير · 420 م · 06:40» and a map marker. Steps: drive there → «إسعاف المصاب» → steps → "المريض في سيارة الإسعاف" → drive to the ER bay (outside `Road_ER` or the garage bay) within 7 minutes → pay + speed bonus.

**Online (phase 6)**: the city match spawns patients and calls (same tables) and broadcasts `PATIENTS` / `CALL` to on-duty staff. Completion is an RPC (`treat_done`) that `matchSignal`s the match. The match checks the patient exists, rank, on duty, that the player is near the bed, and a minimum time per step, then pays. Real players can be patients: a phone-menu «اطلب إسعاف» creates a call at their position; the first paramedic to accept gets it. Revive/treat of injured players comes once health exists.

### 3.8 Online sync design (city match)
- One authoritative match `city` per server (label `"city"`), 10 ticks/s, created lazily by RPC `city_join`.
- Client → server `MOVE` (op 1): `[x, y, z, yaw, flags]` at 10 Hz while moving, 1 Hz idle. Server: speed check (walk 7.5 / car 60 m/s + margin), staff-zone check, else `CORRECT` (op 3) with the last good position. The lift teleport becomes a server-approved RPC.
- Server → client `SNAPSHOT` (op 2): players within 150 m, positions rounded to 5 cm. Clients interpolate about 100 ms behind.
- Server-only economy: paychecks in the loop (1 s cadence), task rewards in `matchSignal`, toasts via op 20.
- Client realtime transport: the Nakama addon socket if it works on 4.8, otherwise raw `WebSocketPeer` against `/ws?token=…` with the Nakama realtime JSON envelope. That decision belongs in Phase 5.

---

## 4. Map / HUD UI (Arabic, same style as the current HUD)

Everything except the login screens is drawn into the existing `Hud` CanvasItem by `jobs_hud.gd`, reusing its look: translucent dark circles with thin white rings, gold for active, teal menu buttons, grey for locked, IBM Plex Sans Arabic. The job menus use the same geometry as the lift menu (`lift_btn_rect`).

| Element | Position | Content |
|---|---|---|
| Money | Top right, left of the cam/char buttons | «5,000 دج» |
| Job chip | Top centre | ● green/grey/orange + «مسعف · الراتب بعد 07:42» / «خارج المناوبة» / «متوقف (عدم نشاط)» |
| Emergency card | Under the chip (red) | «نداء: حادث سير · 420 م · 06:40» / «إلى الاستعجالات · …» |
| Context button | `btn_pos("enter")`, same as car/lift; priority car > lift > treatment > job point | Cross / clipboard / locker icon + small label (e.g. «مكتب الاستقبال») |
| Job point menu | Centre, like the lift menu | Title = point name, 1–3 big buttons |
| Info panels | Centre | «رتب المستشفى» (rank · salary · xp needed), «سجلي في المستشفى» |
| Treatment overlay | Bottom centre | «كسر في الذراع · الخطوة 2 من 3», step ticks, 3–4 big hold buttons with a green progress bar, ✕ |
| Toasts | Upper centre, 3 s | «تم تعيينك: مسعف متدرب»، «استلمت راتبك: 600 دج»، «+200 دج · +10 خبرة»، «ترقية! أصبحت: مسعف»، «هذا الطابق خاص بطاقم المستشفى» |
| Map markers | Minimap (sticks to the edge) + full map | Pulsing red cross = patient/call, blue cross = ER destination, green dot = job points (minimap shows only the reception job ad, full map shows all + names when zoomed) |
| Lift menu | Existing | Floors now greyed per `can_lift()` |
| Login/character | Separate CanvasLayer, real Controls (keyboard, RTL, paste) | Texts in `login_ui.gd` |

Arabic text renders through Godot's TextServer (shaping + RTL), as the lift menu already does. E-mail fields are forced LTR.

---

## 5. Integration into main.gd (all in `draft/main_gd_hooks.patch`)

Copy `jobs_data.gd, jobs.gd, activities.gd, jobs_hud.gd` to `res://jobs/`. Then the patch makes these changes (line numbers = current main.gd):

| # | Where | Change |
|---|---|---|
| 1 | after line 36 (`MAP_RECT`) | `preload` JobsScript / JobsHudScript, `var jobs`, `var jobs_hud` |
| 2 | `_ready()` line 136 (after `make_player()`) | `jobs = JobsScript.new(); jobs.main = self; add_child(jobs)` |
| 3 | `is_staff()` 332–333 | `return jobs != null and jobs.is_staff()`; new `can_lift(level)` and `garage_ok()` (vehicle → `garage`, on foot → `staff`) |
| 4 | `lift_go()` 349 | `if not can_lift(level): toast; return` (also gates floor 1, fixing the label mismatch) |
| 5 | `barrier_update()` 365 | `is_staff()` → `garage_ok()` |
| 6 | `hospital_props()` 385 | swing door entry gets `int(parts[1])` (door id) + `door_blocker(m, c)` |
| 7 | before `props_update()` 399 | new `door_blocker()` |
| 8 | `props_update()` 403 | `ok = jobs.door_allowed(id)`; blocker solid when locked; door opens only if `ok` |
| 9 | `props_update()` 409 | roll door uses `garage_ok()` |
| 10 | `set_model()` end, after 666 | `jobs.apply_uniform()` |
| 11 | `_process()` after 916 (`_shot_tick()`) | `jobs.tick(dt)`, once per frame |
| 12 | `Hud.minimap()` after 1031 | `jobs_hud.draw_markers(self, to_mini, r)` |
| 13 | `Hud.full_map()` after 1051 | `jobs_hud.draw_markers(self, world→screen lambda, Rect2(), true)` |
| 14 | `Hud.lift_menu_draw()` 1076 | `locked = not main.can_lift(lv)` |
| 15 | `Hud._draw()` 1081 | Rename the body to `_draw_main()`; new `_draw()` calls it, then `jobs_hud.draw(self)` on top |
| 16 | `make_ui()` after 1158 | `jobs_hud = JobsHudScript.new(self, jobs)` |
| 17 | `_input()` 1167 | `if not map_full and jobs_hud and jobs_hud.touch(e): return` |

Separate recommended fix (not in the patch): remove the duplicate `hosp_door_update/barrier_update/props_update` + lift check from `_process()` (912–915) **or** from `_physics_process()` (849–852).

Phase 3 hooks (account):
- Autoload `res://net/account.gd` as `Account`.
- In `make_ui()` add a second CanvasLayer with `login_ui.gd`. On `done("online")`, set `jobs.account = Account` and connect `Account.server_state` → `jobs.apply_server_state`.
- `_input()` first line: `if login and login.visible: return`.
- Add `NOTIFICATION_APPLICATION_PAUSED` handling for the socket (phase 5).

---

## 6. Phased plan (small, testable steps)

**Phase 0: prep (no server, ~1 session)**
1. Fix the double door update (one place only). Test: doors still open smoothly.
2. Create a signing key + signed release export (needed before accounts). The developer keeps the keystore backup.

**Phase 1: single-player hospital job**
3. Add `res://jobs/` files + patch hooks 1–3, 10, 11, 16, 17 (jobs exists, permissions = nobody). Test: garage/lift −1/1 now locked for an unemployed player.
4. Reception point + menu + apply. Test: after applying, lift −1/1 and the garage work on foot.
5. Swing-door permissions + blockers (hooks 6–9). Calibrate the door table by walking each door with `--shot`.
6. Lockers: duty on/off + uniform tint + job chip + paycheck timer + AFK pause + money display + offline save.
7. NPC patients + treatment overlay + xp/auto-promotion + map markers.

**Phase 2: ambulance**
8. Refactor main.gd to a `vehicles` array (car selection by nearest), keeping one civilian car.
9. MMU point, ambulance placeholder (later a real CC0/CC-BY ambulance model + siren/lights), emergency calls, ER delivery.

**Phase 3: server + accounts**
10. Developer: create Hetzner account, buy a domain (or a free DNS name), give the assistant SSH access. Assistant: `docker compose up` (pinned tags, secrets from `.env`), Caddy HTTPS, console on localhost only, nightly `pg_dump` + Hetzner backups, firewall 22/80/443.
11. Measure latency from Algerian mobile networks; move to a French VPS if it's > ~100 ms.
12. `account.gd` + `login_ui.gd`: guest + e-mail sign-up/login + logout. Test on the phone.
13. Password reset (e-mail API account by the developer: SPF/DKIM on the domain). Test the full reset on the phone.
14. Character creation with the Arabic name rules; `state_get` on start.

**Phase 4: server-authoritative jobs (still no other players visible)**
15. `job_apply / job_quit / duty_set` via RPC; HUD mirrors the server; wallet from the server.
16. Offline-save import (one time, clamped).

**Phase 5: online city**
17. Socket + `city_join` + MOVE/SNAPSHOT; remote avatars with interpolation (walk/run blend from speed).
18. Server staff-zone enforcement + speed checks + server-approved lift teleports.
19. Binary MOVE/SNAPSHOT (data saving), background disconnect, reconnect.
20. Nearby text chat (Arabic), report/mute, admin ban via `users.metadata`.

**Phase 6: multiplayer hospital**
21. Server-spawned patients/calls, `treat_done` validation, paychecks in the match loop (already drafted).
22. Real players: «اطلب إسعاف» calls, dispatch to on-duty paramedics, ride in the ambulance.
23. Leader/chief panel: on-duty list, promote/demote/fire, audit log view; hospital group chat.

**Phase 7: scale and hardening**
24. Monitoring (Nakama metrics), rate-limit tuning, second shard server, optional headless Godot server for vehicle physics authority.

---

## 7. Open points / needs the developer
- Accounts with Hetzner (or another VPS), domain registrar and e-mail API need the developer to create and pay for them; the assistant should not create accounts.
- Nakama Docker tag, the Nakama Godot addon on 4.8, `String.normalize` in Nakama's JS runtime, `nk.bcryptHash`, and direct SQL on `users.password` are all to be verified against the deployed version. The draft has fallbacks noted.
- Uniform/ambulance/patient-gown models: choose assets with CC0/MIT/CC-BY licences and add them to the in-game credits line (`make_ui()` 1162).
- Calibrate the positions marked "calibrate" in `jobs_data.gd` and the `STAFF_ZONES` boxes in `main.ts`.
