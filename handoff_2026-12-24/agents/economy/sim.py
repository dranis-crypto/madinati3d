#!/usr/bin/env python3
"""Madinati3D economy simulator.

Reads economy.json (next to this file), validates it, simulates player
profiles (casual 1 h/day, hardcore 5 h/day, optional stress test) day by day,
and writes charts + CSV into charts/.

Usage:
    python3 sim.py                 # validate + simulate 120 days + charts
    python3 sim.py --days 60
    python3 sim.py --check         # validation only
    python3 sim.py --sp            # single-player (server price floor off)
    python3 sim.py --no-charts

Deterministic: uses expected values, no random numbers.
Only the standard library + matplotlib (charts are skipped if missing).
Chart labels are English on purpose: matplotlib does not shape Arabic text
without extra packages (arabic_reshaper + python-bidi).
"""
import argparse
import csv
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------- helpers

def round_half_up(x, step):
    return int(math.floor(x / step + 0.5)) * step


def geo(a, b, r, n):
    """a * (b/a)^(r/(n-1))"""
    if n <= 1:
        return float(a)
    return a * (b / a) ** (r / (n - 1))


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def fmt(x):
    return "{:,.0f}".format(x)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- validation

class Checker:
    def __init__(self):
        self.ok = 0
        self.warnings = []

    def check(self, cond, msg):
        if cond:
            self.ok += 1
        else:
            self.warnings.append(msg)

    def report(self):
        print("== validation: {} checks OK, {} warnings".format(self.ok, len(self.warnings)))
        for w in self.warnings:
            print("   WARN:", w)
        return len(self.warnings) == 0


