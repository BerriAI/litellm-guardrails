"""
Indian PII Redactor Guardrail (SovereignPII)
Redacts Indian PII for DPDP Act compliance using deterministic rules and Verhoeff checksum validation.
For neural Hinglish/multi-script NER (names & landmark addresses), see: https://github.com/rushin-07/sovereign-pii

Category: security
Input Type: request
"""


def apply_guardrail(inputs, request_data, input_type):
    """Redact Indian PII identifiers (Aadhaar Verhoeff, PAN, +91 Mobile, UPI, IFSC, Voter ID, DL, Passport, Email).

    Args:
        inputs: Dict with 'texts', 'images', 'tool_calls' lists
        request_data: Full request payload with metadata
        input_type: "request" or "response"

    Returns:
        modify(texts=...) if any PII was redacted, otherwise allow()
    """
    verhoeff_d = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
        [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
        [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
        [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
        [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
        [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
        [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
        [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
        [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
    ]
    verhoeff_p = [
        [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
        [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
        [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
        [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
        [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
        [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
        [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
        [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
    ]
    indian_states = {
        "AP", "AR", "AS", "BR", "CG", "CH", "DD", "DL", "DN", "GA", "GJ", "HR",
        "HP", "JH", "JK", "KA", "KL", "LA", "LD", "MH", "ML", "MN", "MP", "MZ",
        "NL", "OD", "PB", "PY", "RJ", "SK", "TN", "TR", "TS", "UK", "UP", "WB",
    }

    def _is_valid_verhoeff(num_digits):
        c = 0
        n = len(num_digits)
        for i in range(n):
            digit = int(num_digits[n - 1 - i])
            c = verhoeff_d[c][verhoeff_p[i % 8][digit]]
        return c == 0

    texts = inputs.get("texts", [])
    modified_texts = []
    changed = False

    for orig_text in texts:
        if not isinstance(orig_text, str):
            modified_texts.append(orig_text)
            continue

        text = orig_text

        # 1. Indian Mobile Numbers (+91 / 0 optional, 10 digits starting 6-9, supports 5-5 split)
        text = regex_replace(
            r"(?<![\dA-Za-z])(?:(?:\+?91|0)[\-\s]?)?[6-9]\d{4}[\-\s]?\d{5}(?!\d)",
            "[PHONE_MASKED]",
            text,
        )

        # 2. Aadhaar Numbers (12 digits starting 2-9; Verhoeff validated or 4-4-4 grouped)
        aadhaar_hits = regex_find_all(
            r"(?<![\d+A-Za-z])[2-9]\d{3}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)",
            text,
        )
        for cand in aadhaar_hits:
            digits = "".join(ch for ch in cand if "0" <= ch <= "9")
            if len(digits) == 12 and (_is_valid_verhoeff(digits) or " " in cand or "-" in cand):
                text = text.replace(cand, "[AADHAAR_MASKED]")

        # 3. PAN Card (5 uppercase letters + 4 digits + 1 letter)
        text = regex_replace(
            r"(?<![A-Z0-9])[A-Z]{5}[0-9]{4}[A-Z](?![A-Z0-9])",
            "[PAN_MASKED]",
            text,
        )

        # 4. Indian UPI Handles (VPA)
        text = regex_replace(
            r"(?i)(?<![a-z0-9.\-_])[a-z0-9.\-_]{2,64}@(?:okhdfcbank|okaxis|okicici|oksbi|paytm|upi|ybl|ibl|axl|ptaxis|ptyes|federal|kotak|apl|postbank|icici|sbi|hdfcbank|axisbank|slice|jupiteraxis)(?![a-z0-9.\-_])",
            "[UPI_ID_MASKED]",
            text,
        )

        # 5. Email Addresses
        text = regex_replace(
            r"(?<![a-zA-Z0-9._%+\-])[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}(?![a-zA-Z0-9.\-_])",
            "[EMAIL_MASKED]",
            text,
        )

        # 6. RBI IFSC Codes
        text = regex_replace(
            r"(?i)(?<![A-Z0-9])[A-Z]{4}0[A-Z0-9]{6}(?![A-Z0-9])",
            "[IFSC_MASKED]",
            text,
        )

        # 7. Voter ID / EPIC
        text = regex_replace(
            r"(?<![A-Z0-9])[A-Z]{3}[0-9]{7}(?![A-Z0-9])",
            "[VOTER_ID_MASKED]",
            text,
        )

        # 8. State Driving Licenses (validated against 36 Indian State/UT codes)
        dl_hits = regex_find_all(
            r"(?i)(?<![A-Z0-9])[A-Z]{2}[\-\s]?[0-9]{2}[\-\s]?[0-9]{4}[\-\s]?[0-9]{7}(?![A-Z0-9])",
            text,
        )
        for cand in dl_hits:
            if cand[:2].upper() in indian_states:
                text = text.replace(cand, "[DRIVING_LIC_MASKED]")

        # 9. Indian Passport (context-gated)
        if regex_match(r"(?i)\b(?:passport|visa)\b", text):
            text = regex_replace(
                r"(?<![A-Z0-9])[A-Za-z][1-9][0-9]{6}(?![A-Z0-9])",
                "[PASSPORT_MASKED]",
                text,
            )

        if text != orig_text:
            changed = True
        modified_texts.append(text)

    if changed:
        return modify(texts=modified_texts)
    return allow()
