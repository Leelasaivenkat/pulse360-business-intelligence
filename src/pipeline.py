"""Validated ETL, analytics parity checking and dashboard export.

Run: python -m src.pipeline ; no third-party dependencies required.
"""
from __future__ import annotations
import argparse
import csv
import json
import sqlite3
import calendar
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from .model import (generate, write_csv, EVENT_COLUMNS, EVENT_TYPES, MONTHS, SEED,
                    LANGUAGES, CHANNELS, TARGETS)

ROOT=Path(__file__).resolve().parents[1]
KEYS=("month","hour","language","channel")
MEASURES=("visitors","registrations","requests","accepted","completed","cancelled",
          "late_cancelled","unaccepted","wait_count","wait_sum_sec","gross","refunds")
TABLES=("dim_date","dim_hour","dim_language","dim_channel","fact_visitor",
        "fact_booking","fact_payment","fact_capacity")
class DataError(ValueError):
    """Input violates the documented event contract."""

def require(ok,msg):
    if not ok: raise DataError(msg)

def read_events(path: Path):
    seen={}; visitors=defaultdict(list); duplicates=0
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.reader(f)
        require(tuple(next(reader,[]))==EVENT_COLUMNS,"events: expected exact header")
        for n,row in enumerate(reader,start=2):
            require(len(row)==len(EVENT_COLUMNS),f"events row {n}: invalid column count")
            eid,v,b,k,ts,d,h,l,ch,a,r=row
            try:
                hour=int(h);amount=int(a);at=datetime.fromisoformat(ts);dt=date.fromisoformat(d)
            except ValueError as exc: raise DataError(f"events row {n}: invalid date or number") from exc
            require(at.tzinfo is None and at.isoformat(timespec="seconds")==ts and dt.isoformat()==d,
                    f"events row {n}: timestamp must be local ISO seconds and date must be ISO")
            require(bool(eid and v) and k in EVENT_TYPES and d[:7] in MONTHS
                    and 0<=hour<=23 and l in LANGUAGES and ch in CHANNELS,
                    f"events row {n}: invalid id, event type or dimension")
            require(amount>0 if k in {"capture","refund"} else amount==0,
                    f"events row {n}: invalid amount for event type")
            require(bool(b)==(k not in {"visit","register"}),f"events row {n}: booking id missing/unexpected")
            record=(eid,v,b or None,k,ts,d,hour,l,ch,amount,r)
            if eid in seen:
                require(seen[eid]==record,f"events row {n}: conflicting payload for repeated id {eid}")
                duplicates+=1;continue
            seen[eid]=record;visitors[v].append(record)
    require(bool(seen),"events: no data rows")
    booking_owner={}
    for v,rows in visitors.items():
        groups=defaultdict(list)
        for row in rows: groups[row[3]].append(row)
        ids=set(row[2] for row in rows if row[2])
        require(len({row[5:9] for row in rows})==1,f"{v}: inconsistent cohort dimensions")
        require(len(groups["visit"])==1 and len(groups["register"])<=1 and len(groups["request"])<=1,
                f"{v}: unexpected funnel stage cardinality")
        visit=groups["visit"][0];start=visit[4]
        require(start[:10]==visit[5] and int(start[11:13])==visit[6],f"{v}: visit timestamp/cohort mismatch")
        require(all(row[4]>=start for row in rows),f"{v}: event before visit")
        if groups["register"]:
            require(groups["register"][0][4]>=start,f"{v}: register before visit")
        if not groups["request"]:
            require(not ids and set(k for k,x in groups.items() if x)<={"visit","register"},f"{v}: missing request")
            continue
        require(len(groups["register"])==1 and len(ids)==1,f"{v}: request without registration or inconsistent booking id")
        booking=next(iter(ids));require(booking not in booking_owner,f"{booking}: multiple visitor owners")
        booking_owner[booking]=v
        request=groups["request"][0][4]
        require(request>=groups["register"][0][4] and request[:13]==start[:13],f"{v}: request outside first-visit cohort hour")
        require(len(groups["accept"])+len(groups["reject"])==1,f"{v}: requires exactly one final disposition")
        disp=(groups["accept"] or groups["reject"])[0][4]
        require(disp>=request,f"{v}: disposition before request")
        terminal=groups["complete"]+groups["cancel"]+groups["late_cancel"]
        if groups["accept"]:
            require(len(terminal)==1 and terminal[0][4]>=disp,f"{v}: invalid terminal outcome")
        else:
            require(not terminal,f"{v}: rejected booking cannot complete or cancel")
        if groups["late_cancel"]:
            require((datetime.fromisoformat(terminal[0][4])-datetime.fromisoformat(disp)).total_seconds()>=12*3600,
                    f"{v}: late_cancel before twelve-hour threshold")
        if groups["complete"]:
            require(len(groups["capture"])==1 and groups["capture"][0][4]>=terminal[0][4] and groups["capture"][0][9]==50,
                    f"{v}: a completed session must have one INR 50 capture")
            capture=groups["capture"][0]
            require(sum(x[9] for x in groups["refund"])<=capture[9] and all(x[4]>=capture[4] for x in groups["refund"]),
                    f"{v}: refund exceeds capture or precedes capture")
        else: require(not groups["capture"] and not groups["refund"],f"{v}: payment without completion")
    return list(seen.values()),visitors,duplicates