def validate(eco):
    c = Checker()
    for key in ("currency", "start", "factions", "jobs", "licences", "side_jobs",
                "vehicles", "homes", "running_costs", "taxes", "sim"):
        c.check(key in eco, "missing top-level key '{}'".format(key))

    # factions: formula tables
    fx = eco["factions"]
    W0, Wt, H0, Ht = fx["W0"], fx["Wtop"], fx["H0"], fx["Htop"]
    cap = fx["auto_promotion_max_hourly"]
    wstep = eco["rounding"]["wage_step"]
    hstep = eco["rounding"]["hourly_target_step"]
    for f in fx["list"]:
        n = f["rank_count"]
        c.check(10 <= n <= 12, "{}: rank_count {} outside 10-12".format(f["id"], n))
        c.check(len(f["ranks"]) == n, "{}: {} ranks listed, rank_count {}".format(f["id"], len(f["ranks"]), n))
        last_auto = -1
        for rk in f["ranks"]:
            r = rk["order"]
            w = round_half_up(geo(W0, Wt, r, n), wstep)
            h = round_half_up(geo(H0, Ht, r, n), hstep)
            c.check(rk["wage_per_10min"] == w, "{}.{}: wage {} but formula gives {}".format(
                f["id"], rk["id"], rk["wage_per_10min"], w))
            c.check(rk["hourly_target"] == h, "{}.{}: hourly_target {} but formula gives {}".format(
                f["id"], rk["id"], rk["hourly_target"], h))
            c.check(h - 6 * w >= 0, "{}.{}: task income target negative".format(f["id"], rk["id"]))
            if rk["auto"]:
                c.check(h <= cap, "{}.{}: auto rank above {}/h".format(f["id"], rk["id"], cap))
                last_auto = r
            else:
                c.check(rk.get("slots", 0) > 0, "{}.{}: appointed rank without slots".format(f["id"], rk["id"]))
        c.check(last_auto == f["auto_max_order"], "{}: auto_max_order {} but last auto rank is {}".format(
            f["id"], f["auto_max_order"], last_auto))
        c.check(f["auto_max_order"] < len(fx["auto_rank_duty_hours"]),
                "{}: auto_rank_duty_hours too short".format(f["id"]))

    # jobs
    jb = eco["jobs"]
    for r in range(jb["rank_count"]):
        w = round_half_up(geo(jb["J0"], jb["Jtop"], r, jb["rank_count"]), wstep)
        m = round(geo(1.0, jb["Jtop"] / jb["J0"], r, jb["rank_count"]), 3)
        c.check(jb["wage_per_10min"][r] == w, "jobs: wage r{} {} but formula gives {}".format(r, jb["wage_per_10min"][r], w))
        c.check(abs(jb["task_multiplier"][r] - m) < 0.0015, "jobs: multiplier r{} {} vs {}".format(r, jb["task_multiplier"][r], m))
    for j in jb["list"]:
        c.check(j["task_base_pay"] * j["tasks_per_hour_est"] == j["task_base_per_hour"],
                "job {}: base_pay x tasks/h != task_base_per_hour".format(j["id"]))
        top = 6 * jb["wage_per_10min"][-1] + j["task_base_per_hour"] * jb["task_multiplier"][-1]
        c.check(top <= jb["max_hourly_r9"] + 1, "job {}: rank 9 hourly {} > {}".format(j["id"], fmt(top), jb["max_hourly_r9"]))
        for lic in j["licence"]:
            c.check(lic in eco["licences"]["list"], "job {}: unknown licence {}".format(j["id"], lic))

    # side jobs: tables
    for aid, a in eco["side_jobs"]["activities"].items():
        table = a.get("catch_table") or a.get("drop_table")
        if table:
            tot = sum(e["weight"] for e in table)
            c.check(abs(tot - 100) < 1e-6, "{}: table weights sum {} (want 100)".format(aid, tot))
            ev = sum(e["weight"] / 100.0 * e["price"] for e in table)
            key = "ev_per_catch" if "catch_table" in a else "ev_per_unit"
            c.check(abs(ev - a[key]) < 0.5, "{}: {} {} but table gives {:.1f}".format(aid, key, a[key], ev))
            rate = a.get("catches_per_hour") or a.get("units_per_hour") or a.get("logs_per_hour")
            c.check(abs(ev * rate - a["sale_value_per_hour"]) <= 0.02 * a["sale_value_per_hour"],
                    "{}: sale_value_per_hour {} vs EV*rate {:.0f}".format(aid, a["sale_value_per_hour"], ev * rate))
        c.check(a["licence"] in eco["licences"]["list"], "{}: unknown licence".format(aid))
    bands = eco["side_jobs"]["daily_diminishing_returns"]["bands"]
    c.check(bands[-1]["up_to"] is None, "DR: last band must be open-ended")

    # vehicles
    vl = eco["vehicles"]["list"]
    for vid, v in vl.items():
        c.check(v["licence"] in eco["licences"]["list"], "vehicle {}: unknown licence".format(vid))
        c.check(v["tier"] in eco["vehicles"]["tiers"], "vehicle {}: unknown tier".format(vid))
    prices = [v["price"] for v in vl.values()]
    c.check(min(prices) == 12000 and max(prices) == 2500000, "vehicle price range is not 12k..2.5M")

    # homes
    hm = eco["homes"]
    lo, hi = hm["district_mult_range"]
    for d, m in hm["district_mult"].items():
        c.check(lo <= m <= hi, "district {} multiplier {} outside range".format(d, m))
    for t, rng in hm["price_range"].items():
        base = hm["types"][t]["base"]
        pmin = round_half_up(base * lo * hm["size_mult_range"][0], eco["rounding"]["home_price_step"])
        pmax = round_half_up(base * hi * hm["size_mult_range"][1], eco["rounding"]["home_price_step"])
        c.check(rng == [pmin, pmax], "homes {}: price_range {} vs computed {}".format(t, rng, [pmin, pmax]))

    # cross-check with factions.json (read-only)
    fpath = eco["meta"].get("factions_source")
    if fpath and os.path.exists(fpath):
        world = load_json(fpath)
        wf = {f["id"]: f for f in world["factions"]}
        for f in fx["list"]:
            c.check(f["id"] in wf, "faction {} not in factions.json".format(f["id"]))
            if f["id"] not in wf:
                continue
            w = wf[f["id"]]
            c.check(w["rank_count"] == f["rank_count"], "{}: rank_count differs from factions.json".format(f["id"]))
            for rk, wr in zip(f["ranks"], w["ranks"]):
                c.check(rk["id"] == wr["id"], "{} order {}: id {} vs factions.json {}".format(f["id"], rk["order"], rk["id"], wr["id"]))
                if rk["auto"] and wr.get("appointed"):
                    c.warnings.append("{}.{}: economy says auto, factions.json says appointed".format(f["id"], rk["id"]))
                if (not rk["auto"]) and (not wr.get("appointed")):
                    print("   note: {}.{} is appointed for economy reasons (H > cap) but factions.json has appointed=false".format(
                        f["id"], rk["id"]))
        for wid in wf:
            c.check(any(f["id"] == wid for f in fx["list"]), "factions.json faction {} has no wages".format(wid))
    else:
        print("   note: factions.json not found, cross-check skipped")

    # cross-check with vehicles.json (read-only)
    vpath = eco["meta"].get("vehicles_source")
    if vpath and os.path.exists(vpath):
        vj = load_json(vpath)["vehicles"]
        svc = eco["vehicles"]["service_not_for_sale"]
        for vid, v in vj.items():
            known = vid in vl or vid in svc
            c.check(known, "vehicles.json '{}' has no price and is not marked service".format(vid))
            if vid in vl:
                c.check(vl[vid]["source_tier"] == v.get("tier"), "vehicle {}: source_tier {} vs vehicles.json {}".format(
                    vid, vl[vid]["source_tier"], v.get("tier")))
        for vid in vl:
            if vl[vid]["source_tier"] != "PROPOSED":
                c.check(vid in vj, "priced vehicle {} not in vehicles.json".format(vid))
    else:
        print("   note: vehicles.json not found, cross-check skipped")

    return c.report()


