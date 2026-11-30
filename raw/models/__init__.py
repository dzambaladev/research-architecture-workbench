"""Validated RAW domain model registry."""
from raw.models.base import BaseEntity, RelationRef
from raw.models.entities import (
    ArchitecturePattern, CandidateArchitecture, Claim, Concept, Constraint,
    Contradiction, Evidence, Experiment, Invariant, Operator, Problem,
    Project, Relation, Result, Source,
)
ENTITY_TYPES = (
    Project, Source, Evidence, Claim, Concept, Relation, ArchitecturePattern,
    Problem, Contradiction, Constraint, Invariant, Operator,
    CandidateArchitecture, Experiment, Result,
)
MODEL_BY_KIND = {model.KIND: model for model in ENTITY_TYPES}
__all__ = ["BaseEntity", "RelationRef", "ENTITY_TYPES", "MODEL_BY_KIND"] + [
    model.__name__ for model in ENTITY_TYPES
]
