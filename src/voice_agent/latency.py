"""Đo latency tự động: từ lúc người dùng dứt câu đến lúc bot bắt đầu nói.

Pipecat có sẵn ``UserBotLatencyObserver``. Observer này lấy mốc người dùng thực sự im
lặng (thời điểm VAD kết luận trừ ``VAD_STOP_SECS``) và mốc ``BotStartedSpeakingFrame``.
``LatencyRecorder`` nhận sự kiện của observer và ghi mỗi lượt một dòng ``role="latency"``
vào transcript JSONL. ``voice-agent latency`` đọc các dòng đó và in trung bình, p50, p90,
gom theo cấu hình (VAD, model) để điền bảng tuning ở ``ARCHITECTURE.md`` mục 4.

Phần thống kê là Python thuần, không import Pipecat, để test chạy offline.
"""

from __future__ import annotations

import glob
import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .transcript import TranscriptLogger, read_transcript

LATENCY_ROLE = "latency"


# ------------------------------------------------------------------ ghi khi chạy
def config_tag(cfg: Any) -> dict[str, object]:
    """Các tham số tuning đáng so sánh, ghi kèm từng lượt để gom nhóm về sau."""
    return {
        "vad_stop_secs": cfg.vad_stop_secs,
        "llm": f"{cfg.llm_provider}:{cfg.model_for('llm') or 'default'}",
        "llm_max_tokens": cfg.llm_max_tokens,
        "stt": f"{cfg.stt_provider}:{cfg.model_for('stt') or 'default'}",
        "tts": f"{cfg.tts_provider}:{cfg.model_for('tts') or 'default'}",
        "tts_voice": cfg.tts_voice,
    }


class LatencyRecorder:
    """Nối sự kiện của ``UserBotLatencyObserver`` vào transcript.

    Observer phát ``on_latency_measured`` rồi ``on_latency_breakdown`` cho cùng một lượt,
    mỗi handler chạy trong một task riêng. Recorder ghi một dòng duy nhất ở breakdown,
    kèm TTFB từng dịch vụ. Lượt người dùng được nhận ra qua ``user_turn_start_time``,
    không dựa vào thứ tự task. Lời chào đầu phiên đo từ lúc client kết nối nên bị bỏ qua
    để không làm lệch trung bình.
    """

    def __init__(self, transcript: TranscriptLogger, tag: dict[str, object]):
        self.transcript = transcript
        self.tag = tag
        self._pending: float | None = None

    def attach(self, observer: Any) -> None:
        observer.add_event_handler("on_latency_measured", self.on_measured)
        observer.add_event_handler("on_latency_breakdown", self.on_breakdown)

    async def on_measured(self, observer: Any, latency_secs: float) -> None:
        self._pending = float(latency_secs)

    async def on_breakdown(self, observer: Any, breakdown: Any) -> None:
        latency, self._pending = self._pending, None
        if getattr(breakdown, "user_turn_start_time", None) is None:
            return  # lời chào, không phải lượt trả lời câu hỏi
        if latency is None:
            latency = float(getattr(breakdown, "total_secs", 0.0) or 0.0)
        ttfb = {
            m.processor: round(float(m.duration_secs), 3) for m in getattr(breakdown, "ttfb", [])
        }
        tools = [
            {"name": f.function_name, "secs": round(float(f.duration_secs), 3)}
            for f in getattr(breakdown, "function_calls", None) or []
        ]
        self.transcript.write(
            LATENCY_ROLE,
            f"{latency:.3f}s",
            latency_secs=round(latency, 3),
            ttfb=ttfb,
            function_calls=tools,
            config=self.tag,
        )


# ------------------------------------------------------------------ thống kê
@dataclass(frozen=True)
class LatencyStats:
    count: int
    mean: float
    p50: float
    p90: float
    min: float
    max: float


def percentile(values: Sequence[float], q: float) -> float:
    """Percentile kiểu nearest-rank (q trong [0, 100]); dễ kiểm tra bằng tay với ít mẫu."""
    if not values:
        raise ValueError("Không có số liệu latency")
    ordered = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(ordered)))
    return ordered[min(rank, len(ordered)) - 1]


def summarize(values: Sequence[float]) -> LatencyStats:
    if not values:
        raise ValueError("Không có số liệu latency")
    return LatencyStats(
        count=len(values),
        mean=sum(values) / len(values),
        p50=percentile(values, 50),
        p90=percentile(values, 90),
        min=min(values),
        max=max(values),
    )


