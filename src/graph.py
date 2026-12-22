"""Published GLEIF parent-relationship visualization."""

import textwrap

import plotly.graph_objects as go


def build_ownership_graph(bundle):
    nodes = [{"entity": bundle.subject, "role": "Subject", "x": 0.0, "y": 0.0}]
    edges = []
    direct = bundle.direct_parent
    ultimate = bundle.ultimate_parent

    if direct:
        same_as_ultimate = ultimate and direct.lei == ultimate.lei
        nodes.append(
            {
                "entity": direct,
                "role": "Direct / ultimate parent" if same_as_ultimate else "Direct parent",
                "x": 1.8,
                "y": 0.0,
            }
        )
        edges.append((0, 1))
    if ultimate and (not direct or ultimate.lei != direct.lei):
        parent_index = 1 if direct else 0
        nodes.append({"entity": ultimate, "role": "Ultimate parent", "x": 3.6 if direct else 1.8, "y": 0.0})
        edges.append((parent_index, len(nodes) - 1))

    edge_x, edge_y = [], []
    for start, end in edges:
        edge_x.extend([nodes[start]["x"], nodes[end]["x"], None])
        edge_y.extend([nodes[start]["y"], nodes[end]["y"], None])

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(x=edge_x, y=edge_y, mode="lines", line={"color": "#475569", "width": 2}, hoverinfo="skip")
    )
    for index, node in enumerate(nodes):
        entity = node["entity"]
        figure.add_trace(
            go.Scatter(
                x=[node["x"]],
                y=[node["y"]],
                mode="markers+text",
                marker={
                    "size": 24 if index == 0 else 20,
                    "color": "#22d3ee" if index == 0 else "#fbbf24",
                    "line": {"color": "#e2e8f0", "width": 1},
                },
                text=["<br>".join(textwrap.wrap(entity.legal_name, 24))],
                textposition="top center",
                textfont={"family": "IBM Plex Sans", "size": 12, "color": "#e2e8f0"},
                customdata=[[entity.lei, entity.status, node["role"]]],
                hovertemplate="%{customdata[2]}<br>%{text}<br>LEI %{customdata[0]}<br>Status %{customdata[1]}<extra></extra>",
                showlegend=False,
            )
        )
    figure.update_layout(
        paper_bgcolor="#0c1220",
        plot_bgcolor="#0c1220",
        height=330,
        margin={"l": 30, "r": 30, "t": 25, "b": 30},
        xaxis={"visible": False, "range": [-0.6, max(node["x"] for node in nodes) + 0.8]},
        yaxis={"visible": False, "range": [-0.6, 0.8]},
        showlegend=False,
    )
    return figure
