import os
import json
import asyncio
from ecos.kernel.event_bus import event_bus

class EventLogger:
    def __init__(self, log_dir: str = "results/v1_1"):
        self.log_dir = log_dir
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
        self.log_file = os.path.join(self.log_dir, "events.jsonl")
        self.queue = event_bus.subscribe("telemetry")
        self.task = None

    def start(self):
        self.task = asyncio.create_task(self._process_events())

    async def _process_events(self):
        with open(self.log_file, "a") as f:
            while True:
                try:
                    event = await self.queue.get()
                    f.write(json.dumps(event) + "\n")
                    f.flush()
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    print(f"Error persisting event: {e}")

    def stop(self):
        if self.task:
            self.task.cancel()
        event_bus.unsubscribe("telemetry", self.queue)
