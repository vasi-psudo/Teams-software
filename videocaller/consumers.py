import json
import uuid
from channels.generic.websocket import AsyncWebsocketConsumer


class SignalConsumer(AsyncWebsocketConsumer):
    rooms = {}

    async def connect(self):
        self.client_id = str(uuid.uuid4())
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        self.room_group_name = f'signal_{self.room_name}'

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        # Track this user in the room
        if self.room_group_name not in self.rooms:
            self.rooms[self.room_group_name] = set()
        self.rooms[self.room_group_name].add(self.client_id)

        # 1) Tell the new user their own ID
        await self.send(text_data=json.dumps({
            'type': 'init',
            'clientId': self.client_id
        }))

        # 2) Send list of already-connected users (excluding self)
        existing = [uid for uid in self.rooms[self.room_group_name] if uid != self.client_id]
        await self.send(text_data=json.dumps({
            'type': 'users-list',
            'users': existing
        }))

        # 3) Broadcast to others that a new user joined
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_joined',          # underscore → matches method name
                'clientId': self.client_id,
                'sender': self.client_id
            }
        )

    async def disconnect(self, close_code):
        # Remove from tracking
        if self.room_group_name in self.rooms:
            self.rooms[self.room_group_name].discard(self.client_id)
            if not self.rooms[self.room_group_name]:
                del self.rooms[self.room_group_name]

        # Notify others
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_left',            # underscore
                'clientId': self.client_id,
                'sender': self.client_id
            }
        )

        # Leave the group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        data['sender'] = self.client_id
        recipient_id = data.get('to', None)

        # Forward to the group – clients filter by recipient
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'signal_message',       # underscore
                'message': data,
                'recipient': recipient_id,
                'sender': self.client_id
            }
        )

    # ---------- Handlers for group_send ----------
    async def signal_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'signal',
            'sender': event['sender'],
            'recipient': event['recipient'],
            'message': event['message']
        }))

    async def user_joined(self, event):
        await self.send(text_data=json.dumps({
            'type': 'user-joined',
            'clientId': event['clientId'],
            'sender': event['clientId']
        }))

    async def user_left(self, event):
        await self.send(text_data=json.dumps({
            'type': 'user-left',
            'clientId': event['clientId'],
            'sender': event['clientId']
        }))


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.client_id = str(uuid.uuid4())
        self.room_name = self.scope['url_route']['kwargs']['room_name']
        self.room_group_name = f'chat_{self.room_name}'

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

        await self.send(text_data=json.dumps({
            'type': 'init',
            'clientId': self.client_id
        }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        username = self.scope['user'].username
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': text_data_json['message'],
                'username': username,
                'sender': self.client_id
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'sender': event['sender'],
            'username': event['username'],
            'message': event['message']
        }))