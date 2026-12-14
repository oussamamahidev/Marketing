"""Resume a seller-owned paused campaign through the deterministic P14 action core.

PURPOSE: expose the explicit ACTIVE status action without duplicating mutation safeguards.
RESPONSIBILITY: declare the resume intent; shared action logic owns validation, SQL write control and reconciliation.
DEPENDENCIES: application.campaigns.pause only.
USED BY: api.v1.campaigns.
TESTED BY: tests/api/test_campaigns.py and tests/security/test_campaign_idor.py.
"""

from marketing_ai.application.campaigns.pause import CampaignStatusAction


class ResumeCampaign(CampaignStatusAction):
    action = "RESUME"
    desired_external_status = "ACTIVE"
