from pydantic import BaseModel, Field
from typing import Dict, List


class NodeConfig(BaseModel):
    name: str
    agent: str


class EdgeConfig(BaseModel):
    from_node: str = Field(alias="from")
    to: str

    model_config = {
        "populate_by_name": True
    }


class ConditionalEdgeConfig(BaseModel):
    from_node: str = Field(alias="from")
    field: str
    map: Dict[str, str]

    model_config = {
        "populate_by_name": True
    }


class GraphConfig(BaseModel):
    entry_point: str
    nodes: List[NodeConfig]
    edges: List[EdgeConfig]
    conditional_edges: List[ConditionalEdgeConfig]
