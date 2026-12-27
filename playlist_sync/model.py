from dataclasses import dataclass, field


@dataclass
class Track:
    id: str | None          # None = the service shows it, but it cannot be played or added
    title: str
    artists: list[str] = field(default_factory=list)
    duration: int | None = None      # seconds
    extra: dict = field(default_factory=dict)

    @property
    def artist(self) -> str:
        return ", ".join(self.artists)


class SyncError(Exception):
    """Error with a code that the interface translates."""

    def __init__(self, code: str, **info):
        super().__init__(f"{code} {info}" if info else code)
        self.code, self.info = code, info


class NeedLogin(SyncError):
    def __init__(self, service: str):
        super().__init__("need_login", service=service)


class RateLimited(SyncError):
    def __init__(self, service: str, seconds: int = 0):
        super().__init__("rate_limited", service=service, seconds=seconds)
