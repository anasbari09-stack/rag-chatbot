# Engineering Decisions

## 1 — Why Conversation is a separate model
Date: 01/05/2026

### Decision
Created a separate Conversation model instead of linking Messages directly to Users.

### Reasoning
A user will have multiple separate chat sessions over time. Without Conversation, all messages from a user are in one undifferentiated pile. There's no way to group "the admissions questions from Tuesday" separately from "the schedule questions from Friday."

### Alternatives considered
Linking Message directly to User with a timestamp-based grouping. Rejected 
because grouping by timestamp is fragile — what if a user pauses mid-conversation?

## 2 — Why CASCADE on delete
Date: 01/05/2026

### Decision
Used on_delete=CASCADE for Message → Conversation and Conversation → User.

### Reasoning
We use on_delete=CASCADE to keep the database clean and consistent.
When a User is deleted, all their Conversations are deleted.
When a Conversation is deleted, all related Messages are deleted.

This prevents orphan data (data without a parent), which is useless and wastes storage.

CASCADE also simplifies the system because related data is removed automatically.

## 3 — Why store chunks_retrieved in Message
Date: 01/05/2026

### Decision
We store chunks_retrieved to monitor and debug the RAG system.

It helps us understand whether the AI answer is based on retrieved data.

If chunks_retrieved = 0, the problem is in retrieval.
If chunks_retrieved > 0, the problem is in generation.

This improves observability, evaluation, and future optimization of the system.

## 4. Searching Across Models
Date: 03/05/2026

**Decision:** Used `user__username` in `ConversationAdmin` search fields.

**Reasoning:** Since `Conversation` links to `User` via a Foreign Key, the double underscore syntax is required to perform a SQL JOIN, allowing admins to search conversations by the owner's username instead of just their ID.

## 004 — Why vague error messages on login failure
Date: 07/05/2026

### Decision
Return "Identifiants incorrects" for both wrong username 
and wrong password. Never specify which one failed.

### Reasoning
This helps secure user accounts. 
Attackers cannot know if the username or password is wrong.

## 005 — Why logout is POST not GET
Date: 07/05/2026

### Decision
Logout should use POST because it changes the user session on the server. 
When the user logs out, the system removes the session information from the database.

## 006 — Why SESSION_COOKIE_HTTPONLY = True
Date: 07/05/2026

### Decision
SESSION_COOKIE_HTTPONLY = True tells the browser not to allow JavaScript access to the cookie. 
This helps prevent XSS attacks from stealing the session cookie.

## 007 — Why you verify user=user when fetching by ID (security)
Date: 09/05/2026

### Decision
We verify user=user to enforce Strict Authorization. While Authentication proves who you are, Authorization proves what you own. Without this check, the system would be vulnerable to an IDOR (Insecure Direct Object Reference) attack, where a user could simply change the ID number in a request to 'spy' on someone else's chat history.

## Memory & Context Management
### Decision: Limit Conversation History to 20 Messages
Date: 09/05/2026

- **Why:** To balance between providing enough context for the RAG system and managing API costs.
- **Technical Reasoning:** 
  1. **Cost Control:** Reduces token usage per request.
  2. **Performance:** Decreases latency for faster AI responses.
  3. **Model Focus:** Prevents the "lost in the middle" effect where the LLM loses accuracy with massive contexts.

### Decision: Return HTTP 503 for External API Failures
Date: 11/05/2026
- **Action:** Wrapped the Gemini `generate_content` call in a try-except block that returns a 503 status code on failure.
- **Why:** To distinguish between internal application bugs (500) and external dependency outages (503).
- **Technical Reasoning:** 
  - Prevents "false alarms" in error monitoring.
  - Correctly signals to clients/load-balancers that the error is transient and external, rather than a permanent code failure.

### Decision: Include last_message_role in Conversation List API
Date: 11/05/2026
- **Problem:** The Frontend cannot distinguish between a pending AI response and a completed interaction without fetching the entire message history.
- **Solution:** Added `last_message_role` to the list endpoint.
- **Impact:** 
    1. **UI Clarity:** Enables "You: [text]" vs "Bot: [text]" previews.
    2. **UX Control:** Allows the frontend to disable input fields while the assistant role is active/processing.
    3. **Efficiency:** Reduces API calls by providing state metadata directly in the list view.

### Decision: Typed Path Converters in Routing
Date: 11/05/2026
- **Pattern:** Using `<int:conversation_id>` instead of generic `<conversation_id>`.
- **Why:** To implement 'Input Validation at the Edge.'
- **Technical Reasoning:** 
- Stops the system from wasting time on wrong or broken IDs that aren't numbers.
- Does the messy work for you by turning text into numbers automatically, so your code stays clean.
- Makes your app safer by blocking hackers from trying to put bad code into your links.

### Decision: Status Code Policy (404 vs 403)
Date: 11/05/2026
- **Policy for Student API:** Return 404 for unauthorized resource access.
- **Why:** To prevent Resource Enumeration and protect student privacy (Cloaking).
- **Policy for Staff/Admin API (Future):** Return 403 for unauthorized access.
- **Why:** To provide clear feedback on permission levels and reduce "Broken Link" support tickets from internal staff.

## 011 — Why call Gemini before saving to database
Date: today

### Decision
Changed order: call Gemini first, then save both messages 
atomically with transaction.atomic().

### Problem this solves
Previous design saved user message before Gemini call.
When Gemini failed, orphaned user messages accumulated
with no corresponding bot response, corrupting conversation history.

### Why transaction.atomic() over delete-on-error
Deleting on error is manual cleanup that can itself fail.
transaction.atomic() guarantees atomicity at the database level —
both saves succeed or both are rolled back automatically.