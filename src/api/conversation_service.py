from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import sqlite3
import logging
import uuid
from pathlib import Path

from src.api.conversational_models import (
    MessageRequest, MessageResponse, ConversationStatus, 
    SessionInfo, ConversationHistory
)
from src.core.settings import settings

logger = logging.getLogger(__name__)

class ConversationService:
    """Serviço para gerenciar conversas e sessões"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.case_db_path
        self._init_db()
    
    def _init_db(self):
        """Inicializa banco de dados para conversas"""
        try:
            # Cria diretório se não existir
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Tabela de sessões
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    status TEXT,
                    case_data TEXT,
                    created_at TEXT,
                    last_activity TEXT,
                    message_count INTEGER DEFAULT 0
                )
            """)
            
            # Tabela de mensagens
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    role TEXT,
                    content TEXT,
                    timestamp TEXT,
                    metadata TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions (session_id)
                )
            """)
            
            # Tabela de tokens de acesso
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS access_tokens (
                    token TEXT PRIMARY KEY,
                    user_id TEXT,
                    created_at TEXT,
                    expires_at TEXT,
                    is_active BOOLEAN
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info(f"Banco de dados de conversas inicializado em {self.db_path}")
            
        except Exception as e:
            logger.error(f"Erro ao inicializar o banco de dados de conversas: {e}")
            raise
    
    def create_session(self, user_id: str = None) -> str:
        """Cria uma nova sessão de conversa"""
        try:
            session_id = f"sess_{uuid.uuid4().hex[:12]}"
            now = datetime.now().isoformat()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO sessions (session_id, user_id, status, case_data, created_at, last_activity, message_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                user_id,
                ConversationStatus.ACTIVE.value,
                json.dumps({}),
                now,
                now,
                0
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Nova sessão criada: {session_id}")
            return session_id
            
        except Exception as e:
            logger.error(f"Erro ao criar sessão: {e}")
            raise
    
    def get_session(self, session_id: str) -> Optional[SessionInfo]:
        """Obtém informações de uma sessão"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT session_id, user_id, status, case_data, created_at, last_activity, message_count
                FROM sessions 
                WHERE session_id = ?
            """, (session_id,))
            
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return None
            
            session_id, user_id, status, case_data, created_at, last_activity, message_count = row
            
            return SessionInfo(
                session_id=session_id,
                user_id=user_id,
                status=ConversationStatus(status),
                created_at=datetime.fromisoformat(created_at),
                last_activity=datetime.fromisoformat(last_activity),
                message_count=message_count,
                case_data=json.loads(case_data) if case_data else {}
            )
            
        except Exception as e:
            logger.error(f"Erro ao obter sessão {session_id}: {e}")
            return None
    
    def add_message(self, session_id: str, role: str, content: str, metadata: Dict[str, Any] = None) -> bool:
        """Adiciona mensagem à conversa"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Adiciona mensagem
            cursor.execute("""
                INSERT INTO messages (session_id, role, content, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                session_id,
                role,
                content,
                datetime.now().isoformat(),
                json.dumps(metadata) if metadata else None
            ))
            
            # Atualiza contador e última atividade
            cursor.execute("""
                UPDATE sessions 
                SET message_count = message_count + 1, last_activity = ?
                WHERE session_id = ?
            """, (datetime.now().isoformat(), session_id))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao adicionar mensagem: {e}")
            return False
    
    def get_conversation_history(self, session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Obtém histórico da conversa"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT role, content, timestamp, metadata
                FROM messages 
                WHERE session_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (session_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            messages = []
            for row in rows:
                role, content, timestamp, metadata = row
                messages.append({
                    "role": role,
                    "content": content,
                    "timestamp": timestamp,
                    "metadata": json.loads(metadata) if metadata else {}
                })
            
            # Retorna em ordem cronológica (mais antiga primeiro)
            return list(reversed(messages))
            
        except Exception as e:
            logger.error(f"Erro ao obter histórico da sessão {session_id}: {e}")
            return []
    
    def update_session_status(self, session_id: str, status: ConversationStatus) -> bool:
        """Atualiza status da sessão"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE sessions 
                SET status = ?, last_activity = ?
                WHERE session_id = ?
            """, (status.value, datetime.now().isoformat(), session_id))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao atualizar status da sessão {session_id}: {e}")
            return False
    
    def update_case_data(self, session_id: str, case_data: Dict[str, Any]) -> bool:
        """Atualiza dados do caso na sessão"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE sessions 
                SET case_data = ?, last_activity = ?
                WHERE session_id = ?
            """, (
                json.dumps(case_data),
                datetime.now().isoformat(),
                session_id
            ))
            
            conn.commit()
            conn.close()
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao atualizar dados do caso na sessão {session_id}: {e}")
            return False
    
    def list_user_sessions(self, user_id: str, limit: int = 20) -> List[SessionInfo]:
        """Lista sessões de um usuário"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT session_id, user_id, status, case_data, created_at, last_activity, message_count
                FROM sessions 
                WHERE user_id = ?
                ORDER BY last_activity DESC
                LIMIT ?
            """, (user_id, limit))
            
            rows = cursor.fetchall()
            conn.close()
            
            sessions = []
            for row in rows:
                session_id, user_id, status, case_data, created_at, last_activity, message_count = row
                sessions.append(SessionInfo(
                    session_id=session_id,
                    user_id=user_id,
                    status=ConversationStatus(status),
                    created_at=datetime.fromisoformat(created_at),
                    last_activity=datetime.fromisoformat(last_activity),
                    message_count=message_count,
                    case_data=json.loads(case_data) if case_data else {}
                ))
            
            return sessions
            
        except Exception as e:
            logger.error(f"Erro ao listar sessões do usuário {user_id}: {e}")
            return []
    
    def get_session_statistics(self) -> Dict[str, Any]:
        """Obtém estatísticas das sessões"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Total de sessões
            cursor.execute("SELECT COUNT(*) FROM sessions")
            total_sessions = cursor.fetchone()[0]
            
            # Sessões por status
            cursor.execute("""
                SELECT status, COUNT(*) 
                FROM sessions 
                GROUP BY status
            """)
            status_counts = dict(cursor.fetchall())
            
            # Total de mensagens
            cursor.execute("SELECT COUNT(*) FROM messages")
            total_messages = cursor.fetchone()[0]
            
            # Sessões ativas hoje
            today = datetime.now().strftime('%Y-%m-%d')
            cursor.execute("""
                SELECT COUNT(*) 
                FROM sessions 
                WHERE DATE(last_activity) = ?
            """, (today,))
            active_today = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                "total_sessions": total_sessions,
                "total_messages": total_messages,
                "active_today": active_today,
                "status_breakdown": status_counts,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {e}")
            return {}
    
    def cleanup_old_sessions(self, days: int = 30) -> int:
        """Remove sessões antigas"""
        try:
            cutoff_date = datetime.now().replace(day=datetime.now().day - days).isoformat()
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Conta sessões que serão removidas
            cursor.execute("""
                SELECT COUNT(*) 
                FROM sessions 
                WHERE last_activity < ?
            """, (cutoff_date,))
            count = cursor.fetchone()[0]
            
            # Remove mensagens das sessões antigas
            cursor.execute("""
                DELETE FROM messages 
                WHERE session_id IN (
                    SELECT session_id 
                    FROM sessions 
                    WHERE last_activity < ?
                )
            """, (cutoff_date,))
            
            # Remove sessões antigas
            cursor.execute("""
                DELETE FROM sessions 
                WHERE last_activity < ?
            """, (cutoff_date,))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Removidas {count} sessões antigas")
            return count
            
        except Exception as e:
            logger.error(f"Erro ao limpar sessões antigas: {e}")
            return 0

# Instância global do serviço de conversas
conversation_service = ConversationService()
