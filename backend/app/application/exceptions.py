"""Application-layer errors translated into HTTP responses by API adapters."""


class ApplicationError(Exception):
    def __init__(self, detail: str, status_code: int):
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code
