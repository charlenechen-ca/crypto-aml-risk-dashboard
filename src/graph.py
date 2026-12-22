"""Plotly evidence graph without external graph dependencies."""

import math

import plotly.graph_objects as go

from src.data import shared_identifier


def build_graph_figure(case, score):
    count = case["account_count"]
    relationship, hub_label = shared_identifier(case)
    account_ids = [f"A{index + 1}" for index in range(count)]

    if count == 1:
        account_points = [(0.65, 0.0)]
        hub_point = (1.75, 0.0)
    else:
        account_points = [
            (0.55 + 0.12 * math.cos(index), (index - (count - 1) / 2) * 0.72)
            for index in range(count)
        ]
        hub_point = (1.85, 0.0)

    edge_x, edge_y = [], []
    for x, y in account_points:
        edge_x.extend([x, hub_point[0], None])
        edge_y.extend([y, hub_point[1], None])

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line={"color": "#334155", "width": 1.5},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[point[0] for point in account_points],
            y=[point[1] for point in account_points],
            mode="markers+text",
            text=account_ids,
            textposition="middle left",
            textfont={"family": "IBM Plex Mono", "size": 12, "color": "#e2e8f0"},
            marker={"size": 18, "color": "#22d3ee", "line": {"color": "#a5f3fc", "width": 1}},
            customdata=[[f"{case['id']}-{account}"] for account in account_ids],
            hovertemplate="%{customdata[0]}<extra>Account</extra>",
            name="Accounts",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[hub_point[0]],
            y=[hub_point[1]],
            mode="markers+text",
            text=[hub_label],
            textposition="middle right",
            textfont={"family": "IBM Plex Mono", "size": 11, "color": "#fbbf24"},
            marker={
                "size": 22,
                "symbol": "diamond",
                "color": "#fbbf24",
                "line": {"color": "#fde68a", "width": 1},
            },
            hovertemplate=f"{relationship}<br>{hub_label}<extra>Shared evidence</extra>",
            name=relationship,
        )
    )
    figure.update_layout(
        title={"text": f"Relationship view · {relationship} · score {score}", "font": {"size": 14}},
        paper_bgcolor="#0c1220",
        plot_bgcolor="#0c1220",
        font={"family": "IBM Plex Sans", "color": "#cbd5e1"},
        height=310,
        margin={"l": 10, "r": 90, "t": 48, "b": 10},
        xaxis={"visible": False, "range": [0.2, 2.7]},
        yaxis={"visible": False, "scaleanchor": "x", "scaleratio": 0.7},
        legend={"orientation": "h", "y": -0.08, "x": 0},
        showlegend=False,
    )
    return figure
