from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Request, Depends
from app.core.logger import logger

router = APIRouter(tags=["WebSocket-INTERFACES"])

@router.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    pipeline = websocket.app.state.rag_pipeline
    db = websocket.app.state.db 
    logger.info("WebSocket 成功建立连接")

    try:
        while True:
            question = await websocket.receive_text()
            logger.info(f"收到用户消息: {question}")
            async for chunk in pipeline.stream_answer(question, db):
                await websocket.send_text(str(chunk))
            logger.info("发送回复完成")
            await websocket.send_text("END")  # 发送结束标志
    except WebSocketDisconnect:
        logger.info("WebSocket 连接已断开")
