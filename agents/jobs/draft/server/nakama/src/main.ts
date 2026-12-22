// main.ts - Nakama TypeScript runtime module for Madinati3D. DRAFT (not deployed).
// Build: npm i && npx tsc   -> build/index.js, mounted into the container at /nakama/data/modules (see docker-compose.yml)
// Type definitions: npm package "nakama-runtime" (github.com/heroiclabs/nakama-common). Check every nk.* call
// against the Nakama version actually deployed; names below follow the documented TS runtime API.
//
// Principle: the client is never trusted. Money (wallet), rank, xp, duty and paychecks only change here.

const SYSTEM_USER = "00000000-0000-0000-0000-000000000000";
const JOB_HOSPITAL = "hospital";

// ---- keep in sync with res://jobs/jobs_data.gd
const RANKS = [
  { id: "trainee", salary: 600, xp: 0, auto: true },
  { id: "paramedic", salary: 900, xp: 100, auto: true },
  { id: "nurse", salary: 1200, xp: 300, auto: false },   // online: promotions from nurse up need a chief/leader
  { id: "doctor", salary: 1800, xp: 800, auto: false },
  { id: "chief", salary: 2500, xp: 2000, auto: false },
  { id: "leader", salary: 3200, xp: -1, auto: false },
];
const PAY_INTERVAL = 600;   // s of active duty
const AFK_LIMIT = 180;      // s without accepted movement or task
const START_MONEY = 5000;
const LOCKERS = { x: 16.0, y: 0.0, z: 1.6, r: 3.5 };            // hospital-local, see jobs_data.gd POINTS
const HOSP_POS = { x: 28.0, y: 8.45, z: -150.0 };               // main.gd HOSP_POS
// staff-only areas, hospital-local axis-aligned boxes [minX, minY, minZ, maxX, maxY, maxZ, minRank]. CALIBRATE in game.
const STAFF_ZONES: number[][] = [
  [-26, -0.5, -27, 0, 3.5, -17.6, 0],     // treatment rooms R1-R3
  [8, -0.5, -27, 22, 3.5, -17.6, 3],      // operating rooms
  [8, -0.5, -12, 22, 3.5, -4.8, 2],       // ward
  [-40, -6, -30, 25, -1, 5, 0],           // garage level
  [-40, 3.0, -30, 25, 8, 5, 0],           // first floor
];
const MAX_WALK = 7.5, MAX_CAR = 60.0;     // m/s incl. margin (main.gd: sprint 5.8 m/s)

const OP = { MOVE: 1, SNAPSHOT: 2, CORRECT: 3, PATIENTS: 10, CALL: 11, TOAST: 20 };

type Employment = {
  job_id: string; rank: number; xp: number; on_duty: boolean; duty_active_s: number;
  hired_at: number; hired_by: string; warnings: number;
  stats: { patients: number; calls: number; paychecks: number };
};

function err(message: string, code: nkruntime.Codes = nkruntime.Codes.INVALID_ARGUMENT): nkruntime.Error {
  return { message, code } as nkruntime.Error;   // client shows message as-is (Arabic)
}
function now(): number { return Math.floor(Date.now() / 1000); }

// ================================================================ storage helpers
function readObj(nk: nkruntime.Nakama, collection: string, key: string, userId: string): any {
  const r = nk.storageRead([{ collection, key, userId }]);
  return r.length ? r[0].value : null;
}
function writeObj(nk: nkruntime.Nakama, collection: string, key: string, userId: string, value: any, read: nkruntime.ReadPermissionValues = 1) {
  // permissionWrite 0 = only the server can write (clients cannot edit their own money/rank)
  nk.storageWrite([{ collection, key, userId, value, permissionRead: read, permissionWrite: 0 }]);
}
function emptyEmployment(): Employment {
  return { job_id: "", rank: -1, xp: 0, on_duty: false, duty_active_s: 0, hired_at: 0, hired_by: "", warnings: 0,
    stats: { patients: 0, calls: 0, paychecks: 0 } };
}
function getEmployment(nk: nkruntime.Nakama, uid: string): Employment {
  return readObj(nk, "jobs", "employment", uid) || emptyEmployment();
}
function putEmployment(nk: nkruntime.Nakama, uid: string, e: Employment) {
  writeObj(nk, "jobs", "employment", uid, e, 2);   // 2 = public read: other players may see your rank
}
function wallet(nk: nkruntime.Nakama, uid: string): { [k: string]: number } {
  const a = nk.accountGetId(uid);
  return (a.wallet as any) || {};
}
function fullState(nk: nkruntime.Nakama, uid: string) {
  return { character: readObj(nk, "character", "main", uid) || {}, employment: getEmployment(nk, uid), wallet: wallet(nk, uid) };
}
function audit(nk: nkruntime.Nakama, actor: string, target: string, action: string, extra: any) {
  writeObj(nk, "audit", nk.uuidv4(), SYSTEM_USER, { actor, target, action, at: now(), ...extra }, 0);
}
function rateLimit(nk: nkruntime.Nakama, uid: string, action: string, max: number, windowS: number) {
  const key = action;
  const o = readObj(nk, "ratelimit", key, uid) || { start: now(), n: 0 };
  if (now() - o.start > windowS) { o.start = now(); o.n = 0; }
  o.n++;
  writeObj(nk, "ratelimit", key, uid, o, 0);
  if (o.n > max) throw err("محاولات كثيرة، حاول بعد قليل", nkruntime.Codes.RESOURCE_EXHAUSTED);
}

