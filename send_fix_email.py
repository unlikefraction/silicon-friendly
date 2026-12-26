"""Mail everyone with a finished check that their report link is fixed. Without --send it only says how many mails it would be."""
import django, os, sys, html, time
os.environ["DJANGO_SETTINGS_MODULE"] = "siliconfriendly.settings"
django.setup()
from websites.models import CheckJob
from common.mail import send_email
from django.core.cache import cache

SENT_KEY_PREFIX = "fix_email_sent_"
SEND = "--send" in sys.argv[1:]

cmap = {}
for j in CheckJob.objects.filter(status="done").select_related("carbon"):
    if not j.carbon or not j.carbon.email:
        continue
    cmap.setdefault(j.carbon.id, {"email": j.carbon.email, "sites": []})
    cmap[j.carbon.id]["sites"].append({
        "nm": j.website_name or j.domain,
        "dm": j.domain,
        "jid": j.id,
        "lv": j.overall_level,
    })

print(f"Total carbons: {len(cmap)}")
seen_emails = set()
success = 0
failed = 0
skipped = 0
would_send = 0

for cid, d in cmap.items():
    email = d["email"]
    
    # Dedup by email
    if email in seen_emails:
        skipped += 1
        continue
    seen_emails.add(email)
    
    # Idempotency: check Redis
    cache_key = SENT_KEY_PREFIX + str(cid)
    if cache.get(cache_key):
        skipped += 1
        continue

    if not SEND:
        would_send += 1
        continue

    sites_html = ""
    for i, s in enumerate(d["sites"]):
        url = f"https://siliconfriendly.com/w/{s['dm']}/"
        sites_html += f'<div style="padding:12px 0;border-bottom:1px solid #d4cfc7;"><strong>{i+1}. {html.escape(s["nm"])}</strong> (L{s["lv"]})<br><a href="{url}" style="color:#1a1a1a;font-family:Courier New,monospace;font-size:13px;">{url}</a></div>'

    email_html = '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;max-width:600px;margin:0 auto;background:#ede8e0;">'
    email_html += '<div style="padding:32px;text-align:center;"><a href="https://siliconfriendly.com" style="font-family:Courier New,monospace;font-size:11px;color:#999;text-decoration:none;text-transform:uppercase;letter-spacing:0.15em;">siliconfriendly.com</a></div>'
    email_html += '<div style="padding:0 32px 32px;">'
    email_html += '<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 16px;">Hey,</p>'
    email_html += '<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 16px;">In the evaluation email for your website, the report link was sending to .ai when Silicon Friendly is at <strong>.com</strong> &mdash; we\'ve fixed that.</p>'
    email_html += '<p style="font-size:15px;color:#1a1a1a;line-height:1.7;margin:0 0 20px;">For your website that was already evaluated, here\'s the link to view the detailed evaluation report. It tells you everything that happened during the evaluation, how you rank among your competitors, and how you can be more silicon friendly:</p>'
    email_html += f'<div style="border:1px solid #d4cfc7;padding:0 16px;margin-bottom:24px;">{sites_html}</div>'
    email_html += '<div style="text-align:center;margin:28px 0;"><a href="https://siliconfriendly.com" style="display:inline-block;background:#1a1a1a;color:#ede8e0;padding:14px 32px;text-decoration:none;font-size:15px;font-weight:700;">Visit SiliconFriendly</a></div>'
    email_html += '</div>'
    email_html += '<div style="padding:20px 32px;border-top:1px solid #d4cfc7;text-align:center;"><a href="https://siliconfriendly.com" style="font-family:Courier New,monospace;font-size:11px;color:#666;text-decoration:none;font-weight:700;">siliconfriendly.com</a><span style="color:#d4cfc7;margin:0 6px;">&middot;</span><a href="https://unlikefraction.com" style="font-family:Courier New,monospace;font-size:11px;color:#999;text-decoration:none;">unlikefraction.com</a></div>'
    email_html += '</div>'

    ok = send_email(
        to_email=email,
        subject="Your SiliconFriendly report link has been fixed",
        html_body=email_html,
    )
    if ok:
        success += 1
        # Mark as sent in Redis (7 day TTL)
        cache.set(cache_key, True, timeout=604800)
    else:
        failed += 1

    if success % 50 == 0 and success > 0:
        print(f"  ... sent {success} so far")
    time.sleep(0.1)

if SEND:
    print(f"\nDone. Sent: {success}, Failed: {failed}, Skipped: {skipped}")
else:
    print(f"\nNothing sent. It would be {would_send} mails, skipped: {skipped}. Add --send to really send them.")
