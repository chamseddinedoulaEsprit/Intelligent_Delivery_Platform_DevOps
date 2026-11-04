"""Read-only WebSocket push of pipeline and Agent states.

The browser no longer polls: the server sends a snapshot on connection, then pushes a new one only
when its version changes. Workers run in other processes and no Redis is available, so each
connection watches the database every 2 s server-side (cheap read, no tool call, no analysis).
Messages received from the browser are ignored: this channel can never trigger an action.
"""
import asyncio
import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

INTERVAL_S = 2.0
MAX_CONNECTION_S = 1800


class SnapshotConsumer(AsyncWebsocketConsumer):
    def snapshot(self, user, pk):   # pragma: no cover - implemented by subclasses
        raise NotImplementedError

    async def connect(self):
        user = self.scope.get('user')
        if user is None or not user.is_authenticated:
            await self.close(code=4401)
            return
        self.pk = self.scope['url_route']['kwargs'].get('pk')
        try:
            data = await database_sync_to_async(self.snapshot)(user, self.pk)
        except Exception:
            await self.close(code=4403)   # not found or not the owner: nothing disclosed
            return
        await self.accept()
        await self.push(data)
        self.task = asyncio.create_task(self.watch(user))

    async def disconnect(self, code):
        task = getattr(self, 'task', None)
        if task:
            task.cancel()

    async def receive(self, text_data=None, bytes_data=None):
        return   # read-only channel

    async def push(self, data):
        self.version = data.get('version')
        await self.send(text_data=json.dumps(data, ensure_ascii=False))

    async def watch(self, user):
        loop = asyncio.get_running_loop()
        end = loop.time() + MAX_CONNECTION_S
        try:
            while loop.time() < end:
                await asyncio.sleep(INTERVAL_S)
                data = await database_sync_to_async(self.snapshot)(user, self.pk)
                if data.get('version') != self.version:
                    await self.push(data)
            await self.close(code=4000)   # bounded connection; the page reconnects or falls back
        except asyncio.CancelledError:
            pass
        except Exception:
            await self.close(code=1011)


class PipelineConsumer(SnapshotConsumer):
    def snapshot(self, user, pk):
        from workflow.services.pipelines import owned_pipeline
        from delivery.ui import pipeline_snapshot
        return pipeline_snapshot(owned_pipeline(user, pk), user)


class UserConsumer(SnapshotConsumer):
    """Any page: tells the browser that something it may display has changed (hash only)."""
    def snapshot(self, user, pk):
        from delivery.ui import user_snapshot
        return user_snapshot(user)


class InvestigationConsumer(SnapshotConsumer):
    def snapshot(self, user, pk):
        from supervisor.services import owned
        from supervisor.orchestrator import results_arrived, work_available
        from delivery.ui import investigation_snapshot
        inv = owned(user, pk)
        return investigation_snapshot(inv, results_arrived(inv), work_available(inv))
