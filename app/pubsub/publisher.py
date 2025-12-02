import os
import json
import logging
from typing import Optional

from google.cloud import pubsub_v1
from google.api_core.exceptions import AlreadyExists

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

    def publish_review_delete(self, review_id: str, status: str, wait: bool = True, timeout: float = 10.0) -> Optional[str]:
        # TODO: adjust payload to include status if needed
        payload = json.dumps({"id": review_id}).encode("utf-8")
        try:
            self.create_topic_if_needed()
            future = self.publisher.publish(self.topic_path, payload)
            logger.info("Published to %s: id=%s status=%s", self.topic_path, review_id, status)
            if wait:
                message_id = future.result(timeout=timeout)
                logger.info("Message published, id=%s", message_id)
                return message_id
            return None
        except Exception as e:
            logger.exception("Error publishing message: %s", e)
            return None
