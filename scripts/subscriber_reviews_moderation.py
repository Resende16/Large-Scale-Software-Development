import os
import json
import time
import signal
from app.pubsub.subscriber import Subscriber

VERSION = "0.1"
running = True

def sub_callback(message):
    # try parse protobuff msg. if fails, do json
    try:
        from app.protos import review_pb2
        review_msg = review_pb2.Review()
        review_msg.ParseFromString(message.data)
        print(f"📥 Protobuf Message received - review_id={review_msg.id} rating={review_msg.rating} comment={review_msg.comment}")
    except Exception as e:
        print("Protobuf parsing failed, trying JSON:", e)
        try:
            payload = message.data.decode("utf-8")
            data = json.loads(payload)
            print(f"📥 JSON Message received - review_id={data.get('id')} payload={payload}")
        except Exception as e_json:
            print("Error processing JSON message:", e_json)
    finally:
        try:
            message.ack()
            print("Message acknowledged")
        except Exception as e_ack:
            print("Error acknowledging message:", e_ack)


def _handle_signal(sig, frame):
    global running
    print("Shutdown signal received, stopping subscriber...")
    running = False

def main():
    global running
    PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "meic07t3")
    TOPIC_ID = os.getenv("PUBSUB_TOPIC_ID", "review_moderation_topic")
    SUBSCRIPTION_ID = os.getenv("PUBSUB_SUBSCRIPTION_ID", "review-moderation-sub")

    print(f"Subscriber version {VERSION} - starting for topic '{TOPIC_ID}' (project: {PROJECT_ID})")

    subscriber = Subscriber(PROJECT_ID, TOPIC_ID, SUBSCRIPTION_ID)
    subscriber.start(callback=sub_callback, blocking=False)

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    try:
        while running:
            time.sleep(1)
    finally:
        print("Stopping subscriber...")
        try:
            subscriber.stop()
        except Exception as e:
            print("Error stopping subscriber:", e)
        print("Subscriber stopped")

if __name__ == "__main__":
    main()