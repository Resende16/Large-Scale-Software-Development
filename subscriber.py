# python
import os
import json
import logging
from typing import Optional, Callable

from google.cloud import pubsub_v1
from google.api_core.exceptions import AlreadyExists
from concurrent.futures import TimeoutError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Subscriber:
    def __init__(
        self,
        project_id: str,
        topic_id: str,
        subscription_id: str,
        subscriber_client: Optional[pubsub_v1.SubscriberClient] = None,
    ) -> None:
        self.project_id = project_id
        self.topic_id = topic_id
        self.subscription_id = subscription_id
        self.subscriber = subscriber_client or pubsub_v1.SubscriberClient()
        self.topic_path = self.subscriber.topic_path(self.project_id, self.topic_id)
        self.subscription_path = self.subscriber.subscription_path(self.project_id, self.subscription_id)
        self._streaming_pull_future = None

    def create_subscription_if_needed(self) -> None:
        try:
            self.subscriber.create_subscription(
                request={"name": self.subscription_path, "topic": self.topic_path}
            )
            logger.info("Subscription created: %s", self.subscription_path)
        except AlreadyExists:
            logger.info("Subscription already exists: %s", self.subscription_path)
        except Exception as e:
            logger.warning("Could not create subscription: %s", e)

    def _callback(self, message: pubsub_v1.subscriber.message.Message) -> None:
        try:
            payload = message.data.decode("utf-8")
            data = json.loads(payload)
            logger.info("Message received: id=%s payload=%s", data.get("id"), payload)
            # process message...
        except Exception as e:
            logger.exception("Error processing message: %s", e)
        finally:
            message.ack()
            logger.info("Message acked")

    def start(self, callback: Optional[Callable] = None, blocking: bool = True, timeout: Optional[float] = None) -> None:
        callback = callback or self._callback
        self.create_subscription_if_needed()
        self._streaming_pull_future = self.subscriber.subscribe(self.subscription_path, callback=callback)
        logger.info("Subscriber listening on: %s", self.subscription_path)

        if blocking:
            try:
                self._streaming_pull_future.result(timeout=timeout)
            except TimeoutError:
                logger.info("Timeout reached (%s s). Canceling subscriber...", timeout)
                self._streaming_pull_future.cancel()
            except KeyboardInterrupt:
                logger.info("Interrupted by user")
                self._streaming_pull_future.cancel()
            finally:
                self.stop()

    def stop(self) -> None:
        if self._streaming_pull_future:
            logger.info("Canceling subscriber...")
            self._streaming_pull_future.cancel()
            self._streaming_pull_future = None
        self.subscriber.close()
        logger.info("Subscriber closed")

    def __enter__(self):
        self.start(blocking=False)
        return self

    def __exit__(self, exc_type, exc, tb):
        self.stop()
