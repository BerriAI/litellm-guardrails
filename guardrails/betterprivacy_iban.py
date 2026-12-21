def apply_guardrail(inputs, request_data, input_type):
    """Mask common IBAN formats locally. No remote calls or checksum validation."""
    if input_type != "request":
        return allow()
    if inputs.get("images") or inputs.get("tool_calls") or inputs.get("tools"):
        return block("IBAN redaction only supports text messages")
    texts = inputs.get("texts", [])
    if not texts:
        return block("IBAN redaction requires text")
    pattern = (
        r"(?i)\b(?:"
        r"DE(?:[ -]?[0-9]){20}|AT(?:[ -]?[0-9]){18}|ES(?:[ -]?[0-9]){22}|"
        r"FR(?:[ -]?[0-9]){12}(?:[ -]?[a-z0-9]){11}(?:[ -]?[0-9]){2}|"
        r"NL(?:[ -]?[0-9]){2}(?:[ -]?[a-z]){4}(?:[ -]?[0-9]){10}|"
        r"GB(?:[ -]?[0-9]){2}(?:[ -]?[a-z]){4}(?:[ -]?[0-9]){14}"
        r")\b"
    )
    masked = [regex_replace(text=text, pattern=pattern, replacement="[IBAN]") for text in texts]
    if masked == texts:
        return allow()
    return modify(texts=masked)
