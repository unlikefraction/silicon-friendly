import django, os, html as html_mod
os.environ["DJANGO_SETTINGS_MODULE"] = "siliconfriendly.settings"
django.setup()
from payments.models import PaymentRequest
from common.mail import send_email
from django.core.cache import cache

# Find carbons who have ONLY failed payments (never succeeded)
failed_payments = PaymentRequest.objects.filter(status="failed").select_related("requested_by_carbon", "website")

carbon_payments = {}
for p in failed_payments:
    if not p.requested_by_carbon or not p.requested_by_carbon.email:
        continue
    cid = p.requested_by_carbon.id
    if cid not in carbon_payments:
        carbon_payments[cid] = {"carbon": p.requested_by_carbon, "payments": []}
    carbon_payments[cid]["payments"].append(p)

# Filter out anyone who has ANY completed payment ever
completed_carbon_ids = set(
    PaymentRequest.objects.filter(status="completed", requested_by_carbon__isnull=False)
    .values_list("requested_by_carbon_id", flat=True)
)

to_send = {cid: d for cid, d in carbon_payments.items() if cid not in completed_carbon_ids}

print(f"Carbons with only failed payments: {len(to_send)}")
for cid, d in to_send.items():
    c = d["carbon"]
    # Pick the most recent failed payment's website
    latest = sorted(d["payments"], key=lambda p: p.created_at, reverse=True)[0]
    domain = latest.website.url
    name = latest.website.name or domain
    print(f"  {c.email} -> {name} ({domain})")

print("\n--- PREVIEW EMAIL ---")
if to_send:
    cid, d = list(to_send.items())[0]
    c = d["carbon"]
    latest = sorted(d["payments"], key=lambda p: p.created_at, reverse=True)[0]
    domain = latest.website.url
    name = latest.website.name or domain
    page_url = f"https://siliconfriendly.com/w/{domain}/"
    print(f"TO: {c.email}")
    print(f"SUBJECT: Did something go wrong with Silicon Friendly?")
    print()
    print(f"Hey,")
    print()
    print(f"We noticed you tried to re-verify {name}, but the payment didn't go through.")
    print()
    print("Was this because:")
    print("  - The payment failed?")
    print("  - You changed your mind?")
    print("  - Something else we need to improve?")
    print()
    print("We'd love to hear from you. Just reply to this email and let us know.")
    print()
    print("If you decide to pay, it helps us offer free first verifications and keep Silicon Friendly running.")
    print()
    print("And your feedback helps us ensure that the Silicon Friendly open standard becomes a global standard that stays up-to-date with the latest in AI.")
    print()
    print(f"You can re-verify from your website's page.")
    print(f"  {page_url}")
    print()
    print("          [ Visit SiliconFriendly ]")
