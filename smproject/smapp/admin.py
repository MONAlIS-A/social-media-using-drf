from django.contrib import admin
from .models import *

# Register your models here.
admin.site.register(Profile)
admin.site.register(Post)
admin.site.register(PostMedia)
admin.site.register(Hashtag)
admin.site.register(Comment)
admin.site.register(CommentLike)
admin.site.register(PostReaction)
admin.site.register(Follow)
admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(Notification)
admin.site.register(Story)
admin.site.register(StoryView)
admin.site.register(SavedPost)
admin.site.register(Report)
