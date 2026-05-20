from pydantic import BaseModel


class ExampleResource(BaseModel):
    resource_id: str
    foo: int
