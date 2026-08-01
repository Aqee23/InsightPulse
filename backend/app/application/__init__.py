"""Application layer — use cases.

Orchestrates domain objects to fulfil application-specific operations (e.g.
"register a user", "authenticate a user"). Depends on the domain and on ABSTRACT
interfaces (ports) defined in `interfaces/` — never on concrete infrastructure.
"""
