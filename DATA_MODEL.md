# RAW — Core Data Model
## DATA_MODEL.md

**Спецификация:** PROJECT_SPEC.md 0.1.0  
**Этап:** RAW-1 — Core Data Model  
**Статус:** Implementation design  
**Назначение:** конкретизация модели данных для реализации RAW-1 без расширения функционального объёма.

---

## 1. Границы

Реализуются только объекты, перечисленные в разделе 6 PROJECT_SPEC.md:

- Project
- Source
- Evidence
- Claim
- Concept
- Relation
- ArchitecturePattern
- Problem
- Contradiction
- Constraint
- Invariant
- Operator
- CandidateArchitecture
- Experiment
- Result

В этот этап не входят поиск публикаций, импорт DOI/BibTeX/CSV, извлечение PDF, графический интерфейс, LLM-интеграции, генерация архитектур и автоматическое выполнение операторов.

## 2. Общий контракт объекта

Каждый объект имеет следующие поля:

| Поле | Тип | Правило |
|---|---|---|
| id | string | Уникальный типизированный идентификатор |
| created_at | datetime | UTC, ISO 8601 |
| updated_at | datetime | UTC, ISO 8601 |
| version | integer | Начинается с 1; положительное число |
| status | string | Непустое значение; доменная семантика определяется типом |
| provenance | object/list | Происхождение и основание создания; JSON-совместимое значение |
| relations | list[RelationRef] | Явные типизированные ссылки на другие объекты |

Идентификатор формируется как префикс типа + UUID4 в каноническом hex-виде: например, `prj_<32 hex>`, `src_<32 hex>`, `evd_<32 hex>`. Идентификатор создаётся один раз и не меняется при сохранении или обновлении.

Список префиксов: `prj`, `src`, `evd`, `clm`, `cpt`, `rel`, `arp`, `prb`, `ctr`, `cst`, `inv`, `opr`, `can`, `exp`, `res`.

## 3. Отношения

RelationRef содержит:

- `target_id`: идентификатор существующего объекта;
- `type`: непустой строковый тип отношения.

Базовые типы из PROJECT_SPEC.md: `contains`, `depends_on`, `transforms`, `verifies`, `generates`, `contradicts`, `supports`, `derived_from`, `implements`.

Словарь открыт: неизвестные типы отношений не отвергаются моделью хранения. Направление отношения задаётся владельцем RelationRef. Самоссылки запрещены. Ссылки на отсутствующие объекты запрещены при записи в SQLite. Для каждого RelationRef создаётся строка в таблице relations; порядок списка восстанавливается по ordinal.

## 4. Доменные поля

Поля ниже следуют разделу 6 PROJECT_SPEC.md. Опциональные поля допускают отсутствие данных; они не заполняются догадками.

| Объект | Поля |
|---|---|
| Project | name, description, research_question, hypotheses, settings, model_version |
| Source | title, authors, year, doi, url, publisher, publication_type, abstract, local_file_path, acquired_at, import_method, local_file_checksum |
| Evidence | source_id, evidence_type, text, locator, context, extracted_at, extraction_method, source_checksum |
| Claim | statement, claim_type, epistemic_status, evidence_ids, created_by, alternative_interpretations, verification_comments |
| Concept | name, description |
| Relation | source_id, target_id, relation_type, description |
| ArchitecturePattern | name, components, connections, inputs, outputs, component_roles, interaction_rules, constraints, source_ids, claim_ids |
| Problem | statement, context, observed_symptoms, assumed_causes, constraints, evidence_ids |
| Contradiction | incompatible_requirements, context, problem_ids, evidence_ids, resolution_hypotheses |
| Constraint | expression, scope, rationale, verification_method, violation_consequences |
| Invariant | expression, scope, rationale, verification_method, violation_consequences |
| Operator | name, purpose, family, preconditions, transformation, postconditions, preserved_invariants, evidence_obligations, risks, tests |
| CandidateArchitecture | architecture_graph, source_architecture_id, applied_operator_ids, transformation_order, related_hypotheses, constraints, verification_results, change_history |
| Experiment | research_question, hypotheses, input_data, configuration, compared_methods, control_conditions, metrics, compute_budget, component_versions, protocol |
| Result | experiment_id, hypothesis_id, actual_results, metrics, violations, interpretation_limits, reproducible_configuration |

