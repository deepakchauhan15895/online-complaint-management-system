"""Run this in the cms folder to diagnose email setup:  python check_email.py"""
import os

print("=" * 55)
print(" EMAIL SETUP DIAGNOSTIC")
print("=" * 55)

# 1. dotenv installed?
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("1. python-dotenv installed ......... OK")
except ImportError:
    print("1. python-dotenv installed ......... MISSING")
    print("   FIX: pip install python-dotenv")

# 2. .env file present?
env_files = [f for f in os.listdir('.') if f.startswith('.env')]
if '.env' in env_files:
    print("2. .env file in this folder ........ OK")
else:
    print("2. .env file in this folder ........ NOT FOUND")
    print(f"   Files starting with .env here: {env_files}")
    print("   FIX: create a file named exactly '.env' (not .env.txt or .env.example)")

# 3. Values loaded?
u = os.environ.get('MAIL_USERNAME', '')
p = os.environ.get('MAIL_PASSWORD', '')
print(f"3. MAIL_USERNAME ................... {'OK ('+u+')' if u else 'EMPTY'}")
print(f"4. MAIL_PASSWORD ................... {'OK ('+str(len(p))+' chars)' if p else 'EMPTY'}")
if p and ' ' in p:
    print("   WARNING: password has spaces - remove them!")
if p and len(p) != 16:
    print(f"   WARNING: Gmail app passwords are 16 chars; yours is {len(p)}")

# 5. Actually try sending a test email
if u and p:
    print("5. Trying to connect to Gmail ......")
    import smtplib
    try:
        s = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
        s.starttls()
        s.login(u, p)
        s.quit()
        print("   CONNECTION OK - emails will work!")
    except Exception as e:
        print(f"   CONNECTION FAILED: {e}")
        print("   Most likely: wrong app password, or 2-Step Verification not enabled.")
else:
    print("5. Skipping connection test (credentials missing above)")
print("=" * 55)
