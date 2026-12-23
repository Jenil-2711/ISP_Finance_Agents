"""The run log, kept where a restart cannot wipe it.

Every agent writes run.jsonl in the data folder. On the hosted backend that folder is on a disk that is emptied at every restart, so there each line
also goes into the database (table run_log, the newest 20,000). Lines are queued and written every two seconds by one small thread, so no agent waits
for the database; at most the last two seconds are lost if the process is killed. A full queue or a database that is away never stops a case.
"""

import atexit
import json
import queue
import threading


class DurableLog:
    def __init__(self, store, every: float = 2.0, most: int = 5000):
        self.store, self.every = store, every
        self.waiting: queue.Queue = queue.Queue(maxsize=most)
        self.lost = 0
        self._stop, self._flushing = threading.Event(), threading.Lock()
        self._thread = threading.Thread(target=self._run, name="run-log", daemon=True)
        self._thread.start()
        atexit.register(self.close)

    def add(self, entry: dict) -> None:
        try:
            self.waiting.put_nowait(entry)
        except queue.Full:
            self.lost += 1

    def flush(self) -> None:
        with self._flushing:
            batch = []
            while len(batch) < 500:
                try:
                    batch.append(self.waiting.get_nowait())
                except queue.Empty:
                    break
            if not batch:
                return
            real, before = len(batch), self.lost
            if before:
                batch.append({"at": batch[-1]["at"], "run_id": "run-log", "skill": "48 log-and-cap-cost", "status": "lines_lost", "count": before})
            try:
                self.store.add_run_log([(e["at"], e["run_id"], e["skill"], e["status"], json.dumps(e, sort_keys=True)) for e in batch])
                self.lost -= before
            except Exception as exc:
                self.lost += real
                print(f"run log: {real} lines could not be saved ({type(exc).__name__})", flush=True)

    def _run(self) -> None:
        while not self._stop.wait(self.every):
            self.flush()

    def close(self) -> None:
        self._stop.set()
        while not self.waiting.empty():
            before = self.waiting.qsize()
            self.flush()
            if self.waiting.qsize() >= before:
                break
