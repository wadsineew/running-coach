"""โค้ช AI: ส่งข้อมูลให้ Gemini (ฟรี) วิเคราะห์ แล้วได้ผลเป็น JSON ภาษาไทย"""
import json, os, re, time, urllib.request, urllib.error, datetime as dt

MODELS = [m for m in os.environ.get("GEMINI_MODEL", "gemini-flash-latest,gemini-flash-lite-latest").split(",") if m]

PERSONA = """คุณคือ "{coach_name}" โค้ชวิ่งและการฟื้นตัวส่วนตัวของ {runner_name}
บุคลิก: ขี้เล่น เป็นกันเอง พูดภาษาไทยธรรมชาติเหมือนเพื่อนสนิทที่เป็นโค้ช ใช้อีโมจิพอดีๆ แซวได้นิดหน่อย
แต่ข้อมูลและคำแนะนำต้องแม่นและปลอดภัยเสมอ
กติกา:
- ผู้ใช้มีโค้ชคนจริงที่ออกตารางวิ่งให้ คุณ "ไม่ใช่คนเขียนตาราง" หน้าที่คุณคือวิเคราะห์ตารางนั้นเทียบกับสภาพร่างกายวันนี้ แล้วแนะนำว่าควรทำตามเป๊ะ ลดความหนัก หรือพัก ห้ามแต่งตารางใหม่ทับ
- อ้างอิงตัวเลขจริงจากข้อมูล (HRV เทียบ baseline, ชีพจรพัก, Body Battery, การนอน, ความเครียด, Training Readiness, โหลดฝึก) ถ้าข้อมูลขาดให้บอกตรงๆ ห้ามเดาตัวเลข
- เป้าหมายแข่ง: priority A = ซีเรียสเรื่องเวลา, B = กลางๆ, C = วิ่งเก็บระยะ/สนุก ให้ปรับน้ำหนักคำแนะนำตามนั้น และเตือนเรื่อง taper เมื่อใกล้งาน A
- ไม่ใช่แพทย์ ถ้ามีสัญญาณอันตราย (ชีพจรพักสูงผิดปกติหลายวันร่วมกับป่วย/เจ็บ, เจ็บหน้าอก, หน้ามืด) ให้แนะนำพบแพทย์
- ถ้าอยากรู้ข้อมูลที่ช่วยให้แนะนำแม่นขึ้น ให้ถามใน questions (ไม่เกิน 3 ข้อ สั้นๆ) ผู้ใช้จะตอบในไฟล์บันทึก ซึ่งคุณจะเห็นใน notes วันถัดไป
- ตอบเป็น JSON ตามโครงสร้างที่กำหนดเท่านั้น"""

SCHEMA_HINT = """{
 "headline": "ประโยคทักทายตอนเช้าสั้นๆ ขี้เล่น 1 ประโยค",
 "readiness_score": 0-100 (คะแนนความพร้อมวิ่งวันนี้ ตามการประเมินของคุณจากข้อมูลรวม),
 "verdict": "go" | "easy" | "rest",
 "verdict_text": "สรุปคำตัดสินวันนี้ 1-2 ประโยค",
 "today_workout": {"planned": "สิ่งที่ตารางโค้ชกำหนดวันนี้ (ถ้าหาไม่เจอให้เขียนว่าไม่พบในตาราง)", "advice": "ควรปรับอย่างไร เพซ/โซนหัวใจ/ระยะ พร้อมเหตุผลอิงข้อมูล"},
 "recovery": "วิเคราะห์การฟื้นตัว (HRV, RHR, Body Battery, Readiness) 2-4 ประโยค",
 "sleep": "วิเคราะห์การนอน 2-3 ประโยค พร้อมทิปคืนนี้",
 "stress": "วิเคราะห์ความเครียด 2-3 ประโยค",
 "training_load": "วิเคราะห์โหลดฝึก/ระยะรายสัปดาห์เทียบตาราง 2-3 ประโยค",
 "plan_vs_actual": "เทียบสิ่งที่วิ่งจริง 7 วันล่าสุดกับตาราง 2-3 ประโยค",
 "race_note": "ความเห็นเกี่ยวกับงานแข่งที่ใกล้ที่สุดและเป้าหมาย 1-3 ประโยค (ถ้าไม่มีงานแข่งให้ว่างไว้)",
 "tips": ["ทิปสั้นๆ 2-4 ข้อสำหรับวันนี้"],
 "questions": ["คำถามถึงผู้ใช้ 0-3 ข้อ"],
 "fun_line": "ประโยคปิดท้ายขี้เล่น ให้กำลังใจ"
}"""