# ---------------------------------------------------------------- economy helpers

class Eco:
    def __init__(self, eco, single_player=False):
        self.d = eco
        self.sp = single_player
        self.fac = {f["id"]: f for f in eco["factions"]["list"]}
        self.jobs = {j["id"]: j for j in eco["jobs"]["list"]}
        self.side = eco["side_jobs"]["activities"]
        self.veh = eco["vehicles"]["list"]
        self.lic = eco["licences"]["list"]
        self.tools = eco["side_jobs"]["tools"]
        self.homes = eco["homes"]
        self.reg = eco["vehicles"]["registration_fee_pct"] / 100.0
        self.notary = eco["homes"]["notary_pct"] / 100.0

    def home_price(self, htype, district, size):
        t = self.homes["types"][htype]
        m = self.homes["district_mult"][district]
        s = clamp(size, *self.homes["size_mult_range"])
        return round_half_up(t["base"] * m * s, self.d["rounding"]["home_price_step"])

    def item_cost(self, item):
        kind, _, rest = item.partition(":")
        if kind == "licence":
            return self.lic[rest]["price"]
        if kind == "tool":
            return self.tools[rest]["price"]
        if kind == "vehicle":
            return self.veh[rest]["price"] * (1 + self.reg)
        if kind == "home":
            t, dist, size = rest.split(":")
            return self.home_price(t, dist, float(size)) * (1 + self.notary)
        raise ValueError("unknown item " + item)

    def job_rank(self, hours):
        r = 0
        for i, h in enumerate(self.d["jobs"]["rank_work_hours"]):
            if hours >= h:
                r = i
        return r

    def job_hourly(self, jid, rank):
        jb = self.d["jobs"]
        wage = 6 * jb["wage_per_10min"][rank]
        task = self.jobs[jid]["task_base_per_hour"] * jb["task_multiplier"][rank]
        return wage, task

    def faction_rank(self, fid, hours, appointed, has_car):
        f = self.fac[fid]
        auto = self.d["factions"]["auto_rank_duty_hours"]
        r = 0
        for i in range(f["auto_max_order"] + 1):
            if hours >= auto[i]:
                r = i
        if appointed and r == f["auto_max_order"]:
            base = auto[f["auto_max_order"]]
            acc = 0
            extra = self.d["sim"]["appointment_extra_hours"]
            for k in range(1, f["rank_count"] - f["auto_max_order"]):
                if k - 1 >= len(extra):
                    break
                acc += extra[k - 1]
                if hours >= base + acc:
                    r = f["auto_max_order"] + k
        if r >= 1 and not has_car and self.d["factions"].get("requires_licence_from_rank_1") == "car":
            r = 0
        return r

    def faction_hourly(self, fid, rank):
        rk = self.fac[fid]["ranks"][rank]
        wage = 6 * rk["wage_per_10min"]
        return wage, rk["hourly_target"] - wage


