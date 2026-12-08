"""ดึงข้อมูลจาก Garmin Connect (ผ่านไลบรารี garminconnect แบบไม่เป็นทางการ)"""
import os, time, datetime as dt

def g(d, *paths, default=None):
    """ดึงค่าจาก dict ซ้อนหลายชั้น ลองหลายเส้นทางจนเจอ (กันโครงสร้างข้อมูลของ Garmin เปลี่ยน)"""
    for p in paths:
        cur = d
        try:
            for k in p.split("."):
                cur = cur[int(k)] if isinstance(cur, list) else cur[k]
            if cur is not None:
                return cur
        except (KeyError, IndexError, TypeError, ValueError):
            continue
    return default

def hrs(sec):
    return round(sec / 3600, 2) if isinstance(sec, (int, float)) else None

def login():
    from garminconnect import Garmin
    tokens = os.environ.get("GARMIN_TOKENS", "").strip()
    email, pw = os.environ.get("GARMIN_EMAIL"), os.environ.get("GARMIN_PASSWORD")
    if tokens:
        api = Garmin(email, pw)
        api.login(tokens)
    else:
        if not (email and pw):
            raise RuntimeError("ไม่พบ GARMIN_EMAIL / GARMIN_PASSWORD ใน Secrets")
        api = Garmin(email, pw)
        api.login()
    return api

def safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # ข้อมูลบางวันอาจไม่มี ไม่ให้ทั้งระบบล้ม
        print(f"  ! {getattr(fn, '__name__', fn)}{a}: {type(e).__name__}: {str(e)[:120]}")
        return None

def fetch_day(api, day: str) -> dict:
    sleep = safe(api.get_sleep_data, day) or {}
    hrv = safe(api.get_hrv_data, day) or {}
    summ = safe(api.get_user_summary, day) or {}
    stress = safe(api.get_stress_data, day) or {}
    ready = safe(api.get_training_readiness, day)
    ready = (ready[0] if isinstance(ready, list) and ready else ready) or {}
    bb = safe(api.get_body_battery, day, day)
    bb = (bb[0] if isinstance(bb, list) and bb else {}) or {}

    out = {
        "date": day,
        "sleep_score": g(sleep, "dailySleepDTO.sleepScores.overall.value"),
        "sleep_h": hrs(g(sleep, "dailySleepDTO.sleepTimeSeconds")),
        "deep_h": hrs(g(sleep, "dailySleepDTO.deepSleepSeconds")),
        "light_h": hrs(g(sleep, "dailySleepDTO.lightSleepSeconds")),
        "rem_h": hrs(g(sleep, "dailySleepDTO.remSleepSeconds")),
        "awake_h": hrs(g(sleep, "dailySleepDTO.awakeSleepSeconds")),
        "sleep_stress": g(sleep, "dailySleepDTO.avgSleepStress"),
        "hrv": g(hrv, "hrvSummary.lastNightAvg", default=g(sleep, "avgOvernightHrv")),
        "hrv_weekly": g(hrv, "hrvSummary.weeklyAvg"),
        "hrv_status": g(hrv, "hrvSummary.status"),
        "hrv_low": g(hrv, "hrvSummary.baseline.balancedLow"),
        "hrv_high": g(hrv, "hrvSummary.baseline.balancedUpper"),
        "rhr": g(summ, "restingHeartRate", default=g(sleep, "restingHeartRate")),
        "stress_avg": g(stress, "avgStressLevel", default=g(summ, "averageStressLevel")),
        "stress_max": g(stress, "maxStressLevel", default=g(summ, "maxStressLevel")),
        "bb_wake": g(summ, "bodyBatteryAtWakeTime", "bodyBatteryMostRecentValue"),
        "bb_high": g(summ, "bodyBatteryHighestValue"),
        "bb_low": g(summ, "bodyBatteryLowestValue"),
        "bb_charged": g(bb, "charged", default=g(summ, "bodyBatteryChargedValue")),
        "bb_drained": g(bb, "drained", default=g(summ, "bodyBatteryDrainedValue")),
        "readiness": g(ready, "score"),
        "readiness_level": g(ready, "level"),
        "recovery_h": g(ready, "recoveryTime"),
        "steps": g(summ, "totalSteps"),
        "kcal": g(summ, "totalKilocalories"),
        "spo2": g(summ, "averageSpo2", default=g(sleep, "dailySleepDTO.averageSpO2Value")),
    }
    return out

def fetch_activities(api, start: str, end: str) -> list:
    acts = safe(api.get_activities_by_date, start, end) or []
    res = []
    for a in acts:
        dist = a.get("distance") or 0
        dur = a.get("duration") or 0
        res.append({
            "id": a.get("activityId"),
            "name": a.get("activityName"),
            "type": g(a, "activityType.typeKey"),
            "start": a.get("startTimeLocal"),
            "km": round(dist / 1000, 2),
            "min": round(dur / 60, 1),
            "pace_min_km": round((dur / 60) / (dist / 1000), 2) if dist > 500 else None,
            "avg_hr": a.get("averageHR"),
            "max_hr": a.get("maxHR"),
            "te_aerobic": a.get("aerobicTrainingEffect"),
            "te_anaerobic": a.get("anaerobicTrainingEffect"),
            "load": a.get("activityTrainingLoad"),
            "elev": a.get("elevationGain"),
            "cadence": a.get("averageRunningCadenceInStepsPerMinute"),
        })
    return res

def fetch_fitness(api, day: str) -> dict:
    mm = safe(api.get_max_metrics, day)
    mm = (mm[0] if isinstance(mm, list) and mm else mm) or {}
    ts = safe(api.get_training_status, day) or {}
    return {
        "vo2max": g(mm, "generic.vo2MaxPreciseValue", "generic.vo2MaxValue"),
        "training_status": g(ts, "mostRecentTrainingStatus.latestTrainingStatusData.0.trainingStatus"),
        "acute_load": g(ts, "mostRecentTrainingStatus.latestTrainingStatusData.0.acuteTrainingLoadDTO.dailyTrainingLoadAcute"),
    }

def run(today: dt.date, backfill_days: int, act_days: int = 56):
    api = login()
    days = []
    for i in range(backfill_days, -1, -1):
        d = (today - dt.timedelta(days=i)).isoformat()
        print("ดึงข้อมูลวันที่", d)
        days.append(fetch_day(api, d))
        time.sleep(0.4)
    acts = fetch_activities(api, (today - dt.timedelta(days=act_days)).isoformat(), today.isoformat())
    return days, acts, fetch_fitness(api, today.isoformat())
