# Second Brain — Test Plan & Test Cases

**Project:** Second Brain — AI-Powered Knowledge Graph  
**PRD Version:** 1.0  
**Document Version:** 1.0  
**Author:** Testing (tester)  
**Date:** 2026-08-18  

---

## 1. Test Plan

### 1.1 Scope

This test plan covers the Second Brain knowledge graph system, which ingests documents (PDF, Markdown, HTML, email, plain text), extracts entities and relationships using NLP, stores them in Neo4j, and provides natural language query capabilities via REST API and CLI.

**In Scope (MVP — Must Have):**
- PDF/Markdown/HTML ingestion
- Entity extraction (people, places, orgs, concepts)
- Relationship extraction (basic types)
- Neo4j graph storage
- Natural language query engine
- REST API
- CLI interface

**In Scope (v1.1 — Should Have):**
- Incremental updates
- Entity resolution/deduplication
- Semantic similarity search
- Relationship confidence scoring
- Query explanation

**Out of Scope (v2.0 — Could Have, deferred):**
- Email ingestion
- Graph visualization
- Multi-language support
- Collaborative knowledge graphs
- Webhook notifications

**Explicitly Out of Scope (Won't Have v1):**
- Real-time sync
- Mobile app
- Browser extension

---

### 1.2 Test Strategy

| Test Type | Approach |
|-----------|----------|
| **Unit Tests** | Test individual functions (chunking, entity extraction, Cypher generation) in isolation with mocks |
| **Integration Tests** | Test against real Neo4j, PostgreSQL, Redis instances; verify ingestion pipeline end-to-end |
| **CLI Tests** | Execute CLI commands with various args; verify stdout JSON, stderr messages, exit codes |
| **API Tests** | Invoke REST endpoints; verify request/response contracts, status codes |
| **End-to-End Tests** | Simulate user workflows: ingest → extract → query → verify results |
| **Edge Case Tests** | Large documents, conflicting info, missing entities, special chars, large graphs |
| **Performance Tests** | Ingestion speed < 5s/page; query response < 2s; entity accuracy > 85% |
| **Security Tests** | Input sanitization, auth tokens, credential storage |

---

### 1.3 Test Environment

- **Runtime:** Node.js 20+, TypeScript 5+, Python 3.11+
- **Test Framework:** Vitest (Node), pytest (Python)
- **Databases:** Neo4j 5.x (test instance), PostgreSQL 16 with pgvector, Redis 7
- **NLP:** Hugging Face Transformers, spaCy
- **CI:** GitHub Actions (runs on every PR)

---

### 1.4 Entry & Exit Criteria

**Entry Criteria:**
- Code merged to feature branch
- Unit tests pass locally
- Test databases provisioned and accessible

**Exit Criteria:**
- All P1 test cases pass
- No critical or high-severity bugs open
- Entity extraction accuracy >= 85%
- Relationship accuracy >= 75%
- Query response time < 2s
- Ingestion speed < 5s per page

---

### 1.5 Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| NLP model accuracy below targets | Poor entity/relationship extraction | Test with multiple models; fine-tune on domain data |
| Neo4j performance degradation on large graphs | Slow queries | Benchmark with 10k+ entity graphs; add indexes |
| Document parsing failures | Ingestion errors | Test with malformed PDFs, encoding issues |
| LLM API rate limits | Query failures | Mock LLM in unit tests; test fallback behavior |

---

## 2. Test Cases

### 2.1 F1: Ingestion Pipeline

#### TC-F1-001 — Ingest PDF Document
- **Priority:** P1 (MVP)
- **Preconditions:** Valid PDF file available
- **Steps:**
  1. Invoke `second-brain ingest document.pdf`
  2. Verify response
- **Expected:** Returns ingestion ID; status shows "completed"; document stored in PostgreSQL
- **Validation:** Document retrievable via API

#### TC-F1-002 — Ingest Markdown Document
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest notes.md`
- **Expected:** Ingestion succeeds; markdown parsed into chunks

#### TC-F1-003 — Ingest HTML Document
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest page.html`
- **Expected:** HTML tags stripped; text content extracted and ingested

#### TC-F1-004 — Ingest Directory of Documents
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest --dir ./notes/`
- **Expected:** All supported files in directory ingested; count returned

#### TC-F1-005 — Ingest from URL
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest --url "https://example.com/article"`
- **Expected:** URL fetched; content ingested

#### TC-F1-006 — Ingest — Unsupported File Type
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain ingest image.png`
- **Expected:** Error message "Unsupported file type: .png"; exit code 1

#### TC-F1-007 — Ingest — Non-Existent File
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain ingest nonexistent.pdf`
- **Expected:** Error message "File not found"; exit code 1

#### TC-F1-008 — Ingest — Corrupted PDF
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain ingest corrupt.pdf`
- **Expected:** Error message "Failed to parse PDF"; exit code 1

#### TC-F1-009 — Ingest — Empty Document
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain ingest empty.md`
- **Expected:** Warning "Document is empty"; ingestion skipped

#### TC-F1-010 — Ingest — Very Large Document (100+ pages)
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest large-document.pdf`
- **Expected:** Document chunked intelligently; all chunks ingested; no timeout

#### TC-F1-011 — Ingest — Incremental Update
- **Priority:** P1 (Should Have v1.1)
- **Preconditions:** Document already ingested
- **Steps:**
  1. Modify document
  2. Re-ingest same document
- **Expected:** Only changed chunks re-ingested; unchanged content preserved

#### TC-F1-012 — Get Ingestion Status
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest document.pdf` → get ID
  2. Invoke `GET /api/ingest/:id`
- **Expected:** Returns status (pending/processing/completed/failed), progress percentage

#### TC-F1-013 — Remove Document
- **Priority:** P1
- **Steps:**
  1. Ingest document
  2. Invoke `DELETE /api/ingest/:id`
- **Expected:** Document and associated entities/relationships removed; success message

---

### 2.2 F2: Entity Extraction

#### TC-F2-001 — Extract Person Entities
- **Priority:** P1
- **Preconditions:** Document with person names ingested
- **Steps:**
  1. Query `GET /api/entities?type=person`
- **Expected:** Returns list of person entities with names, source documents

#### TC-F2-002 — Extract Organization Entities
- **Priority:** P1
- **Steps:**
  1. Query `GET /api/entities?type=organization`
- **Expected:** Returns list of organization entities

#### TC-F2-003 — Extract Location Entities
- **Priority:** P1
- **Steps:**
  1. Query `GET /api/entities?type=location`
- **Expected:** Returns list of location entities

#### TC-F2-004 — Extract Concept Entities
- **Priority:** P1
- **Steps:**
  1. Query `GET /api/entities?type=concept`
- **Expected:** Returns list of concept entities

#### TC-F2-005 — Entity Resolution — Deduplication
- **Priority:** P1 (Should Have v1.1)
- **Preconditions:** Multiple documents mention "John Doe" and "J. Doe"
- **Steps:**
  1. Ingest documents
  2. Query entities
- **Expected:** "John Doe" and "J. Doe" resolved to single entity (if same person)

#### TC-F2-006 — Entity Extraction Accuracy
- **Priority:** P1
- **Preconditions:** Document with known entities (ground truth)
- **Steps:**
  1. Ingest document
  2. Compare extracted entities to ground truth
- **Expected:** Precision >= 85%, Recall >= 85%

#### TC-F2-007 — Entity Extraction — Special Characters
- **Priority:** P2
- **Preconditions:** Document with names like "O'Brien", "Müller", "José"
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Special characters preserved in entity names

#### TC-F2-008 — Entity Extraction — Unicode
- **Priority:** P2
- **Preconditions:** Document with Chinese, Arabic, Japanese names
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Unicode entities extracted correctly

#### TC-F2-009 — Entity Extraction — Missing Entities
- **Priority:** P2
- **Preconditions:** Document with no recognizable entities
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Empty list returned; no crash

#### TC-F2-010 — Custom Entity Types
- **Priority:** P1
- **Preconditions:** Domain configured with custom types (e.g., "medication", "diagnosis")
- **Steps:**
  1. Ingest domain document
  2. Query custom entity type
- **Expected:** Custom entities extracted and returned

---

### 2.3 F3: Relationship Extraction

#### TC-F3-001 — Extract works_at Relationship
- **Priority:** P1
- **Preconditions:** Document stating "John works at Google"
- **Steps:**
  1. Ingest document
  2. Query `GET /api/entities/:john_id/relationships`
- **Expected:** Relationship `works_at` between John and Google entity

#### TC-F3-002 — Extract located_in Relationship
- **Priority:** P1
- **Steps:**
  1. Ingest document with location info
  2. Query relationships
- **Expected:** `located_in` relationships extracted

#### TC-F3-003 — Extract related_to Relationship
- **Priority:** P1
- **Steps:**
  1. Ingest document with related concepts
  2. Query relationships
- **Expected:** `related_to` relationships extracted

#### TC-F3-004 — Relationship Confidence Scoring
- **Priority:** P1 (Should Have v1.1)
- **Steps:**
  1. Ingest document
  2. Query relationships with confidence
- **Expected:** Each relationship has confidence score (0.0-1.0)

#### TC-F3-005 — Temporal Relationships
- **Priority:** P1
- **Preconditions:** Document with temporal info ("Before X, Y happened")
- **Steps:**
  1. Ingest document
  2. Query relationships
- **Expected:** `before`, `after`, `during` relationships extracted

#### TC-F3-006 — Relationship Accuracy
- **Priority:** P1
- **Preconditions:** Document with known relationships (ground truth)
- **Steps:**
  1. Ingest document
  2. Compare extracted relationships to ground truth
- **Expected:** Precision >= 75%, Recall >= 75%

#### TC-F3-007 — Conflicting Relationships
- **Priority:** P2
- **Preconditions:** Documents with conflicting info (e.g., "John works at Google" vs "John left Google")
- **Steps:**
  1. Ingest both documents
  2. Query relationships
- **Expected:** Both relationships stored with source attribution; conflict flagged

#### TC-F3-008 — Relationship Extraction — No Relationships Found
- **Priority:** P2
- **Preconditions:** Document with entities but no clear relationships
- **Steps:**
  1. Ingest document
  2. Query relationships
- **Expected:** Empty list returned; no crash

---

### 2.4 F4: Knowledge Graph Storage

#### TC-F4-001 — Neo4j Node Creation
- **Priority:** P1
- **Steps:**
  1. Ingest document with entities
  2. Query Neo4j directly
- **Expected:** Entity nodes created with correct labels and properties

#### TC-F4-002 — Neo4j Relationship Creation
- **Priority:** P1
- **Steps:**
  1. Ingest document with relationships
  2. Query Neo4j directly
- **Expected:** Relationships created between correct nodes with properties

#### TC-F4-003 — PostgreSQL Document Storage
- **Priority:** P1
- **Steps:**
  1. Ingest document
  2. Query PostgreSQL
- **Expected:** Document stored with metadata (filename, ingestion date, chunks)

#### TC-F4-004 — pgvector Semantic Search
- **Priority:** P1 (Should Have v1.1)
- **Steps:**
  1. Ingest multiple documents
  2. Query with semantic similarity
- **Expected:** Most relevant documents returned based on meaning, not just keywords

#### TC-F4-005 — Redis Caching
- **Priority:** P1
- **Steps:**
  1. Run query
  2. Run same query again
- **Expected:** Second query served from cache; faster response

#### TC-F4-006 — Graph Query — Entity with Relationships
- **Priority:** P1
- **Steps:**
  1. Invoke `GET /api/entities/:id`
- **Expected:** Returns entity with all relationships and connected entities

#### TC-F4-007 — Graph Query — Depth Traversal
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain entity <id> --depth 2`
- **Expected:** Returns entity and all entities within 2 hops

#### TC-F4-008 — Graph Visualization Data
- **Priority:** P1
- **Steps:**
  1. Invoke `GET /api/graph`
- **Expected:** Returns nodes and edges in visualization-ready format

#### TC-F4-009 — Large Graph Performance (10k+ entities)
- **Priority:** P1
- **Preconditions:** Graph with 10,000+ entities and relationships
- **Steps:**
  1. Run graph traversal query
- **Expected:** Query completes < 2s; no timeout

---

### 2.5 F5: Query Engine

#### TC-F5-001 — Natural Language Query — Simple
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain query "Who works at Google?"`
- **Expected:** Returns list of people who work at Google

#### TC-F5-002 — Natural Language Query — Complex
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain query "What projects is John working on?"`
- **Expected:** Returns projects associated with John

#### TC-F5-003 — Natural Language Query — Multi-hop
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain query "Who does John report to?"`
- **Expected:** Traverses graph to find John's manager

#### TC-F5-004 — Query by Entity and Relationship
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain query --entity "John Doe" --relationship works_at`
- **Expected:** Returns organizations where John works

#### TC-F5-005 — Query Response Time
- **Priority:** P1
- **Steps:**
  1. Measure time for `second-brain query "Who works at Google?"`
- **Expected:** Response < 2 seconds

#### TC-F5-006 — Query Accuracy
- **Priority:** P1
- **Preconditions:** Known graph with known answers
- **Steps:**
  1. Run set of test queries
  2. Compare results to expected answers
- **Expected:** Accuracy >= 80%

#### TC-F5-007 — Query Explanation
- **Priority:** P1 (Should Have v1.1)
- **Steps:**
  1. Invoke `second-brain query "Who works at Google?" --explain`
- **Expected:** Returns answer with explanation of how it was derived (graph path)

#### TC-F5-008 — Query — No Results
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain query "Who works at NonExistentCorp?"`
- **Expected:** Returns "No results found"; exit code 0

#### TC-F5-009 — Query — Ambiguous
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain query "Tell me about Apple"`
- **Expected:** Returns results for both Apple Inc. and apple (fruit) with disambiguation

#### TC-F5-010 — Query — Empty Graph
- **Priority:** P2
- **Preconditions:** No documents ingested
- **Steps:**
  1. Invoke `second-brain query "Who works at Google?"`
- **Expected:** Returns "No data available. Ingest documents first."

---

### 2.6 F6: API & CLI

#### TC-API-001 — POST /api/ingest
- **Priority:** P1
- **Steps:**
  1. Send POST with document file
- **Expected:** Returns 202 with ingestion ID

#### TC-API-002 — GET /api/ingest/:id
- **Priority:** P1
- **Steps:**
  1. Send GET with valid ingestion ID
- **Expected:** Returns 200 with status object

#### TC-API-003 — POST /api/query
- **Priority:** P1
- **Steps:**
  1. Send POST with `{"query": "Who works at Google?"}`
- **Expected:** Returns 200 with results array

#### TC-API-004 — GET /api/entities
- **Priority:** P1
- **Steps:**
  1. Send GET with query params `?type=person`
- **Expected:** Returns 200 with entities array

#### TC-API-005 — GET /api/entities/:id
- **Priority:** P1
- **Steps:**
  1. Send GET with valid entity ID
- **Expected:** Returns 200 with entity and relationships

#### TC-API-006 — GET /api/graph
- **Priority:** P1
- **Steps:**
  1. Send GET
- **Expected:** Returns 200 with nodes and edges

#### TC-API-007 — DELETE /api/ingest/:id
- **Priority:** P1
- **Steps:**
  1. Send DELETE with valid ingestion ID
- **Expected:** Returns 200 with success message

#### TC-API-008 — API Error Handling — Invalid JSON
- **Priority:** P2
- **Steps:**
  1. Send POST with malformed JSON
- **Expected:** Returns 400 with error message

#### TC-API-009 — API Error Handling — Missing Required Field
- **Priority:** P2
- **Steps:**
  1. Send POST /api/query without query field
- **Expected:** Returns 400 with "query is required"

#### TC-API-010 — API Error Handling — Not Found
- **Priority:** P2
- **Steps:**
  1. Send GET /api/entities/nonexistent-id
- **Expected:** Returns 404 with "Entity not found"

#### TC-CLI-001 — CLI No Arguments
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain`
- **Expected:** Help text displayed

#### TC-CLI-002 — CLI Help Flag
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain --help`
- **Expected:** Help text displayed; exit code 0

#### TC-CLI-003 — CLI Version Flag
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain --version`
- **Expected:** Version number displayed; exit code 0

#### TC-CLI-004 — CLI Stats
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain stats`
- **Expected:** Returns entity count, relationship count, document count

#### TC-CLI-005 — CLI Health Check
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain health`
- **Expected:** Returns health status of all components (Neo4j, PostgreSQL, Redis)

#### TC-CLI-006 — CLI JSON Output
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain entities --type person`
  2. Parse stdout as JSON
- **Expected:** Valid JSON output

#### TC-CLI-007 — CLI Exit Code on Success
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain stats`; check `$?`
- **Expected:** Exit code 0

#### TC-CLI-008 — CLI Exit Code on Error
- **Priority:** P1
- **Steps:**
  1. Invoke `second-brain ingest nonexistent.pdf`; check `$?`
- **Expected:** Exit code 1

---

### 2.7 Edge Cases

#### TC-EDGE-001 — Large Document (100+ pages)
- **Priority:** P1
- **Preconditions:** 200-page PDF document
- **Steps:**
  1. Ingest document
  2. Verify all pages processed
- **Expected:** All pages chunked and ingested; no memory overflow

#### TC-EDGE-002 — Conflicting Information
- **Priority:** P1
- **Preconditions:** Two documents with conflicting facts
- **Steps:**
  1. Ingest both documents
  2. Query the conflicting fact
- **Expected:** Both facts returned with source attribution; conflict indicated

#### TC-EDGE-003 — Missing Entities
- **Priority:** P1
- **Preconditions:** Document with pronouns but no named entities ("He went to the store")
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** System handles gracefully; no crash; may use coreference resolution

#### TC-EDGE-004 — Special Characters
- **Priority:** P1
- **Preconditions:** Document with special chars: `O'Brien`, `Müller`, `José`, `François`
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Special characters preserved in entity names

#### TC-EDGE-005 — Unicode Characters
- **Priority:** P1
- **Preconditions:** Document with Chinese, Arabic, Japanese, Korean text
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Unicode entities extracted correctly

#### TC-EDGE-006 — Very Large Graph (10k+ entities)
- **Priority:** P1
- **Preconditions:** Graph with 10,000+ entities
- **Steps:**
  1. Run complex multi-hop query
- **Expected:** Query completes < 2s; results accurate

#### TC-EDGE-007 — Very Large Graph (100k+ entities)
- **Priority:** P2
- **Preconditions:** Graph with 100,000+ entities
- **Steps:**
  1. Run graph traversal
- **Expected:** Query completes < 5s; no timeout

#### TC-EDGE-008 — Empty Document
- **Priority:** P2
- **Steps:**
  1. Ingest empty file
- **Expected:** Warning message; no crash

#### TC-EDGE-009 — Binary File Disguised as Text
- **Priority:** P2
- **Steps:**
  1. Ingest binary file with .txt extension
- **Expected:** Error message; graceful handling

#### TC-EDGE-010 — Very Long Entity Name
- **Priority:** P2
- **Preconditions:** Document with 500+ character entity name
- **Steps:**
  1. Ingest document
  2. Query entity
- **Expected:** Entity stored correctly; no truncation

#### TC-EDGE-011 — Circular Relationships
- **Priority:** P2
- **Preconditions:** A works_at B, B employs A
- **Steps:**
  1. Ingest document
  2. Query graph
- **Expected:** Circular relationship handled; no infinite loop

#### TC-EDGE-012 — Duplicate Document Ingestion
- **Priority:** P2
- **Steps:**
  1. Ingest same document twice
- **Expected:** Duplicate detection; no duplicate entities (or merged)

#### TC-EDGE-013 — SQL Injection in Query
- **Priority:** P2
- **Steps:**
  1. Invoke `second-brain query "'; DROP TABLE entities; --"`
- **Expected:** Input sanitized; no data loss

#### TC-EDGE-014 — XSS in Document Content
- **Priority:** P2
- **Preconditions:** Document with `<script>alert('xss')</script>`
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Script tags stripped or stored as plain text

#### TC-EDGE-015 — Network Failure During Ingestion
- **Priority:** P2
- **Steps:**
  1. Simulate network failure during URL ingestion
- **Expected:** Error message; retry logic; graceful failure

#### TC-EDGE-016 — Concurrent Ingestion
- **Priority:** P2
- **Steps:**
  1. Ingest 10 documents simultaneously
- **Expected:** All documents ingested; no data corruption

#### TC-EDGE-017 — Very Short Document (1 word)
- **Priority:** P2
- **Steps:**
  1. Ingest document with single word
- **Expected:** Ingested successfully; entity extracted if applicable

#### TC-EDGE-018 — Document with Only Numbers
- **Priority:** P2
- **Steps:**
  1. Ingest document with only numbers and symbols
- **Expected:** Ingested; no entities extracted; no crash

#### TC-EDGE-019 — Mixed Language Document
- **Priority:** P2
- **Preconditions:** Document with English, Spanish, French mixed
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Entities from all languages extracted

#### TC-EDGE-020 — Emoji in Document
- **Priority:** P2
- **Preconditions:** Document with emoji: "Project 🚀 launched by Elon 👨‍🚀"
- **Steps:**
  1. Ingest document
  2. Query entities
- **Expected:** Emoji handled gracefully; entities extracted

---

### 2.8 Performance Tests

#### TC-PERF-001 — Ingestion Speed (per page)
- **Priority:** P1
- **Steps:**
  1. Ingest 10-page PDF
  2. Measure time per page
- **Expected:** < 5 seconds per page

#### TC-PERF-002 — Query Response Time (Simple)
- **Priority:** P1
- **Steps:**
  1. Measure time for simple query
- **Expected:** < 2 seconds

#### TC-PERF-003 — Query Response Time (Complex Multi-hop)
- **Priority:** P1
- **Steps:**
  1. Measure time for 3-hop graph traversal
- **Expected:** < 2 seconds

#### TC-PERF-004 — Entity Extraction Accuracy
- **Priority:** P1
- **Preconditions:** Ground truth dataset with 100+ documents
- **Steps:**
  1. Run entity extraction
  2. Calculate precision, recall, F1
- **Expected:** F1 >= 85%

#### TC-PERF-005 — Relationship Extraction Accuracy
- **Priority:** P1
- **Preconditions:** Ground truth dataset
- **Steps:**
  1. Run relationship extraction
  2. Calculate precision, recall, F1
- **Expected:** F1 >= 75%

#### TC-PERF-006 — Graph Query Accuracy
- **Priority:** P1
- **Preconditions:** Known graph with known answers
- **Steps:**
  1. Run 50 test queries
  2. Calculate accuracy
- **Expected:** >= 80% correct answers

#### TC-PERF-007 — Concurrent Query Load
- **Priority:** P2
- **Steps:**
  1. Run 100 concurrent queries
- **Expected:** All queries complete; no errors; avg response < 3s

#### TC-PERF-008 — Memory Usage (Large Graph)
- **Priority:** P2
- **Preconditions:** Graph with 50k+ entities
- **Steps:**
  1. Monitor memory during query
- **Expected:** Memory usage < 2GB

#### TC-PERF-009 — Cache Hit Rate
- **Priority:** P2
- **Steps:**
  1. Run repeated queries
  2. Measure cache hit rate
- **Expected:** > 70% cache hit rate for repeated queries

#### TC-PERF-010 — Ingestion Throughput
- **Priority:** P2
- **Steps:**
  1. Ingest 100 documents
  2. Measure total time
- **Expected:** Average < 5s per page across all documents

---

### 2.9 Security Tests

#### TC-SEC-001 — Input Sanitization (Query)
- **Priority:** P1
- **Steps:**
  1. Send query with SQL injection attempt
- **Expected:** Input sanitized; no data loss

#### TC-SEC-002 — Input Sanitization (Document)
- **Priority:** P1
- **Steps:**
  1. Ingest document with malicious content
- **Expected:** Content stored safely; no script execution

#### TC-SEC-003 — API Authentication
- **Priority:** P1
- **Steps:**
  1. Send API request without auth token
- **Expected:** Returns 401 Unauthorized

#### TC-SEC-004 — API Authorization
- **Priority:** P1
- **Steps:**
  1. Send request with invalid token
- **Expected:** Returns 403 Forbidden

#### TC-SEC-005 — Credential Storage
- **Priority:** P1
- **Steps:**
  1. Inspect credential files
- **Expected:** Credentials encrypted at rest

#### TC-SEC-006 — Token Not Logged
- **Priority:** P1
- **Steps:**
  1. Enable debug logging
  2. Make authenticated request
  3. Check logs
- **Expected:** Auth tokens do NOT appear in logs

#### TC-SEC-007 — Rate Limiting
- **Priority:** P2
- **Steps:**
  1. Send 1000 requests in 1 minute
- **Expected:** Rate limited after threshold; returns 429

#### TC-SEC-008 — CORS Configuration
- **Priority:** P2
- **Steps:**
  1. Send request from unauthorized origin
- **Expected:** CORS headers block request

---

## 3. Test Case Summary

| Category | Count | P1 (Critical) | P2 (Normal) |
|----------|-------|---------------|-------------|
| F1: Ingestion Pipeline | 13 | 8 | 5 |
| F2: Entity Extraction | 10 | 6 | 4 |
| F3: Relationship Extraction | 8 | 5 | 3 |
| F4: Knowledge Graph Storage | 9 | 7 | 2 |
| F5: Query Engine | 10 | 7 | 3 |
| F6: API & CLI | 18 | 12 | 6 |
| Edge Cases | 20 | 6 | 14 |
| Performance | 10 | 6 | 4 |
| Security | 8 | 5 | 3 |
| **TOTAL** | **106** | **62** | **44** |

---

## 4. Test Execution Order

1. **Sprint 1 (MVP):** F1 (Ingestion) + F2 (Entity Extraction) + F4 (Graph Storage) + F6 (API/CLI)
2. **Sprint 2 (v1.1):** F3 (Relationships) + F5 (Query Engine) + Edge Cases
3. **Sprint 3 (Hardening):** Performance + Security + Edge Cases

---

## 5. Defect Severity Definitions

| Severity | Definition | Example |
|----------|------------|---------|
| **S1 — Critical** | Data loss, security breach, complete feature unusable | Document ingestion loses data; auth bypass |
| **S2 — Major** | Feature broken, no workaround | Entity extraction returns empty; query fails |
| **S3 — Minor** | Feature works but incorrect behavior | Wrong exit code; slow response on cache miss |
| **S4 — Trivial** | Cosmetic, typo, minor UX | Help text formatting; inconsistent error message |

---

## 6. Test Fixtures Required

### 6.1 Sample Documents
- `sample.pdf` — 5-page PDF with known entities
- `sample.md` — Markdown with structured content
- `sample.html` — HTML page with mixed content
- `large-document.pdf` — 200-page PDF for performance testing
- `empty.md` — Empty markdown file
- `corrupt.pdf` — Corrupted PDF file
- `unicode.md` — Document with Unicode characters
- `special-chars.md` — Document with special characters
- `conflicting.md` — Document with conflicting facts
- `mixed-language.md` — Document with multiple languages

### 6.2 Ground Truth Data
- `ground-truth-entities.json` — Expected entities for sample documents
- `ground-truth-relationships.json` — Expected relationships
- `ground-truth-queries.json` — Test queries with expected answers

### 6.3 Graph Data
- `small-graph.cypher` — 100 entities, 200 relationships
- `large-graph.cypher` — 10,000 entities, 20,000 relationships
- `xlarge-graph.cypher` — 100,000 entities, 200,000 relationships

---

*End of Test Plan & Test Cases*
