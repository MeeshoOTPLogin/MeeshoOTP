import requests
import json
import random
import string

# Meesho API Constants
BASE_URL = "https://prod.meeshoapi.com"
HEADERS = {
    "User-Agent": "okhttp/4.9.0",
    "Content-Type": "application/json; charset=UTF-8",
    "authorization": "32c4d8137cn9eb493a1921f203173080",
    "app-version": "17.6",
    "app-version-code": "544",
    "country-iso": "in",
    "application-id": "com.meesho.supply",
    "app-sdk-version": "33",
    "app-client-id": "android"
}

def generate_instance_id():
    return ''.join(random.choices(string.hexdigits.lower(), k=32))

def request_otp(phone_number):
    url = f"{BASE_URL}/api/1.0/user/login/request-otp"
    payload = {
        "payload": phone_number # Simplified: Meesho encrypts this, but some bypasses use raw phone
    }
    try:
        res = requests.post(url, json=payload, headers=HEADERS, timeout=15)
        data = res.json()
        if "request_id" in data:
            return data["request_id"]
    except Exception as e:
        print(f"OTP Request Error: {e}")
    return None

def verify_otp(phone_number, otp, request_id):
    url = f"{BASE_URL}/api/2.0/user/login"
    payload = {
        "request_id": request_id,
        "otp": str(otp),
        "login_type": "meesho_sms_auth",
        "ga_id": "40dedca3-8e06-4fb1-b7e5-cb0fc9347c67"
    }
    try:
        res = requests.post(url, json=payload, headers=HEADERS, timeout=15)
        data = res.json()
        
        if "xoox" in data:
            return {
                "mobile": str(phone_number)[-10:],
                "user_id": str(data["user"]["user_id"]),
                "xo": data["xoox"].get("xo"),
                "ox": data["xoox"].get("ox"),
                "instance_id": HEADERS.get("instance-id", generate_instance_id()),
                "source": "otp"
            }
    except Exception as e:
        print(f"OTP Verify Error: {e}")
    return None