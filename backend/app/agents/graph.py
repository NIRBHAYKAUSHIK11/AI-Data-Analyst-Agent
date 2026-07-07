"""LangGraph graph definition.

The graph is a *linear+conditional* pipeline:

    discover_schema
      → generate_sql
      → validate_sql
      → [repair_sql ⇄ validate_sql] until valid
      → execute_sql
      → analyze_results
      → choose_chart
      → generate_insight
      → generate_recommendations
      → log_run → END
"""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents.nodes import (
    analyze_results,
    choose_chart,
    discover_schema,
    execute_sql,
    generate_insight,
    generate_recommendations,
    generate_sql,
    log_run,
    repair_sql,
    route_after_validation,
    validate_sql,
)
from app.agents.state import AgentState


def build_graph():
    g = StateGraph(AgentState)

    g.add_node("discover_schema", discover_schema)
    g.add_node("generate_sql", generate_sql)
    g.add_node("validate_sql", validate_sql)
    g.add_node("repair_sql", repair_sql)
    g.add_node("execute_sql", execute_sql)
    g.add_node("analyze_results", analyze_results)
    g.add_node("choose_chart", choose_chart)
    g.add_node("generate_insight", generate_insight)
    g.add_node("generate_recommendations", generate_recommendations)
    g.add_node("log_run", log_run)

    g.set_entry_point("discover_schema")
    g.add_edge("discover_schema", "generate_sql")
    g.add_edge("generate_sql", "validate_sql")
    g.add_conditional_edges(
        "validate_sql",
        route_after_validation,
        {"repair_sql": "repair_sql", "execute_sql": "execute_sql", "log_run": "log_run"},
    )
    g.add_edge("repair_sql", "validate_sql")
    g.add_edge("execute_sql", "analyze_results")
    g.add_edge("analyze_results", "choose_chart")
    g.add_edge("choose_chart", "generate_insight")
    g.add_edge("generate_insight", "generate_recommendations")
    g.add_edge("generate_recommendations", "log_run")
    g.add_edge("log_run", END)

    return g.compile()


# Singleton compiled graph for performance
graph = build_graph()
