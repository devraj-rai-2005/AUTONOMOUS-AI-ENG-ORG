import re
from typing import List, Pattern

SECRET_PATTERNS: List[Pattern] = [
    # GitHub Personal Access Tokens & Fine-Grained Tokens
    re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{36,255}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{82}\b"),
    # OpenAI API Keys
    re.compile(r"\bsk-[A-Za-z0-9_-]{48,}\b"),
    # Anthropic API Keys
    re.compile(r"\bsk-ant-[A-Za-z0-9_-]{40,}\b"),
    # Generic Bearer Tokens & JWTs
    re.compile(r"Bearer\s+ey[A-Za-z0-9-_=]+\.[A-Za-z0-9-_=]+\.?[A-Za-z0-9-_.+/=]*"),
    # Database connection strings with passwords
    re.compile(r"(postgres(?:ql)?(?:\+asyncpg)?://[^:]+:)([^@]+)(@)"),
    # Standard Private Keys
    re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----[\s\S]+?-----END (?:RSA |EC )?PRIVATE KEY-----"),
]

REPLACEMENT_MASK = "[REDACTED_SECRET]"


def scrub_secrets(text: str) -> str:
    """Scrubs credential patterns, API keys, and connection passwords from text."""
    if not text:
        return text

    scrubbed = text
    for pattern in SECRET_PATTERNS:
        if "postgres" in pattern.pattern:
            # Replace only the password capture group
            scrubbed = pattern.sub(r"\1" + REPLACEMENT_MASK + r"\3", scrubbed)
        else:
            scrubbed = pattern.sub(REPLACEMENT_MASK, scrubbed)

    return scrubbed