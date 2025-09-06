import time
import random

def generate_request_id(request_id: str = "local") -> str:
    """生成唯一 request_id"""
    ts = int(time.time() * 1000)
    rand = random.randint(100000, 999999)
    return f"{request_id}-{ts}-{rand}"