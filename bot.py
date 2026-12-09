import os
import time
import requests
import json
import re
import asyncio
import threading
from meesho_api import request_meesho_otp, verify_meesho_otp

# ================= CONFIGURATION =================
GRIZZLY_API_KEY = "da0b96e131bfe7770fe4466c1019d46a"
GRIZZLY_URL = "https://api.grizzlysms.com/stubs/handler_api.php"
GRIZZLY_SERVICE = "hp"
GRIZZLY_COUNTRY = "22"
MIN_PRICE = "0.09"
MAX_PRICE = "0.11"
MIN_BALANCE = "0.10"

SPEEDZ_API_KEY = "AK_NSl2HyYGhsZhasP7QOmjYT2ENGaxBbBG"
SPEEDZ_URL = "https://tubesave.in"
SPEEDZ_SERVICE = "meesho"

TG_TOKEN = "8483145761:AAH6odoJZ4mnI6mDfUIvw0SYtPP2t7tO3So"
TG_CHAT_ID = "1866858814"

OTP_WAIT_ATTEMPTS = 22
OTP_CHECK_INTERVAL = 5
# =================================================

def send_msg(text):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    payload = {"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"TG Error: {e}")

def check_balance():
    try:
        res = requests.get(f"{GRIZZLY_URL}?api_key={GRIZZLY_API_KEY}&action=getBalance", timeout=15)
        if "ACCESS_BALANCE:" in res.text:
            return float(res.text.split(":")[1])
    except:
        pass
    return 0.0

def check_number_checker(phone):
    headers = {
        "X-API-Key": SPEEDZ_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {"number": phone, "service": SPEEDZ_SERVICE}
    try:
        res = requests.post(f"{SPEEDZ_URL}/api/v1/check", json=payload, headers=headers, timeout=15)
        text = res.text
        if '"is_registered":false' in text or '"is_registered": false' in text:
            return True
        elif '"is_registered":true' in text or '"is_registered": true' in text:
            return False
        else:
            return False
    except Exception as e:
        print(f"❌ Speedz API Error: {e}")
        return False

def buy_number():
    max_tries = 3
    for i in range(1, max_tries + 1):
        print(f"   📞 Buy try {i}/{max_tries}...")
        url = f"{GRIZZLY_URL}?api_key={GRIZZLY_API_KEY}&action=getNumberV2&service={GRIZZLY_SERVICE}&country={GRIZZLY_COUNTRY}&minPrice={MIN_PRICE}&maxPrice={MAX_PRICE}"
        try:
            res = requests.get(url, timeout=20)
            text = res.text
            if "NO_BALANCE" in text or "BAD_KEY" in text:
                return None, None
            if text.startswith("{") and "activationId" in text:
                data = json.loads(text)
                return str(data.get("activationId")), data.get("phoneNumber")
            if i < max_tries:
                time.sleep(3)
        except:
            if i < max_tries:
                time.sleep(3)
    return None, None

def background_cancel(act_id):
    time.sleep(120)
    try:
        resp = requests.get(f"{GRIZZLY_URL}?api_key={GRIZZLY_API_KEY}&action=setStatus&status=8&id={act_id}", timeout=15).text
        if "ACCESS_CANCEL" in resp:
            print(f"\n   ✅ [Bg] Auto-Cancelled ID={act_id}")
    except:
        pass

def cancel_number(act_id):
    if not act_id: return
    print(f"   🗑️ Cancelling ID={act_id}...")
    try:
        resp = requests.get(f"{GRIZZLY_URL}?api_key={GRIZZLY_API_KEY}&action=setStatus&status=8&id={act_id}", timeout=15).text
        if "ACCESS_CANCEL" in resp or "NO_ACTIVATION" in resp:
            print("   ✅ Cancelled")
        elif "EARLY_CANCEL_DENIED" in resp:
            print("   ⏳ Early denied. Background retry in 2 min...")
            threading.Thread(target=background_cancel, args=(act_id,), daemon=True).start()
    except Exception as e:
        print(f"   ❌ Cancel Error: {e}")

def get_otp(act_id):
    url = f"{GRIZZLY_URL}?api_key={GRIZZLY_API_KEY}&action=getStatus&id={act_id}"
    for attempt in range(OTP_WAIT_ATTEMPTS):
        try:
            res = requests.get(url, timeout=10)
            text = res.text
            if "STATUS_OK:" in text:
                return text.split(":")[1].strip().replace('"', '').replace(' ', '')
            elif "STATUS_CANCEL" in text:
                break
        except:
            pass
        print(".", end="", flush=True)
        time.sleep(OTP_CHECK_INTERVAL)
    print("")
    return None

async def main():
    print("🚀 Auto Bot Started...")
    # send_msg("🚀 <b>Auto Bot Started (Auto-Input)</b>")  # <-- Yeh message off kar diya

    attempt = 0
    while True:
        attempt += 1
        print(f"\n{'='*40}\n🔁 Attempt #{attempt}\n{'='*40}")
        
        bal = check_balance()
        print(f"💰 Current Balance: ${bal}")
        if bal < float(MIN_BALANCE):
            print(f"❌ Low Balance: ${bal}")
            # send_msg(f"❌ <b>Low Balance</b> Current: ${bal}") # <-- Yeh bhi off kar diya (spam roka)
            time.sleep(60)
            continue
        
        act_id, phone = buy_number()
        if not act_id or not phone:
            time.sleep(10)
            continue
            
        # 10 digit format fix
        clean_phone = re.sub(r'\D', '', str(phone))
        if clean_phone.startswith("91") and len(clean_phone) > 10:
            clean_phone = clean_phone[2:]
        clean_phone = clean_phone[-10:]
        
        print(f"✅ Grizzly Number: +{phone} | Clean: {clean_phone} | ID: {act_id}")
        
        if len(clean_phone) != 10:
            cancel_number(act_id)
            continue

        print("🔍 NumCheck...")
        if not check_number_checker(clean_phone):
            print("❌ REGISTERED")
            cancel_number(act_id)
            time.sleep(2)
            continue
            
        print(f"🎉 FRESH NUMBER! Auto-sending to Meesho...")
        # send_msg(f"📱 <b>Fresh Number Found</b>\n📞 <code>+91{clean_phone}</code>\n🆔 ID: <code>{act_id}</code>\n⏳ Sending OTP Request...") # <-- Yeh off kar diya
        
        # --- AUTO INPUT FOR NUMBER ---
        manual_num = clean_phone
        print(f"[*] Auto-Input Number: {manual_num}")
        
        print(f"\n[*] Meesho OTP Request bhej rahe hain for: {manual_num}")
        res = await request_meesho_otp(manual_num)
        
        if not res.get("ok"):
            print(f"❌ Meesho API error: {res.get('error')}")
            send_msg(f"❌ <b>Meesho OTP Failed</b>\n📞 {manual_num}\nError: {res.get('error')}") # <-- Yeh rakha hai taaki error pata chale
            cancel_number(act_id)
            continue
            
        session = res["session"]
        print("[+] OTP Request successful! Waiting for OTP from Grizzly...")
        # send_msg(f"✅ <b>OTP Request Accepted</b>\n📞 <code>+91{manual_num}</code>\n⏳ Waiting for OTP...") # <-- Yeh off kar diya
        
        # --- AUTO INPUT FOR OTP ---
        otp = get_otp(act_id)
        
        if not otp:
            print("❌ OTP Timeout.")
            # send_msg(f"⏱️ <b>OTP Timeout</b>\n📞 {manual_num}") # <-- Yeh off kar diya
            cancel_number(act_id)
            continue
            
        print(f"🔐 OTP Received: {otp}")
        # send_msg(f"🔐 <b>OTP Received</b>\n📞 Phone: <code>+91{manual_num}</code>\n🔑 OTP: <code>{otp}</code>\n⏳ Logging in...") # <-- OTP aane ka message bhi off kar diya
        
        # --- VERIFY ---
        print("[*] Verifying OTP with Meesho...")
        verify_res = await verify_meesho_otp(manual_num, otp, session)
        
        if verify_res.get("ok"):
            print("🎉 Login Successful!")
            account_json = {
                "mobile": manual_num,
                "user_id": verify_res.get("user_id"),
                "xo": verify_res.get("xo"),
                "instance_id": verify_res.get("instance_id"),
                "source": "auto_bot"
            }
            json_str = json.dumps(account_json, indent=2)
            # ⭐ YEH MESSAGE RAHEGA (Yahi main goal hai) ⭐
            msg = f"✅ <b>Login Success</b>\n📞 Phone: <code>+91{manual_num}</code>\n\n<b>JSON:</b>\n<pre>{json_str}</pre>"
            send_msg(msg)
            
            # Mark number complete
            requests.get(f"{GRIZZLY_URL}?api_key={GRIZZLY_API_KEY}&action=setStatus&status=6&id={act_id}")
        else:
            print(f"❌ Verify Failed: {verify_res.get('error')}")
            send_msg(f"❌ <b>Login Failed</b>\nOTP: {otp}\nError: {verify_res.get('error')}") # <-- Fail hone par batayega
            cancel_number(act_id)
            
        time.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
