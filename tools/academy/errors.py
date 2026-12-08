"""Shared error types."""


class AcademyError(Exception):
    """User-facing error; the CLI prints the message and exits non-zero."""


class ParseError(AcademyError):
    def __init__(self, path, message, line=None):
        self.path = str(path)
        self.line = line
        loc = f"{self.path}:{line}" if line else self.path
        super().__init__(f"{loc}: {message}")
