"""สคริปต์หลัก: ดึงข้อมูล -> รวมกับประวัติเดิม -> โค้ช AI -> เข้ารหัส -> เขียน docs/data.enc.json"""
import json, os, sys, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent))
import crypto_util, coach

OUT = ROOT / "docs" / "data.enc.json"

def read(p, default=""):
    try:
        return (ROOT / p).read_text(encoding="utf-8")
    except FileNotFoundError:
        return default

def main():
    sample = "--sample" in sys.argv
    pw = os.environ.get("DASH_PASSWORD")
    if not pw:
        sys.exit("ไม่พบ DASH_PASSWORD (รหัสผ่านเปิดดู dashboard) ใน Secrets")
    tz = ZoneInfo(os.environ.get("TZ_NAME", "Asia/Bangkok"))
    now = dt.datetime.now(tz)
    today = now.date()

    old = {}
    if OUT.exists() and not sample:
        try:
            old = crypto_util.decrypt(json.loads(OUT.read_text()), pw)
        except Exception as e:
            print("อ่านข้อมูลเดิมไม่ได้ (เริ่มใหม่):", type(e).__name__)

    blob = {
        "updated": now.isoformat(),
        "profile": json.loads(read("config/profile.json", "{}")),
        "races": json.loads(read("config/races.json", "[]")),
        "plan_text": read("config/plan.txt"),
        "notes": read("config/notes.txt"),
        "days": old.get("days", []),
        "activities": old.get("activities", []),
        "fitness": old.get("fitness", {}),
        "coach": old.get("coach", {}),
        "garmin_error": None,
        "garmin_last_ok": old.get("garmin_last_ok"),
    }

    try:
        if sample:
            import sample as smp
            days, acts, fit = smp.make(today)
        else:
            import fetch_garmin
            backfill = 3 if blob["days"] else 28
            days, acts, fit = fetch_garmin.run(today, backfill)
        by_date = {d["date"]: d for d in blob["days"]}
        for d in days:
            if any(v is not None for k, v in d.items() if k != "date"):
                by_date[d["date"]] = d
        blob["days"] = [by_date[k] for k in sorted(by_date)][-120:]
        by_id = {a["id"]: a for a in blob["activities"]}
        for a in acts:
            by_id[a["id"]] = a
        blob["activities"] = sorted(by_id.values(), key=lambda a: a.get("start") or "")[-300:]
        blob["fitness"] = {k: v for k, v in fit.items() if v is not None} or blob["fitness"]
        blob["garmin_last_ok"] = now.isoformat()
    except Exception as e:
        blob["garmin_error"] = f"{type(e).__name__}: {str(e)[:200]}"
        print("Garmin ผิดพลาด:", blob["garmin_error"])

    blob["coach"] = coach.analyze(blob, today)
    if blob["coach"].get("error"):
        print(blob["coach"]["error"])

    OUT.write_text(json.dumps(crypto_util.encrypt(blob, pw)), encoding="utf-8")
    if "--dump" in sys.argv:
        (ROOT / "plain_debug.json").write_text(json.dumps(blob, ensure_ascii=False, indent=1))
    print("เขียน", OUT, "เรียบร้อย")

if __name__ == "__main__":
    main()
