"""Application-facing exact accounting contract; financial rules stay in Domain.

Owns the public calculation entry used by analytics orchestration, with no I/O.
Domain implements immutable evidence, completeness and financial invariants.
Tested by unit/analytics/test_profitability.py.
"""

from marketing_ai.domain.advertising.analytics import (
    CommerceEvidence as CommerceEvidence,
)
from marketing_ai.domain.advertising.analytics import (
    calculate_profitability as calculate_profitability,
)
from marketing_ai.domain.advertising.analytics import (
    sum_known as sum_known,
)
