from django.contrib import admin
from .models import conversation, Message

admin.site.register(conversation)
admin.site.register(Message)
