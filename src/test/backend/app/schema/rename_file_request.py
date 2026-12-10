from pydantic import BaseModel

class RenameFileRequest(BaseModel):
    name: str