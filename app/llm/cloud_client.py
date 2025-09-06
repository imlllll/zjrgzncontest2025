import grpc
from app.grpc.services import sync_server_pb2 as pb2
from app.grpc.services import sync_server_pb2_grpc as pb2_grpc

class CloudClientGRPC:
    def __init__(self, host: str = "cloud_host:50051"):
        self.host = host

    async def push_chunk_to_cloud(self, chunks, request_id, action: str):
        """
        req: SyncRequest (本地定义，包含 chunks 和 request_id)
        action: insert / update / delete
        """
        try:
            # gRPC 直连
            async with grpc.aio.insecure_channel(self.host) as channel:
                stub = pb2_grpc.SyncChunkServiceStub(channel)

                if action == "insert":
                    grpc_chunks = [
                        pb2.SyncChunkInsert(
                            local_chunk_id=chunk.local_chunk_id,
                            doc_id=str(chunk.doc_id),
                            chunk_index=chunk.chunk_index,
                            text=chunk.text,
                            source=chunk.source,
                            privacy_level=chunk.privacy_level,
                            version=chunk.version,
                            last_modified=int(chunk.last_modified.timestamp()),
                            is_latest=chunk.is_latest,
                            embedding_status=True
                        )
                        for chunk in chunks
                    ]

                    grpc_request = pb2.SyncInsertRequest(
                        request_id=request_id,
                        chunks=grpc_chunks
                    )

                    grpc_response = await stub.InsertChunks(grpc_request)

                    # 直接从 protobuf 取映射表
                    mapping = [
                        (m.local_chunk_id, m.cloud_chunk_id)
                        for m in grpc_response.processed_chunk_ids
                    ]
                    return mapping

                elif action == "update":
                    grpc_chunks = [
                        pb2.SyncChunkUpdate(
                            cloud_chunk_id=chunk.cloud_chunk_id,
                            doc_id=str(chunk.doc_id),
                            chunk_index=chunk.chunk_index,
                            text=chunk.text,
                            source=chunk.source,
                            privacy_level=chunk.privacy_level,
                            version=chunk.version,
                            last_modified=int(chunk.last_modified.timestamp()),
                            is_latest=chunk.is_latest,
                            embedding_status=chunk.embedding_status,
                        )
                        for chunk in chunks
                    ]

                    grpc_request = pb2.SyncUpdateRequest(
                        request_id=request_id,
                        chunks=grpc_chunks
                    )
                    grpc_response = await stub.UpdateChunks(grpc_request)
                    return grpc_response.success

                elif action == "delete":
                    cloud_chunk_ids = [chunk.cloud_chunk_id for chunk in chunks]
                    grpc_request = pb2.SyncDeleteRequest(
                        request_id=request_id,
                        cloud_chunk_ids=cloud_chunk_ids
                    )
                    grpc_response = await stub.DeleteChunks(grpc_request)
                    return grpc_response.success

                else:
                    raise ValueError(f"Unsupported action: {action}")

        except grpc.RpcError as e:
            print(f"[gRPC] Error: {e.code()} - {e.details()}")
            return False
