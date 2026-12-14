"""Smoke-check the isolated demo only. Creates a diagnosis and one assistant thread."""

import datetime as dt
import uuid

import requests

base = "http://127.0.0.1:5174"
client = requests.Session()
client.trust_env = False
client.headers.update({"Origin": base, "X-Atlas-Demo": "1"})


def call(path, body=None, method="GET", status=200):
    r = client.request(
        method,
        base + path,
        json=body,
        timeout=15,
        allow_redirects=False,
        headers={"Idempotency-Key": str(uuid.uuid4())},
    )
    print(method, path, r.status_code)
    assert r.status_code == status
    return r


assert call("/health/ready").json()["status"] == "ready"
call("/api/v1/campaigns", status=401)
data = call("/demo/session", method="POST").json()
client.headers.update({"Authorization": "Bearer " + data["token"]})
call("/api/v1/admin/meta-write-control", status=403)
assert call("/meta/connections/ad-accounts").json()[0]["external_account_id"] == "act_simulated"
campaign = "11111111-0000-4000-8000-000000000004"
end = dt.datetime.now(dt.UTC).date()
start = end - dt.timedelta(days=1)
dates = dict(date_start=str(start), date_end=str(end))
a = call(f"/api/v1/analytics/campaigns/{campaign}?date_start={start}&date_end={end}").json()
assert a["performance_complete"] and a["commerce_complete"] and not a["provisional"]
call(
    f"/meta/connections/ad-accounts/act_simulated/campaigns/sim_history/insights?date_start={start}&date_end={start}"
)
run = call(f"/api/v1/campaigns/{campaign}/analyze", dates, "POST", 201).json()
print("Diagnosis", run["status"])
assert run["status"] == "COMPLETED" and not run["executable"]
thread = call("/api/v1/assistant/threads", method="POST", status=201).json()["thread_id"]
stream = call(
    f"/api/v1/assistant/threads/{thread}/messages",
    dict(text="Explain this campaign", intent="explain_campaign", campaign_id=campaign),
    "POST",
)
assert "event: done" in stream.text and "event: error" not in stream.text
print("Simulated analytics, diagnosis and SSE verified")
