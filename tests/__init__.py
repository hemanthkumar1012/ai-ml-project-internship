"""Tests never call a paid or remote model."""

import os

os.environ["VISIT_MODEL"] = "local"
os.environ["LANGSMITH_TRACING"] = "false"
