"""Domain entities defined by PROJECT_SPEC.md section 6."""
from __future__ import annotations
from typing import Any, ClassVar, Literal
from pydantic import Field, model_validator
from raw.models.base import BaseEntity

class Project(BaseEntity):
    KIND: ClassVar[str] = "project"; ID_PREFIX: ClassVar[str] = "prj"
    name: str = Field(min_length=1)
    description: str | None = None
    research_question: str | None = None
    hypotheses: list[Any] = Field(default_factory=list)
    settings: dict[str, Any] = Field(default_factory=dict)
    model_version: str | None = None

class Source(BaseEntity):
    KIND: ClassVar[str] = "source"; ID_PREFIX: ClassVar[str] = "src"
    title: str = Field(min_length=1)
    authors: list[str] = Field(default_factory=list)
    year: int | None = Field(default=None, ge=0)
    doi: str | None = None; url: str | None = None; publisher: str | None = None
    publication_type: str | None = None; abstract: str | None = None
    local_file_path: str | None = None; acquired_at: str | None = None
    import_method: str | None = None; local_file_checksum: str | None = None

class Evidence(BaseEntity):
    KIND: ClassVar[str] = "evidence"; ID_PREFIX: ClassVar[str] = "evd"
    source_id: str = Field(min_length=1)
    evidence_type: str = Field(min_length=1)
    text: str = Field(min_length=1)
    locator: str | None = None; context: str | None = None
    extracted_at: str | None = None; extraction_method: str | None = None
    source_checksum: str | None = None

class Claim(BaseEntity):
    KIND: ClassVar[str] = "claim"; ID_PREFIX: ClassVar[str] = "clm"
    statement: str = Field(min_length=1)
    claim_type: Literal["descriptive", "interpretive", "hypothesis"]
    epistemic_status: Literal["supported", "contested", "unverified", "refuted"] = "unverified"
    evidence_ids: list[str] = Field(default_factory=list)
    created_by: str | None = None
    alternative_interpretations: list[str] = Field(default_factory=list)
    verification_comments: list[str] = Field(default_factory=list)

class Concept(BaseEntity):
    KIND: ClassVar[str] = "concept"; ID_PREFIX: ClassVar[str] = "cpt"
    name: str = Field(min_length=1)
    description: str | None = None

class Relation(BaseEntity):
    KIND: ClassVar[str] = "relation"; ID_PREFIX: ClassVar[str] = "rel"
    source_id: str = Field(min_length=1); target_id: str = Field(min_length=1)
    relation_type: str = Field(min_length=1)
    description: str | None = None
    @model_validator(mode="after")
    def reject_self_relation(self) -> "Relation":
        if self.source_id == self.target_id:
            raise ValueError("a relation cannot target itself")
        return self

class ArchitecturePattern(BaseEntity):
    KIND: ClassVar[str] = "architecture_pattern"; ID_PREFIX: ClassVar[str] = "arp"
    name: str = Field(min_length=1)
    components: list[Any] = Field(default_factory=list)
    connections: list[Any] = Field(default_factory=list)
    inputs: list[Any] = Field(default_factory=list); outputs: list[Any] = Field(default_factory=list)
    component_roles: dict[str, Any] = Field(default_factory=dict)
    interaction_rules: list[Any] = Field(default_factory=list)
    constraints: list[Any] = Field(default_factory=list)
    source_ids: list[str] = Field(default_factory=list); claim_ids: list[str] = Field(default_factory=list)

class Problem(BaseEntity):
    KIND: ClassVar[str] = "problem"; ID_PREFIX: ClassVar[str] = "prb"
    statement: str = Field(min_length=1)
    context: str | None = None
    observed_symptoms: list[Any] = Field(default_factory=list)
    assumed_causes: list[Any] = Field(default_factory=list)
    constraints: list[Any] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)

class Contradiction(BaseEntity):
    KIND: ClassVar[str] = "contradiction"; ID_PREFIX: ClassVar[str] = "ctr"
    incompatible_requirements: list[str] = Field(min_length=2)
    context: str | None = None
    problem_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    resolution_hypotheses: list[str] = Field(default_factory=list)

class Constraint(BaseEntity):
    KIND: ClassVar[str] = "constraint"; ID_PREFIX: ClassVar[str] = "cst"
    expression: str = Field(min_length=1)
    scope: str | None = None; rationale: str | None = None
    verification_method: str | None = None; violation_consequences: str | None = None

class Invariant(BaseEntity):
    KIND: ClassVar[str] = "invariant"; ID_PREFIX: ClassVar[str] = "inv"
    expression: str = Field(min_length=1)
    scope: str | None = None; rationale: str | None = None
    verification_method: str | None = None; violation_consequences: str | None = None

class Operator(BaseEntity):
    KIND: ClassVar[str] = "operator"; ID_PREFIX: ClassVar[str] = "opr"
    name: str = Field(min_length=1); purpose: str = Field(min_length=1)
    family: str = Field(min_length=1); transformation: str = Field(min_length=1)
    preconditions: list[Any] = Field(default_factory=list)
    postconditions: list[Any] = Field(default_factory=list)
    preserved_invariants: list[str] = Field(default_factory=list)
    evidence_obligations: list[Any] = Field(default_factory=list)
    risks: list[Any] = Field(default_factory=list); tests: list[Any] = Field(default_factory=list)

class CandidateArchitecture(BaseEntity):
    KIND: ClassVar[str] = "candidate_architecture"; ID_PREFIX: ClassVar[str] = "can"
    architecture_graph: dict[str, Any] = Field(default_factory=dict)
    source_architecture_id: str | None = None
    applied_operator_ids: list[str] = Field(default_factory=list)
    transformation_order: list[str] = Field(default_factory=list)
    related_hypotheses: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    verification_results: list[Any] = Field(default_factory=list)
    change_history: list[Any] = Field(default_factory=list)

class Experiment(BaseEntity):
    KIND: ClassVar[str] = "experiment"; ID_PREFIX: ClassVar[str] = "exp"
    research_question: str = Field(min_length=1)
    hypotheses: list[str] = Field(default_factory=list)
    input_data: Any = Field(default_factory=dict)
    configuration: dict[str, Any] = Field(default_factory=dict)
    compared_methods: list[Any] = Field(default_factory=list)
    control_conditions: list[Any] = Field(default_factory=list)
    metrics: list[Any] = Field(default_factory=list)
    compute_budget: dict[str, Any] = Field(default_factory=dict)
    component_versions: dict[str, str] = Field(default_factory=dict)
    protocol: str | None = None

class Result(BaseEntity):
    KIND: ClassVar[str] = "result"; ID_PREFIX: ClassVar[str] = "res"
    experiment_id: str = Field(min_length=1)
    hypothesis_id: str | None = None
    actual_results: Any = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)
    violations: list[Any] = Field(default_factory=list)
    interpretation_limits: list[str] = Field(default_factory=list)
    reproducible_configuration: dict[str, Any] = Field(default_factory=dict)
