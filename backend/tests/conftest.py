import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="consultscribe-test-"))
os.environ.update(
    GROQ_API_KEY="test-key",
    STT_MODEL="whisper-large-v3",
    LLM_MODEL="openai/gpt-oss-120b",
    FHIR_BASE_URL="http://fhir.invalid/fhir",
    RXNORM_BASE_URL="http://rxnorm.invalid/REST",
    DATABASE_PATH=str(_tmp / "test.db"),
    AUDIO_DIR=str(_tmp / "audio"),
    DEMO_PASSWORD="demo-pass",
    SESSION_SECRET="test-secret",
)
