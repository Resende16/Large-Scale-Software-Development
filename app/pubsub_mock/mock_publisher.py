import json
import os
import time
import random
from datetime import datetime
from google.cloud import pubsub_v1
from faker import Faker
import review_pb2 ## TODO: workaound for import path (fix later)

# --- CONFIGURATION ---
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "meic07t3")
TOPIC_ID = os.getenv("PUBSUB_TOPIC_ID", "new-reviews")

publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)

try:
    publisher.create_topic(name=topic_path)
except Exception:
    pass  # Topic already exists

fake = Faker()


def get_callback(future, data_id):
    def callback(fut):
        try:
            message_id = fut.result()
            print(f"✅ Published review ID {data_id} (Msg ID: {message_id})")
        except Exception as e:
            print(f"❌ Failed to publish review ID {data_id}: {e}")
    return callback


def generate_review_pb():
    r = review_pb2.Review()
    r.id = random.randint(10000, 99999)
    r.product_id = random.randint(1, 100)
    r.customer_id = random.randint(500, 5000)
    r.customer_name = fake.name()
    r.customer_email = fake.email()
    r.rating = random.randint(1, 5)
    r.comment = fake.text(max_nb_chars=80)
    r.created = datetime.now().isoformat() + "Z"
    return r


def start_publisher():
    print(f"🚀 Starting mock publisher to: {topic_path}")
    print("Press Ctrl+C to stop...\n")

    try:
        while True:
            review_msg = generate_review_pb()
            data_bytes = review_msg.SerializeToString()
            publish_future = publisher.publish(topic_path, data_bytes)
            publish_future.add_done_callback(get_callback(publish_future, review_msg.id))
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n🛑 Publisher stopped.")


if __name__ == "__main__":
    start_publisher()