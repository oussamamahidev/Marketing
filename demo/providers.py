"""Private HTTP fixtures for Commerce, Orders and Meta. No upstream network calls."""

from datetime import date, timedelta
from hashlib import sha256

from fastapi import FastAPI, HTTPException, Request
from fixtures import ACCOUNT, CREATIVES, PRODUCTS, SAMPLE, SELLER

app = FastAPI(docs_url=None, openapi_url=None)


@app.get("/health")
def health():
    return {"status": "simulated"}


@app.get("/v1/sellers/{seller}/{resource:path}")
def read(seller: str, resource: str, request: Request):
    if (
        seller != str(SELLER)
        or request.headers.get("X-Seller-ID") != seller
        or request.headers.get("X-Service-Identity") != "simulator"
    ):
        raise HTTPException(404)
    for p, c in zip(PRODUCTS, CREATIVES, strict=True):
        base = "products/" + p["productId"]
        scope = dict(seller_id=seller, product_id=p["productId"])
        if resource == base:
            return dict(
                **scope, name=p["title"], price_centimes=25000, gross_margin_pct=p["grossMarginPct"]
            )
        if resource == base + "/inventory-summary":
            return dict(**scope, available_units=p["availableUnits"], warehouse_count=1)
        if resource == base + "/order-outcomes":
            return dict(
                **scope, orders_in_sample=200, cancellation_rate_pct="8", return_rate_pct="4"
            )
        if resource == "creatives/" + c["creativeId"]:
            return dict(
                creative_id=c["creativeId"],
                seller_id=seller,
                name=c["title"],
                media_url="https://media.demo.invalid/studio.jpg",
                media_type="IMAGE",
                status="APPROVED",
            )
    if resource == f"campaigns/{SAMPLE}/commerce-outcomes":
        q = request.query_params
        start, end = date.fromisoformat(q["date_start"]), date.fromisoformat(q["date_end"])
        days = [
            dict(
                cohort_date=start + timedelta(days=i),
                placed=45,
                confirmed=42,
                shipped=42,
                delivered=40,
                returned=2,
                cancelled=3,
                pending=0,
                confirmation_eligible=45,
                delivery_attempted=42,
                delivered_revenue_centimes=1000000,
                returned_revenue_centimes=0,
                cogs_centimes=460000,
                complete=True,
            )
            for i in range((end - start).days)
        ]
        return dict(
            seller_id=seller,
            campaign_id=SAMPLE,
            product_id=PRODUCTS[0]["productId"],
            external_campaign_id="sim_history",
            date_start=start,
            date_end=end,
            observed_at=q["as_of"],
            currency="MAD",
            attribution_basis="tracked_campaign_interaction",
            revenue_basis="recognized_delivery_gross",
            cohort_timezone="UTC",
            attribution_rule_version="demo-1",
            attribution_window_days=int(q["attribution_window_days"]),
            source_version="simulated-orders",
            days=days,
        )
    raise HTTPException(404)


@app.post("/tools/call")
def tool(request: Request, body: dict):
    if request.headers.get("Authorization") != "Bearer simulation":
        raise HTTPException(403)
    name, args = body["tool"], body["arguments"]
    if name == "meta.ads.accounts.list":
        return {
            "accounts": [
                dict(id=ACCOUNT, name="Atlas Studio · Demo MAD", currency="MAD", status="ACTIVE")
            ]
        }
    if args.get("account_id") != ACCOUNT:
        raise HTTPException(404)
    if name == "meta.ads.campaigns.create_paused" and args["initial_status"] == "PAUSED":
        suffix = sha256(args["idempotency_key"].encode()).hexdigest()[:24]
        return {
            "publication": dict(
                account_id=ACCOUNT,
                campaign_id="sim_" + suffix,
                ad_set_id="set_" + suffix,
                creative_id="asset_" + suffix,
                ad_id="ad_" + suffix,
                status="PAUSED",
            )
        }
    if name in ("meta.ads.campaigns.pause", "meta.ads.campaigns.resume") and args[
        "campaign_id"
    ].startswith("sim_"):
        return {
            "campaign": dict(
                account_id=ACCOUNT,
                campaign_id=args["campaign_id"],
                status="PAUSED" if name.endswith(".pause") else "ACTIVE",
            )
        }
    if name == "meta.ads.campaigns.insights.get" and args["campaign_id"] == "sim_history":
        start, end = date.fromisoformat(args["date_start"]), date.fromisoformat(args["date_end"])
        n = (end - start).days + 1
        return {
            "insights": dict(
                **args,
                spend_centimes=36000 * n,
                impressions=12400 * n,
                clicks=430 * n,
                purchases=44 * n,
                purchase_value_centimes=1100000 * n,
                reporting_timezone="UTC",
            )
        }
    raise HTTPException(404)
