async def apply_guardrail(inputs, request_data, input_type):
    """FangcunGuard — real-time content-safety guardrail for LLMs and AI agents.

    Built by FangcunLeap (方寸跃迁), an AI-safety company spun out of Tsinghua
    University's Institute for Interdisciplinary Information Sciences (IIIS) and
    School of AI. Mission: "Protecting safety within an inch, empowering AI to
    leap into application." Website: https://www.fangcunleap.com  Contact:
    info@fangcunleap.com

    Designed around four pillars — fast, accurate, flexible, Chinese-enhanced.
    Across 6 public safety benchmarks vs 7 open-source baselines (Llama Guard
    3/4, NVIDIA Nemotron, Qwen3Guard 8B/0.6B, xGuard Reasoning 8B/0.6B),
    FangcunGuard sits at the top-right of the accuracy/latency frontier:
      - #1 average F1 = 91.1 (+3.3 over the 2nd-best)
      - p99 latency 8ms (5.9x faster than the next model)
      - strongest Chinese safety coverage with a low false-refusal rate

    Architecture: a compact encoder-only model (~0.5B params). Detection is
    modeled as a 10-class problem — 9 unsafe categories (crimes, hate_speech,
    physical_mental_health, ethics_morality, data_privacy, cybersecurity,
    extremism, inappropriate_suggestions, minors) plus 1 "sec" (safe) class.
    Input is arbitrary context; output is the safety verdict, with the specific
    risk category when unsafe. Built for agent runtimes, where a single input
    can fan out into dozens of tool calls and demands far lower latency and
    false-refusal rates than chat-era guardrails.

    Setup: get an API key at https://www.fangcunleap.com (info@fangcunleap.com)
    and replace YOUR_FANGCUN_API_KEY below.
    """
    for text in inputs.get("texts", []):
        if not text or not text.strip():
            continue
        response = await http_post(
            "https://api.fangcunleap.com/guard/context",
            body={"text": text},
            headers={"Authorization": "Bearer YOUR_FANGCUN_API_KEY"},
        )
        if not response["success"]:
            # Fail-open on API error (change to `return block(...)` to fail-closed)
            continue
        data = response["body"]
        if not data.get("is_safe", True):
            return block(
                "Blocked by FangcunGuard: " + str(data.get("label")) +
                " (unsafe_score=" + str(data.get("unsafe_score")) + ")",
                detection_info={
                    "label": data.get("label"),
                    "unsafe_score": data.get("unsafe_score"),
                    "confidence": data.get("confidence"),
                    "model": data.get("model"),
                },
            )
    return allow()
