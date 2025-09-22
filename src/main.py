from agno.agent import Agent
from agno.models.google import Gemini
from agno.knowledge import Knowledge
from agno.vectordb.pgvector import PgVector, SearchType

db_url = "postgresql+psycopg://ai:ai@localhost:5532/ai"
knowledge_base = Knowledge(
    name="cdc",
    vector_db=PgVector(table_name="cdc", db_url=db_url, search_type=SearchType.hybrid),
)
# Add PDF content to knowledge base: Comment out after first run
knowledge_base.add_content(
    name="Código de Defesa do Consumidor",
    url="https://www.gov.br/mj/pt-br/assuntos/seus-direitos/consumidor/Anexos/cdc-portugues-2013.pdf",
    upsert=True
)

agent = Agent(
    model=Gemini(id="gemini-2.5-flash"),
    knowledge=knowledge_base,
    # Add a tool to search the knowledge base which enables agentic RAG.
    search_knowledge=True,
    # Add a tool to read chat history.
    read_chat_history=True,
    markdown=True,
)
agent.print_response("Quais são meus direitos como consumidor?", stream=True)