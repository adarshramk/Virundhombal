from dataclasses import replace


def adjust(rows, graph, transition):
    """Keep original units and order. Only successive human uses need handoff time."""
    free = {}
    result = {}
    for row in rows:
        t = graph.tasks[row.task_id]
        start = max(
            [
                row.start,
                *(result[p].finish for p in t.parents),
                *(free.get(u, 0) for u in row.cook_ids + row.equipment_ids),
            ]
        )
        finish = start + t.duration
        result[t.key] = replace(row, start=start, finish=finish)
        for u in row.cook_ids:
            free[u] = finish + transition
        for u in row.equipment_ids:
            free[u] = finish
    return result


def budget(session, end, dishes=None):
    raw = session.raw
    adjusted = max(r.finish for r in session.original.values()) - session.planned_start
    reserve = (
        session.buffers.reserve(adjusted)
        if session.reserve is None
        else session.reserve
    )
    slack = session.deadline - end
    if dishes and session.preferences:
        slack = min(
            (p.deadline if p.deadline is not None else session.deadline)
            - dishes[rid]
            - p.rest
            for rid, p in session.preferences.items()
        )
    left = min(reserve, max(0, slack))
    return {
        "raw": raw,
        "adjusted": adjusted,
        "recommended": reserve,
        "recommended_start": session.planned_start
        if session.plan_id
        else session.deadline - adjusted - reserve,
        "completion": end,
        "deadline": session.deadline,
        "slack": slack,
        "consumed": reserve - left,
        "remaining": left,
        "delay": max(0, -slack),
    }
