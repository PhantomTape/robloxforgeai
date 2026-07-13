import time

_START = time.time()
_STEP = 0


def reset_progress() -> None:
    global _START, _STEP
    _START = time.time()
    _STEP = 0


def progress(message: str) -> None:
    global _STEP
    _STEP += 1
    elapsed = time.time() - _START
    print(f"[{_STEP:02d}] +{elapsed:6.1f}s {message}", flush=True)
