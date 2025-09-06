from app.services.sync_service import IncrementalSyncService
from app.core.logger import logger
import asyncio

class AutoSyncWorker:
    def __init__(self, sync_service: IncrementalSyncService, interval_sec=300, batch_threshold=10):
        self.sync_service = sync_service
        self.interval_sec = interval_sec
        self.batch_threshold = batch_threshold
        self._task = None
        self._stop_event = asyncio.Event()

    async def start(self):
        if self._task is None:
            self._stop_event.clear()
            self._task = asyncio.create_task(self._run_loop())

    async def stop(self):
        if self._task:
            self._stop_event.set()
            await self._task
            self._task = None

    async def _run_loop(self):
        while not self._stop_event.is_set():
            try:
                pending = await self.sync_service.get_pending_changes()
                if len(pending) >= self.batch_threshold:
                    logger.info(f"待同步数据 {len(pending)} 超过阈值，立即同步")
                else:
                    logger.info(f"待同步数据 {len(pending)} 未达到阈值，仍尝试同步（周期触发）")           
                await self.sync_service.push_changes_to_cloud()   
            except Exception as e:
                logger.error(f"AutoSyncWorker 错误: {e}")
            await asyncio.wait([self._stop_event.wait()], timeout=self.interval_sec)
