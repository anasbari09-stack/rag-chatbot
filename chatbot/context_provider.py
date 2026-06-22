# chatbot/context_provider.py

STATIC_SCHOOL_CONTEXT = """
HORAIRES
L'école OMNIA est ouverte du lundi au vendredi de 8h00 à 18h00.
Le samedi de 8h00 à 12h00. Fermée le dimanche et jours fériés.

ADMISSIONS
Dossiers acceptés du 1er mars au 30 juin.
Documents requis: acte de naissance, photos, relevé de notes, certificat médical.
Contact admissions: admissions@omnia.ma

CONTACTS
Secrétariat: secretariat@omnia.ma — 0522-000-001
Direction: direction@omnia.ma — 0522-000-002

RÈGLEMENT
Absences justifiées dans les 48h. Trois absences = avertissement écrit.
Téléphone interdit en classe.

SCOLARITÉ
Frais payables en 3 tranches: septembre, janvier, avril.
Bourses disponibles sur dossier avant le 15 septembre.

FILIÈRES
Développement logiciel, Big Data, Intelligence Artificielle.
Programme sur 2 ans au Maroc + 3ème année optionnelle en Chine.
"""


def get_context(user_message: str = "", conversation_history: list = None) -> tuple[str, int]:
    """
    Returns (context_string, chunks_count).
    
    Phase 1: returns static hardcoded context, chunks_count=0
    Phase 2: replace body with ChromaDB retrieval, same interface
    
    The calling code (views.py) never changes.
    Only this function changes when you add RAG.
    """
    # TODO Phase 2: replace with:
    # from .rag.retriever import retrieve_with_context, format_context
    # chunks = retrieve_with_context(user_message, conversation_history)
    # return format_context(chunks), len(chunks)
    
    return STATIC_SCHOOL_CONTEXT, 0
