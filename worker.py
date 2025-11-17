import os
import redis
from rq import Worker, Queue

# Connexion Redis
redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
conn = redis.from_url(redis_url)

# File par défaut
queue = Queue("default", connection=conn)

if __name__ == "__main__":
    worker = Worker(queues=[queue], connection=conn)
    print(" Worker prêt à recevoir des tâches...")
    worker.work()