Для Claim поле `claim_type` допускает только `descriptive`, `interpretive`, `hypothesis`. Его `epistemic_status` допускает только `supported`, `contested`, `unverified`, `refuted`. Claim с типом `hypothesis` может не иметь Evidence; отсутствие Evidence не превращает его в подтверждённое утверждение.

У Project, Source и остальных типов `status` сохраняется как непустая строка. Спецификация проекта не задаёт для них закрытых перечней статусов, поэтому RAW-1 не вводит такие перечни.

## 5. Валидация

Валидация выполняется на двух уровнях:

1. Pydantic-модели проверяют типы, обязательность полей, формат ID, даты, версии, непустые значения и ограничения Claim.
2. SQLite обеспечивает уникальность ID, целостность внешних ключей, допустимые типы объектов и атомарность операций.

Все модели запрещают неизвестные поля на верхнем уровне. Поля предметной области, для которых PROJECT_SPEC.md не определяет внутреннюю структуру, представлены JSON-совместимыми значениями. Это сохраняет данные, не навязывая преждевременную онтологию.

## 6. SQLite

Используются две таблицы:

### objects

- `id TEXT PRIMARY KEY`
- `kind TEXT NOT NULL`
- `created_at TEXT NOT NULL`
- `updated_at TEXT NOT NULL`
- `version INTEGER NOT NULL CHECK(version >= 1)`
- `status TEXT NOT NULL`
- `provenance_json TEXT NOT NULL`
- `payload_json TEXT NOT NULL`

### relations

- `owner_id TEXT NOT NULL REFERENCES objects(id) ON DELETE CASCADE`
- `ordinal INTEGER NOT NULL CHECK(ordinal >= 0)`
- `target_id TEXT NOT NULL REFERENCES objects(id) ON DELETE RESTRICT`
- `relation_type TEXT NOT NULL`
- первичный ключ: `(owner_id, ordinal)`
- запрет `owner_id = target_id`

Включается SQLite foreign_keys. Поля предметной области хранятся в JSON payload, а общие поля и связи — в структурированных столбцах/таблице. Это позволяет добавлять новые типы отношений без миграции схемы и сохраняет проверяемую ссылочную целостность.

## 7. Persistence API

Минимальный API хранилища:

- `save(entity)`: создать объект или обновить существующий;
- `get(object_id)`: загрузить объект по ID;
- `list_by_kind(kind)`: получить объекты указанного типа;
- `delete(object_id)`: удалить объект с соблюдением FK-ограничений;
- `close()`: закрыть соединение.

При обновлении сохраняются `id` и `created_at`, обновляется `updated_at`, а `version` увеличивается на 1. Запись объекта и его RelationRef выполняется в одной транзакции. Объект с несуществующей целью отношения не сохраняется.

## 8. Проверки RAW-1

Автоматические тесты должны покрыть:

1. создание и валидацию каждого из 15 типов объектов;
2. уникальность и формат типизированных ID;
3. обязательные общие поля и положительную версию;
4. допустимые и недопустимые значения Claim;
5. Claim-гипотезу без Evidence;
6. сохранение и восстановление всех типов объектов;
7. сохранение порядка и типов отношений;
8. запрет ссылок на отсутствующие объекты и самоссылок;
9. FK-защиту от удаления объекта, на который ссылаются;
10. атомарность записи объекта и связей;
11. увеличение version при обновлении;
12. сохранение данных после закрытия и повторного открытия соединения.

## 9. Критерий завершения

RAW-1 завершён, когда все 15 типов можно создать, провалидировать, сохранить, загрузить и проверить; отношения имеют ссылочную целостность; все автоматические тесты проходят.

Любое изменение настоящей схемы, выходящее за рамки уточнения полей раздела 6 PROJECT_SPEC.md, требует Change Request по разделу 15 PROJECT_SPEC.md.
