"""ใช้ครั้งเดียว (เฉพาะคนที่เปิดยืนยันตัวตน 2 ขั้นตอน/MFA ของ Garmin) เพื่อสร้าง GARMIN_TOKENS
รันใน Google Colab หรือคอมพิวเตอร์ แล้วคัดลอกข้อความยาวๆ ที่ได้ไปใส่ใน GitHub Secrets"""
import getpass
from garminconnect import Garmin

email = input("อีเมล Garmin: ")
pw = getpass.getpass("รหัสผ่าน Garmin: ")
api = Garmin(email, pw, prompt_mfa=lambda: input("ใส่รหัส MFA ที่ Garmin ส่งให้: "))
api.login()
print("\n===== คัดลอกตั้งแต่บรรทัดถัดไปจนจบ ใส่เป็น GARMIN_TOKENS =====")
print(api.client.dumps())
