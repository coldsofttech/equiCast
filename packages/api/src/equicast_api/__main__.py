"""Start the server with ``python -m equicast_api``."""


def serve(host: str | None = None, port: int | None = None) -> None:
    """Run uvicorn. Arguments left out come from the settings.

    Raises:
        ValueError: If authentication is misconfigured (no API key and auth not switched off).
    """
    import uvicorn

    from equicast_api._config import get_settings
    from equicast_api._logs import start_logging

    settings = get_settings()
    settings.check_auth()
    start_logging()
    # log_config=None leaves uvicorn's logs to the handlers set up by start_logging(); one worker
    # and no reload, so this process is the only writer of the log files.
    uvicorn.run(
        "equicast_api._main:create_app",
        factory=True,
        host=host or settings.host,
        port=port if port is not None else settings.port,
        log_config=None,
        workers=1,
        reload=False,
    )


if __name__ == "__main__":
    serve()
