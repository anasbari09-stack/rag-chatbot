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
Created services.py with get_or_create_conversation(),
get_conversation_history(), save_message().

### Reasoning
We verify user=user when fetching a conversation by ID to enforce authorization and protect user data.
This ensures that a user can only access conversations that belong to them and cannot access another user’s conversations by changing the ID in the request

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

## 12 — Why service functions instead of logic in views
Date: 13/05/2026

### Decision
Created services.py with get_or_create_conversation(),
get_conversation_history(), save_message().

### Reasoning
We moved logic into services.py to achieve Separation of Concerns. By isolating 'Business Logic' (how a message is saved) from 'Transport Logic' (how a JSON request is handled), the code becomes Reusable. We can now use these same functions for a Web App, a Mobile App, or a WhatsApp bot without rewriting the code. It also improves Testability, as we can verify our logic with Unit Tests without needing to simulate complex HTTP requests.

Why it checks authenticationThe system checks if a user is logged in (is_authenticated) to protect pages and ensure a smooth experience. It prevents logged-in users from seeing entry forms (like Login/Register) and stops strangers from reading private conversations.Decision matrixLogin Page: If already logged in $\rightarrow$ Go to Chat. Otherwise $\rightarrow$ Show Login Form.Register Page: If already logged in $\rightarrow$ Go to Chat. Otherwise $\rightarrow$ Show Register Form.Chat Page: If NOT logged in $\rightarrow$ Go to Login. Otherwise $\rightarrow$ Show Chat Room.ReasoningUser Convenience: If someone is already logged into the OMNIA Assistant, forcing them to look at a login or registration screen makes no sense. The code instantly fast-tracks them straight to their active dashboard.Security Gatekeeping: The chat page holds personal conversations and institutional RAG data. The code acts as a strict security guard; if the visitor lacks active credentials, it blocks access and redirects them to the entrance gate (/login/).

# Authentication Routing Decisions

## why we check authentication

We check if a user is logged in to keep private pages safe and make the website easy to use. It stops logged-in users from seeing login forms again, and it blocks strangers from reading private chat messages or accessing school data.

### decision logic

* **When a user asks for the Login Page (`/login/`):**
  * If they are already logged in $\rightarrow$ Send them directly to the chat page (`/chat/`).
  * If they are not logged in $\rightarrow$ Show them the login form.

* **When a user asks for the Register Page (`/register/`):**
  * If they are already logged in $\rightarrow$ Send them directly to the chat page (`/chat/`).
  * If they are not logged in $\rightarrow$ Show them the signup form.

* **When a user asks for the Chat Page (`/chat/`):**
  * If they are not logged in $\rightarrow$ Kick them out and send them to the login page (`/login/`).
  * If they are already logged in $\rightarrow$ Open the chat room safely.

### Reasoning

1. **Better User Flow:** If a student is already logged in, they should not waste time looking at login boxes. The code immediately fast-tracks them to the app.
2. **Strict Security:** The chat screen contains personal history and assistant tools. The code acts as a digital guard that blocks anyone who has not signed in first.

## Frontend Decisions
Date: 20/06/2026

### Decision
The frontend was built as a premium, responsive Django web interface for the OMNIA Assistant instead of a plain chatbot page.

### Reasoning
The project represents a school AI assistant, so the interface needs to feel trustworthy, modern, and institutional. The templates and CSS use the OMNIA logo, school-blue design tokens, dark/light theme support, glass-style surfaces, careful typography, and a clean technology identity. This makes the assistant feel like an official student-facing product, not a temporary demo.

The layout is responsive because students may use the assistant from laptops and phones. On desktop, the conversation sidebar stays visible and pushes the main chat area. On mobile, the sidebar becomes an overlay with a backdrop and toggle button so the chat remains usable on small screens.

Login and registration are separate pages because they are different user tasks. The login page focuses on returning users, while the registration page handles account creation, email, password confirmation, and client-side validation before calling the backend. Authenticated users are redirected away from login/register pages, and unauthenticated users are redirected away from the chat page.

The chat screen uses a sidebar conversation list because the backend supports multiple conversations per user. This gives users a clear way to start a new conversation, reopen older conversations, rename them, or delete them without losing the main chat context.

JavaScript is used for dynamic chat behavior because the chat experience must update without full page reloads. The frontend loads the user profile, conversation list, conversation messages, sends new messages, shows assistant replies, updates the active conversation, and handles logout through JSON API calls.

Frontend state is managed in one `state` object in `static/js/chat.js`. This keeps the current conversation, username, sending status, sidebar status, theme, and pending deletion in one place. That reduces fragile DOM-based state and helps prevent duplicate sends with `isSending`.

The frontend respects the session-based security model by using `credentials: 'same-origin'` for API requests and by never reading the session cookie directly. `SESSION_COOKIE_HTTPONLY = True` keeps the session cookie unavailable to JavaScript. Django CSRF middleware is enabled globally, but the current JSON mutation endpoints are explicitly marked `csrf_exempt`; if those exemptions are removed later, CSRF token handling should be added once in the shared `apiCall()` wrapper.

The user experience includes loading and recovery states. Conversation and message loads show skeleton placeholders, empty conversation lists show an empty state, outgoing messages show a typing indicator, failed requests show visible error messages, and the input/send button are disabled while a message is being sent.

The frontend avoids exposing sensitive data. It only displays limited profile information such as username and initials, escapes conversation titles and message content before injecting them into HTML, redirects on 401 responses, and depends on backend ownership checks so users cannot read conversations that do not belong to them.