def read_capacity(path):
    rows=[];keys=set()
    with path.open(newline="",encoding="utf-8-sig") as f:
        reader=csv.reader(f)
        require(next(reader,[])==["cohort_date","hour","language","slots"],"capacity: expected exact header")
        for n,row in enumerate(reader,2):
            require(len(row)==4,f"capacity row {n}: invalid column count")
            d,h,l,s=row
            try: day=date.fromisoformat(d);hour=int(h);slots=int(s)
            except ValueError as exc: raise DataError(f"capacity row {n}: invalid number/date") from exc
            key=(d,hour,l)
            require(d==day.isoformat() and d[:7] in MONTHS and 0<=hour<=23 and l in LANGUAGES and slots>=0,
                    f"capacity row {n}: invalid dimensions/slots")
            require(key not in keys,f"capacity row {n}: duplicate cell")
            keys.add(key);rows.append((*key,slots))
    require(bool(rows),"capacity: empty data")
    return rows

def python_cube(visitors):
    result=defaultdict(lambda:[0]*len(MEASURES))
    for records in visitors.values():
        _,_,_,_,_,d,h,l,ch,*_=records[0]
        key=(d[:7],h,l,ch);out=result[key]
        kinds=Counter(x[3] for x in records)
        out[0]+=1;out[1]+=kinds["register"];out[2]+=kinds["request"];out[3]+=kinds["accept"]
        out[4]+=kinds["complete"];out[5]+=kinds["cancel"];out[6]+=kinds["late_cancel"];out[7]+=kinds["reject"]
        if kinds["accept"]:
            req=next(datetime.fromisoformat(x[4]) for x in records if x[3]=="request")
            act=next(datetime.fromisoformat(x[4]) for x in records if x[3]=="accept")
            out[8]+=1;out[9]+=int((act-req).total_seconds())
        out[10]+=sum(x[9] for x in records if x[3]=="capture")
        out[11]+=sum(x[9] for x in records if x[3]=="refund")
    return result

