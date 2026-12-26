"""Deterministic fictional booking event generator.

No external APIs, no real user data. Attribution dimensions are cohort dimensions
(first visit; request occurs in the same hour/day by construction).
"""
from __future__ import annotations
from collections import Counter
from datetime import datetime, timedelta
import calendar
import csv
import random
from pathlib import Path

SEED = 20261226
MONTHS = ("2026-10", "2026-11")
LANGUAGES = ("English", "Hindi", "Telugu", "Other")
CHANNELS = ("Organic", "Paid", "Referral")
TARGETS = {
    "2026-10": (35000, 8000, 4500, 3800, 3200),
    "2026-11": (50000, 12000, 6000, 3500, 2800),
}
EVENT_COLUMNS = ("event_id","visitor_id","booking_id","event_type","event_ts",
                 "cohort_date","hour","language","channel","amount_inr","reason")
EVENT_TYPES = {"visit","register","request","accept","reject","complete",
               "cancel","late_cancel","capture","refund"}

def write_csv(path: Path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(rows)

def generate(out: Path, seed: int=SEED) -> dict:
    rng = random.Random(seed)
    events=[]; capacity=[]; global_id=0
    request_counts=Counter(); accept_counts=Counter()
    def emit(visitor, booking, kind, at, base, amount=0, reason=""):
        nonlocal global_id
        global_id+=1
        d,h,l,ch = base
        events.append((f"EV{global_id:07d}",visitor,booking,kind,
                       at.isoformat(timespec="seconds"),d,h,l,ch,amount,reason))
    for mon, (n,reg,req,acc,comp) in TARGETS.items():
        year,month=map(int,mon.split("-"));days=calendar.monthrange(year,month)[1]
        visits=[]; timed={}
        for i in range(n):
            visitor=f"V{mon.replace('-','')}-{i+1:05d}"
            # Evening visits are deliberately overrepresented in the second month.
            weights=[1 if h<7 else 3 if h<17 else (9 if mon==MONTHS[1] else 6) if h<23 else 2 for h in range(24)]
            hour=rng.choices(range(24),weights=weights)[0]
            day=rng.randint(1,days)
            lang=rng.choices(LANGUAGES,weights=(43,28,22,7) if mon==MONTHS[1] else (48,26,18,8))[0]
            ch=rng.choices(CHANNELS,weights=(38,45,17) if mon==MONTHS[1] else (53,30,17))[0]
            at=datetime(year,month,day,hour,rng.randint(0,5),rng.randint(0,59))
            base=(at.date().isoformat(),hour,lang,ch)
            visits.append(visitor);timed[visitor]=(at,base)
            emit(visitor,"","visit",at,base)
        registered=rng.sample(visits,reg)
        requested=rng.sample(registered,req)
        requested_set=set(requested)
        def priority(v):
            _,(_,h,l,_)=timed[v]
            peak=17<=h<=22 and l in ("Hindi","Telugu")
            # Deliberately induce a bottleneck in the example. No causal inference.
            return rng.random() - ((0.65 if mon==MONTHS[1] else 0.12) if peak else 0)
        accepted=set(sorted(requested,key=priority,reverse=True)[:acc])
        completed=set(rng.sample(sorted(accepted),comp))
        late_n=(120 if mon==MONTHS[0] else 220)
        late=set(rng.sample(sorted(accepted-completed),late_n))
        refund_n=(64 if mon==MONTHS[0] else 112)
        refunded=set(rng.sample(sorted(completed),refund_n))
        for v in registered:
            start,base=timed[v];d,h,l,ch=base
            emit(v,"","register",start+timedelta(minutes=4),base)
            if v not in requested_set: continue
            b="B"+v[1:]
            at=start+timedelta(minutes=12)
            emit(v,b,"request",at,base);request_counts[(d,h,l)]+=1
            hotspot=17<=h<=22 and l in ("Hindi","Telugu")
            if v in accepted:
                accept_counts[(d,h,l)]+=1
                upper=(30 if mon==MONTHS[1] and hotspot else 13 if mon==MONTHS[1] else 9)
                wait=rng.randint(1,upper)*60+rng.randint(0,55)
                disposition=at+timedelta(seconds=wait)
                emit(v,b,"accept",disposition,base)
                if v in completed:
                    end=disposition+timedelta(minutes=rng.randint(15,50))
                    emit(v,b,"complete",end,base)
                    emit(v,b,"capture",end+timedelta(seconds=5),base,50)
                    if v in refunded:
                        # Refund ledger is a different grain and can cross month end.
                        amount=50 if rng.random()<0.65 else 25
                        emit(v,b,"refund",end+timedelta(days=rng.randint(1,4)),base,amount,"service_credit")
                elif v in late:
                    emit(v,b,"late_cancel",disposition+timedelta(hours=rng.randint(12,72)),base,0,"customer_cancelled_late")
                else:
                    emit(v,b,"cancel",disposition+timedelta(minutes=rng.randint(5,90)),base,0,"customer_cancelled")
            else:
                # Rejected requests get a final disposition. Acceptance waits and
                # rejected disposition times are different metrics, not mixed.
                wait=rng.randint(20,65)*60 if mon==MONTHS[1] and hotspot else rng.randint(8,35)*60
                emit(v,b,"reject",at+timedelta(seconds=wait),base,0,
                     "no_listener_available" if hotspot or rng.random()<0.50 else "request_expired")
        for day in range(1,days+1):
            d=f"{mon}-{day:02d}"
            for h in range(24):
                for l in LANGUAGES:
                    a=accept_counts[d,h,l];r=request_counts[d,h,l]
                    # Fictional supplied slot count: observed accepted plus a
                    # deliberately sparse pool of unused slots. Not causal evidence.
                    slack_ratio=0.08 if mon==MONTHS[1] and 17<=h<=22 and l in ("Hindi","Telugu") else 0.28
                    unused=max(0,round((r-a)*slack_ratio))+rng.randint(0,1)
                    capacity.append((d,h,l,a+unused))
    canonical=len(events)
    # Idempotency challenge: exact transport retries, not distinct customers.
    events.extend(rng.sample(events,300))
    rng.shuffle(events)
    write_csv(out/"events.csv",EVENT_COLUMNS,events)
    write_csv(out/"capacity.csv",("cohort_date","hour","language","slots"),capacity)
    return {"raw_events":len(events),"canonical_events":canonical,
            "duplicate_transport_rows":len(events)-canonical,
            "capacity_rows":len(capacity),"seed":seed}
