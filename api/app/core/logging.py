import logging

CALLBACK_PATH = "/api/v1/auth/google/callback"
GITHUB_CALLBACK_PATH = "/api/v1/integrations/github/callback"


class HideCallbackQuery(logging.Filter):
    """Keeps the sign-in code and state out of the access log."""

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) == 5:
            for path in (CALLBACK_PATH, GITHUB_CALLBACK_PATH):
                if str(args[2]).startswith(path):
                    record.args = (args[0], args[1], f"{path}?[hidden]", args[3], args[4])
        return True


def configure_logging() -> None:
    logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(item, HideCallbackQuery) for item in logger.filters):
        logger.addFilter(HideCallbackQuery())
