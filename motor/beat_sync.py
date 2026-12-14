from typing import List, Optional, Tuple
import numpy as np


def _find_best_music_start(
    y: np.ndarray,
    sr: int,
    beat_times: List[float],
    needed_duration: float,
) -> float:
    """Find the highest-energy, beat-aligned start time for a highlight segment."""
    total_dur = float(len(y) / sr)
    if total_dur <= needed_duration + 3.0:
        return 0.0

    hop = 512
    rms = np.sqrt(
        np.convolve(y ** 2, np.ones(2048) / 2048.0, mode="same")[::hop] + 1e-12
    )
    times = np.arange(len(rms)) * (hop / float(sr))

    win_frames = int(needed_duration * sr / hop)
    end_guard_frames = int(2.0 * sr / hop)
    usable_len = len(rms) - end_guard_frames

    if usable_len <= win_frames:
        return 0.0

    csum = np.cumsum(np.insert(rms[:usable_len], 0, 0.0))
    win_means = (csum[win_frames:] - csum[:-win_frames]) / float(win_frames)
    best_idx = int(np.argmax(win_means))
    raw_start = float(times[best_idx])

    if beat_times:
        beats = np.array(beat_times, dtype=float)
        valid_beats = beats[beats <= max(0.0, total_dur - needed_duration - 1.0)]
        if len(valid_beats) > 0:
            snapped = float(valid_beats[np.argmin(np.abs(valid_beats - raw_start))])
            return round(max(0.0, snapped), 3)

    return round(max(0.0, raw_start), 3)


def analyze_beats(
    audio_path: str, needed_duration: float = 23.0
) -> Tuple[float, List[float], float, float]:
    """
    Analyze audio to extract:
      - BPM
      - beat timestamps relative to the selected highlight start
      - total audio duration
      - best energetic start time (seconds)
    """
    import librosa

    y, sr = librosa.load(audio_path, sr=22050, mono=True)
    audio_duration = float(len(y) / sr)
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    bpm = float(np.asarray(tempo).reshape(-1)[0]) if np.size(tempo) > 0 else 120.0
    raw_beats = [float(t) for t in librosa.frames_to_time(beat_frames, sr=sr).tolist()]

    start_sec = _find_best_music_start(y, sr, raw_beats, needed_duration)
    rel_beats = [round(t - start_sec, 3) for t in raw_beats if t >= start_sec]
    return bpm, rel_beats, audio_duration, start_sec


def plan_clip_durations(
    num_clips: int,
    target_duration: float,
    beat_times: Optional[List[float]] = None,
    transition_dur: float = 0.35,
    min_clip: float = 1.6,
    max_clip: float = 4.2,
) -> List[float]:
    """
    Plan per-clip durations so that every xfade midpoint lands directly on a musical beat.
    """
    if num_clips <= 0:
        return []
    if num_clips == 1:
        return [max(min_clip, target_duration)]

    needed_total = target_duration + (num_clips - 1) * transition_dur
    avg = needed_total / num_clips
    eff_min = min(min_clip, max(1.0, avg * 0.72))

    if not beat_times or len(beat_times) < num_clips + 2:
        return [round(max(eff_min, min(max_clip, avg)), 3) for _ in range(num_clips)]

    ideal_cuts = [i * (target_duration / num_clips) for i in range(1, num_clips)]
    beats = np.array(beat_times, dtype=float)
    min_step = max(0.95, eff_min - transition_dur)

    snapped_cuts: List[float] = []
    prev_t = 0.0
    for idx, ideal_t in enumerate(ideal_cuts):
        remaining_clips = num_clips - idx - 1
        min_next = prev_t + min_step
        max_next = target_duration - remaining_clips * min_step
        candidates = beats[(beats >= min_next) & (beats <= max_next)]
        if len(candidates) > 0:
            best_beat = float(candidates[np.argmin(np.abs(candidates - ideal_t))])
        else:
            best_beat = float(max(min_next, min(max_next, ideal_t)))
        snapped_cuts.append(best_beat)
        prev_t = best_beat

    # Exact xfade midpoint alignment:
    #   clip 0 duration = cut[0] + td/2
    #   clip i duration = (cut[i] - cut[i-1]) + td
    #   clip n-1 duration = (target_duration - cut[n-2]) + td/2
    half_td = transition_dur * 0.5
    durations: List[float] = []
    for i in range(num_clips):
        if i == 0:
            seg = snapped_cuts[0] + half_td
        elif i == num_clips - 1:
            seg = (target_duration - snapped_cuts[-1]) + half_td
        else:
            seg = (snapped_cuts[i] - snapped_cuts[i - 1]) + transition_dur
        seg = max(eff_min, min(max_clip + transition_dur, seg))
        durations.append(round(seg, 3))

    return durations
