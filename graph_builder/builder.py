import json
from langgraph.graph import StateGraph
from core.state import ShoppingState
from graph_builder.models import GraphConfig
from graph_builder.agent_registry import AgentRegistry
from utils.logger import logger


class ConfigGraphBuilder:

    def __init__(self, config_path: str):
        self.config_path = config_path
        logger.info(f"ConfigGraphBuilder initialized with config: {config_path}")

    def load_config(self) -> GraphConfig:
        logger.info("Loading workflow configuration")
        with open(self.config_path, "r") as f:
            data = json.load(f)
        logger.info("Workflow configuration loaded successfully")
        return GraphConfig(**data)

    def build(self):
        logger.info("Starting graph build process")
        config = self.load_config()
        builder = StateGraph(ShoppingState)

        # Add Nodes
        logger.info("Adding nodes to graph")
        for node in config.nodes:
            logger.info(f"Adding node '{node.name}' using agent '{node.agent}'")
            agent_instance = AgentRegistry.get_agent(node.agent)
            builder.add_node(node.name, agent_instance.run)

        # Entry point
        builder.set_entry_point(config.entry_point)
        logger.info(f"Entry point set to '{config.entry_point}'")

        # Add Simple Edges
        logger.info("Adding standard edges")
        for edge in config.edges:
            logger.info(f"Edge added: {edge.from_node} → {edge.to}")
            builder.add_edge(edge.from_node, edge.to)

        # Add Conditional Edges
        logger.info("Adding conditional edges")
        for cond in config.conditional_edges:
            logger.info(
                f"Conditional edge from '{cond.from_node}' "
                f"using field '{cond.field}' with routes {cond.map}"
            )
            builder.add_conditional_edges(
                cond.from_node,
                lambda state, field=cond.field: state.get(field),
                cond.map
            )

        logger.info("Graph compilation complete")
        return builder.compile()