def apply_dr(progress, nominal, weight, bands):
    """Pay a side sale of `nominal` given today's DR progress. Returns (paid, new_progress)."""
    paid = 0.0
    remaining = nominal * weight
    for b in bands:
        hi = b["up_to"] if b["up_to"] is not None else float("inf")
        if remaining <= 0:
            break
        if progress < hi:
            take = min(hi - progress, remaining)
            paid += b["payout"] * take / weight
            remaining -= take
            progress += take
    return paid, progress


# ---------------------------------------------------------------- player

class Player:
    def __init__(self, E, pid, prof):
        self.E = E
        self.pid = pid
        self.p = prof
        self.cash = float(E.d["start"]["starting_cash"])
        self.licences = set()
        self.tools = set()
        self.vehicles = []          # vehicle ids
        self.homes = []             # dicts {type, district, size, price}
        self.job_hours = {}
        self.fac_hours = {}
        self.wish_idx = 0
        self.milestones = []
        self.rows = []
        self.catalog_done_day = None
        self.totals = {"faucet": 0.0, "recurring": 0.0, "purchases": 0.0, "resale": 0.0}

    # ---- ownership
    def has_licence(self, lic):
        if lic in self.licences:
            return True
        for l in self.licences:
            if lic in self.E.lic[l].get("covers", []):
                return True
        return False

    def garage_slots(self):
        s = self.E.d["vehicles"]["garage_slots_without_home"]
        for h in self.homes:
            s += self.E.homes["types"][h["type"]]["garage_slots"]
        return s

    def max_cargo(self):
        return max([self.E.veh[v]["cargo_kg"] for v in self.vehicles] or [0])

    def primary_vehicle(self):
        if not self.vehicles:
            return None
        return max(self.vehicles, key=lambda v: self.E.veh[v]["price"])

    def net_worth(self):
        bb = self.E.d["vehicles"]["dealer_buyback_pct"] / 100.0
        sb = self.E.homes["sell_back_pct"] / 100.0
        return (self.cash + sum(self.E.veh[v]["price"] * bb for v in self.vehicles)
                + sum(h["price"] * sb for h in self.homes))

    # ---- activity resolution
    def can_do(self, act):
        if act["type"] == "job":
            return all(self.has_licence(l) for l in self.E.jobs[act["id"]]["licence"])
        if act["type"] == "faction":
            return True
        if act["type"] == "side":
            a = self.E.side[act["id"]]
            return (self.has_licence(a["licence"]) and all(t in self.tools for t in a["tools"])
                    and self.max_cargo() >= a["min_cargo_kg"])
        return False

    # ---- buying
    def _sell_cheapest_vehicle(self, day):
        v = min(self.vehicles, key=lambda x: self.E.veh[x]["price"])
        amount = self.E.veh[v]["price"] * self.E.d["vehicles"]["dealer_buyback_pct"] / 100.0
        self.vehicles.remove(v)
        self.cash += amount
        self.totals["resale"] += amount
        self.milestones.append((day, "sold " + v))
        return amount

    def _sell_home(self, h, day, reconcile=True):
        amount = h["price"] * self.E.homes["sell_back_pct"] / 100.0
        self.homes.remove(h)
        self.cash += amount
        self.totals["resale"] += amount
        self.milestones.append((day, "sold home {}:{}".format(h["type"], h["district"])))
        if reconcile:
            self._fit_garage(day)
        return amount

    def _fit_garage(self, day):
        # garage shrank: sell the cheapest vehicles until they fit
        while len(self.vehicles) > self.garage_slots():
            self._sell_cheapest_vehicle(day)

    def try_buy(self, item, day):
        """Return True if bought or already owned, False if cannot afford / blocked."""
        E = self.E
        reserve = E.d["sim"]["reserve_cash"]
        kind, _, rest = item.partition(":")
        if kind == "licence":
            if rest in self.licences:
                return True
            for req in E.lic[rest].get("requires", []):
                if not self.has_licence(req):
                    return False
            cost = E.item_cost(item)
            if self.cash - cost < reserve and cost > 0:
                return False
            self.cash -= cost
            self.totals["purchases"] += cost
            self.licences.add(rest)
            self.milestones.append((day, item))
            return True
        if kind == "tool":
            if rest in self.tools:
                return True
            cost = E.item_cost(item)
            if self.cash - cost < reserve:
                return False
            self.cash -= cost
            self.totals["purchases"] += cost
            self.tools.add(rest)
            self.milestones.append((day, item))
            return True
        if kind == "vehicle":
            if rest in self.vehicles:
                return True
            v = E.veh[rest]
            extra = 0
            if not self.has_licence(v["licence"]):
                extra = E.lic[v["licence"]]["price"]
            cost = E.item_cost(item)
            resale = 0.0
            if len(self.vehicles) >= self.garage_slots() and self.vehicles:
                cheapest = min(self.vehicles, key=lambda x: E.veh[x]["price"])
                if E.veh[cheapest]["price"] >= v["price"]:
                    return False
                resale = E.veh[cheapest]["price"] * E.d["vehicles"]["dealer_buyback_pct"] / 100.0
            if self.cash + resale - cost - extra < reserve:
                return False
            if extra:
                self.try_buy("licence:" + v["licence"], day)
            if len(self.vehicles) >= self.garage_slots() and self.vehicles:
                self._sell_cheapest_vehicle(day)
            self.cash -= cost
            self.totals["purchases"] += cost
            self.vehicles.append(rest)
            self.milestones.append((day, item))
            return True
        if kind == "home":
            t, dist, size = rest.split(":")
            for h in self.homes:
                if h["type"] == t and h["district"] == dist:
                    return True
            price = E.home_price(t, dist, float(size))
            cost = price * (1 + E.notary)
            to_sell = None
            same_type = [h for h in self.homes if h["type"] == t]
            if len(same_type) >= E.homes["types"][t]["max_per_player"]:
                to_sell = min(same_type, key=lambda h: h["price"])
            elif len(self.homes) >= E.homes["max_homes_per_player"]:
                to_sell = min(self.homes, key=lambda h: h["price"])
            resale = to_sell["price"] * E.homes["sell_back_pct"] / 100.0 if to_sell else 0.0
            if self.cash + resale - cost < reserve:
                return False
            if to_sell:
                self._sell_home(to_sell, day, reconcile=False)
            self.cash -= cost
            self.totals["purchases"] += cost
            self.homes.append({"type": t, "district": dist, "size": float(size), "price": price})
            self._fit_garage(day)
            self.milestones.append((day, item))
            return True
        raise ValueError(item)

    def shop(self, day):
        wl = self.p["wishlist"]
        while self.wish_idx < len(wl):
            if self.try_buy(wl[self.wish_idx], day):
                self.wish_idx += 1
            else:
                return
        if not self.p.get("collect_after_wishlist"):
            return
        # collector: keep buying the cheapest unowned vehicle that is an upgrade
        while True:
            unowned = sorted([v for v, d in self.E.veh.items() if d["for_sale"] and v not in self.vehicles],
                             key=lambda v: self.E.veh[v]["price"])
            if len(self.vehicles) >= self.garage_slots() and self.vehicles:
                floor = min(self.E.veh[v]["price"] for v in self.vehicles)
                unowned = [v for v in unowned if self.E.veh[v]["price"] > floor]
            if not unowned:
                if self.catalog_done_day is None:
                    self.catalog_done_day = day
                    self.milestones.append((day, "catalogue exhausted (garage full of the best cars)"))
                return
            if not self.try_buy("vehicle:" + unowned[0], day):
                return

    # ---- one day
    def simulate_day(self, day):
        E = self.E
        S = E.d["sim"]
        beh = S["behaviour"]
        hours = self.p["hours_per_day"]
        eff = self.p["efficiency"]
        market = 1.0 if E.sp else S["market_mult_online"]
        bands = E.d["side_jobs"]["daily_diminishing_returns"]["bands"]
        soft_cap = E.d["duty"]["daily_paid_hours_soft_cap"]
        cap_mult = E.d["duty"]["after_soft_cap_wage_multiplier"]

        wages = tasks = side_paid = side_cost = 0.0
        paid_hours = 0.0
        side_hours = 0.0
        dr_progress = 0.0
        rank_label = []
        for act in self.p["activities"]:
            hrs = hours * act["share"]
            a = act if self.can_do(act) else self.p["fallback"]
            if a["type"] in ("job", "faction"):
                if a["type"] == "job":
                    r = E.job_rank(self.job_hours.get(a["id"], 0.0))
                    w, t = E.job_hourly(a["id"], r)
                    self.job_hours[a["id"]] = self.job_hours.get(a["id"], 0.0) + hrs
                else:
                    r = E.faction_rank(a["id"], self.fac_hours.get(a["id"], 0.0), self.p.get("appointed"),
                                       self.has_licence("car"))
                    w, t = E.faction_hourly(a["id"], r)
                    self.fac_hours[a["id"]] = self.fac_hours.get(a["id"], 0.0) + hrs
                full = max(0.0, min(hrs, soft_cap - paid_hours))
                over = hrs - full
                mult_hours = full + over * cap_mult
                wages += w * eff * mult_hours
                tasks += t * eff * mult_hours
                paid_hours += hrs
                rank_label.append("{}:{}".format(a["id"], r))
            else:
                sa = E.side[a["id"]]
                nominal = sa["sale_value_per_hour"] * market * eff * hrs
                paid, dr_progress = apply_dr(dr_progress, nominal, sa["dr_weight"], bands)
                side_paid += paid
                side_cost += sa["costs_per_hour"] * eff * hrs
                side_hours += hrs
                rank_label.append(a["id"])

        faucet = wages + tasks + side_paid

        # recurring sinks
        pv = self.primary_vehicle()
        km = 0.0
        fuel = repairs = 0.0
        if pv:
            km = (hours - side_hours) * beh["personal_km_per_hour"] + side_hours * beh["side_km_per_hour"]
            v = E.veh[pv]
            fuel = km * v["fuel_l_per_100km"] / 100.0 * E.d["running_costs"]["fuel_price_per_l"]
            # expected value: damage fraction accrued today x repair coefficient x list price
            # (repair_min applies per real repair event, not to the daily expectation)
            repairs = km / 100.0 * beh["damage_per_100km"] * E.d["running_costs"]["repair_coef"] * v["price"]
        fines = hours * beh["fines_per_hour"]
        hospital = hours * beh["hospital_per_hour"]
        upkeep = 0.0
        for h in self.homes:
            pct = E.homes["types"][h["type"]]["upkeep_pct_per_day"]
            upkeep += max(E.homes["upkeep"]["min_per_day"], h["price"] * pct / 100.0)
        vtax = 0.0
        for vid in self.vehicles:
            vtax += max(E.d["vehicles"]["daily_road_tax_min"],
                        E.veh[vid]["price"] * E.d["vehicles"]["daily_road_tax_pct"] / 100.0)
        recurring = side_cost + fuel + repairs + fines + hospital + upkeep + vtax

        self.cash += faucet - recurring
        self.totals["faucet"] += faucet
        self.totals["recurring"] += recurring

        purchases_before = self.totals["purchases"]
        resale_before = self.totals["resale"]
        self.shop(day)
        bought = self.totals["purchases"] - purchases_before
        sold = self.totals["resale"] - resale_before

        self.rows.append({
            "day": day, "cash": round(self.cash), "net_worth": round(self.net_worth()),
            "faucet": round(faucet), "wages": round(wages), "tasks": round(tasks), "side": round(side_paid),
            "recurring": round(recurring), "side_cost": round(side_cost), "fuel": round(fuel),
            "repairs": round(repairs), "fines": round(fines), "hospital": round(hospital),
            "upkeep": round(upkeep), "vehicle_tax": round(vtax),
            "purchases": round(bought), "resale": round(sold),
            "income_per_hour": round(faucet / hours) if hours else 0,
            "ranks": " ".join(rank_label), "vehicles": len(self.vehicles), "homes": len(self.homes),
        })


