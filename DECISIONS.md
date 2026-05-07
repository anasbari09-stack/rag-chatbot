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