def expand_paths(patterns: Iterable[str | Path]) -> list[Path]:
    """Tự mở rộng glob vì PowerShell không làm việc đó thay cho chương trình."""
    paths: list[Path] = []
    for pattern in patterns:
        text = str(pattern)
        matches = sorted(glob.glob(text)) if glob.has_magic(text) else [text]
        paths.extend(Path(m) for m in matches)
    return paths


def load_latency_records(paths: Iterable[Path]) -> list[dict]:
    records: list[dict] = []
    for path in paths:
        records.extend(r for r in read_transcript(path) if r.get("role") == LATENCY_ROLE)
    return records


@dataclass(frozen=True)
class Turn:
    user: str
    assistant: str
    latency_secs: float | None
    interrupted: bool


def pair_turns(records: Iterable[dict]) -> list[Turn]:
    """Ghép mỗi lượt ``user`` với lượt ``assistant`` kế tiếp và dòng latency giữa chúng.

    Bỏ qua lời chào. Nếu người dùng nói tiếp trước khi bot trả lời (STT chia một câu
    thành hai lượt), các đoạn được nối lại thành một câu hỏi.
    """
    turns: list[Turn] = []
    question: list[str] = []
    latency: float | None = None
    for r in records:
        role = r.get("role")
        if role == "user":
            question.append(str(r.get("text", "")).strip())
        elif role == LATENCY_ROLE and question:
            latency = float(r["latency_secs"])
        elif role == "assistant" and question and not r.get("greeting"):
            turns.append(
                Turn(
                    user=" ".join(q for q in question if q),
                    assistant=str(r.get("text", "")).strip(),
                    latency_secs=latency,
                    interrupted=bool(r.get("interrupted")),
                )
            )
            question, latency = [], None
    return turns


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def format_turns_table(turns: Sequence[Turn]) -> str:
    """Bảng markdown để dán vào docs/EVALUATION.md; cột chấm điểm để trống cho người chấm."""
    lines = [
        "| # | STT nghe được | Bot trả lời | Latency (s) | Bị ngắt | Đúng tài liệu? |",
        "| --- | --- | --- | ---: | --- | --- |",
    ]
    for i, t in enumerate(turns, 1):
        latency = "" if t.latency_secs is None else f"{t.latency_secs:.2f}"
        lines.append(
            f"| {i} | {_cell(t.user)} | {_cell(t.assistant)} | {latency} | "
            f"{'có' if t.interrupted else ''} |  |"
        )
    return "\n".join(lines)


def group_key(record: dict) -> str:
    cfg = record.get("config") or {}
    if not cfg:
        return "(không rõ cấu hình)"
    return (
        f"VAD_STOP_SECS={cfg.get('vad_stop_secs')} · LLM={cfg.get('llm')} "
        f"max_tokens={cfg.get('llm_max_tokens')} · STT={cfg.get('stt')} · "
        f"TTS={cfg.get('tts')} voice={cfg.get('tts_voice')}"
    )


def mean_ttfb(records: Iterable[dict]) -> dict[str, float]:
    samples: dict[str, list[float]] = defaultdict(list)
    for record in records:
        for processor, secs in (record.get("ttfb") or {}).items():
            samples[processor].append(float(secs))
    return {name: sum(v) / len(v) for name, v in sorted(samples.items())}


def format_report(records: Sequence[dict]) -> str:
    """Bảng tóm tắt theo từng cấu hình, rồi toàn bộ."""
    if not records:
        return "Chưa có dòng latency nào. Chạy voice-agent run, hỏi vài câu rồi thử lại."
    groups: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        groups[group_key(record)].append(record)

    lines: list[str] = []
    for key, rows in groups.items():
        stats = summarize([float(r["latency_secs"]) for r in rows])
        lines.append(key)
        lines.append(
            f"  n={stats.count}  TB={stats.mean:.2f}s  p50={stats.p50:.2f}s  "
            f"p90={stats.p90:.2f}s  min={stats.min:.2f}s  max={stats.max:.2f}s"
        )
        ttfb = mean_ttfb(rows)
        if ttfb:
            lines.append(
                "  TTFB TB: " + ", ".join(f"{name}={secs:.2f}s" for name, secs in ttfb.items())
            )
    if len(groups) > 1:
        total = summarize([float(r["latency_secs"]) for r in records])
        lines.append(
            f"Tổng cộng: n={total.count}  TB={total.mean:.2f}s  p50={total.p50:.2f}s  "
            f"p90={total.p90:.2f}s"
        )
    return "\n".join(lines)
