"""Model validation tests."""
import pytest
from pydantic import ValidationError
from raw.models import ENTITY_TYPES, Claim, Contradiction, Project

def payload(model):
    return {
        "Project": {"name": "RAW"},
        "Source": {"title": "Paper"},
        "Evidence": {"source_id": "src_" + "a"*32, "evidence_type": "quote", "text": "Excerpt"},
        "Claim": {"statement": "A testable statement", "claim_type": "hypothesis"},
        "Concept": {"name": "Concept"},
        "Relation": {"source_id": "cpt_" + "a"*32, "target_id": "cpt_" + "b"*32, "relation_type": "depends_on"},
        "ArchitecturePattern": {"name": "Pattern"},
        "Problem": {"statement": "Problem"},
        "Contradiction": {"incompatible_requirements": ["A", "not A"]},
        "Constraint": {"expression": "x > 0"},
        "Invariant": {"expression": "x remains positive"},
        "Operator": {"name": "Add evidence", "purpose": "Traceability", "family": "evidence", "transformation": "Add evidence node"},
        "CandidateArchitecture": {},
        "Experiment": {"research_question": "Does it work?"},
        "Result": {"experiment_id": "exp_" + "a"*32},
    }[model.__name__]

@pytest.mark.parametrize("model", ENTITY_TYPES)
def test_every_entity_type_is_constructible(model):
    entity = model(**payload(model))
    assert entity.id.startswith(model.ID_PREFIX + "_")
    assert len(entity.id.split("_", 1)[1]) == 32
    assert entity.version == 1
    assert entity.status == "draft"
    assert entity.provenance == {}
    assert entity.relations == []

def test_claim_enums_are_restricted():
    with pytest.raises(ValidationError):
        Claim(statement="x", claim_type="guess")
    with pytest.raises(ValidationError):
        Claim(statement="x", claim_type="hypothesis", epistemic_status="certain")

def test_hypothesis_may_have_no_evidence():
    claim = Claim(statement="Test hypothesis", claim_type="hypothesis")
    assert claim.evidence_ids == []
    assert claim.epistemic_status == "unverified"

def test_contradiction_requires_two_requirements():
    with pytest.raises(ValidationError):
        Contradiction(incompatible_requirements=["only one"])

def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        Project(name="RAW", invented_field="not allowed")

def test_identifier_prefix_is_type_specific():
    with pytest.raises(ValidationError):
        Project(id="src_" + "a"*32, name="RAW")
