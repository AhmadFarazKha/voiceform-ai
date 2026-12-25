"""Run the full VoiceForm demo: synthetic transcripts -> extraction,
validation, review queue, offline sync -> outputs/ (measured.json,
charts, mobile report)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from voiceform.cli import run_demo

if __name__ == "__main__":
    run_demo()
