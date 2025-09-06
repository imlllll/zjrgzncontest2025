from collections import defaultdict
from app.core.logger import logger
from app.utils.id_generator import generate_request_id

class IncrementalSyncService:
    def __init__(self, db, cloud_client):
        self.db = db
        self.cloud_client = cloud_client

    async def get_pending_changes(self):
        return self.db.get_pending_changes()

    async def push_changes_to_cloud(self, client_id="local"):
        pending = await self.get_pending_changes()
        grouped_chunks = defaultdict(list) 
        change_id_map = {}

        for change in pending:
            change_id, local_chunk_id, action = change
            # 从 chunks 表拿具体内容
            chunk = self.db.retrieve_chunk(local_chunk_id)
            if chunk:
                grouped_chunks[action].append(chunk)
                change_id_map[chunk["local_chunk_id"]] = change_id
                    
        for action, chunks in grouped_chunks.items():
            request_id = generate_request_id(client_id)
            try:
                if action == "insert":
                    sync_result = await self.cloud_client.push_chunks_to_cloud(chunks, request_id, "insert")
                    for mapping in sync_result:
                        local_id = mapping["local_chunk_id"]
                        cloud_id = mapping["cloud_chunk_id"]
                        self.db.insert_chunk_id_mapping(local_id, cloud_id)
                        change_id = change_id_map.get(local_id)
                        if change_id:
                            self.db.mark_synced(change_id)
                            logger.info(f"已插入的chunk映射: {local_id} → {cloud_id}")
                
                elif action == "update":
                    updated_chunks = []
                    local_ids = []
                    for chunk in chunks:
                        local_id = chunk.pop("local_chunk_id", None)
                        chunk["cloud_chunk_id"] = self.db.get_cloud_chunk_id(local_id)
                        updated_chunks.append(chunk)
                        local_ids.append(local_id)

                    sync_result = await self.cloud_client.push_chunks_to_cloud(updated_chunks, request_id, "update")
                    logger.info("端云同步更新结果: %s", sync_result)

                    for local_id in local_ids:
                        change_id = change_id_map.get(local_id)
                        if change_id:
                            self.db.mark_synced(change_id)
                            logger.info(f"已更新的chunk映射: {local_id}")
                
                elif action == "delete":
                    sync_result = await self.cloud_client.push_chunks_to_cloud(chunks, request_id, "delete")
                    logger.info("端云同步删除结果: %s", sync_result)
                    for chunk in chunks:
                        local_id = chunk["local_chunk_id"]
                        change_id = change_id_map.get(local_id)
                        if change_id:
                            self.db.mark_synced(change_id)
                            logger.info(f"已删除的chunk: {local_id}")

            except Exception as e:
                logger.exception(f"Failed to sync {len(chunks)} chunks for action={action}: {e}")
