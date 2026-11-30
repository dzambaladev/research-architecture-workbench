"""SQLite persistence tests."""
import pytest
from raw.models import ENTITY_TYPES, Claim, Project, RelationRef, Source
from raw.store import SQLiteStore
from tests.test_models import payload

def test_round_trip_survives_reopening(tmp_path):
    database = tmp_path / "raw.sqlite3"
    project = Project(name="RAW", provenance={"created_by": "test"})
    source = Source(title="Source A")
    with SQLiteStore(database) as store:
        store.save(project)
        store.save(source)
        claim = Claim(
            statement="A hypothesis", claim_type="hypothesis",
            relations=[RelationRef(target_id=source.id, type="derived_from")],
        )
        store.save(claim)
    with SQLiteStore(database) as reopened:
        loaded = reopened.get(project.id)
        assert isinstance(loaded, Project) and loaded.name == "RAW"
        loaded_claim = reopened.get(claim.id)
        assert loaded_claim.relations[0].target_id == source.id
        assert loaded_claim.relations[0].type == "derived_from"

def test_all_fifteen_entity_kinds_can_be_saved_and_loaded():
    with SQLiteStore() as store:
        entities = [model(**payload(model)) for model in ENTITY_TYPES]
        for entity in entities:
            store.save(entity)
        for entity in entities:
            assert type(store.get(entity.id)) is type(entity)
            assert len(store.list_by_kind(entity.KIND)) == 1

def test_missing_relation_target_is_rejected_without_partial_write():
    with SQLiteStore() as store:
        claim = Claim(
            statement="Unpersisted target", claim_type="hypothesis",
            relations=[RelationRef(target_id="src_" + "f"*32, type="derived_from")],
        )
        with pytest.raises(ValueError, match="does not exist"):
            store.save(claim)
        with pytest.raises(KeyError):
            store.get(claim.id)

def test_delete_is_restricted_when_referenced():
    with SQLiteStore() as store:
        source = store.save(Source(title="Source"))
        store.save(Claim(
            statement="Claim", claim_type="hypothesis",
            relations=[RelationRef(target_id=source.id, type="derived_from")],
        ))
        with pytest.raises(Exception):
            store.delete(source.id)

def test_update_increments_version_and_preserves_identity():
    with SQLiteStore() as store:
        project = store.save(Project(name="RAW"))
        updated = store.save(project.model_copy(update={"description": "Updated"}))
        assert updated.id == project.id
        assert updated.created_at == project.created_at
        assert updated.version == 2
        assert updated.description == "Updated"
        assert store.get(project.id).version == 2

def test_relation_order_is_preserved():
    with SQLiteStore() as store:
        a = store.save(Source(title="A"))
        b = store.save(Source(title="B"))
        claim = Claim(statement="Ordered", claim_type="hypothesis", relations=[
            RelationRef(target_id=b.id, type="supports"),
            RelationRef(target_id=a.id, type="derived_from"),
        ])
        store.save(claim)
        assert [r.target_id for r in store.get(claim.id).relations] == [b.id, a.id]
