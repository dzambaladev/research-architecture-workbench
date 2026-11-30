from raw.evidence.importers import parse_bibtex, parse_csv

def test_bibtex_import_preserves_entry_identity_and_unknown_fields():
    source = """@article{key42,
      title={A research paper},
      author={Ada Lovelace and Alan Turing},
      year={2024},
      doi={10.1234/example},
      customfield={keep me}
    }"""
    batch = parse_bibtex(source)
    assert len(batch.records) == 1
    assert batch.records[0].title == "A research paper"
    assert batch.records[0].authors == ["Ada Lovelace", "Alan Turing"]
    assert batch.provenance[0]["citation_key"] == "key42"
    assert batch.records[0].raw_metadata["customfield"] == "keep me"

def test_csv_import_has_row_level_provenance_and_errors():
    source = "title,authors,year,doi\nPaper A,Ada Lovelace,2024,10.1234/a\n,No title,2023,\nPaper B,Alan Turing,2022,"
    batch = parse_csv(source)
    assert len(batch.records) == 2
    assert len(batch.issues) == 1
    assert batch.provenance[0]["row_number"] == 2

def test_csv_custom_mapping():
    batch = parse_csv("work,creator\nA paper,Grace Hopper", {"work": "title", "creator": "authors"})
    assert batch.records[0].title == "A paper"
    assert batch.records[0].authors == ["Grace Hopper"]
