import os
import time

import redis


def client():
    url = os.getenv("REDIS_URL")
    return redis.Redis.from_url(url, socket_connect_timeout=0.2, socket_timeout=1) if url else None


def notify(kind, identifier):
    connection = client()
    if connection is None:
        return
    queue = "research" if kind.startswith("research:") else "trading"
    try:
        with connection.pipeline() as pipe:
            pipe.lpush(f"whale:{queue}", identifier)
            pipe.ltrim(f"whale:{queue}", 0, 1000)
            pipe.execute()
    except redis.RedisError:
        pass  # PostgreSQL remains the durable source of commands.


def wait(queue):
    connection = client()
    if connection is not None:
        try:
            connection.blpop(f"whale:{queue}", timeout=0.5)
            return
        except redis.RedisError:
            pass
    time.sleep(0.5)
