from pydantic import BaseModel


class CreateJobRequest(BaseModel):
    url: str
    goal: str