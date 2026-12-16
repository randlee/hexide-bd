"""Agent-name rules every hexide hook shares."""


def same_agent(bd_assignee, caller_identity, caller_team, hook_team):
    """bd `name` or `name@team` (bare name = hook_team) is the caller."""
    name, _, team = (bd_assignee or "").partition("@")
    return bool(name) and (name, team or hook_team) == (caller_identity, caller_team)
