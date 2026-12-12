"""Lọc câu STT "ảo": model STT đôi khi trả lại nguyên văn ``STT_PROMPT`` khi chỉ nghe thấy
tiếng ồn hoặc im lặng. Câu đó không phải người dùng nói, nên bỏ đi trước khi tới LLM.
"""

from __future__ import annotations

from loguru import logger
from pipecat.frames.frames import Frame, TranscriptionFrame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor

from .knowledge import normalize

# So khớp phần đầu prompt: STT có thể chép thiếu đuôi hoặc đổi "một một năm" thành "115".
PREFIX_CHARS = 30


def is_prompt_echo(text: str, prompt: str) -> bool:
    key = normalize(prompt)[:PREFIX_CHARS]
    return bool(key) and normalize(text).startswith(key)


class PromptEchoFilter(FrameProcessor):
    def __init__(self, prompt: str):
        super().__init__()
        self._prompt = prompt

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, TranscriptionFrame) and is_prompt_echo(frame.text, self._prompt):
            logger.warning("Bỏ câu STT lặp lại STT_PROMPT: {!r}", frame.text[:60])
            return
        await self.push_frame(frame, direction)
