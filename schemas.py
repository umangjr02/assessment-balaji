from pydantic import BaseModel, Field, ConfigDict


class UploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    filename: str
    size: int = Field(ge=0)
    pages: int = Field(ge=0)
    chunks_ingested: int = Field(ge=0)
    message: str


class MetaResponse(BaseModel):
    namespace: str
    embed_model: str
    chroma_persist: str | None = None
