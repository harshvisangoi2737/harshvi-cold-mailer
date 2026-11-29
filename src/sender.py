# -*- coding: utf-8 -*-
"""Who the emails come from. The address, login and token are GitHub Secrets, never stored here."""
from pathlib import Path

NAME = "Harshvi Sangoi"
ATTACHMENT = "Harshvi_Sangoi_Resume.pdf"
RESUME_PATH = Path(__file__).resolve().parents[2] / "resume.pdf"  # next to the repo folder, never committed
ATTENTION_LABEL = "needs-attention"
PER_DAY = 200
