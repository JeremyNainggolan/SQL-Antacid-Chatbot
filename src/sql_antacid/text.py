"""Helpers for pulling code out of model output."""

import re


def extract_fenced(text: str, tag: str) -> str:
    """Return the content of a ```tag fenced block.

    Tolerates a missing closing fence (truncated generation) and an untagged fence.
    If there is no fence at all, the stripped text is returned unchanged.
    """
    patterns = (
        rf"```{tag}\s*(.*?)```",
        rf"```{tag}\s*(.*?)$",
        r"```\s*(.*?)```",
        r"```\s*(.*?)$",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            content = match.group(1).strip()
            return re.sub(rf"^{tag}\s*", "", content, flags=re.IGNORECASE).strip()
    return text.strip()


def extract_sql(text: str) -> str:
    """Return the SQL from a ```sql / ```sqlite fenced block, or the raw text if unfenced."""
    match = re.search(r"```(?:sqlite|sql)?[ \t]*\n?(.*?)(?:```|$)", text, re.DOTALL | re.IGNORECASE)
    return (match.group(1) if match else text).strip()
