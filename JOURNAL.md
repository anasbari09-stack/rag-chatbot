### Django
- Comment fonctionne le routing (urls.py → views.py)?
When a user sends a request, Django uses urls.py to match the URL with a specific route.
 This route points to a view function in views.py. The view then processes the request, 
 applies the business logic, and returns a response to the user.

 - Ce que fait JsonResponse?
 JsonResponse is used in Django to send data back to the client in JSON format. 
 It converts Python data (like dictionaries or lists) into JSON and returns it as an HTTP response.

 - Pourquoi csrf_exempt est nécessaire pour les POST externes?
 jango use CRSF protection for secure POST request by requering CRSF Token. external ghalibane makista3mloch had tokens so jango rejects this request.
 we use csrf_exempt disables this check from specific views, allowing external POST request to work, but it should be use carefully because it reduces security

 ### OpenAI API
- Structure des messages (system / user / assistant)
In a chat system, messages are structured into roles. The system message defines the AI’s behavior and rules,
 the user message contains the user’s input, and the assistant message is the AI’s response.
 This structure helps maintain context and control how the AI behaves.

 - Ce que max_tokens contrôle?
 max_tokens controls the maximum length of the AI’s response by limiting how many tokens it can generate.

- Comment sécuriser la clé API avec .env ?
 To secure an API key, we store it in a .env file instead of hardcoding it in the code. 
 Then we load it using environment variables, and we add the .env file to .gitignore to prevent it from being pushed to GitHub.

 ### HTTP
- Différence entre GET et POST ?
GET is used to retrieve data from the server without modifying it,
 while POST is used to send data to the server to create or process something. 
 GET sends data through the URL, while POST sends data in the request body.

- Ce que les status codes signifient ?
Status codes are HTTP response codes that indicate the result of a request. 
Codes in the 2xx range mean success, 4xx indicate client errors like 404 (not found), 
and 5xx indicate server errors like 500 (internal server error).

### Ce qui m'a bloqué et comment j'ai résolu
I had an issue with Gemini models because many tutorials were outdated and suggested models that were not available to me. 
I solved it by checking the official API documentation and selecting a compatible model. 
I also adapted to changes in the library and understood the differences between Gemini and OpenAI APIs.

### Questions sans réponse encore?
I think i need more experience to unserstand more system design and have strong thinking