"""Re-export of the shared contract specs.

The canonical module lives at ``research.backtesting.contract_specs`` so the API
can import it without triggering this package's pandas imports.
"""

from research.backtesting.contract_specs import SYMBOL_SPECS, spec_for

__all__ = ["SYMBOL_SPECS", "spec_for"]
