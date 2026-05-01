from django.contrib import admin
from .models import Message, Conversation

class MessageInline(admin.TabularInline):
     """
    Show messages directly inside the Conversation admin page.
    This is called an inline — you see related records without
    navigating to a separate page.
    """
     
     model = Message
     extra = 0
     readonly_fields = ['created_at', 'chunks_retrieved']

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    #  this is the columns it will be show in the big table
     list_display = ['user', 'title', 'created_at', 'message_count']

    #  filters for filter data like if we want just messages of today
     list_filter = ['created_at', 'user']

     # search_fields: fine i-qelleb Django melli t-kteb chi haja f l-barre de recherche
     # user__username kat-3ni qelleb f smiya dyal l-user (hit user ForeignKey)
     search_fields = ['title', 'user__username']

    #  inlines let as to see or to add messages inside conversation liderna lfo9
     inlines = [MessageInline]

     
     def message_count(self, obj):
          return obj.messages.count() # it works with related name of conversation in class message because conv foreing key so has all messages in this conversation
         
     message_count.short_description = 'Messages'

     @admin.register(Message)
     class MessageAdmin(admin.ModelAdmin):
          # columns will be show in Message page
          list_display = ['conversation', 'role', 'content', 'created_at', 'chunks_retrieved']
          
          # filteres of messages like show just messages from ai assistant
          list_filter = ['role', 'created_at']
          
          # search in messages
          search_fields = ['content']

           # this function show just the first part of the msg because we don't want to be the the table very big 
          def content_preview(self, obj):
               return obj.content[:80] + "..." if obj.content > 80 else obj.content
          # the name of the column in the table 
          content_preview.short_description = 'Content'


    
