"""Worker-owned activation state, independent of HTTP processes and broker SDKs."""

from backend.shared.config.settings import Settings


class ActivationGate:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._active = False

    def update_settings(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def active(self) -> bool:
        return self._active

    def activate(self, *, account_id: str | None = None, broker_name: str | None = None) -> None:
        self._active = False
        if not self._settings.trading_enabled:
            raise PermissionError("Trading is disabled by deployment configuration")
        provider = (
            broker_name if broker_name in {"mt5", "delta"} else self._settings.trading_provider
        )
        enabled = getattr(self._settings, f"{provider}_trading_enabled", False)
        if not enabled:
            raise PermissionError(f"{provider.upper()} broker is disabled")
        if self._settings.trading_mode == "live":
            if not self._settings.allow_live_trading:
                raise PermissionError("Live execution is not authorized")
            configured_account = (
                self._settings.delta_account_id
                if self._settings.trading_provider == "delta"
                else self._settings.mt5_account_id
            )
            if not configured_account or account_id != configured_account:
                raise PermissionError("Broker account does not match the configured account")
        self._active = True

    def stop(self) -> None:
        self._active = False

    def require_active(self) -> None:
        if not self._active:
            raise PermissionError("Explicit worker activation is required")
