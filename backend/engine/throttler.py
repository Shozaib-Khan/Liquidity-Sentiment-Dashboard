import asyncio
import time
from typing import Dict, Any, Callable, Awaitable
from collections import deque
import logging

logger = logging.getLogger(__name__)

class DataThrottler:
    """
    Buffers high-frequency updates and emits a 'UI-Ready' state at a fixed interval.
    Target frequency: 60Hz (~16ms).
    """
    def __init__(self, interval_ms: int = 16, emit_callback: Callable[[Any], Awaitable[None]] = None):
        self.interval_s = interval_ms / 1000.0
        self.emit_callback = emit_callback
        self.buffer: Dict[str, Any] = {}
        self.running = False
        self._lock = asyncio.Lock()
        
    async def update(self, key: str, value: Any):
        """
        Update the latest value for a key. Overwrites previous values in the buffer.
        Thread-safe (asyncio-safe).
        """
        async with self._lock:
            self.buffer[key] = value

    async def start(self):
        """
        Starts the emission loop.
        """
        self.running = True
        logger.info(f"DataThrottler started. Emitting every {self.interval_s}s")
        
        while self.running:
            start_time = time.perf_counter()
            
            # Create a snapshot
            snapshot = await self.flush()
            
            if snapshot and self.emit_callback:
                try:
                    await self.emit_callback(snapshot)
                except Exception as e:
                    logger.error(f"Error in emit_callback: {e}")

            elapsed = time.perf_counter() - start_time
            sleep_time = max(0, self.interval_s - elapsed)
            
            await asyncio.sleep(sleep_time)

    async def flush(self) -> Dict[str, Any]:
        """
        Returns the current buffer and clears it (or keeps it, depending on strategy).
        For state like prices, we probably want to keep the LAST known value if no new update came.
        But for cumulative deltas, we might reset.
        
        For this simplified engine, we return a copy of the current state (Latest Value Cache).
        """
        async with self._lock:
            if not self.buffer:
                return {}
            # Return a shallow copy of the buffer
            return self.buffer.copy()

    def stop(self):
        self.running = False
