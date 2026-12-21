from pydantic import BaseModel, ConfigDict


class Model(BaseModel):
    """Base Pydantic que rechaza campos no declarados en las solicitudes."""
    model_config = ConfigDict(extra='forbid')
