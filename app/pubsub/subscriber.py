# python
import base64
import datetime
import os
import json
import logging
from typing import Optional, Callable

from google.cloud import pubsub_v1
from google.cloud import secretmanager
from google.oauth2 import service_account
from google.api_core.exceptions import AlreadyExists
from concurrent.futures import TimeoutError
from google.auth import jwt
from google.protobuf import timestamp_pb2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Subscriber:
    def __init__(
            self,
            project_id: str,
            topic_id: str,
            subscription_id: str,
            credentials: Optional[jwt.Credentials] = None,
            subscriber_client: Optional[pubsub_v1.SubscriberClient] = None,
    ) -> None:
        self.project_id = project_id
        self.topic_id = topic_id
        self.subscription_id = subscription_id
        sm_client = secretmanager.SecretManagerServiceClient()
        name = f"projects/{project_id}/secrets/ds-2526-mips-credentials/versions/latest"
        response = sm_client.access_secret_version(name=name)
        service_account_info = json.loads(base64.decodebytes(response.payload.data))
        self.credentials = credentials or jwt.Credentials.from_service_account_info(
            service_account_info, audience="https://pubsub.googleapis.com/google.pubsub.v1.Subscriber"
        )
        print("Credentials obtained, initializing subscriber client...")
        self.subscriber = subscriber_client or pubsub_v1.SubscriberClient(credentials=self.credentials)
        print("Subscriber client initialized.")
        account_info_project_id = service_account_info["project_id"]
        print("Account info project ID:", account_info_project_id)
        self.topic_path = self.subscriber.topic_path(account_info_project_id, self.topic_id)
        self.subscription_path = self.subscriber.subscription_path(account_info_project_id,
                                                                   self.subscription_id)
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

    # Reset subscription to 24 hours ago (for reprocessing messages)
    # just for testing purposes, not to use in "final" production
    def reset(self) -> None:
        sub_path = self.subscriber.subscription_path("ds-2526-mips", self.subscription_id)
        ts = timestamp_pb2.Timestamp()
        dt = datetime.datetime.utcnow() - datetime.timedelta(hours=48)
        ts.FromDatetime(dt)
        seek_request_dict = {
            "subscription": sub_path,
            "time": ts
        }
        request = pubsub_v1.types.SeekRequest(seek_request_dict)
        print("Seeking to time:", dt.isoformat())
        self.subscriber.seek(request=request)
        print("Subscription reset to 48 hours ago.")

    def start(self, callback: Optional[Callable] = None, blocking: bool = True,
              timeout: Optional[float] = None) -> None:
        callback = callback or self._callback
        # self.create_subscription_if_needed()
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
