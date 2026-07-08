"""Custom static-files storage.

Uses WhiteNoise's compressed + manifest storage, but with ``manifest_strict``
disabled so a missing manifest entry falls back to the un-hashed name instead of
raising a 500. This keeps templates renderable in tests (before collectstatic)
and avoids a hard crash in production if a single asset reference goes stale.
"""
from whitenoise.storage import CompressedManifestStaticFilesStorage


class WhiteNoiseStaticStorage(CompressedManifestStaticFilesStorage):
    manifest_strict = False
