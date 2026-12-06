from typing import Any

from dify_plugin import ToolProvider


class BrazilDataProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        # BrasilAPI is public: no credentials to validate.
        return None
