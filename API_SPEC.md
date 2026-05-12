# API Specification — Chat System

## POST /api/chat/

**Purpose:** Send a message and receive an AI response.
**Authentication:** Required (session cookie)

**Request body:**
{
    "message": string (required, non-empty),
    "conversation_id": integer (optional, null for new conversation)
}

**Success response (200):**
{
    "response": string,
    "conversation_id": integer,
    "is_new_conversation": boolean
}

**Error responses:**
- 401: Not authenticated
- 400: Empty message or invalid JSON
- 404: conversation_id provided but not found or not owned by user
- 405: Wrong HTTP method
- 500: Server error

---

## GET /api/conversations/

**Purpose:** List all conversations for the authenticated user.
**Authentication:** Required

**Success response (200):**
{
    "conversations": [
        {
            "id": integer,
            "title": string,
            "created_at": string (ISO 8601),
            "message_count": integer,
            "last_message_preview": string
        }
    ]
}

---

## GET /api/conversations/{id}/messages/

**Purpose:** Retrieve all messages in a specific conversation.
**Authentication:** Required (must own the conversation)

**Success response (200):**
{
    "conversation": {
        "id": integer,
        "title": string,
        "created_at": string
    },
    "messages": [
        {
            "role": "user" | "assistant",
            "content": string,
            "created_at": string,
            "chunks_retrieved": integer
        }
    ]
}

**Error responses:**
- 401: Not authenticated
- 404: Conversation not found or not owned by user