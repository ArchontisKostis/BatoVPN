"""Background jobs, so slow backend calls never freeze the screen.

Connecting can take 30 seconds and a status check a few. Jobs run on worker
threads; their results land in a queue that the main loop drains every frame.
"""

import queue
from concurrent.futures import ThreadPoolExecutor


class Result:
    def __init__(self, name, value=None, error=None):
        self.name = name
        self.value = value
        self.error = error

    @property
    def ok(self):
        return self.error is None


class Jobs:
    def __init__(self, workers=3):
        self._pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="batovpn-job")
        self._done = queue.Queue()
        self._running = set()

    def submit(self, name, fn, *args, **kwargs):
        """Run fn in the background. A job with the same name already running
        is not started twice (pressing A repeatedly stays harmless)."""
        if name in self._running:
            return False
        self._running.add(name)

        def run():
            try:
                self._done.put(Result(name, value=fn(*args, **kwargs)))
            except Exception as exc:  # reported to the screen, never raised
                self._done.put(Result(name, error=exc))

        self._pool.submit(run)
        return True

    def running(self, name):
        return name in self._running

    def drain(self):
        """Finished jobs since the last call."""
        results = []
        while True:
            try:
                result = self._done.get_nowait()
            except queue.Empty:
                return results
            self._running.discard(result.name)
            results.append(result)

    def shutdown(self):
        self._pool.shutdown(wait=False, cancel_futures=True)
