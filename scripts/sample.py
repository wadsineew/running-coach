"""สร้างข้อมูลปลอมไว้ทดสอบหน้า dashboard (ไม่ใช่ข้อมูลจริง)"""
import random, datetime as dt
def make(today, n=28):
    random.seed(7)
    days = []
    for i in range(n, -1, -1):
        d = today - dt.timedelta(days=i)
        sl = round(random.uniform(5.6, 8.2), 2); deep = round(sl*random.uniform(.14,.22),2); rem = round(sl*random.uniform(.17,.25),2)
        awake = round(random.uniform(.2,.7),2)
        days.append({"date": d.isoformat(), "sleep_score": int(50+sl*5+random.randint(-6,6)), "sleep_h": sl, "deep_h": deep,
          "light_h": round(sl-deep-rem,2), "rem_h": rem, "awake_h": awake, "sleep_stress": random.randint(10,25),
          "hrv": random.randint(48,78), "hrv_weekly": 62, "hrv_status": "BALANCED", "hrv_low": 52, "hrv_high": 72,
          "rhr": random.randint(48,56), "stress_avg": random.randint(20,45), "stress_max": random.randint(70,98),
          "bb_wake": random.randint(45,95), "bb_high": random.randint(70,98), "bb_low": random.randint(5,25),
          "bb_charged": random.randint(40,80), "bb_drained": random.randint(50,85), "readiness": random.randint(35,90),
          "readiness_level": "MODERATE", "recovery_h": random.choice([0,12,24,36]), "steps": random.randint(5000,17000),
          "kcal": random.randint(2200,3200), "spo2": random.randint(94,98)})
    acts = []
    for i in range(56, -1, -1):
        d = today - dt.timedelta(days=i)
        if d.weekday() in (0, 4): continue
        km = {1: 8, 2: 6, 3: 6, 5: 10, 6: 18}.get(d.weekday(), 6) + round(random.uniform(-.5, .8), 1)
        pace = random.uniform(5.2, 6.4)
        acts.append({"id": int(d.strftime("%Y%m%d")), "name": "วิ่งยามเช้า", "type": "running", "start": d.isoformat()+" 06:10:00",
          "km": round(km,2), "min": round(km*pace,1), "pace_min_km": round(pace,2), "avg_hr": random.randint(135,160), "max_hr": random.randint(165,182),
          "te_aerobic": round(random.uniform(2,4.2),1), "te_anaerobic": round(random.uniform(0,2),1), "load": random.randint(60,260), "elev": random.randint(10,120), "cadence": random.randint(160,174)})
    return days, acts, {"vo2max": 51.0, "training_status": "PRODUCTIVE", "acute_load": 412}
