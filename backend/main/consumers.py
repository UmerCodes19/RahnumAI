from urllib.parse import parse_qs

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken

from .models import ChatRoom, ChatMessage, ChatMembership
from .serializers import ChatMessageSerializer

User = get_user_model()


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs'].get('room_id')
        token = self._extract_token()
        if not token:
            await self.close(code=4001)
            return

        self.user = await self._authenticate(token)
        if not self.user:
            await self.close(code=4003)
            return

        is_member = await self._user_in_room()
        if not is_member:
            await self.close(code=4003)
            return

        self.group_name = f'chat_{self.room_id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if not content:
            return
        action = content.get('action') or content.get('type')
        if action != 'message':
            return
        message_text = (content.get('message') or '').strip()
        if not message_text:
            return
        serialized = await self._persist_message(message_text)
        if not serialized:
            return
        await self.channel_layer.group_send(
            self.group_name,
            {
                'type': 'dispatch.message',
                'message': serialized,
            }
        )

    async def dispatch_message(self, event):
        await self.send_json({'event': 'message', 'message': event.get('message')})

    def _extract_token(self):
        query_string = self.scope.get('query_string', b'').decode('utf-8')
        params = parse_qs(query_string)
        tokens = params.get('token') or params.get('access')
        return tokens[0] if tokens else None

    @sync_to_async
    def _authenticate(self, token):
        try:
            access = AccessToken(token)
            user_id = access['user_id']
            return User.objects.get(pk=user_id)
        except Exception:
            return None

    @database_sync_to_async
    def _user_in_room(self):
        try:
            room = ChatRoom.objects.select_related('course').get(pk=self.room_id)
        except ChatRoom.DoesNotExist:
            return False
        if room.participants.filter(pk=self.user.pk).exists():
            return True
        if room.is_global:
            ChatMembership.objects.get_or_create(room=room, user=self.user)
            return True
        if room.course and self._user_can_join_course(room.course):
            ChatMembership.objects.get_or_create(room=room, user=self.user)
            return True
        return False

    @database_sync_to_async
    def _persist_message(self, text):
        try:
            room = ChatRoom.objects.get(pk=self.room_id)
        except ChatRoom.DoesNotExist:
            return None
        message = ChatMessage.objects.create(room=room, sender=self.user, content=text)
        return ChatMessageSerializer(message).data

    def _user_can_join_course(self, course):
        if not course:
            return False
        if course.students.filter(pk=self.user.pk).exists():
            return True
        if course.teacher_id == self.user.id or course.created_by_id == self.user.id:
            return True
        return self.user.is_staff or self.user.is_superuser
