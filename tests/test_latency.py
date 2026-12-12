"""Đo latency tự động: recorder ghi transcript, thống kê, lệnh voice-agent latency."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from voice_agent.cli import main
from voice_agent.config import load_config
from voice_agent.latency import (
    LATENCY_ROLE,
    LatencyRecorder,
    config_tag,
    expand_paths,
    format_report,
    format_turns_table,
    load_latency_records,
    pair_turns,
    percentile,
    summarize,
)
from voice_agent.transcript import TranscriptLogger, read_transcript


def breakdown(user_turn: bool = True, total: float = 0.0, **ttfb: float) -> SimpleNamespace:
    return SimpleNamespace(
        user_turn_start_time=100.0 if user_turn else None,
        total_secs=total,
        ttfb=[SimpleNamespace(processor=k, duration_secs=v) for k, v in ttfb.items()],
        function_calls=[SimpleNamespace(function_name="search_knowledge", duration_secs=0.0042)],
    )


def test_percentile_nearest_rank():
    values = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert percentile(values, 50) == 5.0
    assert percentile(values, 90) == 9.0
    assert percentile([2.5], 90) == 2.5
    with pytest.raises(ValueError):
        percentile([], 50)


def test_summarize():
    stats = summarize([1.2, 0.8, 2.0, 1.0])
    assert stats.count == 4
    assert stats.mean == pytest.approx(1.25)
    assert (stats.min, stats.max) == (0.8, 2.0)
    assert stats.p90 == 2.0


def test_config_tag_records_tuning_params(base_env):
    cfg = load_config({**base_env, "VAD_STOP_SECS": "0.6", "LLM_MAX_TOKENS": "150"})
    tag = config_tag(cfg)
    assert tag["vad_stop_secs"] == 0.6
    assert tag["llm_max_tokens"] == 150
    assert tag["llm"].startswith("openai:")


async def test_recorder_writes_one_row_per_user_turn(tmp_path):
    log = TranscriptLogger("s1", log_dir=tmp_path)
    rec = LatencyRecorder(log, {"vad_stop_secs": 0.2})

    # Lời chào: chỉ có breakdown (đo từ lúc client kết nối) -> không ghi.
    await rec.on_breakdown(None, breakdown(user_turn=False, TTS=0.4))
    # Lượt người dùng: measured rồi breakdown.
    await rec.on_measured(None, 1.23456)
    await rec.on_breakdown(None, breakdown(STT=0.3, LLM=0.5))

    rows = read_transcript(log.path)
    assert len(rows) == 1
    row = rows[0]
    assert row["role"] == LATENCY_ROLE
    assert row["latency_secs"] == 1.235
    assert row["ttfb"] == {"STT": 0.3, "LLM": 0.5}
    assert row["function_calls"] == [{"name": "search_knowledge", "secs": 0.004}]
    assert row["config"] == {"vad_stop_secs": 0.2}


async def test_recorder_falls_back_to_breakdown_total(tmp_path):
    log = TranscriptLogger("s4", log_dir=tmp_path)
    rec = LatencyRecorder(log, {})
    await rec.on_breakdown(None, breakdown(total=0.9))
    assert read_transcript(log.path)[0]["latency_secs"] == 0.9


def test_recorder_attaches_to_pipecat_observer(tmp_path):
    from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver

    observer = UserBotLatencyObserver()
    LatencyRecorder(TranscriptLogger("s2", log_dir=tmp_path), {}).attach(observer)
    assert observer._event_handlers["on_latency_measured"].handlers
    assert observer._event_handlers["on_latency_breakdown"].handlers


async def test_real_observer_feeds_recorder(tmp_path):
    """Đẩy frame qua observer thật của Pipecat với đồng hồ giả: user im lặng ở t=10.0
    (VAD kết luận ở 10.2 với stop_secs=0.2), bot bắt đầu nói ở t=11.5 -> latency 1.5s."""
    from pipecat.frames.frames import (
        BotStartedSpeakingFrame,
        VADUserStartedSpeakingFrame,
        VADUserStoppedSpeakingFrame,
    )
    from pipecat.observers.base_observer import FramePushed
    from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
    from pipecat.processors.frame_processor import FrameDirection

    clock = {"now": 9.0}
    observer = UserBotLatencyObserver(time_source=lambda: clock["now"])
    log = TranscriptLogger("s3", log_dir=tmp_path)
    LatencyRecorder(log, {"vad_stop_secs": 0.2}).attach(observer)
    src = SimpleNamespace(name="proc")

    async def push(frame, at):
        clock["now"] = at
        await observer.on_push_frame(
            FramePushed(
                source=src,
                destination=src,
                frame=frame,
                direction=FrameDirection.DOWNSTREAM,
                timestamp=0,
            )
        )

    await push(VADUserStartedSpeakingFrame(), 9.0)
    await push(VADUserStoppedSpeakingFrame(stop_secs=0.2, timestamp=10.2), 10.2)
    await push(BotStartedSpeakingFrame(), 11.5)
    await observer.cleanup()  # handler chạy trong task nền; chờ chúng ghi xong

    rows = read_transcript(log.path)
    assert [r["role"] for r in rows] == [LATENCY_ROLE]
    assert rows[0]["latency_secs"] == pytest.approx(1.5)


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_report_groups_by_config(tmp_path):
    fast = {"vad_stop_secs": 0.2, "llm": "openai:m"}
    slow = {"vad_stop_secs": 1.0, "llm": "openai:m"}
    write_jsonl(
        tmp_path / "transcript-a.jsonl",
        [
            {"role": "user", "text": "hi"},
            {"role": "latency", "latency_secs": 1.0, "ttfb": {"LLM": 0.4}, "config": fast},
            {"role": "latency", "latency_secs": 2.0, "ttfb": {"LLM": 0.6}, "config": fast},
        ],
    )
    write_jsonl(
        tmp_path / "transcript-b.jsonl",
        [{"role": "latency", "latency_secs": 3.0, "config": slow}],
    )
    paths = expand_paths([str(tmp_path / "transcript-*.jsonl")])
    assert len(paths) == 2
    records = load_latency_records(paths)
    assert len(records) == 3

    report = format_report(records)
    assert "VAD_STOP_SECS=0.2" in report and "VAD_STOP_SECS=1.0" in report
    assert "n=2  TB=1.50s" in report
    assert "LLM=0.50s" in report
    assert "Tổng cộng: n=3  TB=2.00s" in report


def test_report_empty():
    assert "Chưa có dòng latency" in format_report([])


def test_cli_latency(tmp_path, capsys):
    path = tmp_path / "transcript-x.jsonl"
    write_jsonl(path, [{"role": "latency", "latency_secs": 1.5, "config": {}}])
    assert main(["latency", str(path)]) == 0
    assert "n=1  TB=1.50s" in capsys.readouterr().out


def test_cli_latency_missing_or_empty(tmp_path):
    assert main(["latency", str(tmp_path / "nope.jsonl")]) == 1
    empty = tmp_path / "transcript-y.jsonl"
    write_jsonl(empty, [{"role": "user", "text": "hi"}])
    assert main(["latency", str(empty)]) == 1


def test_pair_turns_skips_greeting_and_joins_split_question():
    records = [
        {"role": "assistant", "text": "Chào bạn", "greeting": True},
        {"role": "user", "text": "git status"},
        {"role": "user", "text": "dùng để làm gì"},
        {"role": "latency", "latency_secs": 1.2},
        {"role": "assistant", "text": "Xem trạng thái | tệp.", "interrupted": False},
        {"role": "user", "text": "mưa ở Huế"},
        {"role": "assistant", "text": "Xin lỗi, mình chưa có thông tin.", "interrupted": True},
    ]
    turns = pair_turns(records)
    assert [t.user for t in turns] == ["git status dùng để làm gì", "mưa ở Huế"]
    assert turns[0].latency_secs == 1.2 and turns[1].latency_secs is None
    assert turns[1].interrupted

    table = format_turns_table(turns)
    assert "| 1 | git status dùng để làm gì | Xem trạng thái \\| tệp. | 1.20 |  |  |" in table
    assert "| 2 | mưa ở Huế | Xin lỗi, mình chưa có thông tin. |  | có |  |" in table


def test_cli_turns(tmp_path, capsys):
    path = tmp_path / "transcript-t.jsonl"
    write_jsonl(
        path,
        [
            {"role": "user", "text": "git log"},
            {"role": "latency", "latency_secs": 0.9},
            {"role": "assistant", "text": "Xem lịch sử commit."},
        ],
    )
    assert main(["turns", str(path)]) == 0
    assert "| 1 | git log | Xem lịch sử commit. | 0.90 |" in capsys.readouterr().out
    empty = tmp_path / "transcript-e.jsonl"
    write_jsonl(empty, [{"role": "assistant", "text": "hi", "greeting": True}])
    assert main(["turns", str(empty)]) == 1
