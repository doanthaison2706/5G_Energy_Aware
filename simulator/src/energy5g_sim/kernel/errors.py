class ConfigError(ValueError):
    """Invalid scenario configuration."""


class CoreInvariantError(RuntimeError):
    """A simulator invariant was violated."""