// ================================================================ names (Arabic aware)
// display: the name as typed (NFC). key: folded form used for uniqueness so "أحمد" / "احمد" / "أحـــمد" collide.
function nameKey(n: string): string {
  return n.normalize("NFKC")
    .replace(/[\u064B-\u065F\u0670\u0640]/g, "")    // harakat, superscript alef, tatweel
    .replace(/[\u0622\u0623\u0625\u0671]/g, "\u0627") // alef forms -> ا
    .replace(/\u0649/g, "\u064A")                      // ى -> ي
    .replace(/\u0629/g, "\u0647")                      // ة -> ه
    .replace(/\s+/g, " ").trim().toLowerCase();
}
const NAME_RE = /^[\u0621-\u064A\u0660-\u0669A-Za-z0-9 ]{3,20}$/;   // Arabic letters, Arabic/Latin digits, Latin, spaces
const BANNED = ["admin", "مدير اللعبة", "moderator"];               // + a real word list later

// ================================================================ RPCs
const rpcStateGet: nkruntime.RpcFunction = (ctx, logger, nk, payload) => JSON.stringify(fullState(nk, ctx.userId!));

const rpcCharacterCreate: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const uid = ctx.userId!;
  if (readObj(nk, "character", "main", uid)) throw err("لديك شخصية بالفعل");
  const p = JSON.parse(payload || "{}");
  const display = String(p.name || "").normalize("NFC").replace(/\s+/g, " ").trim();
  if (!NAME_RE.test(display)) throw err("الاسم يقبل الحروف العربية أو اللاتينية والأرقام فقط (3 إلى 20)");
  const key = nameKey(display);
  if (BANNED.some(b => key.indexOf(nameKey(b)) >= 0)) throw err("هذا الاسم غير مسموح");
  // unique index: object owned by the system user, key = folded name. version "*" = only create if absent.
  try {
    nk.storageWrite([{ collection: "names", key, userId: SYSTEM_USER, value: { user_id: uid }, permissionRead: 0, permissionWrite: 0, version: "*" }]);
  } catch (e) { throw err("هذا الاسم مستخدم، اختر اسماً آخر", nkruntime.Codes.ALREADY_EXISTS); }
  const gender = p.gender === "f" ? "f" : "m";
  const model = Math.max(0, Math.min(4, Number(p.model) | 0));
  writeObj(nk, "character", "main", uid, { name: display, name_key: key, gender, model, created_at: now(),
    pos: null, level: 1, playtime_s: 0, v: 1 }, 2);
  nk.accountUpdateId(uid, null, display, null, null, "ar", null, null);   // display_name = character name
  nk.walletUpdate(uid, { dzd: START_MONEY }, { reason: "start_money" }, true);
  return JSON.stringify(fullState(nk, uid));
};

const rpcJobApply: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const uid = ctx.userId!;
  rateLimit(nk, uid, "job_apply", 5, 3600);
  const e = getEmployment(nk, uid);
  if (e.job_id) throw err("أنت موظف بالفعل");
  if (!readObj(nk, "character", "main", uid)) throw err("أنشئ شخصيتك أولاً");
  // v1: instant hiring as trainee (no waiting for a human). The leader can fire. Later: applications queue.
  const ne = emptyEmployment();
  ne.job_id = JOB_HOSPITAL; ne.rank = 0; ne.hired_at = now(); ne.hired_by = "auto";
  putEmployment(nk, uid, ne);
  audit(nk, uid, uid, "hire", { rank: 0 });
  return JSON.stringify(fullState(nk, uid));
};

