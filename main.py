# API de log de eventos de Big Data

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from sqlalchemy import create_engine, Column, Integer, String, JSON
from sqlalchemy.orm import declarative_base, sessionmaker

# Criando a API
app = FastAPI(title="API de Logs Centralizados")

# Configuração do banco SQLite
DATABASE_URL = "sqlite:///./logs.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# Modelo no Pydantic - Tomei como padrão uma entrada no formato JSON, se não for essas as entrdas, precisa mudar
class LogEntry(BaseModel):
    system: str
    level: str   # INFO, ERROR, WARNING...
    message: str
    timestamp: str
    metadata: Dict[str, Any] = {}


# Modelo no banco - Se mudar o modelo de entrada, precisa mudar aqui também
class LogDB(Base):
    __tablename__ = "logscentralizados"

    id = Column(Integer, primary_key=True, index=True)
    system = Column(String, index=True)
    level = Column(String, index=True)
    message = Column(String)
    timestamp = Column(String)
    meta_data = Column("metadata", JSON)


# Criar a tabela no banco - Só roda essa parte se não rodou antes
Base.metadata.create_all(bind=engine)


# Endpoint: adicionar log
@app.post("/logs/adicionarevento")
def add_log(log: LogEntry):
    db = SessionLocal()
    log_db = LogDB(**log.dict())
    db.add(log_db)
    db.commit()
    db.refresh(log_db)
    db.close()
    return {"status": "success", "message": "Log salvo no banco!", "log_id": log_db.id}

# Só para checar
@app.get("/logs")
def root():
    return {"message": "API de Logs está rodando 🚀"}


# Endpoint: listar logs com filtros opcionais
@app.get("/logs/listadeeventos")
def get_logs(
    level: Optional[str] = Query(None, description="Filtrar por nível do log (INFO, ERROR, WARNING)"),
    system: Optional[str] = Query(None, description="Filtrar por sistema (ex: auth-service)")
):
    db = SessionLocal()
    query = db.query(LogDB)

    if level:
        query = query.filter(LogDB.level == level)
    if system:
        query = query.filter(LogDB.system == system)

    logs = query.all()
    db.close()

    if not logs:
        raise HTTPException(status_code=404, detail="Nenhum log encontrado")

    return {"logs": [
        {
            "id": log.id,
            "system": log.system,
            "level": log.level,
            "message": log.message,
            "timestamp": log.timestamp,
            "metadata": log.meta_data
        } for log in logs
    ]}
