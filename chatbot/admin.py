from django.contrib import admin
from .models import Message, Conversation
from django.contrib.auth.models import User    #import user table already complete from django
from django.contrib.auth.admin import UserAdmin #  By importing 'UserAdmin', we ensure we don't re-invent the wheel. We take 90% of what's already built and only change the 10% we need. This is "Open-Closed Principle" in practice.

class CustomerAdmin(UserAdmin):
    # 3. INTERFACE DESIGN: "Column Prioritization"
    # System Design: We define the 'list_display' to control what the admin sees
    # at a glance. Adding 'conversation_count' here avoids the "N+1 problem" 
    # of clicking into every user to see their activity. 
     list_display = ['username', 'email', 'date_joined', 'is_active', 'conversation_count']

     # 4. COMPUTATIONAL LAYER: "Calculated Fields"
    # Engineering Thinking: This is a "Calculated Field." Instead of storing 
    # the count in the database (which can get out of sync), we calculate it 
    # on the fly. 
    # NOTE: In a high-traffic system, we would optimize this with 'annotate()' 
    # to avoid multiple database hits.
     def conversation_count(self, obj):
          # 'obj' here is the User that they are currently working on
          return obj.conversations.count()
     
     # 5. UI/UX CONTRACT: "Human-Readable Labels"
     # Engineering Thinking: Code-speak ('conversation_count') is for devs. 
     # 'Conversations' is for human admins. This separation makes the 
     # tool accessible to non-technical staff.
     conversation_count.short_description = 'Conversations'

# System Design: Django comes with 'User' pre-registered. 
# To change how it looks, we must "Unregister" the original and 
# "Register" our custom version. This is the "Hook Pattern" – 
# intercepting a standard flow to inject custom behavior.
admin.site.unregister(User)
admin.site.register(User, CustomerAdmin)
    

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


    
