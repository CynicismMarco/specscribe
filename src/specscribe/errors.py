"""SpecScribe error types."""


class SpecScribeError(Exception):
    """Base class for all SpecScribe errors."""


class ConfigError(SpecScribeError):
    """Raised when the API model is missing or invalid."""


class GenerationError(SpecScribeError):
    """Raised when a generator cannot produce output."""


class FieldImportError(SpecScribeError):
    """Raised when a field CSV cannot be imported."""
