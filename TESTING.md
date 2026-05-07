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
