"""VoiceForm AI — field-worker voice-note transcript (English / Roman
Urdu / mixed) to validated structured inspection form, offline-first
(synthetic-data evaluation; see README)."""
from .extract import extract_form
from .validate import validate_form

__version__ = "1.0.0"
__all__ = ["extract_form", "validate_form", "__version__"]
