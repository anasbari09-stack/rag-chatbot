# Test Results — Authentication

## Test 1 — Register a new user
- Expected: 201 with user_id and username
- Got: 201 with user_id and username
- Status: PASS

## Test 2 — Register same username again 
- Expected : 409 with "Ce usename est déjà utilisé
- Got: 409 with "Ce username est déjà utilisé"
- status: PASS

## Test 3 — Register with weak password (length)
- Expected: 400 with password length error
- Got: 400 with "Password trop court (min 8 caracteres)"
- status: PASS

## Test 4 — Register with weak password (uppercase)
- Expected: 400 with password uppercase error
- Got: 400 with "Le mot de passe doit contenir au moins une lettre majuscule"
- status: PASS

## Test 5 — Register with weak password (numbers)
- Expected: 400 with password numbers error
- Got: 400 with "Le mot de passe doit contenir au moins un chiffre"
- status: PASS

## Test 6 — Register with weak password (symbols)
- Expected: 400 with password symbols error
- Got: 400 with "Le mot de passe doit contenir au moins un caractere special"
- status: PASS

## Test 8 — Login with correct credentials
- Expected: 200 with username and user_id
- Got: 200 with username and user_id with ""Conexion reussie""
- status: PASS

## Test 9 — Access profile with session (authenticated)
- Expected: 200 with username, user_id, email, date_joined, conversation_count
- Got: 200 with username, user_id, email, date_joined, conversation_count
- status: PASS

## Test 10 — Access profile without session (unauthenticated)
- Expected: 401 Non authentifié
- Got: 401 with "Non authentifié"
- status: PASS

## Test 11 — Login with wrong password
- Expected: 401 Identifiants incorrects
- Got: 401 with "Identifiants incorrects"
- status: PASS

## Test 12 — Login with non-existent username
- Expected: 401 Identifiants incorrects
- Got: 401 with "Identifiants incorrects"
- status: PASS

## Test 13 — Logout
- Expected: 200 Déconnexion réussie
- Got: 200 with "Déconection réussie"
- status: PASS

## Test 14 — Profile after logout
- Expected: 401 — session deleted, cookie now stale
- Got: 401 with "Non authentifié"
- status: PASS

## Test 14 — chat Without session cookie(unauthenticated)
Body: {"message": "test"}
Expected: 401 Non authentifié
Got: 401 with "Non authentifié"

## Test 14 — chat With session cookie(authenticated)
Body: {"message": "test"}
Expected: 200 response from API
Got: 200 with response from API


# Test Results — the complete conversation flow

## Test 1 — Start a new conversation
body: {"message": "Quels sont les horaires de l'école?"}
Expected: Note the conversation_id returned ,is_new_conversation should be true
Got:{"response": "Je suis désolé, mais je n'ai pas encore d'informations spécifiques sur les horaires de l'école.", "conversation_id": 9, "is_new_conversation": true}

## Test 2 — Continue the same conversation
body: {
    "message": "Et le samedi?",
    "conversation_id": [id from Test 1]
}
Expected: Response should reference Saturday specifically, is_new_conversation should be false, The AI has context from the previous message
Got: {"response": "Je suis d\u00e9sol\u00e9, mais je n'ai toujours pas d'informations sp\u00e9cifiques sur les horaires de l'\u00e9cole, y compris pour le samedi.", "conversation_id": 9, "is_new_conversation": false}

## Test 3 — Start a second conversation
body: {"message": "Comment contacter le secrétariat?"}
Expected: Different conversation_id than Test 1
Got:{"response": "Je suis desole, mais je n'ai pas encore d'informations specifiques sur les coordonnees du secretariat d'OMNIA School of Business and Technology.", "conversation_id": 11, "is_new_conversation": true}

## Test 4 — List conversations
body: {"message": "Comment contacter le secrétariat?"}
Expected: Should show conversations, Titles should reflect first messages, message_count should be accurate
Got: {"conversations": [{"id": 11, "title": "Comment contacter le secr\u00e9tariat?", "created_at": "2026-05-12T08:43:02.611815+00:00", "message_count": 2, "last_message_preview": "Je suis d\u00e9sol\u00e9, mais je n'ai pas encore d'informations sp\u00e9cifiques sur les coord...", "last_message_role": "assistant"}, {"id": 10, "title": "Comment contacter le secr\u00e9tariat?", "created_at": "2026-05-12T08:42:38.200327+00:00", "message_count": 1, "last_message_preview": "Comment contacter le secr\u00e9tariat?", "last_message_role": "user"}, {"id": 9, "title": "Quels sont les horaires de l'\u00e9cole?", "created_at": "2026-05-12T08:15:39.613586+00:00", "message_count": 7, "last_message_preview": "Je suis d\u00e9sol\u00e9, mais je n'ai toujours pas d'informations sp\u00e9cifiques sur les hor...", "last_message_role": "assistant"}, {"id": 8, "title": "Quels sont les horaires de l'\u00e9cole?", "created_at": "2026-05-12T08:02:46.003068+00:00", "message_count": 2, "last_message_preview": "Je suis d\u00e9sol\u00e9, mais je n'ai pas encore d'informations sp\u00e9cifiques sur les horai...", "last_message_role": "assistant"}, {"id": 7, "title": "Quels sont les horaires de l'\u00e9cole?", "created_at": "2026-05-12T08:02:20.682236+00:00", "message_count": 1, "last_message_preview": "Quels sont les horaires de l'\u00e9cole?", "last_message_role": "user"}, {"id": 6, "title": "Quels sont les horaires de l'\u00e9cole?", "created_at": "2026-05-12T07:36:37.047960+00:00", "message_count": 2, "last_message_preview": "Je suis d\u00e9sol\u00e9, mais je n'ai pas encore d'informations sp\u00e9cifiques sur les horai...", "last_message_role": "assistant"}, {"id": 5, "title": "Quels sont les horaires de l'\u00e9cole?", "created_at": "2026-05-12T07:35:24.003662+00:00", "message_count": 1, "last_message_preview": "Quels sont les horaires de l'\u00e9cole?", "last_message_role": "user"}]}

## Test 5 — Get conversation history:
Expected: Should show 4 messages (2 user + 2 bot), In chronological order, chunks_retrieved should be 0 (RAG not integrated yet)
Got: 4 messages (2 user + 2 bot), In chronological order, chunks_retrieved should be 0

## Test 6 — Try to access another user's conversation
Expected: Should return 404 — not the current user's conversation
Got: return 404 with "Conversation non trouvée"

## Test 7 — Chat without authentication:
body: {"message": "test"}
Expected: Should return 401
Got: return 401 with ""Non authentifie""


