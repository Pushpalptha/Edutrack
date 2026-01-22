import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

def send_otp_email(receiver_email: str, otp_code: str):
    # Try ZeptoMail specific, then Zepto, then standard SMTP variables
    use_zeptomail = bool(os.getenv("ZEPTOMAIL_SMTP_HOST"))
    use_zepto = bool(os.getenv("ZEPTO_SMTP_HOST"))
    
    provider = "ZEPTOMAIL" if use_zeptomail else ("ZEPTO" if use_zepto else "STANDARD SMTP")
    prefix = "ZEPTOMAIL_" if use_zeptomail else ("ZEPTO_" if use_zepto else "")
    
    smtp_host = os.getenv(f"{prefix}SMTP_HOST") or os.getenv("SMTP_HOST")
    smtp_port = os.getenv(f"{prefix}SMTP_PORT") or os.getenv("SMTP_PORT", "587")
    smtp_user = os.getenv(f"{prefix}SMTP_USER") or os.getenv("SMTP_USER")
    smtp_pass = os.getenv(f"{prefix}SMTP_PASS") or os.getenv("SMTP_PASS")
    sender_email = os.getenv("SMTP_SENDER") or smtp_user

    subject = "Your Verification Code"
    body = f"Your verification code is: {otp_code}. It will expire in 10 minutes."

    # If no SMTP credentials, log to console
    if not all([smtp_host, smtp_user, smtp_pass]):
        print(f"\n[MOCK EMAIL] To: {receiver_email}\nSubject: {subject}\nBody: {body}\n")
        print(f"DEBUG: Missing {provider} credentials. Host: {smtp_host}, User: {smtp_user}, Pass: {'Found' if smtp_pass else 'Missing'}")
        return True

    try:
        msg = MIMEMultipart()
        msg['From'] = f"Authentication <{sender_email}>"
        msg['To'] = receiver_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        print(f"Connecting to {provider} server ({smtp_host})...")
        server = smtplib.SMTP(smtp_host, int(smtp_port))
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)
        server.quit()
        print(f"Email sent successfully via {provider} to {receiver_email}")
        return True
    except Exception as e:
        print(f"Error sending email via {provider} to {receiver_email}: {type(e).__name__}: {e}")
        return False
