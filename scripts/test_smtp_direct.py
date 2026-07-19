"""
Direct SMTP test - bypasses stale environment variables.
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Direct credentials (correct ones from .env)
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_HOST_USER = 'mrgreatosagie@gmail.com'
EMAIL_HOST_PASSWORD = 'nxqnumppkucfvhcu'
FROM_EMAIL = 'mrgreatosagie@gmail.com'
TO_EMAIL = 'hedob53142@fisedo.com'

# Remove any overriding env vars
for key in ['EMAIL_HOST_USER', 'EMAIL_HOST_PASSWORD', 'DEFAULT_FROM_EMAIL']:
    if key in os.environ:
        del os.environ[key]

print(f"Connecting to {EMAIL_HOST}:{EMAIL_PORT}...")
print(f"User: {EMAIL_HOST_USER}")
print(f"Password length: {len(EMAIL_HOST_PASSWORD)}")

try:
    server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT, timeout=30)
    server.set_debuglevel(True)
    server.ehlo()
    server.starttls()
    server.ehlo()
    server.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
    
    # Create message
    msg = MIMEMultipart('alternative')
    msg['Subject'] = 'Direct SMTP Test - Email Bot System'
    msg['From'] = FROM_EMAIL
    msg['To'] = TO_EMAIL
    
    html = """
    <html>
    <body>
        <h1>Direct SMTP Test</h1>
        <p>This is a direct SMTP test from the Email Bot system.</p>
        <p>Time: {{time}}</p>
    </body>
    </html>
    """
    
    part = MIMEText(html, 'html')
    msg.attach(part)
    
    server.sendmail(FROM_EMAIL, [TO_EMAIL], msg.as_string())
    server.quit()
    print("\n✅ SUCCESS: Email sent successfully!")
    
except Exception as e:
    print(f"\n❌ FAILED: {type(e).__name__}: {e}")