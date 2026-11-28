"""Exception hierarchy for the notable tool."""

__all__ = ['ConfigError', 'GitHubApiError', 'NotableError']


class NotableError(Exception):
    """Base error for the notable tool."""


class ConfigError(NotableError):
    """Required configuration is missing or invalid."""


class GitHubApiError(NotableError):
    """GitHub returned an error or an unexpected response."""
