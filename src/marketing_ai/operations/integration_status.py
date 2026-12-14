"""Print consumed integration setting names and missing prerequisites, never secrets."""

import json

from marketing_ai.core.config import load_settings


def main() -> None:
    settings = load_settings()
    groups = {
        "commerce_context": (
            "CATALOG_SERVICE_BASE_URL",
            "INVENTORY_SERVICE_BASE_URL",
            "ORDERS_SERVICE_BASE_URL",
            "CONTENT_HUB_SERVICE_BASE_URL",
            "INTERNAL_SERVICE_IDENTITY",
            "INTERNAL_READ_TIMEOUT_SECONDS",
            "INTERNAL_READ_MAX_RETRIES",
            "CONTENT_HUB_APPROVED_STORAGE_HOSTS",
        ),
        "openai": (
            "OPENAI_API_KEY",
            "OPENAI_MODEL",
            "LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS",
            "LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS",
            "LLM_COST_TARIFF_VERSION",
        ),
        "meta_reads": (
            "META_GRAPH_VERSION",
            "META_GRAPH_ACCOUNT_ID",
            "META_GRAPH_SELLER_ID",
            "META_GRAPH_USER_ID",
            "META_CREDENTIAL_RESOLVER_FACTORY",
        )
        if settings.META_GRAPH_VERSION
        else ("META_MCP_BASE_URL", "META_CREDENTIAL_RESOLVER_FACTORY"),
        "meta_vault": ("META_TOKEN_VAULT_FACTORY",),
    }
    result: dict[str, object] = {
        "environment": settings.ENVIRONMENT,
        "note": "Configuration inventory only. Successful live requests require reachable providers, authorized resources and operational acceptance.",
        "browser_origins": list(settings.CORS_ALLOW_ORIGINS),
        "openai_enabled": settings.OPENAI_ENABLED,
        "llm_cost_tariff_version": settings.LLM_COST_TARIFF_VERSION,
        "meta_http_transport": "graph_read_only" if settings.META_GRAPH_VERSION else "mcp",
        "meta_live_writes_enabled": settings.META_LIVE_WRITES_ENABLED,
        "meta_oauth_callback": "Not implemented; external trusted code-exchange/account-linking handoff required",
    }
    for name, keys in groups.items():
        result[name] = {
            "missing_settings": [
                key
                for key in keys
                if getattr(settings, key) is None or getattr(settings, key) == ()
            ],
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