def build_db(input_dir: Path,working_dir: Path):
    events,visitors,dups=read_events(input_dir/"events.csv")
    capacities=read_capacity(input_dir/"capacity.csv")
    # Capacity is shared across channels, and must exist for every request cell.
    accepted_by_cell=Counter(x[5:8] for x in events if x[3]=="accept")
    requested_cells={x[5:8] for x in events if x[3]=="request"}
    cap_map={row[:3]:row[3] for row in capacities}
    for key in requested_cells:
        require(key in cap_map,f"capacity missing for request cell {key}")
        require(cap_map[key]>=accepted_by_cell[key],f"accepted bookings exceed slots in {key}")
    working_dir.mkdir(parents=True,exist_ok=True)
    db=working_dir/"pulse360.sqlite"
    if db.exists(): db.unlink()
    con=sqlite3.connect(db)
    con.executescript((ROOT/"sql/schema.sql").read_text())
    dates=[]
    for mon in MONTHS:
        y,m=map(int,mon.split("-"))
        dates.extend((f"{mon}-{d:02d}",mon,d) for d in range(1,calendar.monthrange(y,m)[1]+1))
    con.executemany("INSERT INTO dim_date VALUES(?,?,?)",dates)
    con.executemany("INSERT INTO dim_hour VALUES(?,?)",[(hour,f"{hour:02d}:00") for hour in range(24)])
    con.executemany("INSERT INTO dim_language VALUES(?)",[(x,) for x in LANGUAGES])
    con.executemany("INSERT INTO dim_channel VALUES(?)",[(x,) for x in CHANNELS])
    con.executemany("INSERT INTO stg_event VALUES (?,?,?,?,?,?,?,?,?,?,?)",events)
    con.executemany("INSERT INTO fact_capacity VALUES (?,?,?,?)",capacities)
    con.executescript((ROOT/"sql/transform.sql").read_text())
    con.commit()
    cube=con.execute((ROOT/"sql/kpis.sql").read_text()).fetchall()
    py=python_cube(visitors)
    require({tuple(x[:4]):list(x[4:]) for x in cube}==dict(py),"SQL/Python aggregation differs")
    require(not con.execute("PRAGMA foreign_key_check").fetchall(),"foreign key failure")
    # Export actual fact/dimension tables; model relationships are documented.
    for table in TABLES:
        cur=con.execute(f"SELECT * FROM {table}")
        write_csv(working_dir/"powerbi"/f"{table}.csv",[x[0] for x in cur.description],cur)
    require(con.execute("PRAGMA integrity_check").fetchone()[0]=="ok","SQLite integrity check failed")
    monthly={}
    for mon in MONTHS:
        totals=[sum(x[4+i] for x in cube if x[0]==mon) for i in range(len(MEASURES))]
        stats=dict(zip(MEASURES,totals))
        stats["net"]=stats["gross"]-stats["refunds"]
        stats["acceptance_rate"]=stats["accepted"]/stats["requests"] if stats["requests"] else None
        stats["completion_rate_given_acceptance"]=stats["completed"]/stats["accepted"] if stats["accepted"] else None
        stats["avg_accept_wait_min"]=stats["wait_sum_sec"]/60/stats["wait_count"] if stats["wait_count"] else None
        monthly[mon]=stats
    cap_cube=con.execute("SELECT d.month,hour,language,SUM(slots) FROM fact_capacity JOIN dim_date d USING(cohort_date) GROUP BY 1,2,3 ORDER BY 1,2,3").fetchall()
    late_cross=con.execute("SELECT COUNT(*) FROM stg_event WHERE event_type='late_cancel' AND substr(event_ts,1,7)<>substr(cohort_date,1,7)").fetchone()[0]
    refund_cross=con.execute("SELECT COUNT(*) FROM fact_payment WHERE payment_type='refund' AND substr(payment_ts,1,7)<>substr(cohort_date,1,7)").fetchone()[0]
    con.close()
    data={"schema_version":1,"months":list(MONTHS),"languages":list(LANGUAGES),
          "channels":list(CHANNELS),"measure_columns":list(MEASURES),"keys":list(KEYS),
          "cube":cube,"capacity":cap_cube}
    return data,monthly,{"canonical_events":len(events),"duplicate_transport_rows":dups,
              "raw_events":len(events)+dups,"visitor_rows":len(visitors),
              "sql_python_matching_cells":len(cube),"foreign_key_violations":0,
              "late_cancellations_across_month_boundary":late_cross,
              "refunds_across_month_boundary":refund_cross}

def build(input_dir, output_dir, publish=False):
    generation=generate(input_dir) if publish else {}
    data,monthly,validation=build_db(input_dir,output_dir)
    if publish:
        for mon,target in TARGETS.items():
            m=monthly[mon]
            require(tuple(m[k] for k in MEASURES[:5])==target,f"fixture totals differ for {mon}")
            require(m["gross"]==target[-1]*50,f"fixture gross differs for {mon}")
        require(validation["raw_events"]>=100000,"fixture event volume too low")
        require(validation["duplicate_transport_rows"]==300,"fixture duplicate event challenge missing")
    validation.update({"monthly":monthly,"synthetic":True,
        "generation":generation,"power_bi_desktop_executed":False,
        "validated_engine":"SQLite + independent Python reducer",
        "dax_note":"DAX definitions provided, source measure totals independently checked; desktop execution not verified."})
    target_dir=ROOT/"reports" if publish else output_dir
    target_dir.mkdir(parents=True,exist_ok=True)
    (target_dir/"validation.json").write_text(json.dumps(validation,indent=2)+"\n")
    cols=list(next(iter(monthly.values())).keys())
    write_csv(target_dir/"monthly-kpis.csv",["month"]+cols,[[mon]+[v[k] for k in cols] for mon,v in monthly.items()])
    html=(ROOT/"src/dashboard.html").read_text()
    require(html.count("__PULSE360_DATA__")==1,"dashboard template missing data placeholder")
    rendered=html.replace("__PULSE360_DATA__",json.dumps(data,separators=(",",":")))
    (ROOT/"index.html" if publish else output_dir/"index.html").write_text(rendered)
    print(json.dumps(validation,indent=2))
    return validation

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,help="Directory with validated events.csv + capacity.csv (read-only)")
    p.add_argument("--out",type=Path,default=ROOT/"build")
    args=p.parse_args()
    if args.input:
        require(args.input.is_dir() and (args.input/"events.csv").is_file() and (args.input/"capacity.csv").is_file(),
                "--input must contain both CSVs")
        build(args.input,args.out,publish=False)
    else:
        # Regenerate the deterministic input; don't silently reuse stale input.
        input_dir=args.out/"raw"
        build(input_dir,args.out,publish=True)
if __name__=="__main__": main()
