"""Errors a user can fix. The message says what went wrong and how to fix it."""

from __future__ import annotations


class SesError(Exception):
    """A problem with the inputs or the setup, not a bug in SES."""
