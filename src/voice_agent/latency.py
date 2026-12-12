"""Đo latency từng lượt từ file log Pipecat (``logs/pipecat-<session>.log``).

Với STT dạng segment (OpenAI), thứ tự trong log là: VAD chờ ``VAD_STOP_SECS`` im lặng → STT
chép cả đoạn (dòng ``STTService processing time``) → ``User stopped speaking`` → LLM → TTS →
``Bot started speaking``. Vì vậy latency người dùng cảm nhận (từ lúc ngừng nói đến lúc nghe
tiếng bot) ≈ ``VAD_STOP_SECS`` + thời gian STT + khoảng từ ``User stopped speaking`` đến
``Bot started speaking``.
Các dòng ``TTFB`` trong lượt được gom theo service để biết thời gian nằm ở đâu.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}) \|[^|]*\|[^-]*- (.*)$")
_TTFB = re.compile(r"(\w+?)(?:Service)?#\d+ TTFB: ([\d.]+)s")
_STT_TIME = re.compile(r"STT\w*#\d+ processing time: ([\d.]+)s")


@dataclass
class Turn:
    stopped_at: datetime
    spoke_at: datetime | None = None
    ttfb: dict[str, list[float]] = field(default_factory=dict)
    tool_calls: int = 0
    stt_secs: float = 0.0

    @property
    def response_secs(self) -> float | None:
        if self.spoke_at is None:
            return None
        return (self.spoke_at - self.stopped_at).total_seconds()

    def total_secs(self, vad_stop_secs: float) -> float | None:
        """Ước lượng từ lúc người dùng ngừng nói đến lúc nghe tiếng bot."""
        if self.response_secs is None:
            return None
        return vad_stop_secs + self.stt_secs + self.response_secs


def kind_of(service: str) -> str:
    """OpenAILLM -> llm, OpenAISTT -> stt, OpenAIRealtimeTTS -> tts."""
    lowered = service.lower()
    for kind in ("stt", "llm", "tts"):
        if kind in lowered:
            return kind
    return lowered


def parse_turns(text: str) -> list[Turn]:
    turns: list[Turn] = []
    current: Turn | None = None
    pending_stt = 0.0  # STT chép xong TRƯỚC dòng "User stopped speaking" của lượt đó
    for line in text.splitlines():
        match = _LINE.match(line)
        if not match:
            continue
        ts = datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S.%f")
        message = match.group(2)
        if stt := _STT_TIME.search(message):
            pending_stt = float(stt.group(1))
            continue
        if "User stopped speaking" in message:
            if current is None or current.spoke_at is not None:
                current = Turn(stopped_at=ts)
                turns.append(current)
            else:
                # Người dùng nói tiếp trước khi bot kịp trả lời: tính từ lần ngừng cuối.
                current.stopped_at = ts
            current.stt_secs, pending_stt = pending_stt, 0.0
            continue
        if current is None or current.spoke_at is not None:
            continue
        if "Bot started speaking" in message:
            current.spoke_at = ts
        elif ttfb := _TTFB.search(message):
            current.ttfb.setdefault(kind_of(ttfb.group(1)), []).append(float(ttfb.group(2)))
        elif "Calling function" in message:
            current.tool_calls += 1
    return turns


def load_turns(path: Path) -> list[Turn]:
    return parse_turns(Path(path).read_text(encoding="utf-8", errors="replace"))
