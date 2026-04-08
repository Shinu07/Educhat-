import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import conversation, Message
from django.contrib.auth import get_user_model

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']

        user = self.scope['user']
        if not user.is_authenticated:
            await self.close()
            return

        # Verify user belongs to this conversation
        convo_data = await self.get_conversation_data(self.conversation_id)
        if not convo_data:
            await self.close()
            return

        allowed = user.id in [convo_data['teacher_id'], convo_data['student_id']]
        if not allowed:
            await self.close()
            return

        # Room group name: subject_teacherID_studentID
        self.room_group_name = f"{convo_data['subject_name']}_{convo_data['teacher_id']}_{convo_data['student_id']}"

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        message_content = data.get('message', '').strip()
        sender = self.scope['user']

        if not sender.is_authenticated or not message_content:
            return

        # Check conversation is not blocked
        is_blocked = await self.conversation_is_blocked(self.conversation_id)
        if is_blocked:
            await self.send(text_data=json.dumps({'error': 'This conversation is blocked.'}))
            return

        msg = await self.save_message(sender, message_content)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': message_content,
                'sender': sender.username,
                'sender_id': sender.id,
                'message_id': msg.id,
                'timestamp': msg.timestamp.isoformat(),
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'message': event['message'],
            'sender': event['sender'],
            'sender_id': event['sender_id'],
            'message_id': event['message_id'],
            'timestamp': event['timestamp'],
        }))

    @database_sync_to_async
    def save_message(self, sender, content):
        convo = conversation.objects.get(id=self.conversation_id)
        return Message.objects.create(conversation=convo, sender=sender, content=content)

    @database_sync_to_async
    def get_conversation_data(self, conversation_id):
        try:
            convo = conversation.objects.select_related('Subject').get(id=conversation_id)
            return {
                'teacher_id': convo.teacher_id,
                'student_id': convo.student_id,
                'subject_name': convo.Subject.name.lower().replace(' ', '_') if convo.Subject else 'general',
            }
        except conversation.DoesNotExist:
            return None

    @database_sync_to_async
    def conversation_is_blocked(self, conversation_id):
        try:
            convo = conversation.objects.get(id=conversation_id)
            return convo.is_blocked_by_teacher
        except conversation.DoesNotExist:
            return True