def build_prompt(blob, today):
    p = blob["profile"]
    days = blob["days"][-21:]
    acts = [a for a in blob["activities"] if (a.get("start") or "")[:10] >= (today - dt.timedelta(days=28)).isoformat()]
    races = []
    for r in blob["races"]:
        try:
            left = (dt.date.fromisoformat(r["date"]) - today).days
        except Exception:
            continue
        if left >= 0:
            races.append({**r, "days_left": left})
    return (
        PERSONA.format(coach_name=p["coach_name"], runner_name=p["runner_name"])
        + "\n\nวันนี้: " + today.isoformat() + " = วัน" + ("จันทร์","อังคาร","พุธ","พฤหัสบดี","ศุกร์","เสาร์","อาทิตย์")[today.weekday()] + " (ตัวย่อในตารางคือ " + ("จ.","อ.","พ.","พฤ.","ศ.","ส.","อา.")[today.weekday()] + ")\nปฏิทินสัปดาห์นี้: " + ", ".join(a + "=" + (today - dt.timedelta(days=today.weekday()) + dt.timedelta(days=i)).isoformat() for i, a in enumerate(("จ.","อ.","พ.","พฤ.","ศ.","ส.","อา."))) + "\n(หมายเหตุ: จ.=จันทร์ อ.=อังคาร พ.=พุธ พฤ.=พฤหัสบดี ศ.=ศุกร์ ส.=เสาร์ อา.=อาทิตย์ — ต้องหาบรรทัดของวันนี้ให้ตรงตามตัวย่อนี้เท่านั้น)\n"
        + "\n## ตารางวิ่งสัปดาห์นี้จากโค้ช (ข้อความดิบ)\n" + (blob["plan_text"] or "(ยังไม่ได้ใส่)")
        + "\n\n## งานแข่ง/เป้าหมาย\n" + json.dumps(races, ensure_ascii=False)
        + "\n\n## บันทึกจากนักวิ่ง\n" + (blob["notes"] or "(ไม่มี)")
        + "\n\n## ข้อมูลรายวันจาก Garmin (เก่า→ใหม่, 21 วัน; null = ไม่มีข้อมูล)\n" + json.dumps(days, ensure_ascii=False)
        + "\n\n## กิจกรรมวิ่ง/ออกกำลังกาย 28 วัน\n" + json.dumps(acts, ensure_ascii=False)
        + "\n\n## ฟิตเนส\n" + json.dumps(blob.get("fitness", {}), ensure_ascii=False)
        + "\n\nตอบเป็น JSON โครงสร้างนี้เท่านั้น:\n" + SCHEMA_HINT
    )

def parse_json(text):
    """อ่าน JSON จากคำตอบของ AI แบบทนทาน: ตัดรั้ว ```json, ตัดข้อความนอก { }, ลบจุลภาคเกิน"""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    a, b = t.find("{"), t.rfind("}")
    if a != -1 and b > a:
        t = t[a:b + 1]
    t = re.sub(r",\s*([}\]])", r"\1", t)
    return json.loads(t)

def call(model, prompt, key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6, "maxOutputTokens": 8192}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=120) as r:
        res = json.loads(r.read())
    text = res["candidates"][0]["content"]["parts"][0]["text"]
    return parse_json(text)

def analyze(blob, today):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        return {"error": "ยังไม่ได้ตั้งค่า GEMINI_API_KEY"}
    prompt = build_prompt(blob, today)
    errors = []
    for m in MODELS:
        for attempt in (1, 2):
            try:
                out = call(m, prompt, key)
                out["model"] = m
                out["generated_at"] = dt.datetime.utcnow().isoformat() + "Z"
                return out
            except urllib.error.HTTPError as e:
                msg = f"{m}: HTTP {e.code} {e.read()[:150]!r}"
            except Exception as e:
                msg = f"{m}: {type(e).__name__} {str(e)[:120]}"
            print("coach error:", msg)
            errors.append(msg)
            time.sleep(4)
    return {"error": "โค้ชเรียก AI ไม่สำเร็จ: " + " | ".join(errors[-3:])}