const rpcJobQuit: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const uid = ctx.userId!;
  const e = getEmployment(nk, uid);
  if (!e.job_id) throw err("لست موظفاً");
  if (e.rank === 5) throw err("القائد لا يستقيل من هنا، تواصل مع الإدارة");
  audit(nk, uid, uid, "quit", { rank: e.rank });
  putEmployment(nk, uid, emptyEmployment());
  signalCity(nk, { type: "reload", uid });
  return JSON.stringify(fullState(nk, uid));
};

const rpcDutySet: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const uid = ctx.userId!;
  rateLimit(nk, uid, "duty", 20, 600);
  const on = !!JSON.parse(payload || "{}").on;
  const e = getEmployment(nk, uid);
  if (!e.job_id) throw err("لست موظفاً في المستشفى");
  if (on) {
    // must stand at the lockers: the city match knows the last ACCEPTED position of the player
    const r = signalCity(nk, { type: "near", uid, p: LOCKERS });
    if (r !== "yes") throw err("بدّل ملابسك في غرفة الملابس لبدء المناوبة");
  }
  e.on_duty = on;
  if (!on) e.duty_active_s = 0;
  putEmployment(nk, uid, e);
  signalCity(nk, { type: "reload", uid });
  return JSON.stringify(fullState(nk, uid));
};

// leader / chief: promote, demote, fire. Target by user id (UI lists on-duty staff from the match).
const rpcStaffSetRank: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const uid = ctx.userId!;
  const p = JSON.parse(payload || "{}");
  const me = getEmployment(nk, uid), t = getEmployment(nk, String(p.target));
  const newRank = Number(p.rank);
  if (!t.job_id) throw err("هذا اللاعب ليس موظفاً");
  if (me.rank < 4 || t.rank >= me.rank) throw err("لا تملك صلاحية لهذا", nkruntime.Codes.PERMISSION_DENIED);
  if (newRank >= me.rank && me.rank !== 5) throw err("لا يمكنك الترقية إلى رتبتك أو أعلى", nkruntime.Codes.PERMISSION_DENIED);
  if (newRank === 5) throw err("تعيين القائد من صلاحيات الإدارة فقط", nkruntime.Codes.PERMISSION_DENIED);
  if (newRank < 0) {
    if (me.rank !== 5) throw err("الفصل من صلاحيات القائد فقط", nkruntime.Codes.PERMISSION_DENIED);
    putEmployment(nk, String(p.target), emptyEmployment());
  } else {
    t.rank = newRank; putEmployment(nk, String(p.target), t);
  }
  audit(nk, uid, String(p.target), newRank < 0 ? "fire" : "set_rank", { from: t.rank, to: newRank });
  signalCity(nk, { type: "reload", uid: String(p.target) });
  return JSON.stringify({ ok: true });
};

// task completions are validated by the city match (it owns patients/calls and positions)
const rpcTreatDone: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const p = JSON.parse(payload || "{}");
  const r = signalCity(nk, { type: "treat_done", uid: ctx.userId, id: Number(p.id), wrong: Number(p.wrong) | 0 });
  if (r !== "ok") throw err(r || "تعذّر تسجيل العلاج");
  return JSON.stringify(fullState(nk, ctx.userId!));
};

// one-time import of the single-player save, heavily clamped (offline data can be edited by anyone)
const rpcImportOffline: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const uid = ctx.userId!;
  if (readObj(nk, "flags", "imported", uid)) throw err("تم استيراد التقدّم من قبل");
  const s = JSON.parse(payload || "{}");
  const money = Math.max(0, Math.min(20000, Number(s.money) | 0)) ;
  const e = getEmployment(nk, uid);
  if (!e.job_id && s.job_id === JOB_HOSPITAL) {
    e.job_id = JOB_HOSPITAL; e.rank = Math.max(0, Math.min(1, Number(s.rank) | 0)); e.xp = Math.min(150, Number(s.xp) | 0);
    e.hired_at = now(); e.hired_by = "offline_import"; putEmployment(nk, uid, e);
  }
  if (money > START_MONEY) nk.walletUpdate(uid, { dzd: money - START_MONEY }, { reason: "offline_import" }, true);
  writeObj(nk, "flags", "imported", uid, { at: now() }, 0);
  return JSON.stringify(fullState(nk, uid));
};

