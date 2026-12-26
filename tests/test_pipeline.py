import csv
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from src.model import EVENT_COLUMNS, TARGETS, write_csv, generate
from src.pipeline import read_events, read_capacity, DataError, python_cube, build_db

ROOT=Path(__file__).resolve().parents[1]
def row(i,kind,ts,booking="",amount=0,reason="",visitor="V01",lang="English"):
    return (f"E{i}",visitor,booking,kind,ts,"2026-10-02",18,lang,"Organic",amount,reason)

def fixture():
    return [
      row(1,"visit","2026-10-02T18:00:00"),
      row(2,"register","2026-10-02T18:04:00"),
      row(3,"request","2026-10-02T18:10:00","B01"),
      row(4,"accept","2026-10-02T18:15:00","B01"),
      row(5,"complete","2026-10-02T18:35:00","B01"),
      row(6,"capture","2026-10-02T18:35:05","B01",50),
      row(7,"refund","2026-10-03T18:35:05","B01",25)
    ]

class InputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.path=self.root/"events.csv"
    def tearDown(self): self.temp.cleanup()
    def read(self,rows):
        write_csv(self.path,EVENT_COLUMNS,rows);return read_events(self.path)
    def test_happy_path(self):
        data,visitors,dups=self.read(fixture())
        self.assertEqual((7,1,0),(len(data),len(visitors),dups))
        self.assertEqual([1,1,1,1,1,0,0,0,1,300,50,25],next(iter(python_cube(visitors).values())))
    def test_exact_retry_idempotent(self):
        events,visitors,dup=self.read(fixture()+[fixture()[4]])
        self.assertEqual((7,1),(len(events),dup))
    def test_conflicting_id_rejected(self):
        rows=fixture();rows.append(row(7,"refund","2026-10-03T18:35:05","B01",30))
        with self.assertRaisesRegex(DataError,"conflicting payload"):self.read(rows)
    def test_refund_exceeds_capture(self):
        rows=fixture();rows[6]=row(7,"refund","2026-10-03T18:35:05","B01",51)
        with self.assertRaisesRegex(DataError,"refund exceeds"):self.read(rows)
    def test_refund_before_capture(self):
        rows=fixture();rows[6]=row(7,"refund","2026-10-02T18:34:05","B01",20)
        with self.assertRaisesRegex(DataError,"refund exceeds"):self.read(rows)
    def test_invalid_date(self):
        rows=fixture();rows[0]=row(1,"visit","2026-10-32T18:00:00")
        with self.assertRaisesRegex(DataError,"invalid date"):self.read(rows)
    def test_empty_file(self):
        with self.assertRaisesRegex(DataError,"no data rows"):self.read([])
    def test_bad_header(self):
        self.path.write_text("bad,header\n")
        with self.assertRaisesRegex(DataError,"expected exact header"):read_events(self.path)
    def test_unknown_language(self):
        rows=fixture();rows[1]=row(2,"register","2026-10-02T18:04:00",lang="Unknown")
        with self.assertRaisesRegex(DataError,"invalid id, event type or dimension"):self.read(rows)
    def test_request_without_registration(self):
        rows=fixture();del rows[1]
        with self.assertRaisesRegex(DataError,"request without registration"):self.read(rows)
    def test_request_outside_cohort_hour(self):
        rows=fixture();rows[2]=row(3,"request","2026-10-02T19:10:00","B01")
        with self.assertRaisesRegex(DataError,"outside first-visit"):self.read(rows)
    def test_rejected_cannot_complete(self):
        rows=fixture();rows[3]=row(4,"reject","2026-10-02T18:15:00","B01")
        with self.assertRaisesRegex(DataError,"rejected booking cannot"):self.read(rows)
    def test_late_cancel_threshold(self):
        rows=fixture()[:4]+[row(8,"late_cancel","2026-10-02T19:00:00","B01")]
        with self.assertRaisesRegex(DataError,"twelve-hour"):self.read(rows)
    def test_missing_booking_id(self):
        rows=fixture();rows[2]=row(3,"request","2026-10-02T18:10:00")
        with self.assertRaisesRegex(DataError,"booking id missing"):self.read(rows)
    def test_missing_capacity_for_request(self):
        self.read(fixture())
        write_csv(self.root/"capacity.csv",("cohort_date","hour","language","slots"),[("2026-10-02",18,"Hindi",5)])
        with self.assertRaisesRegex(DataError,"capacity missing"):build_db(self.root,self.root/"out")
    def test_accepted_cannot_exceed_slots(self):
        self.read(fixture())
        write_csv(self.root/"capacity.csv",("cohort_date","hour","language","slots"),[("2026-10-02",18,"English",0)])
        with self.assertRaisesRegex(DataError,"exceed slots"):build_db(self.root,self.root/"out")
    def test_duplicate_capacity(self):
        cap=self.root/"capacity.csv"
        write_csv(cap,("cohort_date","hour","language","slots"),[("2026-10-02",18,"English",1)]*2)
        with self.assertRaisesRegex(DataError,"duplicate cell"):read_capacity(cap)
    def test_small_end_to_end_sql(self):
        self.read(fixture())
        write_csv(self.root/"capacity.csv",("cohort_date","hour","language","slots"),[("2026-10-02",18,"English",2)])
        data,monthly,val=build_db(self.root,self.root/"out")
        self.assertEqual(monthly["2026-10"]["net"],25)
        self.assertEqual(monthly["2026-10"]["avg_accept_wait_min"],5)
        self.assertEqual(monthly["2026-11"]["acceptance_rate"],None)
        self.assertEqual(val["sql_python_matching_cells"],1)

class BuiltDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=json.loads((ROOT/"reports/validation.json").read_text())
        cls.db=sqlite3.connect((ROOT/"build/pulse360.sqlite").as_uri()+"?mode=ro",uri=True)
    @classmethod
    def tearDownClass(cls):cls.db.close()
    def test_exact_funnel(self):
        for mon,target in TARGETS.items():
            r=self.report["monthly"][mon]
            self.assertEqual(tuple(r[k] for k in ("visitors","registrations","requests","accepted","completed")),target)
            self.assertEqual(r["gross"],target[-1]*50)
    def test_transport_duplicates(self):
        self.assertEqual(self.report["duplicate_transport_rows"],300)
        self.assertGreaterEqual(self.report["raw_events"],100000)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM stg_event").fetchone()[0],self.report["canonical_events"])
    def test_booking_and_payment_reconciliation(self):
        for m in self.report["monthly"].values():
            self.assertEqual(m["accepted"],m["completed"]+m["cancelled"]+m["late_cancelled"])
            self.assertEqual(m["requests"],m["accepted"]+m["unaccepted"])
            self.assertEqual(m["net"],m["gross"]-m["refunds"])
    def test_cross_month_events_keep_cohort(self):
        self.assertGreater(self.report["late_cancellations_across_month_boundary"],0)
        self.assertGreater(self.report["refunds_across_month_boundary"],0)
    def test_star_relationships_and_integrity(self):
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(),[])
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
        self.assertEqual(self.report["sql_python_matching_cells"],576)

if __name__=="__main__": unittest.main()
