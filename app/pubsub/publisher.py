import os
import json
import logging
from typing import Optional

from google.cloud import pubsub_v1
from google.api_core.exceptions import AlreadyExists

from app.protos import review_pb2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Publisher:
    def __init__(
        self,
        project_id: Optional[str] = None,
        topic_id: str = "review_moderation",
        publisher_client: Optional[pubsub_v1.PublisherClient] = None,
    ) -> None:
        self.project_id = project_id or os.getenv("GOOGLE_CLOUD_PROJECT", "meic07t3")
        self.topic_id = topic_id
        self.publisher = publisher_client or pubsub_v1.PublisherClient()
        self.topic_path = self.publisher.topic_path(self.project_id, self.topic_id)

    def create_topic_if_needed(self) -> None:
        try:
            self.publisher.create_topic(request={"name": self.topic_path})
            logger.info("Topic created: %s", self.topic_path)
        except AlreadyExists:
            logger.info("Topic already exists: %s", self.topic_path)
        except Exception as e:
            logger.warning("Could not create topic: %s", e)

    def publish_review_delete(self, review_id: int, wait: bool = True, timeout: float = 10.0) -> Optional[str]:
        print("Publishing review delete message for review ID:", review_id)
        msg = review_pb2.Review()
        msg.id = review_id

        payload = msg.SerializeToString()
        attributes = {
            "content-type": "application/x-protobuf",
            "proto-full-name": msg.DESCRIPTOR.full_name,
        }
        try:
            self.create_topic_if_needed()
            future = self.publisher.publish(self.topic_path, payload, **attributes)
            logger.info("Published to %s: id=%s", self.topic_path, review_id )
            if wait:
                message_id = future.result(timeout=timeout)
                logger.info("Message published, id=%s", message_id)
                logger.info("✅ Published review ID %s (Msg ID: %s)", review_id, message_id)
                return message_id
            return None
        except Exception as e:
            logger.exception("Failed to publish review ID %s: %s", review_id, e)
            return None
