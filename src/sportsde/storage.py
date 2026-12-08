"""Outils de mesure pour comparer les formats de stockage."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any


def benchmark_read(fn: Callable[[], Any], repeats: int = 5, warmup: int = 1) -> float:
    """Temps moyen d'exécution de `fn` en millisecondes, sur `repeats` appels.

    Les `warmup` premiers appels ne sont pas chronométrés : ils absorbent les coûts
    de premier appel (import paresseux d'une librairie, cache disque froid).
    """
    if repeats < 1:
        raise ValueError("repeats doit être >= 1")
    if warmup < 0:
        raise ValueError("warmup doit être >= 0")
    for _ in range(warmup):
        fn()
    start = time.perf_counter()
    for _ in range(repeats):
        fn()
    return ((time.perf_counter() - start) / repeats) * 1000.0
