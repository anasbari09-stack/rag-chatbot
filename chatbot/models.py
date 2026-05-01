from django.db import models
from django.contrib.auth.models import User


class Conversation(models.Model):
    """
    Groups messages into a session.
    
    Why does this exist?
    Without it, you'd link Messages directly to Users.
    But one user will have many separate conversations over time.
    Without Conversation, you can't separate "Tuesday's chat about 
    admissions" from "Friday's chat about schedules."
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='conversations'
    )
    title = models.CharField(max_length=200, default="Nouvelle conversation")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} — {self.title}"


class Message(models.Model):
    """
    A single message in a conversation.
    Stores both user messages and bot responses.
    
    Why store bot responses?
    Because conversation history is what makes multi-turn
    conversation possible. Without storing what the bot said,
    it has no memory of the previous exchange.
    
    Why chunks_retrieved?
    Observability. After a week of usage, you can query:
    "How many messages had 0 chunks retrieved?"
    That tells you when your RAG system found nothing useful.
    """
    
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'Assistant'),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    chunks_retrieved = models.IntegerField(default=0)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.role}] {self.content[:60]}..."