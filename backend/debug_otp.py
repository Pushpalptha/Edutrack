from database import SessionLocal
from models import OTPVerification
import time

def debug_otp():
    db = SessionLocal()
    try:
        otps = db.query(OTPVerification).all()
        with open("otp_debug.log", "w") as f:
            f.write(f"Total OTP records in DB: {len(otps)}\n")
            now = int(time.time())
            for otp in otps:
                status = "EXPIRED" if otp.expires_at < now else "VALID"
                f.write(f"ID: {otp.id}\n")
                f.write(f"  Email: {repr(otp.email)}\n")
                f.write(f"  Code:  {repr(otp.otp_code)}\n")
                f.write(f"  Expires: {otp.expires_at} ({status})\n")
                f.write(f"  Now:     {now}\n")
                f.write("-" * 20 + "\n")
            print(f"Debug info written to otp_debug.log. Found {len(otps)} records.")
    except Exception as e:
        print(f"Error during OTP debug: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    debug_otp()