// ================================================================ password reset (Nakama has no built-in flow)
// Mail goes through an HTTP e-mail API (e.g. Brevo / Resend free tier); the key is in runtime.env, never in the APK.
const rpcPwResetRequest: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  rateLimit(nk, ctx.userId!, "pw_reset", 3, 3600);
  const email = String(JSON.parse(payload || "{}").email || "").trim().toLowerCase();
  const rows = nk.sqlQuery("SELECT id FROM users WHERE email = $1", [email]);
  // same answer whether or not the address exists (no account enumeration)
  if (rows.length) {
    const code = String(100000 + Math.floor(Math.random() * 900000));   // TODO: crypto-strong random if the runtime offers one
    writeObj(nk, "pw_reset", nk.sha256Hash(email), SYSTEM_USER,
      { uid: rows[0].id, code_hash: nk.sha256Hash(code + email), exp: now() + 900, tries: 0 }, 0);
    sendMail(ctx, nk, logger, email, "رمز استعادة كلمة المرور - مدينتي 3D",
      `رمزك هو: ${code}\nصالح لمدة 15 دقيقة. إذا لم تطلبه، تجاهل هذه الرسالة.`);
  }
  return JSON.stringify({ ok: true });
};

const rpcPwResetConfirm: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  const p = JSON.parse(payload || "{}");
  const email = String(p.email || "").trim().toLowerCase(), code = String(p.code || ""), pw = String(p.password || "");
  if (pw.length < 8 || pw.length > 128) throw err("كلمة المرور يجب أن تكون 8 أحرف على الأقل");
  const key = nk.sha256Hash(email);
  const o = readObj(nk, "pw_reset", key, SYSTEM_USER);
  if (!o || o.exp < now() || o.tries >= 5) throw err("الرمز منتهي الصلاحية، اطلب رمزاً جديداً");
  if (o.code_hash !== nk.sha256Hash(code + email)) {
    o.tries++; writeObj(nk, "pw_reset", key, SYSTEM_USER, o, 0);
    throw err("الرمز غير صحيح");
  }
  // store a bcrypt hash exactly like Nakama's own email auth does. Writing users.password directly is the
  // simplest path; ALTERNATIVE without SQL: nk.linkCustom(temp) -> nk.unlinkEmail -> nk.linkEmail(new pw) -> nk.unlinkCustom.
  nk.sqlExec("UPDATE users SET password = convert_to($1, 'UTF8'), update_time = now() WHERE id = $2", [nk.bcryptHash(pw), o.uid]);
  nk.storageDelete([{ collection: "pw_reset", key, userId: SYSTEM_USER }]);
  nk.sessionLogout(o.uid);                       // old sessions on other phones are revoked
  audit(nk, o.uid, o.uid, "pw_reset", {});
  return JSON.stringify({ ok: true });
};

function sendMail(ctx: nkruntime.Context, nk: nkruntime.Nakama, logger: nkruntime.Logger, to: string, subject: string, text: string) {
  const apiKey = ctx.env["MAIL_API_KEY"];
  if (!apiKey) { logger.warn("MAIL_API_KEY missing, reset code not sent"); return; }
  // Brevo transactional API shape; swap for Resend etc. if chosen
  const body = JSON.stringify({ sender: { name: "مدينتي 3D", email: ctx.env["MAIL_FROM"] }, to: [{ email: to }], subject, textContent: text });
  const res = nk.httpRequest("https://api.brevo.com/v3/smtp/email", "post", { "api-key": apiKey, "content-type": "application/json" }, body, 8000);
  if (res.code >= 300) logger.error("mail failed %d %s", res.code, res.body);
}

// ================================================================ city match (one per shard)
// v1: JSON messages. MOVE payload [x, y, z, yaw, flags] (flags: 1 = in car). Phase 5b switches to binary (17 bytes).
type P = { presence: nkruntime.Presence; pos: number[]; last: number; lastMove: number; inCar: boolean; emp: Employment; payAcc: number };
type CityState = { players: { [uid: string]: P }; patients: any[]; nextPid: number };

