import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

# Load variables from .env (since we are in myapp/backend already)
load_dotenv('.env')

def test_smtp():
    # Try ZeptoMail specific, then Zepto, then standard SMTP variables
    use_zeptomail = bool(os.getenv("ZEPTOMAIL_SMTP_HOST"))
    use_zepto = bool(os.getenv("ZEPTO_SMTP_HOST"))
    
    provider = "ZEPTOMAIL" if use_zeptomail else ("ZEPTO" if use_zepto else "STANDARD SMTP")
    prefix = "ZEPTOMAIL_" if use_zeptomail else ("ZEPTO_" if use_zepto else "")

    smtp_host = os.getenv(f"{prefix}SMTP_HOST") or os.getenv("SMTP_HOST")
    smtp_port = os.getenv(f"{prefix}SMTP_PORT") or os.getenv("SMTP_PORT", "587")
    smtp_user = os.getenv(f"{prefix}SMTP_USER") or os.getenv("SMTP_USER")
    smtp_pass = os.getenv(f"{prefix}SMTP_PASS") or os.getenv("SMTP_PASS")

    print("--- SMTP Configuration ---")
    print(f"Host: {smtp_host}")
    print(f"Port: {smtp_port}")
    print(f"User: {smtp_user}")
    print(f"Pass: {'*' * len(smtp_pass) if smtp_pass else 'MISSING'}")
    print("--------------------------")

    if not all([smtp_host, smtp_port, smtp_user, smtp_pass]):
        print("Error: Missing one or more SMTP environment variables.")
        print("Make sure you have SMTP_HOST, SMTP_PORT, SMTP_USER, and SMTP_PASS in your .env file.")
        return

    receiver_email = smtp_user  # Send a test email to yourself
    subject = "SMTP Test Connection"
    body = "This is a test email to verify your SMTP configuration."

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = receiver_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        print(f"Connecting to {smtp_host}:{smtp_port}...")
        server = smtplib.SMTP(smtp_host, int(smtp_port))
        server.starttls()
        
        print(f"Logging in as {smtp_user}...")
        server.login(smtp_user, smtp_pass)
        
        print("Sending test email...")
        server.send_message(msg)
        server.quit()
        print("Success! Test email sent.")
    except Exception as e:
        print(f"Failed to send test email: {type(e).__name__}: {e}")

if __name__ == "__main__":
    test_smtp()
