import re

from app.llm import generate


# ============================================================
# PROMPTS
# ============================================================

SHIP_PROMPT = """
You are a dedicated Ship 30 for 30 writing skill.

Transform the supplied grounded material into an approximately
1,250-word essay.

Apply these principles:

- a specific topic and clear point of view
- a strong hook
- a clear narrative progression
- concrete, useful examples
- skimmable headings and bullets where helpful
- selective bold emphasis
- concise sentences
- quick rate of revelation
- a specific actionable takeaway

Use ONLY the supplied transcript material.

Preserve [S1], [S2], [S3], etc. source labels for claims.

Never invent:
- facts
- quotes
- guests
- source details
- companies
- examples not present in the supplied material

Return only the essay.

Do not wrap the answer in a Markdown code fence.
"""


ARTIFACT_PROMPT = """
Create an artifact using only the supplied grounded
Lenny transcript material.

Keep claims traceable with [S1], [S2], [S3], etc. labels.

For Markdown:
Return only Markdown.
Do not wrap it in a Markdown code fence.

For HTML:
Return a complete HTML document.
Include embedded CSS.
Do not include JavaScript.
Do not include external resources.
Do not include forms.
Do not include event handlers.
Do not include javascript: URLs.
Do not include data: URLs.
Do not include vbscript: URLs.

The HTML must be self-contained and renderable
inside a sandboxed iframe.

Return only the artifact.
Do not explain the artifact.
Do not wrap the HTML in a Markdown code fence.
"""


# ============================================================
# SOURCES
# ============================================================

def _sources_text(
    sources: list[dict],
) -> str:

    return "\n\n".join(
        f"[S{i + 1}] "
        f"{source['title']}\n"
        f"{source['content']}"
        for i, source in enumerate(sources)
    )


# ============================================================
# SHIP 30
# ============================================================

def ship30(
    question: str,
    grounded_answer: str,
    sources: list[dict],
) -> str:

    prompt = (
        SHIP_PROMPT
        + "\n\n"
        + "Request:\n"
        + question
        + "\n\n"
        + "Grounded answer:\n"
        + grounded_answer
        + "\n\n"
        + "Sources:\n"
        + _sources_text(sources)
    )

    return generate(prompt)


# ============================================================
# ARTIFACT
# ============================================================

def artifact(
    prompt: str,
    sources: list[dict],
    kind: str,
) -> str:

    if kind == "html":

        format_instruction = """
Return a COMPLETE HTML DOCUMENT.

It must contain:

<!DOCTYPE html>
<html>
<head>
<style>
...
</style>
</head>
<body>
...
</body>
</html>

Do not return Markdown.
Do not return ```html fences.
Do not include JavaScript.
"""

    else:

        format_instruction = """
Return only Markdown.
Do not return ```markdown fences.
"""


    full_prompt = (
        ARTIFACT_PROMPT
        + "\n\n"
        + format_instruction
        + "\n\n"
        + "Request:\n"
        + prompt
        + "\n\n"
        + "Sources:\n"
        + _sources_text(sources)
    )

    return generate(
        full_prompt
    )


# ============================================================
# HTML SANITIZATION
# ============================================================

def sanitize_html(
    value: str,
) -> str:

    if not value:
        return ""

    value = value.strip()

    # --------------------------------------------------------
    # Remove Markdown fences if the model ignored instructions.
    # --------------------------------------------------------

    fenced = re.match(
        r"^```(?:html)?\s*([\s\S]*?)\s*```$",
        value,
        flags=re.I,
    )

    if fenced:

        value = fenced.group(1).strip()


    # --------------------------------------------------------
    # Remove script elements.
    # --------------------------------------------------------

    value = re.sub(
        r"<script\b[^>]*>.*?</script\s*>",
        "",
        value,
        flags=re.I | re.S,
    )


    # --------------------------------------------------------
    # Remove iframe elements.
    # --------------------------------------------------------

    value = re.sub(
        r"<iframe\b[^>]*>.*?</iframe\s*>",
        "",
        value,
        flags=re.I | re.S,
    )

    value = re.sub(
        r"<iframe\b[^>]*/?>",
        "",
        value,
        flags=re.I | re.S,
    )


    # --------------------------------------------------------
    # Remove object/embed elements.
    # --------------------------------------------------------

    value = re.sub(
        r"<object\b[^>]*>.*?</object\s*>",
        "",
        value,
        flags=re.I | re.S,
    )

    value = re.sub(
        r"<embed\b[^>]*>",
        "",
        value,
        flags=re.I,
    )


    # --------------------------------------------------------
    # Remove event handler attributes.
    #
    # onclick
    # onload
    # onerror
    # onmouseover
    # etc.
    # --------------------------------------------------------

    value = re.sub(
        r"\son[a-zA-Z]+\s*=\s*"
        r"(['\"])[\s\S]*?\1",
        "",
        value,
        flags=re.I,
    )


    # --------------------------------------------------------
    # Remove javascript/data/vbscript URLs.
    # --------------------------------------------------------

    dangerous_url_pattern = (
        r"\s(?:href|src|action|formaction)"
        r"\s*=\s*"
        r"(['\"])\s*"
        r"(?:javascript:|data:|vbscript:)"
        r"[\s\S]*?\1"
    )

    value = re.sub(
        dangerous_url_pattern,
        "",
        value,
        flags=re.I,
    )


    # --------------------------------------------------------
    # Handle unquoted dangerous URLs.
    # --------------------------------------------------------

    def remove_dangerous_unquoted_url(
        match: re.Match,
    ) -> str:

        attribute = match.group(1)
        url = match.group(2)

        if re.match(
            r"^(javascript:|data:|vbscript:)",
            url,
            flags=re.I,
        ):
            return ""

        return match.group(0)


    value = re.sub(
        r"\s(?:href|src|action|formaction)"
        r"\s*=\s*"
        r"([^\s>]+)\s*",
        lambda match: (
            ""
            if re.match(
                r"^(javascript:|data:|vbscript:)",
                match.group(1),
                flags=re.I,
            )
            else match.group(0)
        ),
        value,
        flags=re.I,
    )


    # --------------------------------------------------------
    # Remove meta refresh.
    # --------------------------------------------------------

    value = re.sub(
        r"<meta\b[^>]*http-equiv\s*=\s*"
        r"(['\"]?)refresh\1[^>]*>",
        "",
        value,
        flags=re.I,
    )


    return value.strip()