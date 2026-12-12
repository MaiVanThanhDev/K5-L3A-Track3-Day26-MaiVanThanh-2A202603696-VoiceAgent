from __future__ import annotations

from voice_agent.cli import main
from voice_agent.latency import kind_of, parse_turns

# Trích từ log Pipecat thật (rút gọn phần module).
LOG = """\
2026-12-12 13:54:52.300 | DEBUG    | pipecat.transports.base_output:x:768 - Bot started speaking
2026-12-12 13:47:42.100 | DEBUG    | pipecat.m:x:308 - OpenAISTTService#0 processing time: 2.000s
2026-12-12 13:47:42.188 | DEBUG    | pipecat.agg:x:1681 - User stopped speaking
2026-12-12 13:47:42.500 | DEBUG    | pipecat.m:x:175 - OpenAISTTService#0 TTFB: 0.300s
2026-12-12 13:47:43.745 | DEBUG    | pipecat.m:x:175 - OpenAILLMService#0 TTFB: 1.557s
2026-12-12 13:47:43.878 | DEBUG    | pipecat.s:x:2243 - OpenAILLM#0 Calling function x
2026-12-12 13:47:44.798 | DEBUG    | pipecat.m:x:175 - OpenAILLMService#0 TTFB: 0.830s
2026-12-12 13:47:45.667 | DEBUG    | pipecat.m:x:175 - OpenAIRealtimeTTSService#0 TTFB: 0.197s
2026-12-12 13:47:45.691 | DEBUG    | pipecat.transports.base_output:x:768 - Bot started speaking
2026-12-12 13:47:48.752 | DEBUG    | pipecat.transports.base_output:x:768 - Bot started speaking
2026-12-12 13:47:50.000 | DEBUG    | pipecat.agg:x:1681 - User stopped speaking
"""


def test_parse_turns_measures_stop_to_first_audio():
    turns = parse_turns(LOG)
    assert len(turns) == 2  # câu chào trước lượt đầu bị bỏ qua
    first = turns[0]
    assert round(first.response_secs, 3) == 3.503
    assert first.ttfb == {"stt": [0.3], "llm": [1.557, 0.83], "tts": [0.197]}
    assert first.tool_calls == 1
    assert first.stt_secs == 2.0
    assert round(first.total_secs(0.2), 3) == 5.703
    assert turns[1].stt_secs == 0.0  # không lấy lại STT của lượt trước
    assert turns[1].response_secs is None  # bot chưa kịp nói


def test_kind_of_services():
    assert kind_of("OpenAILLM") == "llm"
    assert kind_of("OpenAIRealtimeTTS") == "tts"
    assert kind_of("DeepgramSTT") == "stt"


def test_latency_command(tmp_path, capsys):
    log = tmp_path / "pipecat-abc.log"
    log.write_text(LOG, encoding="utf-8")
    assert main(["latency", str(log)]) == 0
    out = capsys.readouterr().out
    assert "1.56+0.83" in out and "5.70s" in out
