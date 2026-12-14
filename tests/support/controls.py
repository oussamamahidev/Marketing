"""Explicit allowed SQL-control substitute for isolated pre-P19 application tests."""

from marketing_ai.application.admin.controls import WriteAuditContext


class AllowedWrites:
    async def assert_allowed(self, *, context: WriteAuditContext | None = None) -> None:
        pass