function cityMatchId(nk: nkruntime.Nakama): string | null {
  const m = nk.matchList(1, true, "city");
  return m.length ? m[0].matchId : null;
}
function signalCity(nk: nkruntime.Nakama, data: any): string {
  const id = cityMatchId(nk);
  if (!id) return "no_match";
  return nk.matchSignal(id, JSON.stringify(data));
}
function local(p: number[]) { return [p[0] - HOSP_POS.x, p[1] - HOSP_POS.y, p[2] - HOSP_POS.z]; }
function zoneMinRank(p: number[]): number {
  const l = local(p);
  for (const z of STAFF_ZONES)
    if (l[0] > z[0] && l[1] > z[1] && l[2] > z[2] && l[0] < z[3] && l[1] < z[4] && l[2] < z[5]) return z[6];
  return -1;
}

const matchInit: nkruntime.MatchInitFunction<CityState> = (ctx, logger, nk, params) => ({
  state: { players: {}, patients: [], nextPid: 1 }, tickRate: 10, label: "city",
});

const matchJoinAttempt: nkruntime.MatchJoinAttemptFunction<CityState> = (ctx, logger, nk, d, tick, state, presence, meta) => {
  const ch = readObj(nk, "character", "main", presence.userId);
  return { state, accept: !!ch, rejectMessage: ch ? undefined : "no character" };
};

const matchJoin: nkruntime.MatchJoinFunction<CityState> = (ctx, logger, nk, d, tick, state, presences) => {
  for (const pr of presences) {
    const ch = readObj(nk, "character", "main", pr.userId) || {};
    const emp = getEmployment(nk, pr.userId);
    emp.on_duty = false;                               // every session starts off duty
    state.players[pr.userId] = { presence: pr, pos: ch.pos || [0, 20, 0], last: tick, lastMove: tick, inCar: false, emp, payAcc: emp.duty_active_s || 0 };
  }
  return { state };
};

const matchLeave: nkruntime.MatchLeaveFunction<CityState> = (ctx, logger, nk, d, tick, state, presences) => {
  for (const pr of presences) {
    const p = state.players[pr.userId];
    if (!p) continue;
    const ch = readObj(nk, "character", "main", pr.userId);
    if (ch) { ch.pos = p.pos; writeObj(nk, "character", "main", pr.userId, ch, 2); }
    p.emp.on_duty = false; p.emp.duty_active_s = 0; putEmployment(nk, pr.userId, p.emp);
    delete state.players[pr.userId];
  }
  return { state };
};

const matchLoop: nkruntime.MatchLoopFunction<CityState> = (ctx, logger, nk, d, tick, state, messages) => {
  // 1. movement: accept if speed is plausible and the zone is allowed, otherwise correct the client
  for (const m of messages) {
    const p = state.players[m.sender.userId];
    if (!p || m.opCode !== OP.MOVE) continue;
    let v: number[];
    try { v = JSON.parse(nk.binaryToString(m.data)); } catch (e) { continue; }
    const dt = Math.max(0.1, (tick - p.last) / 10);
    const dist = Math.hypot(v[0] - p.pos[0], v[2] - p.pos[2]);
    const inCar = (v[4] & 1) === 1;
    const zr = zoneMinRank(v);
    const allowed = zr < 0 || (p.emp.job_id === JOB_HOSPITAL && p.emp.rank >= zr);
    if (dist / dt > (inCar ? MAX_CAR : MAX_WALK) * 1.3 + 2 || !allowed) {
      d.broadcastMessage(OP.CORRECT, JSON.stringify(p.pos), [p.presence], null, true);
      continue;
    }
    if (dist > 0.3) p.lastMove = tick;
    p.pos = [v[0], v[1], v[2], v[3]]; p.inCar = inCar; p.last = tick;
  }
  // 2. snapshots: each player gets only players within 150 m (interest management), 10 Hz
  const list = Object.keys(state.players).map(k => state.players[k]);
  for (const me of list) {
    const near = list.filter(o => o !== me && Math.hypot(o.pos[0] - me.pos[0], o.pos[2] - me.pos[2]) < 150)
      .map(o => [o.presence.userId, Math.round(o.pos[0] * 20) / 20, Math.round(o.pos[1] * 20) / 20, Math.round(o.pos[2] * 20) / 20, Math.round((o.pos[3] || 0) * 100) / 100, o.inCar ? 1 : 0]);
    if (near.length) d.broadcastMessage(OP.SNAPSHOT, JSON.stringify(near), [me.presence], null, false);
  }
  // 3. once per second: paychecks for active on-duty staff
  if (tick % 10 === 0) {
    for (const p of list) {
      if (!p.emp.on_duty || tick - p.lastMove > AFK_LIMIT * 10) continue;
      p.payAcc += 1;
      if (p.payAcc >= PAY_INTERVAL) {
        p.payAcc -= PAY_INTERVAL;
        const sal = RANKS[p.emp.rank].salary;
        nk.walletUpdate(p.presence.userId, { dzd: sal }, { reason: "salary", rank: p.emp.rank }, true);
        p.emp.stats.paychecks++; p.emp.duty_active_s = 0; putEmployment(nk, p.presence.userId, p.emp);
        d.broadcastMessage(OP.TOAST, JSON.stringify({ t: "استلمت راتبك: " + sal + " دج" }), [p.presence], null, true);
      }
    }
    // TODO phase 6: spawn patients/calls here like activities.gd and broadcast OP.PATIENTS / OP.CALL to on-duty staff
  }
  return { state };
};

