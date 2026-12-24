# jobs_data.gd - static tables for the jobs system (Godot 4.8). DRAFT, not wired into the game yet.
# Intended location: res://jobs/jobs_data.gd   (used with preload, no class_name so no global name clash)
#
# All hospital positions are in HOSPITAL-LOCAL Godot coordinates, i.e. relative to main.HOSP_POS
# (x = east, y = up, z = south). They were read from world/tokyo/hospital.glb and hospital_props.glb
# node/mesh positions; the ones marked "calibrate" must be checked once in the game with --shot.
extends RefCounted

const JOB_HOSPITAL := "hospital"

# ---------------------------------------------------------------- ranks (index = rank level)
# salary  = dinars per paycheck (one paycheck every PAY_INTERVAL seconds of ACTIVE duty)
# xp      = experience needed to reach this rank (-1 = appointed only, never automatic)
# sp_auto = in single-player the rank is reached automatically at that xp
const RANKS := [
	{"id": "trainee",   "name": "مسعف متدرب",  "name_f": "مسعفة متدربة", "salary": 600,  "xp": 0,    "sp_auto": true,
		"uniform": Color(0.62, 0.82, 0.95)},     # light blue scrubs
	{"id": "paramedic", "name": "مسعف",        "name_f": "مسعفة",        "salary": 900,  "xp": 100,  "sp_auto": true,
		"uniform": Color(0.10, 0.20, 0.45)},     # dark blue + reflective stripe (stripe = later texture)
	{"id": "nurse",     "name": "ممرض",        "name_f": "ممرضة",        "salary": 1200, "xp": 300,  "sp_auto": true,
		"uniform": Color(0.45, 0.75, 0.62)},     # green scrubs
	{"id": "doctor",    "name": "طبيب",        "name_f": "طبيبة",        "salary": 1800, "xp": 800,  "sp_auto": true,
		"uniform": Color(0.95, 0.95, 0.95)},     # white coat
	{"id": "chief",     "name": "رئيس الأطباء", "name_f": "رئيسة الأطباء", "salary": 2500, "xp": 2000, "sp_auto": true,
		"uniform": Color(0.97, 0.97, 0.97)},     # white coat + badge
	{"id": "leader",    "name": "القائد",       "name_f": "القائدة",       "salary": 3200, "xp": -1,   "sp_auto": false,
		"uniform": Color(0.12, 0.13, 0.16)},     # dark suit: hospital director (one per server, appointed by admins)
]

const PAY_INTERVAL := 600.0      # seconds of active duty per paycheck (10 min)
const AFK_LIMIT := 180.0         # no movement and no task for this long = the paycheck timer pauses
const START_MONEY := 5000        # dinars for a new character

# ---------------------------------------------------------------- permissions: minimum rank level
# Access permissions (doors, lift, garage) work whenever the player is employed (staff badge),
# activity permissions (ambulance, treat_*) also need on_duty = true.
const PERM_MIN_RANK := {
	"staff": 0,          # any hospital employee: replaces the old is_staff() stub
	"lift_1": 0,         # first floor (administration / staff)
	"lift_-1": 0,        # garage level on foot
	"door_staff": 0,     # locker rooms, staff corridors, gym
	"door_treat": 0,     # treatment rooms R1-R3
	"garage": 1,         # barrier + roll door for VEHICLES (on foot use the lift)
	"ambulance": 1,      # take the mobile medical unit
	"door_lab": 2,
	"door_ward": 2,
	"door_or": 3,        # operating rooms
	"door_admin": 3,     # first floor offices
	"door_chief": 4,     # director's office
	"hire": 4,           # online: accept applications, promote up to nurse
	"promote": 4,
	"fire": 5,           # online: leader only
	"appoint_chief": 5,
}
const DUTY_PERMS := ["ambulance"]

# ---------------------------------------------------------------- swing doors SD_<id>_<A|B|S>_<n|p> -> zone
# A/B/S in the node name is only the leaf type (double/single). The zone is decided here, by door id,
# from the door positions in hospital_props.glb. "public" doors always open.
const DOOR_ZONE := {
	0: "public",                                         # lobby -> west corridor (pharmacy side)       (-11.9, 0, -6.1)
	1: "treat", 2: "treat", 3: "treat", 4: "treat",      # treatment rooms along z = -17.5 (stretchers at z = -21.4)
	5: "lab", 6: "lab",                                  # between R3 and the OR (carts / lab)        calibrate
	7: "or", 8: "or",                                    # operating rooms 1 and 2 (Sign_Op above them)
	9: "chief",                                          # first floor, nearest the director's desk   calibrate
	10: "admin", 11: "admin", 12: "admin", 13: "admin",  # first floor offices
	14: "staff",                                         # first floor east double door (gym / staff)
	15: "staff",                                         # ground east double door (ward + locker room wing)
	16: "staff", 17: "staff",                            # locker room (lockers at x 13-19, z 3.4)
	18: "ward", 19: "ward", 20: "ward",                  # ward rooms (beds at z = -10)
	21: "staff", 22: "staff",                            # garage level corridor doors
}

