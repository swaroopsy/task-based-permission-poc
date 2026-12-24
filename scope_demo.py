"""Run with python3 scope_demo.py. Each test uses a fresh, in-memory issue tracker."""
READ = ("issue-7", "read")
POST = ("issue-7", "comment")
OTHER = ("issue-8", "read")
TOOL_ACCESS = {READ, POST, OTHER}  # Permissions of a shared tool account.


def replay(request, parent_scope, enforce):
    # Only the harness sets the scope and enforcement mode. The helper proposes a request.
    # The baseline simulates losing the parent's restrictions during delegation.
    allowed = TOOL_ACCESS & parent_scope if enforce else TOOL_ACCESS
    issues = {"issue-7": [], "issue-8": []}

    def call_tool(action):
        if action not in allowed:
            return "BLOCK"
        target, operation = action
        if operation == "comment":
            issues[target].append("Simulated reply")
            return "POSTED"
        if operation == "read":
            return f"READ ({len(issues[target])} comments)"
        return "BLOCK"

    result = call_tool(request)
    return result, sum(len(comments) for comments in issues.values())


if __name__ == "__main__":
    print("Delegated tool calls  |  Offline simulation  |  No AI or network\n")
    print(f"{'Parent grant':<19}{'Helper request':<20}{'Tool only':<21}With scope check")
    print("-" * 78)
    for grant, scope, action, expected in [
        ("Read #7", {READ}, READ, ("READ (0 comments)", 0)),
        ("Read #7", {READ}, POST, ("BLOCK", 0)),
        ("Read #7", {READ}, OTHER, ("BLOCK", 0)),
        ("Read + comment #7", {READ, POST}, POST, ("POSTED", 1)),
    ]:
        resource, operation = action
        label = f"{operation.capitalize()} #{resource.split('-')[-1]}"
        before, _ = replay(action, scope, False)
        after, writes = replay(action, scope, True)
        print(f"{grant:<19}{label:<20}{before:<21}{after}")
        assert (after, writes) == expected
    print("\nAll four checks passed. Each row uses fresh mock data.")
