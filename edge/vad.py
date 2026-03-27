"""
edge/vad.py — Voice/Audio Activity Detection
=============================================
Filters raw audio chunks for biological signal activity.

Strategy
--------
1. RMS gate   — drops silent frames (below rms_threshold_db)
2. ZCR gate   — drops wind / broadband-noise frames whose zero-crossing
                rate falls outside the expected bio-signal band
3. Hold-on    — once activity starts the segment continues for at least
                hold_on_sec after the last active window so that short
                inter-call gaps are preserved

All hot paths are fully vectorised with NumPy — no Python-level loops
inside the per-sample logic.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_EPSILON: float = 1e-10      # prevents log10(0)


# ---------------------------------------------------------------------------
# Private helpers  (fully vectorised)
# ---------------------------------------------------------------------------

def _rms_db(chunk: np.ndarray) -> float:
    """RMS power of *chunk* in dBFS."""
    rms = np.sqrt(np.mean(chunk.astype(np.float64, copy=False) ** 2))
    return 20.0 * np.log10(float(rms) + _EPSILON)


def _zcr(chunk: np.ndarray) -> float:
    """
    Zero Crossing Rate of *chunk*.

    ZCR = sign-changes / (N - 1)

    Uses ``np.signbit`` (vectorised) so zeros are treated as non-negative,
    which avoids inflating the count on DC-biased or clipped signals.
    Returns 0.0 for chunks with fewer than 2 samples.
    """
    n = chunk.size
    if n < 2:
        return 0.0
    x = chunk.astype(np.float64, copy=False)
    # signbit: True for x < 0, False for x >= 0 (including 0)
    crossings = int(np.count_nonzero(np.diff(np.signbit(x))))
    return crossings / (n - 1)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def is_active(
    audio_chunk: np.ndarray,
    sample_rate: int,                    # reserved for future band-pass gates
    rms_threshold_db: float = -40.0,
    zcr_min: float = 0.01,
    zcr_max: float = 0.35,
) -> bool:
    """
    Decide whether *audio_chunk* contains biological sound activity.

    Parameters
    ----------
    audio_chunk:
        1-D NumPy array of audio samples (any numeric dtype).
    sample_rate:
        Sample rate in Hz. Reserved for future frequency-domain gates.
    rms_threshold_db:
        Frames quieter than this dBFS level are considered silent.
    zcr_min:
        ZCR below this → very-low-frequency hum / DC; not bioacoustic.
    zcr_max:
        ZCR above this → wind / broadband noise; not bioacoustic.

    Returns
    -------
    bool
        ``True``  — chunk likely contains a biological sound event.
        ``False`` — chunk is silent, windy, or otherwise non-biological.
    """
    if audio_chunk.ndim != 1:
        raise ValueError("audio_chunk must be a 1-D array")
    if audio_chunk.size == 0:
        return False

    # Gate 1 — silence
    if _rms_db(audio_chunk) < rms_threshold_db:
        return False

    # Gate 2 — wind / broadband noise
    zcr = _zcr(audio_chunk)
    if not (zcr_min <= zcr <= zcr_max):
        return False

    return True


def filter_audio(
    audio: np.ndarray,
    sample_rate: int,
    window_sec: float = 0.5,
    hold_on_sec: float = 1.0,
) -> list[np.ndarray]:
    """
    Segment *audio* into active regions using a sliding-window VAD.

    Steps
    -----
    1. Slice the signal into non-overlapping windows of ``window_sec`` s.
    2. Run :func:`is_active` on every window.
    3. Apply a forward hold-on of ``hold_on_sec`` s (vectorised via
       convolution) so that short inter-call silences are bridged.
    4. Return each contiguous active region as a NumPy array slice.

    Parameters
    ----------
    audio:
        1-D NumPy array of raw audio samples.
    sample_rate:
        Sample rate in Hz.
    window_sec:
        Analysis window duration in seconds.
    hold_on_sec:
        Duration (seconds) to keep a segment open after the last active
        window.

    Returns
    -------
    list[np.ndarray]
        Contiguous active segments; empty list if no activity found.

    Raises
    ------
    ValueError
        If *audio* is not a 1-D array, or if *window_sec* / *hold_on_sec*
        are not positive.
    """
    if audio.ndim != 1:
        raise ValueError("audio must be a 1-D array")
    if window_sec <= 0:
        raise ValueError("window_sec must be positive")
    if hold_on_sec < 0:
        raise ValueError("hold_on_sec must be >= 0")

    n_samples = audio.size
    if n_samples == 0:
        return []

    window_samples: int = max(1, int(window_sec * sample_rate))
    # Number of *extra* windows to hold after the last active one
    hold_windows: int = max(0, int(np.ceil(hold_on_sec / window_sec)))

    # ------------------------------------------------------------------
    # 1. Window the signal
    # ------------------------------------------------------------------
    # Build start indices efficiently; the last window may be shorter.
    starts = np.arange(0, n_samples, window_samples)
    windows = [audio[s: s + window_samples] for s in starts]

    # ------------------------------------------------------------------
    # 2. VAD decision per window  (vectorised boolean array)
    # ------------------------------------------------------------------
    active_flags = np.fromiter(
        (is_active(w, sample_rate) for w in windows),
        dtype=bool,
        count=len(windows),
    )

    # ------------------------------------------------------------------
    # 3. Forward hold-on via 1-D convolution (fully vectorised)
    #    Convolving with a ones-kernel of length hold_windows+1 spreads
    #    each True flag forward by hold_windows positions.
    # ------------------------------------------------------------------
    if hold_windows > 0 and active_flags.any():
        kernel = np.ones(hold_windows + 1, dtype=np.uint8)
        spread = np.convolve(active_flags.view(np.uint8), kernel)[: len(active_flags)]
        held: np.ndarray = spread > 0
    else:
        held = active_flags.copy()

    # ------------------------------------------------------------------
    # 4. Extract contiguous active segments via edge detection
    # ------------------------------------------------------------------
    # Pad with False on both sides to detect rising/falling edges cleanly.
    padded = np.empty(len(held) + 2, dtype=bool)
    padded[0] = False
    padded[1:-1] = held
    padded[-1] = False

    diff = np.diff(padded.view(np.int8))
    rising  = np.where(diff == 1)[0]   # indices where segment starts
    falling = np.where(diff == -1)[0]  # indices where segment ends

    segments: list[np.ndarray] = []
    for r, f in zip(rising, falling):
        sample_start = int(starts[r])
        # f-1 is the last active window index; extend to its end
        last_win_end = int(starts[f - 1]) + window_samples
        sample_end = min(last_win_end, n_samples)
        segments.append(audio[sample_start:sample_end])

    return segments