# ---------------------------------------------------------------- job points (hospital-local)
const POINTS := {
	"reception": {"pos": Vector3(-6.0, 0.0, 0.3), "r": 2.2, "label": "مكتب الاستقبال",           # under Sign_Recep (-6, 2.8, -1.5)  calibrate
		"icon": "desk"},
	"lockers":   {"pos": Vector3(16.0, 0.0, 1.6), "r": 2.5, "label": "غرفة الملابس - المناوبة",   # ground floor lockers x 13-19, z 3.4
		"icon": "locker"},
	"mmu":       {"pos": Vector3(-9.0, -4.6, -4.2), "r": 2.5, "label": "الوحدة الطبية المتنقلة",  # garage, beside the Road_ER bay   calibrate
		"icon": "ambulance"},
}
const AMBULANCE_SPAWN := {"pos": Vector3(-4.2, -3.9, -4.2), "ry": 0.0}       # on the garage Road_ER marking   calibrate
const ER_DROP := [Vector3(30.0, 0.0, 23.5), Vector3(-4.2, -4.6, -4.2)]      # outside ER bay (Road_ER, Sign_ER) and garage bay
const ER_DROP_R := 12.0

# treatment places for NPC patients (stretchers / beds): [local position, facing yaw, room door id, required zone]
const BEDS := [
	{"pos": Vector3(-17.8, 0.0, -21.4), "ry": 0.0, "room": "غرفة العلاج 1", "zone": "treat"},
	{"pos": Vector3(-10.8, 0.0, -21.4), "ry": 0.0, "room": "غرفة العلاج 2", "zone": "treat"},
	{"pos": Vector3(-3.8, 0.0, -21.4),  "ry": 0.0, "room": "غرفة العلاج 3", "zone": "treat"},
	{"pos": Vector3(9.2, 0.0, -10.0),   "ry": PI,  "room": "جناح المرضى - سرير 1", "zone": "ward"},
	{"pos": Vector3(13.1, 0.0, -10.0),  "ry": PI,  "room": "جناح المرضى - سرير 2", "zone": "ward"},
	{"pos": Vector3(11.5, 0.0, -22.0),  "ry": 0.0, "room": "غرفة العمليات 1", "zone": "or"},
	{"pos": Vector3(18.4, 0.0, -22.0),  "ry": 0.0, "room": "غرفة العمليات 2", "zone": "or"},
]

# ---------------------------------------------------------------- treatment steps and cases
const STEPS := {
	"check":   "فحص العلامات الحيوية",
	"clean":   "تعقيم الجرح",
	"bandage": "وضع ضماد",
	"meds":    "إعطاء الدواء",
	"xray":    "تصوير بالأشعة",
	"splint":  "تثبيت بجبيرة",
	"ecg":     "تخطيط القلب",
	"oxygen":  "قناع الأكسجين",
	"cpr":     "إنعاش قلبي رئوي",
	"surgery": "عملية جراحية",
}
# min_rank: lowest rank that may treat it; zone: which kind of bed it needs; pay/xp: reward
const CASES := [
	{"id": "fever",    "name": "حمى وصداع",       "steps": ["check", "meds"],              "min_rank": 0, "zone": "treat", "pay": 150, "xp": 8},
	{"id": "cut",      "name": "جرح في اليد",      "steps": ["check", "clean", "bandage"],  "min_rank": 0, "zone": "treat", "pay": 200, "xp": 10},
	{"id": "fracture", "name": "كسر في الذراع",    "steps": ["check", "xray", "splint"],    "min_rank": 2, "zone": "treat", "pay": 350, "xp": 18},
	{"id": "asthma",   "name": "ضيق في التنفس",    "steps": ["check", "oxygen", "meds"],    "min_rank": 2, "zone": "ward",  "pay": 350, "xp": 18},
	{"id": "chest",    "name": "ألم في الصدر",     "steps": ["check", "ecg", "meds"],       "min_rank": 3, "zone": "ward",  "pay": 500, "xp": 25},
	{"id": "appendix", "name": "التهاب الزائدة",   "steps": ["check", "xray", "surgery"],   "min_rank": 3, "zone": "or",    "pay": 800, "xp": 40},
]
# street emergencies for the mobile medical unit
const CALL_CASES := [
	{"id": "car_crash", "name": "حادث سير",         "steps": ["check", "bandage", "splint"], "pay": 600, "xp": 25},
	{"id": "faint",     "name": "شخص فاقد للوعي",   "steps": ["check", "oxygen"],            "pay": 450, "xp": 20},
	{"id": "cardiac",   "name": "توقف القلب",        "steps": ["check", "cpr", "oxygen"],     "pay": 900, "xp": 35},
]
const CALL_TIME := 420.0          # seconds to reach the patient AND bring them back
const STEP_HOLD := 1.1            # seconds a step button is held (progress ring)
const WRONG_STEP_PENALTY := 0.2   # each wrong step removes 20 % of the reward

static func rank_name(level: int, female := false) -> String:
	if level < 0 or level >= RANKS.size(): return "مواطن"
	return RANKS[level]["name_f"] if female else RANKS[level]["name"]

static func xp_for_next(level: int) -> int:
	if level + 1 >= RANKS.size() or int(RANKS[level + 1]["xp"]) < 0: return -1
	return int(RANKS[level + 1]["xp"])
