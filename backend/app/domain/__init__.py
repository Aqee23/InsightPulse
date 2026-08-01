"""Domain layer — enterprise business rules (the INNERMOST layer).

Pure-Python entities, value objects, enums, and domain exceptions. MUST NOT
import FastAPI, SQLAlchemy, or anything from outer layers. This purity is what
keeps the core testable and framework-independent.
"""
