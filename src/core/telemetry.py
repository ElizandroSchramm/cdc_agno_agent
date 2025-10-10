import logging
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json

@dataclass
class TelemetryEvent:
    timestamp: datetime
    agent_name: str
    event_type: str
    duration_ms: Optional[float] = None
    tokens_used: Optional[int] = None
    success: bool = True
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class TelemetryLogger:
    def __init__(self, log_level: str = "INFO"):
        self.logger = logging.getLogger("reclamai_telemetry")
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Configurar handler se não existir
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def log_event(self, event: TelemetryEvent):
        """Registra um evento de telemetria"""
        log_data = {
            "timestamp": event.timestamp.isoformat(),
            "agent_name": event.agent_name,
            "event_type": event.event_type,
            "duration_ms": event.duration_ms,
            "tokens_used": event.tokens_used,
            "success": event.success,
            "error_message": event.error_message,
            "metadata": event.metadata
        }
        
        if event.success:
            self.logger.info(f"Event: {json.dumps(log_data)}")
        else:
            self.logger.error(f"Error Event: {json.dumps(log_data)}")
    
    def log_agent_start(self, agent_name: str, metadata: Optional[Dict] = None):
        """Registra início de execução de agente"""
        event = TelemetryEvent(
            timestamp=datetime.now(),
            agent_name=agent_name,
            event_type="agent_start",
            metadata=metadata
        )
        self.log_event(event)
        return time.time()
    
    def log_agent_end(self, agent_name: str, start_time: float, 
                     tokens_used: Optional[int] = None, 
                     success: bool = True,
                     error_message: Optional[str] = None,
                     metadata: Optional[Dict] = None):
        """Registra fim de execução de agente"""
        duration_ms = (time.time() - start_time) * 1000
        
        event = TelemetryEvent(
            timestamp=datetime.now(),
            agent_name=agent_name,
            event_type="agent_end",
            duration_ms=duration_ms,
            tokens_used=tokens_used,
            success=success,
            error_message=error_message,
            metadata=metadata
        )
        self.log_event(event)
    
    def log_rag_query(self, query: str, results_count: int, 
                     similarity_scores: Optional[list] = None):
        """Registra consulta RAG"""
        event = TelemetryEvent(
            timestamp=datetime.now(),
            agent_name="rag",
            event_type="query",
            metadata={
                "query_length": len(query),
                "results_count": results_count,
                "avg_similarity": sum(similarity_scores) / len(similarity_scores) if similarity_scores else None
            }
        )
        self.log_event(event)

# Instância global
telemetry = TelemetryLogger()

