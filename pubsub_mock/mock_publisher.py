import json
import os
import time
import random
from datetime import datetime
from google.cloud import pubsub_v1
from faker import Faker

# --- CONFIGURATION ---
# also need to set PUBSUB_EMULATOR_HOST in your env for local testing
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "meic07t3")
TOPIC_ID = os.getenv("PUBSUB_TOPIC_ID", "new-reviews")

# Initialize the Publisher and Faker
publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)

topic_name = 'projects/{project_id}/topics/{topic}'.format(
    project_id=os.getenv('GOOGLE_CLOUD_PROJECT'),
    topic=TOPIC_ID
)

try:
    publisher.create_topic(name=topic_name)
except Exception:
    pass  # Topic already exists

fake = Faker()


def get_callback(future, data):
    """Callback function to handle the result of the publish call."""

    def callback(future):
        try:
            # Get the message_id if publish was successful
            message_id = future.result()
            print(f"✅ Published review ID {data['id']} (Msg ID: {message_id})")
        except Exception as e:
            print(f"❌ Failed to publish review ID {data['id']}: {e}")

    return callback


def generate_review():
    """Creates a random review matching your specific schema."""
    return {
        "id": random.randint(10000, 99999),
        "product_id": random.randint(1, 100),
        "customer_id": random.randint(500, 5000),
        "customer_name": fake.name(),
        "customer_email": fake.email(),
        "rating": random.randint(1, 5),
        "comment": fake.text(max_nb_chars=80),
        "created": datetime.now().isoformat() + "Z"
    }


def start_publisher():
    print(f"🚀 Starting mock publisher to: {topic_path}")
    print("Press Ctrl+C to stop...\n")

    try:
        while True:
            # 1. Create the data
            review_data = generate_review()

            # 2. Convert to JSON bytes
            data_str = json.dumps(review_data)
            data_bytes = data_str.encode("utf-8")

            # 3. Publish asynchronously
            publish_future = publisher.publish(topic_path, data_bytes)

            # 4. Attach a callback to check if it worked
            publish_future.add_done_callback(get_callback(publish_future, review_data))

            # 5. Wait a bit before the next one
            time.sleep(5)

    except KeyboardInterrupt:
        print("\n🛑 Publisher stopped.")


if __name__ == "__main__":
    start_publisher()
