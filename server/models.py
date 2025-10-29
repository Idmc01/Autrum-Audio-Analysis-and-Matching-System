# server/models.py
from sqlalchemy import Column, Integer, String, Float, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Base declarativa de SQLAlchemy
Base = declarative_base()

# Modelo de tabla para almacenar metadatos de audios
class AudioEntry(Base):
    __tablename__ = "audios"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    sample_rate = Column(Integer, nullable=False)
    duration_seconds = Column(Float, nullable=False)
    wav_path = Column(String, nullable=False)
    zarr_path = Column(String, nullable=False)

# Motor de BD (SQLite por defecto, puedes cambiar a PostgreSQL si quieres)
engine = create_engine("sqlite:///autrum.db", connect_args={"check_same_thread": False})

# Crear tablas si no existen
Base.metadata.create_all(engine)

# Sesiones de BD
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
