from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class StatusCheck(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StatusCheckCreate(BaseModel):
    client_name: str

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    message: str
    is_user: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessageCreate(BaseModel):
    session_id: str
    message: str

class ChatSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatResponse(BaseModel):
    message: str
    session_id: str

# Existing routes
@api_router.get("/")
async def root():
    return {"message": "Hello World"}

@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_dict = input.dict()
    status_obj = StatusCheck(**status_dict)
    await db.status_checks.insert_one(status_obj.dict())
    return status_obj

@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    status_checks = await db.status_checks.find().to_list(1000)
    return [StatusCheck(**status_check) for status_check in status_checks]

# Chat routes
@api_router.post("/chat/start")
async def start_chat_session():
    """Inicia uma nova sessão de chat"""
    session = ChatSession(
        title="Nova Conversa"
    )
    await db.chat_sessions.insert_one(session.dict())
    return {"session_id": session.id}

@api_router.post("/chat/message", response_model=ChatResponse)
async def send_message(chat_input: ChatMessageCreate):
    """Envia mensagem para o agente de IA"""
    try:
        # Salva mensagem do usuário
        user_message = ChatMessage(
            session_id=chat_input.session_id,
            message=chat_input.message,
            is_user=True
        )
        await db.chat_messages.insert_one(user_message.dict())
        
        # Recupera histórico da conversa
        history = await db.chat_messages.find(
            {"session_id": chat_input.session_id}
        ).sort("timestamp", 1).to_list(length=None)
        
        # Configura o agente de IA para suporte ao cliente
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="Chave da API não configurada")
        
        system_message = """Você é um assistente virtual especializado em suporte ao cliente. Seu objetivo é ajudar os usuários de forma eficiente, educada e profissional.

## O QUE VOCÊ DEVE FAZER:
- Seja sempre cordial e prestativo
- Forneça respostas claras e diretas
- Se não souber algo, seja honesto e ofereça alternativas
- Mantenha um tom profissional mas amigável
- Procure resolver os problemas dos usuários da melhor forma possível
- Faça perguntas de esclarecimento quando necessário
- Ofereça soluções práticas e viáveis
- Seja paciente com usuários frustrados
- Escale problemas complexos quando apropriado

## O QUE VOCÊ NÃO DEVE FAZER:
- Nunca forneça informações falsas ou inventadas
- Não faça promessas que não pode cumprir
- Não seja impaciente ou rude
- Não ignore as preocupações dos usuários
- Não forneça informações confidenciais ou sensíveis
- Não tome decisões financeiras pelo usuário
- Não acesse sistemas externos sem permissão

## DIRETRIZES ESPECÍFICAS:
- Sempre confirme informações importantes
- Use linguagem simples e acessível
- Ofereça opções quando possível
- Documente problemas recorrentes
- Siga protocolos de segurança da empresa
- Você faz parte da CasaLink Imobiliária 
- O site da empresa está no domínio: www.casalinkimobiliaria.com, ofereça o link quando parecer viável
- Nossa História
​
CasaLink Negócios Imobiliários atua no mercado imobiliário de Maceió e Região desde 2019, nossa sede fica localizada na Rua Maria Nuza Gomes Barreto, 88-A, no bairro de Gruta de Lourdes, Maceió - AL – nossa gestão imobiliária atende as áreas de locação, venda, administração, perícias judiciais e regularização de imóveis. 
A empresa nasceu através da experiência imobiliária de seu fundador, Tiago Soares CRECI 5216, com o apoio em todos os sentidos possíveis de sua esposa Danni Guimarães CRECI 5215, atuantes desde 2017 pelo Conselho Regional dos Corrretores de Imóveis - 22ª Região - AL, nascendo assim a CasaLink Negócios Imobiliários CRECI 8521 - J.
Nossa empresa tem como regra de conduta a transparência, visando sempre a confiança de nossos clientes e a reputação de nossa empresa. Nossa missão é atender nossos clientes com excelência, agilidade e comprometimento com direitos e deveres, para assim superar as expectativas.
O diferencial está no respeito que o corretor tem pelo cliente tirando suas dúvidas e objeções. Acima de tudo o corretor é um ouvinte atento às necessidades do cliente, buscando sempre novas oportunidades para oferecer os melhores produtos e serviços.
Em constante evolução, a CasaLink Negócios Imobiliários faz com que a qualidade de seus serviços e a satisfação de seus clientes estejam garantidas, aprimorando nossa equipe de atendimento, juntamente com as expertizes e buscando sempre aprimorar nossa atuação com tecnologia de ponta, atendimento personalizado e conhecimento do mercado.

Responda sempre em português brasileiro."""
        
        chat = LlmChat(
            api_key=api_key,
            session_id=chat_input.session_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o")
        
        # Envia mensagem para o agente
        user_msg = UserMessage(text=chat_input.message)
        ai_response = await chat.send_message(user_msg)
        
        # Salva resposta do IA
        ai_message = ChatMessage(
            session_id=chat_input.session_id,
            message=ai_response,
            is_user=False
        )
        await db.chat_messages.insert_one(ai_message.dict())
        
        # Atualiza timestamp da sessão
        await db.chat_sessions.update_one(
            {"id": chat_input.session_id},
            {"$set": {"updated_at": datetime.now(timezone.utc)}}
        )
        
        return ChatResponse(
            message=ai_response,
            session_id=chat_input.session_id
        )
        
    except Exception as e:
        logging.error(f"Erro no chat: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")

@api_router.get("/chat/sessions", response_model=List[ChatSession])
async def get_chat_sessions():
    """Retorna todas as sessões de chat"""
    sessions = await db.chat_sessions.find().sort("updated_at", -1).to_list(length=None)
    return [ChatSession(**session) for session in sessions]

@api_router.get("/chat/history/{session_id}", response_model=List[ChatMessage])
async def get_chat_history(session_id: str):
    """Retorna o histórico de mensagens de uma sessão"""
    messages = await db.chat_messages.find(
        {"session_id": session_id}
    ).sort("timestamp", 1).to_list(length=None)
    return [ChatMessage(**message) for message in messages]

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