# ---------------------------------------------------------------- runner / output

def run(eco, days, single_player):
    E = Eco(eco, single_player)
    players = {}
    for pid, prof in eco["sim"]["profiles"].items():
        pl = Player(E, pid, prof)
        for d in range(1, days + 1):
            pl.simulate_day(d)
        players[pid] = pl
    return E, players


def write_outputs(E, players, outdir, report_days):
    outdir.mkdir(parents=True, exist_ok=True)
    lines = []
    for pid, pl in players.items():
        with open(outdir / "daily_{}.csv".format(pid), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(pl.rows[0].keys()))
            w.writeheader()
            w.writerows(pl.rows)
        lines.append("== {} ({})".format(pid, pl.p["label"]))
        for rd in report_days:
            if rd <= len(pl.rows):
                r = pl.rows[rd - 1]
                lines.append("  day {:>3}: cash {:>12}  net worth {:>12}  income/h {:>7}  recurring/day {:>8}  ranks [{}]".format(
                    rd, fmt(r["cash"]), fmt(r["net_worth"]), fmt(r["income_per_hour"]), fmt(r["recurring"]), r["ranks"]))
        t = pl.totals
        lines.append("  totals: earned {}  recurring sinks {}  purchases {}  resale back {}".format(
            fmt(t["faucet"]), fmt(t["recurring"]), fmt(t["purchases"]), fmt(t["resale"])))
        if t["faucet"]:
            lines.append("  sink ratio (recurring + purchases - resale) / earned = {:.0%}".format(
                (t["recurring"] + t["purchases"] - t["resale"]) / t["faucet"]))
        lines.append("  catalogue exhausted on day: {}".format(pl.catalog_done_day or "not within run"))
        lines.append("  milestones:")
        for d, m in pl.milestones:
            lines.append("    day {:>3}  {}".format(d, m))
        lines.append("")

    # hours to afford
    levels = [("new job 4,800/h", 4800), ("mid 10,000/h", 10000), ("auto cap 16,000/h", 16000), ("top 26,000/h", 26000)]
    lines.append("== hours of play to afford (price incl. registration / notary)")
    items = [("licence:car", "Car licence")] + \
            [("vehicle:" + v, d["name"]) for v, d in sorted(E.veh.items(), key=lambda kv: kv[1]["price"])] + \
            [("home:flat:Docklands:1.0", "Flat Docklands"), ("home:flat:Soho:1.0", "Flat base (Soho)"),
             ("home:villa:Soho:1.0", "Villa base"), ("home:mansion:Soho:1.0", "Mansion base"),
             ("home:mansion:Manhattan:1.3", "Mansion Manhattan XL")]
    lines.append("  {:<34}{:>12}".format("item", "cost") + "".join("{:>20}".format(n) for n, _ in levels))
    afford = []
    for it, name in items:
        cost = E.item_cost(it)
        hrs = [cost / lv for _, lv in levels]
        afford.append((name, cost, hrs))
        lines.append("  {:<34}{:>12}".format(name[:34], fmt(cost)) + "".join("{:>19.1f}h".format(h) for h in hrs))
    text = "\n".join(lines)
    with open(outdir / "summary.txt", "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    return afford, levels


def make_charts(E, players, afford, levels, outdir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: charts skipped (pip install matplotlib)")
        return
    outdir.mkdir(parents=True, exist_ok=True)

    # 1. cash and net worth
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for pid, pl in players.items():
        days = [r["day"] for r in pl.rows]
        line, = ax.plot(days, [r["net_worth"] for r in pl.rows], label=pl.p["label"] + " - net worth")
        ax.plot(days, [r["cash"] for r in pl.rows], linestyle="--", color=line.get_color(), alpha=0.7,
                label=pl.p["label"] + " - cash")
    ax.set_yscale("symlog", linthresh=1e4)
    ax.set_xlabel("day")
    ax.set_ylabel("MD (symlog)")
    ax.set_title("Cash and net worth (net worth = cash + resale value of homes and vehicles)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "balance.png", dpi=120)
    plt.close(fig)

    # 2. faucet vs sinks per profile
    n = len(players)
    fig, axes = plt.subplots(n, 1, figsize=(10, 3.4 * n), squeeze=False)
    for ax, (pid, pl) in zip(axes[:, 0], players.items()):
        days = [r["day"] for r in pl.rows]
        ax.plot(days, [r["faucet"] for r in pl.rows], label="earned / day", color="tab:green")
        ax.plot(days, [r["recurring"] for r in pl.rows], label="recurring sinks / day", color="tab:red")
        ax.bar(days, [r["purchases"] for r in pl.rows], label="purchases (one-off)", color="tab:blue", alpha=0.35)
        ax.set_yscale("symlog", linthresh=1e3)
        ax.set_title(pl.p["label"])
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    axes[-1, 0].set_xlabel("day")
    fig.tight_layout()
    fig.savefig(outdir / "faucet_vs_sinks.png", dpi=120)
    plt.close(fig)

    # 3. income per played hour
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for pid, pl in players.items():
        ax.plot([r["day"] for r in pl.rows], [r["income_per_hour"] for r in pl.rows], label=pl.p["label"])
    ax.axhline(16000, color="grey", linestyle=":", label="auto-promotion cap 16,000/h")
    ax.set_xlabel("day")
    ax.set_ylabel("MD per played hour")
    ax.set_title("Income per played hour")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "income_per_hour.png", dpi=120)
    plt.close(fig)

    # 4. wage curves
    fx = E.d["factions"]
    jb = E.d["jobs"]
    fig, ax = plt.subplots(figsize=(10, 5))
    for nr in (10, 11, 12):
        xs = list(range(nr))
        ax.plot(xs, [6 * round_half_up(geo(fx["W0"], fx["Wtop"], r, nr), 50) for r in xs], marker="o", markersize=3,
                label="faction wage only, N={}".format(nr))
        ax.plot(xs, [round_half_up(geo(fx["H0"], fx["Htop"], r, nr), 100) for r in xs], linestyle="--",
                label="faction target incl. tasks, N={}".format(nr))
    xs = list(range(jb["rank_count"]))
    ax.plot(xs, [6 * jb["wage_per_10min"][r] for r in xs], color="black", marker="s", markersize=3, label="job wage only")
    ax.plot(xs, [6 * jb["wage_per_10min"][r] + 3000 * jb["task_multiplier"][r] for r in xs], color="black",
            linestyle="--", label="job incl. tasks (3,000/h base)")
    ax.axhline(fx["auto_promotion_max_hourly"], color="grey", linestyle=":", label="auto cap")
    ax.set_xlabel("rank order")
    ax.set_ylabel("MD per active hour")
    ax.set_title("Pay curves")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(outdir / "pay_curves.png", dpi=120)
    plt.close(fig)

    # 5. diminishing returns
    bands = E.d["side_jobs"]["daily_diminishing_returns"]["bands"]
    xs = list(range(0, 100001, 1000))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for wgt, lab in ((1.0, "fishing / mining / logging (weight 1.0)"), (0.5, "farming (weight 0.5)")):
        ax.plot(xs, [apply_dr(0.0, x, wgt, bands)[0] for x in xs], label=lab)
    ax.plot(xs, xs, color="grey", linestyle=":", label="no cap")
    ax.set_xlabel("side-job sale value in one day (MD)")
    ax.set_ylabel("paid (MD)")
    ax.set_title("Daily diminishing returns on side jobs")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "side_dr.png", dpi=120)
    plt.close(fig)

    # 6. hours to afford
    fig, ax = plt.subplots(figsize=(10, 0.32 * len(afford) + 1.5))
    ys = list(range(len(afford)))
    hgt = 0.8 / len(levels)
    for k, (lname, _) in enumerate(levels):
        ax.barh([y + k * hgt for y in ys], [a[2][k] for a in afford], height=hgt, label=lname)
    ax.set_yticks([y + 0.4 - hgt / 2 for y in ys])
    ax.set_yticklabels(["{} ({})".format(a[0], fmt(a[1])) for a in afford], fontsize=7)
    ax.set_xscale("log")
    ax.set_xlabel("hours of play (log)")
    ax.set_title("Hours to afford at four income levels")
    ax.grid(alpha=0.3, axis="x")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "hours_to_afford.png", dpi=120)
    plt.close(fig)

    print("charts written to", outdir)


def main():
    ap = argparse.ArgumentParser(description="Madinati3D economy simulator")
    ap.add_argument("--json", default=str(HERE / "economy.json"))
    ap.add_argument("--days", type=int, default=None)
    ap.add_argument("--out", default=str(HERE / "charts"))
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--sp", action="store_true", help="single-player: server price floor off")
    ap.add_argument("--no-charts", action="store_true")
    args = ap.parse_args()

    eco = load_json(args.json)
    ok = validate(eco)
    if args.check:
        sys.exit(0 if ok else 1)

    days = args.days or eco["sim"]["days"]
    single = args.sp or eco["sim"].get("single_player", False)
    E, players = run(eco, days, single)
    report = [d for d in eco["sim"]["report_days"] if d <= days] or [days]
    outdir = Path(args.out)
    afford, levels = write_outputs(E, players, outdir, report)
    if not args.no_charts:
        make_charts(E, players, afford, levels, outdir)


if __name__ == "__main__":
    main()