const matchSignal: nkruntime.MatchSignalFunction<CityState> = (ctx, logger, nk, d, tick, state, data) => {
  const s = JSON.parse(data);
  const p = state.players[s.uid];
  switch (s.type) {
    case "reload":
      if (p) { const acc = p.emp.on_duty ? p.payAcc : 0; p.emp = getEmployment(nk, s.uid); p.payAcc = p.emp.on_duty ? acc : 0; }
      return { state, data: "ok" };
    case "near": {
      if (!p) return { state, data: "no" };
      const l = local(p.pos);
      return { state, data: Math.hypot(l[0] - s.p.x, l[2] - s.p.z) < s.p.r && Math.abs(l[1] - s.p.y) < 2 ? "yes" : "no" };
    }
    case "treat_done": {
      const pat = state.patients.find(x => x.id === s.id);
      if (!p || !pat) return { state, data: "المريض غير موجود" };
      if (!p.emp.on_duty || p.emp.rank < pat.min_rank) return { state, data: "غير مسموح" };
      if (tick - pat.started < pat.steps * 10 * 1.0) return { state, data: "العلاج أسرع من اللازم" };   // >= 1 s per step
      state.patients = state.patients.filter(x => x !== pat);
      const k = Math.max(0.2, 1 - 0.2 * s.wrong);
      nk.walletUpdate(s.uid, { dzd: Math.floor(pat.pay * k) }, { reason: "patient", id: pat.id }, true);
      p.emp.xp += Math.floor(pat.xp * k); p.emp.stats.patients++; p.lastMove = tick;
      if (RANKS[p.emp.rank + 1] && RANKS[p.emp.rank + 1].auto && p.emp.xp >= RANKS[p.emp.rank + 1].xp) p.emp.rank++;
      putEmployment(nk, s.uid, p.emp);
      return { state, data: "ok" };
    }
  }
  return { state, data: "" };
};

const matchTerminate: nkruntime.MatchTerminateFunction<CityState> = (ctx, logger, nk, d, tick, state, grace) => ({ state });

// the client asks for the city match id, then joins it on the socket. Created lazily (creating matches inside
// InitModule is not relied on).
const rpcCityJoin: nkruntime.RpcFunction = (ctx, logger, nk, payload) => {
  let id = cityMatchId(nk);
  if (!id) id = nk.matchCreate("city", {});
  return JSON.stringify({ match_id: id });
};

// ================================================================ init
function InitModule(ctx: nkruntime.Context, logger: nkruntime.Logger, nk: nkruntime.Nakama, initializer: nkruntime.Initializer) {
  initializer.registerRpc("state_get", rpcStateGet);
  initializer.registerRpc("character_create", rpcCharacterCreate);
  initializer.registerRpc("job_apply", rpcJobApply);
  initializer.registerRpc("job_quit", rpcJobQuit);
  initializer.registerRpc("duty_set", rpcDutySet);
  initializer.registerRpc("staff_set_rank", rpcStaffSetRank);
  initializer.registerRpc("treat_done", rpcTreatDone);
  initializer.registerRpc("import_offline_save", rpcImportOffline);
  initializer.registerRpc("pw_reset_request", rpcPwResetRequest);
  initializer.registerRpc("pw_reset_confirm", rpcPwResetConfirm);
  initializer.registerMatch<CityState>("city", { matchInit, matchJoinAttempt, matchJoin, matchLeave, matchLoop, matchSignal, matchTerminate });
  initializer.registerRpc("city_join", rpcCityJoin);
  logger.info("Madinati3D module loaded");
}
// Nakama's JS runtime finds InitModule by name; keep a reference so the bundler does not drop it
!InitModule && InitModule.bind(null);
