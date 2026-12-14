"""Atomic append-only auditing, global write control and dashboard notifications.

Financial/authorization tables emit allowlisted diffs transactionally. Source
objects may be removed without erasing audit history. No token/AI text enters
the audit or notification payload. Administrative DDL is outside this boundary.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0011_audit_notifications"
down_revision = "0010_assistant_threads"
branch_labels = None
depends_on = None

AUDITED_TABLES = {
    "campaign_drafts": "draft_id",
    "approvals": "approval_id",
    "campaign_executions": "execution_id",
    "meta_connections": "connection_id",
    "meta_ad_account_links": "link_id",
    "campaign_recommendations": "run_id",
    "assistant_operations": "operation_id",
}


def upgrade() -> None:
    op.create_table(
        "audit_events",
        sa.Column("event_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("actor_id", pg.UUID(as_uuid=True)),
        sa.Column("seller_id", pg.UUID(as_uuid=True)),
        sa.Column("action", sa.String(96), nullable=False),
        sa.Column("object_type", sa.String(64), nullable=False),
        sa.Column("object_id", pg.UUID(as_uuid=True)),
        sa.Column("before", pg.JSONB(), nullable=False),
        sa.Column("after", pg.JSONB(), nullable=False),
        sa.Column("request_id", pg.UUID(as_uuid=True)),
        sa.Column("approval_id", pg.UUID(as_uuid=True)),
        sa.Column("execution_id", pg.UUID(as_uuid=True)),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("source IN ('AI', 'HUMAN', 'SYSTEM')", name="audit_source"),
    )
    op.create_index(
        "ix_audit_seller_time", "audit_events", ["seller_id", "occurred_at", "event_id"]
    )
    op.create_index("ix_audit_object", "audit_events", ["object_type", "object_id", "occurred_at"])
    op.create_table(
        "write_controls",
        sa.Column("control_id", sa.String(32), primary_key=True),
        sa.Column("disabled", sa.Boolean(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("control_id = 'META_WRITES'", name="control_singleton"),
        sa.CheckConstraint("version > 0", name="control_version"),
    )
    op.create_table(
        "seller_notifications",
        sa.Column("notification_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("dedupe_key", sa.String(255), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("object_id", pg.UUID(as_uuid=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("seller_id", "dedupe_key", name="seller_notification_dedupe"),
        sa.CheckConstraint(
            "kind IN ('CONNECTION_EXPIRED', 'PUBLICATION_SUCCEEDED', 'PUBLICATION_FAILED', 'STOCK_RISK', 'RECOMMENDATION_AVAILABLE', 'ADMIN_DISABLED_WRITES')",
            name="notification_kind",
        ),
    )
    op.create_index(
        "ix_notifications_seller_created",
        "seller_notifications",
        ["seller_id", "created_at", "notification_id"],
    )
    op.create_index(
        "ix_notifications_seller_unread",
        "seller_notifications",
        ["seller_id", "read_at", "created_at"],
    )
    op.execute("""
        CREATE FUNCTION reject_audit_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'Audit history is append-only' USING ERRCODE = '42501'; END;
        $$;
        CREATE TRIGGER audit_no_mutation BEFORE UPDATE OR DELETE ON audit_events
        FOR EACH ROW EXECUTE FUNCTION reject_audit_mutation();
        CREATE TRIGGER audit_no_truncate BEFORE TRUNCATE ON audit_events
        FOR EACH STATEMENT EXECUTE FUNCTION reject_audit_mutation();
    """)
    op.execute("""
        CREATE FUNCTION safe_audit_state(doc jsonb) RETURNS jsonb LANGUAGE sql IMMUTABLE AS $$
            SELECT COALESCE(jsonb_object_agg(key, value), '{}'::jsonb)
            FROM jsonb_each(COALESCE(doc, '{}'::jsonb))
            WHERE key IN ('status', 'version', 'budget_centimes', 'payload_hash',
                          'proposal_version', 'is_active', 'expires_at', 'revoked_at',
                          'external_status', 'failure_code', 'cost_centimes',
                          'reserved_cost_centimes', 'input_tokens', 'output_tokens');
        $$;
        CREATE FUNCTION record_sensitive_change() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE old_doc jsonb; new_doc jsonb; doc jsonb; actor uuid; source text;
                old_safe jsonb; new_safe jsonb;
        BEGIN
            old_doc := CASE WHEN TG_OP <> 'INSERT' THEN to_jsonb(OLD) ELSE '{}'::jsonb END;
            new_doc := CASE WHEN TG_OP <> 'DELETE' THEN to_jsonb(NEW) ELSE '{}'::jsonb END;
            doc := CASE WHEN TG_OP = 'DELETE' THEN old_doc ELSE new_doc END;
            IF TG_TABLE_NAME = 'assistant_operations' AND doc->>'intent' <> 'start_proposal' THEN
                RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
            END IF;
            old_safe := safe_audit_state(old_doc); new_safe := safe_audit_state(new_doc);
            IF TG_OP = 'UPDATE' AND old_doc = new_doc THEN RETURN NEW; END IF;
            actor := NULLIF(current_setting('marketing_ai.audit_actor', true), '')::uuid;
            actor := COALESCE(actor, NULLIF(doc->>'decided_by', '')::uuid,
                              NULLIF(doc->>'actor_id', '')::uuid, NULLIF(doc->>'requested_by', '')::uuid);
            source := COALESCE(NULLIF(current_setting('marketing_ai.audit_source', true), ''), 'SYSTEM');
            IF TG_TABLE_NAME = 'campaign_recommendations' THEN source := 'AI'; END IF;
            IF TG_TABLE_NAME = 'campaign_drafts' AND new_doc->>'ai_generated_at' IS NOT NULL
               AND new_doc->>'ai_generated_at' IS DISTINCT FROM old_doc->>'ai_generated_at' THEN source := 'AI'; END IF;
            INSERT INTO audit_events (event_id, actor_id, seller_id, action, object_type, object_id,
                before, after, request_id, approval_id, execution_id, source, occurred_at)
            VALUES (gen_random_uuid(), actor, (doc->>'seller_id')::uuid,
                TG_TABLE_NAME || '.' || TG_OP, TG_TABLE_NAME, (doc->>TG_ARGV[0])::uuid,
                old_safe || jsonb_build_object('state_hash', encode(sha256(convert_to(old_doc::text, 'UTF8')), 'hex')),
                new_safe || jsonb_build_object('state_hash', encode(sha256(convert_to(new_doc::text, 'UTF8')), 'hex')),
                NULLIF(current_setting('marketing_ai.audit_request', true), '')::uuid,
                NULLIF(doc->>'approval_id', '')::uuid, NULLIF(doc->>'execution_id', '')::uuid,
                source, clock_timestamp());
            RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
        END;
        $$;
    """)
    for table, identity in AUDITED_TABLES.items():
        op.execute(
            f"CREATE TRIGGER sensitive_change AFTER INSERT OR UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION record_sensitive_change('{identity}')"
        )
    op.execute("""
        CREATE FUNCTION notify_campaign_change() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE kind text; previous text;
        BEGIN
            previous := CASE WHEN TG_OP = 'UPDATE' THEN OLD.status ELSE NULL END;
            IF NEW.status IS NOT DISTINCT FROM previous THEN RETURN NEW; END IF;
            IF TG_TABLE_NAME = 'campaign_executions' THEN
                kind := CASE WHEN NEW.status = 'PUBLISHED' THEN 'PUBLICATION_SUCCEEDED'
                             WHEN NEW.status IN ('FAILED', 'RECONCILIATION_REQUIRED') THEN 'PUBLICATION_FAILED' END;
                IF kind IS NOT NULL THEN
                    INSERT INTO seller_notifications (notification_id, seller_id, dedupe_key, kind, object_id, created_at)
                    VALUES (gen_random_uuid(), NEW.seller_id, 'publication:' || NEW.execution_id || ':' || kind,
                            kind, NEW.draft_id, clock_timestamp())
                    ON CONFLICT (seller_id, dedupe_key) DO NOTHING;
                END IF;
            ELSE
                IF NEW.status IN ('COMPLETED', 'INSUFFICIENT_DATA') THEN
                    INSERT INTO seller_notifications (notification_id, seller_id, dedupe_key, kind, object_id, created_at)
                    VALUES (gen_random_uuid(), NEW.seller_id, 'recommendation:' || NEW.run_id,
                            'RECOMMENDATION_AVAILABLE', NEW.campaign_id, clock_timestamp())
                    ON CONFLICT (seller_id, dedupe_key) DO NOTHING;
                    IF NEW.diagnosis->>'signal' = 'STOCK_RISK' THEN
                        INSERT INTO seller_notifications (notification_id, seller_id, dedupe_key, kind, object_id, created_at)
                        VALUES (gen_random_uuid(), NEW.seller_id, 'stock:' || NEW.run_id,
                                'STOCK_RISK', NEW.campaign_id, clock_timestamp())
                        ON CONFLICT (seller_id, dedupe_key) DO NOTHING;
                    END IF;
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$;
        CREATE TRIGGER publication_notification AFTER INSERT OR UPDATE ON campaign_executions
        FOR EACH ROW EXECUTE FUNCTION notify_campaign_change();
        CREATE TRIGGER recommendation_notification AFTER INSERT OR UPDATE ON campaign_recommendations
        FOR EACH ROW EXECUTE FUNCTION notify_campaign_change();
        INSERT INTO write_controls VALUES ('META_WRITES', false, 1, clock_timestamp());
        INSERT INTO audit_events (event_id, action, object_type, before, after, source, occurred_at)
        VALUES (gen_random_uuid(), 'META_WRITES_INITIALIZED', 'write_controls', '{}',
                jsonb_build_object('disabled', false, 'version', 1), 'SYSTEM', clock_timestamp());
    """)


def downgrade() -> None:
    for table in AUDITED_TABLES:
        op.execute(f"DROP TRIGGER sensitive_change ON {table}")
    op.execute("DROP TRIGGER publication_notification ON campaign_executions")
    op.execute("DROP TRIGGER recommendation_notification ON campaign_recommendations")
    op.execute("DROP FUNCTION notify_campaign_change()")
    op.execute("DROP FUNCTION record_sensitive_change()")
    op.execute("DROP FUNCTION safe_audit_state(jsonb)")
    op.drop_table("seller_notifications")
    op.drop_table("write_controls")
    op.drop_table("audit_events")
    op.execute("DROP FUNCTION reject_audit_mutation()")
