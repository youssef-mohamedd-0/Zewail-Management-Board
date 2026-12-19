"""Optional SMTP adapter with bounded retry for outbound notification email."""
import os, smtplib, time
from email.message import EmailMessage

def send_notification_email(recipient, subject, body, attempts=3):
    host=os.environ.get('SMTP_HOST'); sender=os.environ.get('SMTP_FROM')
    if not host or not sender: return False  # in-app notifications remain available
    port=int(os.environ.get('SMTP_PORT','587')); username=os.environ.get('SMTP_USERNAME'); password=os.environ.get('SMTP_PASSWORD')
    for attempt in range(max(1,attempts)):
        try:
            msg=EmailMessage(); msg['Subject']=subject; msg['From']=sender; msg['To']=recipient; msg.set_content(body)
            with smtplib.SMTP(host,port,timeout=10) as server:
                server.starttls()
                if username: server.login(username,password or '')
                server.send_message(msg)
            return True
        except (OSError,smtplib.SMTPException):
            if attempt+1 < attempts: time.sleep(min(2 ** attempt,4))
    return False
