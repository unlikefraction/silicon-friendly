"""Mail everyone whose payments only ever failed. Without --send it only says how many mails it would be."""
import django, os, sys, html as html_mod, time
os.environ["DJANGO_SETTINGS_MODULE"] = "siliconfriendly.settings"
django.setup()
from payments.models import PaymentRequest
from common.mail import send_email
from django.core.cache import cache

failed_payments = PaymentRequest.objects.filter(status="failed").select_related("requested_by_carbon", "website")

carbon_payments = {}
for p in failed_payments:
    if not p.requested_by_carbon or not p.requested_by_carbon.email:
        continue
    cid = p.requested_by_carbon.id
    if cid not in carbon_payments:
        carbon_payments[cid] = {"carbon": p.requested_by_carbon, "payments": []}
    carbon_payments[cid]["payments"].append(p)

completed_carbon_ids = set(
    PaymentRequest.objects.filter(status="completed", requested_by_carbon__isnull=False)
    .values_list("requested_by_carbon_id", flat=True)
)

to_send = {cid: d for cid, d in carbon_payments.items() if cid not in completed_carbon_ids}

SEND = "--send" in sys.argv[1:]
sent = 0
would_send = 0
for cid, d in to_send.items():
    c = d["carbon"]
    cache_key = f"abandoned_manual_email_{cid}"
    if cache.get(cache_key):
        print(f"SKIP (already sent): {c.email}")
        continue

    if not SEND:
        would_send += 1
        continue

    latest = sorted(d["payments"], key=lambda p: p.created_at, reverse=True)[0]
    domain = latest.website.url
    name = html_mod.escape(latest.website.name or domain)
    page_url = f"https://siliconfriendly.com/w/{domain}/"

    email_html = '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;max-width:600px;margin:0 auto;background:#ede8e0;">'
    email_html += '<div style="padding:32px;text-align:center;"><a href="https://siliconfriendly.com" style="font-family:Courier New,monospace;font-size:11px;color:#999;text-decoration:none;text-transform:uppercase;letter-spacing:0.15em;">siliconfriendly.com</a></div>'
    email_html += '<div style="padding:0 32px 32px;">'
    email_html += '<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 16px;">Hey,</p>'
    email_html += f'<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 16px;">We noticed you tried to re-verify <strong><a href="{page_url}" style="color:#1a1a1a;">{name}</a></strong>, but the payment didn\'t go through.</p>'
    email_html += '<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 8px;">Was this because:</p>'
    email_html += '<ul style="font-size:15px;color:#1a1a1a;line-height:1.8;margin:0 0 16px;padding-left:20px;">'
    email_html += '<li>The payment failed?</li>'
    email_html += '<li>You changed your mind?</li>'
    email_html += '<li>Something else we need to improve?</li>'
    email_html += '</ul>'
    email_html += '<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 16px;">We\'d love to hear from you. Just reply to this email and let us know.</p>'
    email_html += '<p style="font-size:14px;color:#666;line-height:1.7;margin:0 0 8px;">If you decide to pay, it helps us offer free first verifications and keep Silicon Friendly running.</p>'
    email_html += '<p style="font-size:14px;color:#666;line-height:1.7;margin:0 0 20px;">And your feedback helps us ensure that the Silicon Friendly open standard becomes a global standard that stays up-to-date with the latest in AI.</p>'
    email_html += f'<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 24px;">You can re-verify from <a href="{page_url}" style="color:#1a1a1a;font-weight:700;">your website\'s page</a>.</p>'
    email_html += f'<div style="text-align:center;margin:28px 0;"><a href="{page_url}" style="display:inline-block;background:#1a1a1a;color:#ede8e0;padding:14px 32px;text-decoration:none;font-size:15px;font-weight:700;">Visit SiliconFriendly</a></div>'
    email_html += '</div>'
    email_html += '<div style="padding:20px 32px;border-top:1px solid #d4cfc7;text-align:center;"><a href="https://siliconfriendly.com" style="font-family:Courier New,monospace;font-size:11px;color:#666;text-decoration:none;font-weight:700;">siliconfriendly.com</a><span style="color:#d4cfc7;margin:0 6px;">&middot;</span><a href="https://unlikefraction.com" style="font-family:Courier New,monospace;font-size:11px;color:#999;text-decoration:none;">unlikefraction.com</a></div>'
    email_html += '</div>'

    ok = send_email(
        to_email=c.email,
        subject="Did something go wrong with Silicon Friendly?",
        html_body=email_html,
    )
    if ok:
        cache.set(cache_key, True, timeout=604800)
        sent += 1
        print(f"SENT: {c.email} -> {domain}")
    else:
        print(f"FAILED: {c.email}")
    time.sleep(0.2)

if SEND:
    print(f"\nDone. Sent: {sent}")
else:
    print(f"\nNothing sent. It would be {would_send} mails. Add --send to really send them.")
