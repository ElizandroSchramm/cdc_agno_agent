from typing import Dict, Any, Optional, List
from datetime import datetime
import json
import sqlite3
import logging
from pathlib import Path

from src.api.models import CaseRequest, CaseResponse, CaseStatus, CaseData
from src.core.settings import settings

logger = logging.getLogger(__name__)

class CaseService:
    """Serviço para gerenciar casos"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or settings.case_db_path
        self._init_db()
    
    def _init_db(self):
        """Inicializa banco de dados SQLite"""
        try:
            # Cria diretório se não existir
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Remove tabela existente se tiver schema incorreto
            cursor.execute("DROP TABLE IF EXISTS cases")
            
            # Tabela de casos
            cursor.execute("""
                CREATE TABLE cases (
                    case_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    user_input TEXT,
                    structured_data TEXT,
                    consent_given BOOLEAN,
                    status TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    processed_data TEXT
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
            
            # Tabela de logs de atividade
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS activity_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT,
                    user_id TEXT,
                    action TEXT,
                    details TEXT,
                    timestamp TEXT
                )
            """)
            
            conn.commit()
            conn.close()
            logger.info(f"Banco de dados de casos inicializado em {self.db_path}")
            
        except Exception as e:
            logger.error(f"Erro ao inicializar o banco de dados de casos: {e}")
            raise
    
    def create_case(self, case_request: CaseRequest, user_id: str) -> CaseResponse:
        """Cria um novo caso"""
        try:
            case_id = f"case_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{user_id}"
            
            case_data = {
                "case_id": case_id,
                "user_input": case_request.user_input,
                "user_name": case_request.user_name,
                "user_cpf": case_request.user_cpf,
                "consent_given": case_request.consent_given,
                "status": "pending",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO cases (case_id, user_id, user_input, structured_data, 
                                 consent_given, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                case_id,
                user_id,
                case_request.user_input,
                json.dumps(case_data),
                case_request.consent_given,
                "pending",
                case_data["created_at"],
                case_data["updated_at"]
            ))
            
            conn.commit()
            conn.close()
            
            # Log da atividade
            self._log_activity(case_id, user_id, "case_created", case_data)
            
            return CaseResponse(
                case_id=case_id,
                status=CaseStatus.PENDING,
                message="Caso criado com sucesso",
                data=case_data,
                next_steps=["Aguardando processamento"],
                recommendations=["Mantenha cópias de todos os documentos"]
            )
            
        except Exception as e:
            logger.error(f"Erro ao criar caso: {e}")
            raise
    
    def get_case(self, case_id: str, user_id: str) -> Optional[CaseResponse]:
        """Obtém um caso específico"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT case_id, user_id, user_input, structured_data, 
                       consent_given, status, created_at, updated_at, processed_data
                FROM cases 
                WHERE case_id = ? AND user_id = ?
            """, (case_id, user_id))
            
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return None
            
            case_id, user_id, user_input, structured_data, consent_given, status, created_at, updated_at, processed_data = row
            
            case_data = json.loads(structured_data) if structured_data else {}
            processed_data = json.loads(processed_data) if processed_data else None
            
            return CaseResponse(
                case_id=case_id,
                status=CaseStatus(status),
                message=f"Caso {status}",
                data={
                    "case_data": case_data,
                    "processed_data": processed_data
                },
                created_at=datetime.fromisoformat(created_at),
                updated_at=datetime.fromisoformat(updated_at)
            )
            
        except Exception as e:
            logger.error(f"Erro ao obter caso {case_id}: {e}")
            return None
    
    def update_case_status(self, case_id: str, status: str, processed_data: Dict[str, Any] = None) -> bool:
        """Atualiza status de um caso"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE cases 
                SET status = ?, updated_at = ?, processed_data = ?
                WHERE case_id = ?
            """, (
                status,
                datetime.now().isoformat(),
                json.dumps(processed_data) if processed_data else None,
                case_id
            ))
            
            conn.commit()
            conn.close()
            
            # Log da atividade
            self._log_activity(case_id, None, "status_updated", {"status": status})
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao atualizar status do caso {case_id}: {e}")
            return False
    
    def update_consent(self, case_id: str, consent: bool, user_id: str) -> bool:
        """Atualiza consentimento de um caso"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE cases 
                SET consent_given = ?, updated_at = ?
                WHERE case_id = ? AND user_id = ?
            """, (
                consent,
                datetime.now().isoformat(),
                case_id,
                user_id
            ))
            
            conn.commit()
            conn.close()
            
            # Log da atividade
            self._log_activity(case_id, user_id, "consent_updated", {"consent": consent})
            
            return True
            
        except Exception as e:
            logger.error(f"Erro ao atualizar consentimento do caso {case_id}: {e}")
            return False
    
    def list_user_cases(self, user_id: str, limit: int = 50, offset: int = 0) -> List[CaseResponse]:
        """Lista casos de um usuário"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT case_id, user_id, user_input, structured_data, 
                       consent_given, status, created_at, updated_at, processed_data
                FROM cases 
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, (user_id, limit, offset))
            
            rows = cursor.fetchall()
            conn.close()
            
            cases = []
            for row in rows:
                case_id, user_id, user_input, structured_data, consent_given, status, created_at, updated_at, processed_data = row
                
                case_data = json.loads(structured_data) if structured_data else {}
                processed_data = json.loads(processed_data) if processed_data else None
                
                cases.append(CaseResponse(
                    case_id=case_id,
                    status=CaseStatus(status),
                    message=f"Caso {status}",
                    data={
                        "case_data": case_data,
                        "processed_data": processed_data
                    },
                    created_at=datetime.fromisoformat(created_at),
                    updated_at=datetime.fromisoformat(updated_at)
                ))
            
            return cases
            
        except Exception as e:
            logger.error(f"Erro ao listar casos do usuário {user_id}: {e}")
            return []
    
    def get_case_statistics(self, user_id: str = None) -> Dict[str, Any]:
        """Obtém estatísticas dos casos"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if user_id:
                cursor.execute("""
                    SELECT status, COUNT(*) 
                    FROM cases 
                    WHERE user_id = ?
                    GROUP BY status
                """, (user_id,))
            else:
                cursor.execute("""
                    SELECT status, COUNT(*) 
                    FROM cases 
                    GROUP BY status
                """)
            
            status_counts = dict(cursor.fetchall())
            
            cursor.execute("""
                SELECT COUNT(*) 
                FROM cases
            """)
            total_cases = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                "total_cases": total_cases,
                "status_breakdown": status_counts,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erro ao obter estatísticas: {e}")
            return {}
    
    def _log_activity(self, case_id: str, user_id: str, action: str, details: Dict[str, Any]):
        """Registra atividade no log"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO activity_logs (case_id, user_id, action, details, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (
                case_id,
                user_id,
                action,
                json.dumps(details),
                datetime.now().isoformat()
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Erro ao registrar atividade: {e}")
    
    def get_activity_log(self, case_id: str = None, user_id: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Obtém log de atividades"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = "SELECT * FROM activity_logs WHERE 1=1"
            params = []
            
            if case_id:
                query += " AND case_id = ?"
                params.append(case_id)
            
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.close()
            
            activities = []
            for row in rows:
                id, case_id, user_id, action, details, timestamp = row
                activities.append({
                    "id": id,
                    "case_id": case_id,
                    "user_id": user_id,
                    "action": action,
                    "details": json.loads(details) if details else {},
                    "timestamp": timestamp
                })
            
            return activities
            
        except Exception as e:
            logger.error(f"Erro ao obter log de atividades: {e}")
            return []

# Instância global do serviço de casos
case_service = CaseService()
