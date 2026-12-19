from graph_builder.builder import ConfigGraphBuilder
from utils.logger import logger


def build_graph_from_config():
    logger.info("Initializing graph build from config file")
    builder = ConfigGraphBuilder("graph_builder/config.json")
    graph = builder.build()
    logger.info("Graph successfully built from config")
    return graph


if __name__ == "__main__":
    graph = build_graph_from_config()
    mermaid_code = graph.get_graph().draw_mermaid()
    print(mermaid_code)