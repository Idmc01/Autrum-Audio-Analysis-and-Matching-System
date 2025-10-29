from pydantic import BaseModel
from typing import List

class StoreRequest(BaseModel):
    name: str
    description: str
    audio_base64: str

class StoreResponse(BaseModel):
    id: int
    name: str
    description: str
    sample_rate: int
    duration_seconds: float

class SearchRequest(BaseModel):
    audio_base64: str

class SearchResult(BaseModel):
    id: int
    name: str
    description: str
    confidence: float
    audio_base64: str

class SearchResponse(BaseModel):
    results: List[SearchResult]
