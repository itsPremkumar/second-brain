# Second Brain — System Architecture

**Version:** 1.0
**Author:** Architect (@architect)
**Date:** 2026-01-19
**Status:** In Progress — Awaiting Implementation
**Source PRD:** `C:\one\PRD-second-brain.md`

---

## 1. Executive Summary

Second Brain is an AI-powered knowledge graph system that automatically extracts entities and relationships from documents, emails, notes, and web content — then enables natural language queries against your personal knowledge graph.

This document defines the system architecture: NLP pipeline, Neo4j graph data model, entity resolution strategy, API contracts, data flow, and deployment topology.

---

## 2. System Architecture Overview

### 2.1 High-Level Architecture Diagram

```
                          ┌─────────────────────────────────────────────┐
                          │           Hermes AI Agent                  │
                          │    (natural language query interface)       │
                          └───────────────────┬─────────────────────────┘
                                              │ MCP Tools / CLI
                                              ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        REST API Gateway (Fastify)                            │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │              Auth / Rate Limiting / Request Validation                 │ │
│  └────────────────────────────┬───────────────────────────────────────────┘ │
│                               │                                              │
│  ┌────────────────────────────▼───────────────────────────────────────────┐ │
│  │                    Core Service Layer                                   │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │ │
│  │  │  Ingestion   │  │    Query     │  │   Entity     │  │  NLP       │ │ │
│  │  │  Service     │  │   Engine     │  │  Resolver    │  │  Pipeline  │ │ │
│  │  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └─────┬──────┘ │ │
│  └─────────┼─────────────────┼─────────────────┼────────────────┼────────┘ │
│            │                 │                 │                │           │
│  ┌─────────▼─────────────────▼─────────────────▼────────────────▼────────┐ │
│  │                  Data Access Layer                                     │ │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐    │ │
│  │  │  Neo4j Driver    │  │  PostgreSQL      │  │  Redis Client    │    │ │
│  │  │  (Cypher)        │  │  (SQL/pgvector)  │  │  (Cache)         │    │ │
│  │  └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘    │ │
│  └───────────┼─────────────────────┼─────────────────────┼───────────────┘ │
│              │                     │                     │                  │
└──────────────┼─────────────────────┼─────────────────────┼──────────────────┘
               │                     │                     │
               ▼                     ▼                     ▼
     ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
     │      Neo4j       │  │   PostgreSQL     │  │      Redis       │
     │   (Graph DB)     │  │  (Documents +    │  │    (Cache)       │
     │                  │  │   pgvector)      │  │                  │
     └──────────────────┘  └──────────────────┘  └──────────────────┘
               ▲
               │
     ┌─────────┴─────────┐
     │   NLP Pipeline    │
     │  (Python/FastAPI) │
     │                   │
     │  ┌─────────────┐  │
     │  │   spaCy     │  │
     │  │   (NER)     │  │
     │  └─────────────┘  │
     │  ┌─────────────┐  │
     │  │ HuggingFace │  │
     │  │ Transformers│  │
     │  └─────────────┘  │
     │  ┌─────────────┐  │
     │  │  Ollama     │  │
     │  │  (LLM)      │  │
     │  └─────────────┘  │
     └───────────────────┘
```

### 2.2 Module Boundaries

| Module | Responsibility | Depends On |
|--------|---------------|------------|
| **API Gateway** | Request routing, auth, rate limiting, validation | Service Layer |
| **Ingestion Service** | Document parsing, chunking, deduplication | NLP Pipeline, PostgreSQL |
| **Query Engine** | NL-to-Cypher, graph traversal, semantic search | Neo4j, pgvector, Redis |
| **Entity Resolver** | Entity deduplication, merging, canonicalization | Neo4j, NLP Pipeline |
| **NLP Pipeline** | NER, relationship extraction, embedding generation | spaCy, Transformers, Ollama |
| **Data Access Layer** | Database drivers, connection pooling, query building | Neo4j, PostgreSQL, Redis |

---

## 3. Neo4j Graph Data Model

### 3.1 Node Labels (Entity Types)

```cypher
// Core entity nodes
(:Entity {
  id: string,           // UUID v4
  name: string,         // canonical name
  type: string,         // 'Person' | 'Organization' | 'Location' | 'Concept' | 'Event' | 'Document'
  aliases: string[],    // alternative names
  embedding: float[],   // vector embedding (pgvector or Neo4j vector index)
  confidence: float,    // 0.0 - 1.0
  metadata: map,        // type-specific metadata
  source_ids: string[], // references to source documents
  created_at: datetime,
  updated_at: datetime
})

// Document nodes (source material)
(:Document {
  id: string,           // UUID v4
  title: string,
  content: string,      // full text content
  content_hash: string, // SHA-256 for dedup
  source_type: string,  // 'pdf' | 'markdown' | 'html' | 'email' | 'note' | 'url'
  source_url: string,   // original URL if applicable
  chunk_ids: string[],  // references to chunks
  metadata: map,        // author, date, tags, etc.
  ingested_at: datetime,
  updated_at: datetime
})

// Chunk nodes (for semantic search)
(:Chunk {
  id: string,           // UUID v4
  text: string,         // chunk content
  index: number,        // position in document
  embedding: float[],   // vector embedding for semantic search
  token_count: number,  // approximate token count
  document_id: string,  // parent document
  metadata: map         // page number, section, etc.
})

// Custom entity types (per domain)
(:Person:Entity {      // inherits Entity properties
  email: string,
  phone: string,
  job_title: string,
  organization: string
})

(:Organization:Entity {
  industry: string,
  founded: date,
  headquarters: string
})

(:Location:Entity {
  latitude: float,
  longitude: float,
  address: string
})

(:Event:Entity {
  start_date: datetime,
  end_date: datetime,
  location: string
})

(:Concept:Entity {
  domain: string,       // 'technology' | 'science' | 'business' | etc.
  definition: string
})
```

### 3.2 Relationship Types

```cypher
// Core relationships
(:Entity)-[:RELATES_TO {
  confidence: float,    // 0.0 - 1.0
  evidence: string,     // text snippet supporting this relationship
  source_ids: string[], // source documents
  extracted_at: datetime,
  metadata: map
}]->(:Entity)

// Semantic relationships (extracted)
(:Entity)-[:WORKS_AT {
  confidence: float,
  evidence: string,
  source_ids: string[],
  start_date: date,
  end_date: date
}]->(:Organization)

(:Entity)-[:LOCATED_IN {
  confidence: float,
  evidence: string
}]->(:Location)

(:Entity)-[:KNOWS {
  confidence: float,
  evidence: string
}]->(:Entity)

(:Entity)-[:PART_OF {
  confidence: float,
  evidence: string
}]->(:Entity)

// Document relationships
(:Document)-[:CONTAINS {
  chunk_index: number
}]->(:Chunk)

(:Chunk)-[:MENTIONS {
  confidence: float,
  offset: number,       // character offset in chunk
  length: number
}]->(:Entity)

(:Chunk)-[:SIMILAR_TO {
  score: float          // cosine similarity
}]->(:Chunk)

// Temporal relationships
(:Event)-[:BEFORE]->(:Event)
(:Event)-[:AFTER]->(:Event)
(:Event)-[:DURING]->(:Event)

// Hierarchical relationships
(:Concept)-[:SUBCLASS_OF]->(:Concept)
(:Concept)-[:RELATED_TO {
  confidence: float
}]->(:Concept)

// Entity resolution relationships
(:Entity)-[:SAME_AS {
  confidence: float,    // merge confidence
  resolution_method: string, // 'exact' | 'fuzzy' | 'embedding' | 'manual'
  merged_at: datetime
}]->(:Entity)
```

### 3.3 Graph Schema Visualization

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Knowledge Graph Schema                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌──────────┐    WORKS_AT     ┌──────────┐                                │
│   │  :Person  │────────────────►│:Organization│                              │
│   │          │                 │            │                                │
│   └────┬─────┘                 └─────┬──────┘                                │
│        │                             │                                      │
│        │ KNOWS                       │ LOCATED_IN                            │
│        ▼                             ▼                                      │
│   ┌──────────┐                 ┌──────────┐                                │
│   │  :Person  │                 │:Location  │                                │
│   │          │                 │            │                                │
│   └──────────┘                 └──────────┘                                │
│                                                                             │
│   ┌──────────┐    RELATES_TO   ┌──────────┐                                │
│   │:Concept  │◄──────────────►│:Concept   │                                │
│   │          │                 │            │                                │
│   └────┬─────┘                 └─────┬──────┘                                │
│        │                             │                                      │
│        │ SUBCLASS_OF                 │ PART_OF                              │
│        ▼                             ▼                                      │
│   ┌──────────┐                 ┌──────────┐                                │
│   │:Concept  │                 │:Entity   │                                │
│   │          │                 │            │                                │
│   └──────────┘                 └─────┬──────┘                                │
│                                      │                                      │
│                                      │ MENTIONS                              │
│                                      ▼                                      │
│   ┌──────────┐    CONTAINS     ┌──────────┐    SIMILAR_TO    ┌──────────┐  │
│   │:Document  │───────────────►│:Chunk    │◄──────────────►│:Chunk    │  │
│   │          │                 │          │                 │            │  │
│   └──────────┘                 └──────────┘                 └──────────┘  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.4 Neo4j Indexes and Constraints

```cypher
// Constraints (uniqueness)
CREATE CONSTRAINT entity_id IF NOT EXISTS
  FOR (e:Entity) REQUIRE e.id IS UNIQUE;

CREATE CONSTRAINT document_id IF NOT EXISTS
  FOR (d:Document) REQUIRE d.id IS UNIQUE;

CREATE CONSTRAINT chunk_id IF NOT EXISTS
  FOR (c:Chunk) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT entity_name_type IF NOT EXISTS
  FOR (e:Entity) REQUIRE (e.name, e.type) IS UNIQUE;

// Indexes for performance
CREATE INDEX entity_name_idx IF NOT EXISTS
  FOR (e:Entity) ON (e.name);

CREATE INDEX entity_type_idx IF NOT EXISTS
  FOR (e:Entity) ON (e.type);

CREATE INDEX entity_embedding_idx IF NOT EXISTS
  FOR (e:Entity) ON (e.embedding);

CREATE INDEX document_hash_idx IF NOT EXISTS
  FOR (d:Document) ON (d.content_hash);

CREATE INDEX chunk_document_idx IF NOT EXISTS
  FOR (c:Chunk) ON (c.document_id);

CREATE INDEX chunk_embedding_idx IF NOT EXISTS
  FOR (c:Chunk) ON (c.embedding);

// Full-text index for text search
CREATE FULLTEXT INDEX entity_search IF NOT EXISTS
  FOR (e:Entity) ON EACH [e.name, e.aliases];

CREATE FULLTEXT INDEX chunk_search IF NOT EXISTS
  FOR (c:Chunk) ON EACH [c.text];

// Vector index for semantic search (Neo4j 5.x+)
CREATE VECTOR INDEX entity_embedding_vec IF NOT EXISTS
  FOR (e:Entity) ON (e.embedding)
  OPTIONS {indexConfig: {
    `vector.dimensions`: 768,
    `vector.similarity_function`: 'cosine'
  }};

CREATE VECTOR INDEX chunk_embedding_vec IF NOT EXISTS
  FOR (c:Chunk) ON (c.embedding)
  OPTIONS {indexConfig: {
    `vector.dimensions`: 768,
    `vector.similarity_function`: 'cosine'
  }};
```

### 3.5 Example Graph Data

```cypher
// Create sample graph
CREATE (john:Person:Entity {
  name: 'John Doe',
  type: 'Person',
  aliases: ['J. Doe', 'John D.'],
  email: 'john@example.com',
  job_title: 'Software Engineer',
  confidence: 0.95
})

CREATE (acme:Organization:Entity {
  name: 'Acme Corp',
  type: 'Organization',
  aliases: ['Acme'],
  industry: 'Technology',
  confidence: 0.90
})

CREATE (sf:Location:Entity {
  name: 'San Francisco',
  type: 'Location',
  aliases: ['SF'],
  latitude: 37.7749,
  longitude: -122.4194,
  confidence: 0.98
})

CREATE (doc:Document {
  title: 'Engineering Team Update',
  content_hash: 'abc123...',
  source_type: 'markdown',
  ingested_at: datetime()
})

CREATE (chunk:Chunk {
  text: 'John Doe works at Acme Corp in San Francisco.',
  index: 0,
  token_count: 12
})

CREATE (chunk)-[:MENTIONS {confidence: 0.95, offset: 0, length: 8}]->(john)
CREATE (chunk)-[:MENTIONS {confidence: 0.90, offset: 22, length: 9}]->(acme)
CREATE (chunk)-[:MENTIONS {confidence: 0.88, offset: 35, length: 13}]->(sf)
CREATE (doc)-[:CONTAINS {chunk_index: 0}]->(chunk)

CREATE (john)-[:WORKS_AT {
  confidence: 0.92,
  evidence: 'John Doe works at Acme Corp',
  start_date: date('2020-01-15')
}]->(acme)

CREATE (acme)-[:LOCATED_IN {
  confidence: 0.88,
  evidence: 'Acme Corp in San Francisco'
}]->(sf)
```

---

## 4. NLP Pipeline Architecture

### 4.1 Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          NLP Pipeline (Python)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Stage 1: Preprocessing                        │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│  │  │  Document   │  │   Text      │  │   Language  │  │  Token    │  │   │
│  │  │  Parser     │──►│   Cleaner   │──►│   Detection │──►│  Counter  │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Stage 2: Chunking                             │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │  Recursive  │  │   Overlap   │  │   Token     │                │   │
│  │  │  Splitter   │──►│   Window    │──►│   Budget    │                │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Stage 3: NER Extraction                       │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │   spaCy     │  │  Custom     │  │  Entity     │                │   │
│  │  │   NER       │──►│  Rules      │──►│  Linking    │                │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Stage 4: Relationship Extraction              │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │  Dependency │  │  LLM-based  │  │  Confidence │                │   │
│  │  │  Parsing    │──►│  Relations  │──►│  Scoring    │                │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Stage 5: Embedding                            │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │  Sentence   │  │  Entity     │  │  Vector     │                │   │
│  │  │  Transformers│──►│  Context    │──►│  Store      │                │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 NLP Pipeline Components

```python
# src/nlp/pipeline.py

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import spacy
from transformers import pipeline, AutoTokenizer, AutoModel
import numpy as np

@dataclass
class ExtractedEntity:
    id: str
    name: str
    type: str  # 'Person', 'Organization', 'Location', 'Concept', 'Event'
    confidence: float
    offset: int  # character offset in text
    length: int
    context: str  # surrounding text
    metadata: Dict[str, Any]

@dataclass
class ExtractedRelationship:
    source: ExtractedEntity
    target: ExtractedEntity
    relation_type: str  # 'WORKS_AT', 'LOCATED_IN', 'KNOWS', 'RELATES_TO', etc.
    confidence: float
    evidence: str  # text snippet
    metadata: Dict[str, Any]

@dataclass
class ChunkResult:
    text: str
    index: int
    token_count: int
    embedding: np.ndarray
    entities: List[ExtractedEntity]
    relationships: List[ExtractedRelationship]

@dataclass
class PipelineResult:
    document_id: str
    chunks: List[ChunkResult]
    entities: List[ExtractedEntity]
    relationships: List[ExtractedRelationship]
    processing_time_ms: float

class NLPPipeline:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.nlp = spacy.load(config.get('spacy_model', 'en_core_web_trf'))
        self.ner_pipeline = pipeline(
            'ner',
            model=config.get('ner_model', 'dslim/bert-base-NER'),
            aggregation_strategy='simple'
        )
        self.embedding_tokenizer = AutoTokenizer.from_pretrained(
            config.get('embedding_model', 'sentence-transformers/all-mpnet-base-v2')
        )
        self.embedding_model = AutoModel.from_pretrained(
            config.get('embedding_model', 'sentence-transformers/all-mpnet-base-v2')
        )
        self.relation_extractor = RelationExtractor(config)
        self.entity_resolver = EntityResolver(config)

    async def process_document(self, document: str, metadata: Dict) -> PipelineResult:
        """Process a document through the full NLP pipeline."""
        # Stage 1: Preprocessing
        cleaned = self.preprocess(document)

        # Stage 2: Chunking
        chunks = self.chunk_text(cleaned)

        # Stage 3-5: Process each chunk
        chunk_results = []
        all_entities = []
        all_relationships = []

        for chunk in chunks:
            entities = await self.extract_entities(chunk)
            relationships = await self.extract_relationships(chunk, entities)
            embedding = self.embed_text(chunk.text)

            # Resolve entities against existing graph
            resolved = await self.entity_resolver.resolve(entities)

            chunk_results.append(ChunkResult(
                text=chunk.text,
                index=chunk.index,
                token_count=chunk.token_count,
                embedding=embedding,
                entities=resolved,
                relationships=relationships
            ))
            all_entities.extend(resolved)
            all_relationships.extend(relationships)

        return PipelineResult(
            document_id=metadata.get('id'),
            chunks=chunk_results,
            entities=all_entities,
            relationships=all_relationships,
            processing_time_ms=0
        )

    def preprocess(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = ' '.join(text.split())
        # Normalize unicode
        import unicodedata
        text = unicodedata.normalize('NFKC', text)
        return text

    def chunk_text(self, text: str) -> List[ChunkResult]:
        """Split text into overlapping chunks with token budget."""
        max_tokens = self.config.get('max_chunk_tokens', 512)
        overlap = self.config.get('chunk_overlap', 50)

        # Use spaCy for sentence boundary detection
        doc = self.nlp(text)
        chunks = []
        current_chunk = []
        current_tokens = 0

        for sent in doc.sents:
            sent_tokens = len(sent)
            if current_tokens + sent_tokens > max_tokens and current_chunk:
                chunks.append(' '.join(current_chunk))
                # Keep overlap sentences
                overlap_sentences = current_chunk[-2:] if len(current_chunk) >= 2 else current_chunk
                current_chunk = overlap_sentences + [sent.text]
                current_tokens = sum(len(s.split()) for s in current_chunk)
            else:
                current_chunk.append(sent.text)
                current_tokens += sent_tokens

        if current_chunk:
            chunks.append(' '.join(current_chunk))

        return [
            ChunkResult(
                text=chunk,
                index=i,
                token_count=len(chunk.split()),
                embedding=np.array([]),
                entities=[],
                relationships=[]
            )
            for i, chunk in enumerate(chunks)
        ]

    async def extract_entities(self, chunk: ChunkResult) -> List[ExtractedEntity]:
        """Extract named entities using spaCy + Transformers ensemble."""
        entities = []

        # spaCy NER
        doc = self.nlp(chunk.text)
        for ent in doc.ents:
            entities.append(ExtractedEntity(
                id='',
                name=ent.text,
                type=self.map_spacy_label(ent.label_),
                confidence=0.8,
                offset=ent.start_char,
                length=ent.end_char - ent.start_char,
                context=chunk.text[max(0, ent.start_char-50):ent.end_char+50],
                metadata={'source': 'spacy'}
            ))

        # Transformers NER (ensemble)
        hf_entities = self.ner_pipeline(chunk.text)
        for ent in hf_entities:
            entities.append(ExtractedEntity(
                id='',
                name=ent['word'],
                type=self.map_hf_label(ent['entity_group']),
                confidence=ent['score'],
                offset=ent['start'],
                length=ent['end'] - ent['start'],
                context=chunk.text[max(0, ent['start']-50):ent['end']+50],
                metadata={'source': 'huggingface'}
            ))

        # Deduplicate overlapping entities
        return self.deduplicate_entities(entities)

    async def extract_relationships(
        self,
        chunk: ChunkResult,
        entities: List[ExtractedEntity]
    ) -> List[ExtractedRelationship]:
        """Extract relationships between entities."""
        return await self.relation_extractor.extract(chunk.text, entities)

    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding vector for text."""
        inputs = self.embedding_tokenizer(
            text,
            return_tensors='pt',
            padding=True,
            truncation=True,
            max_length=512
        )
        outputs = self.embedding_model(**inputs)
        # Mean pooling
        embeddings = outputs.last_hidden_state.mean(dim=1).detach().numpy()
        return embeddings.flatten()

    def map_spacy_label(self, label: str) -> str:
        """Map spaCy entity labels to our type system."""
        mapping = {
            'PERSON': 'Person',
            'ORG': 'Organization',
            'GPE': 'Location',
            'LOC': 'Location',
            'EVENT': 'Event',
            'WORK_OF_ART': 'Concept',
            'PRODUCT': 'Concept',
            'NORP': 'Concept'
        }
        return mapping.get(label, 'Concept')

    def map_hf_label(self, label: str) -> str:
        """Map HuggingFace entity labels to our type system."""
        mapping = {
            'PER': 'Person',
            'ORG': 'Organization',
            'LOC': 'Location',
            'MISC': 'Concept'
        }
        return mapping.get(label, 'Concept')

    def deduplicate_entities(self, entities: List[ExtractedEntity]) -> List[ExtractedEntity]:
        """Remove overlapping entities, keeping highest confidence."""
        if not entities:
            return []

        # Sort by confidence descending
        entities.sort(key=lambda e: e.confidence, reverse=True)
        result = [entities[0]]

        for entity in entities[1:]:
            # Check overlap with existing entities
            overlaps = False
            for existing in result:
                if self.overlaps(entity, existing):
                    # Keep higher confidence
                    if entity.confidence > existing.confidence:
                        result.remove(existing)
                        result.append(entity)
                    overlaps = True
                    break
            if not overlaps:
                result.append(entity)

        return result

    def overlaps(self, e1: ExtractedEntity, e2: ExtractedEntity) -> bool:
        """Check if two entities overlap significantly."""
        if e1.offset >= e2.offset + e2.length or e2.offset >= e1.offset + e1.length:
            return False
        overlap_start = max(e1.offset, e2.offset)
        overlap_end = min(e1.offset + e1.length, e2.offset + e2.length)
        overlap_len = overlap_end - overlap_start
        min_len = min(e1.length, e2.length)
        return overlap_len / min_len > 0.5
```

### 4.3 Relationship Extractor

```python
# src/nlp/relation_extractor.py

from typing import List, Dict, Any
import re

class RelationExtractor:
    """Extract semantic relationships from text using patterns + LLM."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        # Rule-based patterns
        self.patterns = [
            (r'(\w+(?:\s\w+)?)\s+works?\s+(?:at|for)\s+(\w+(?:\s\w+)?)', 'WORKS_AT'),
            (r'(\w+(?:\s\w+)?)\s+is\s+(?:a|an)\s+(\w+(?:\s\w+)?)', 'IS_A'),
            (r'(\w+(?:\s\w+)?)\s+located\s+in\s+(\w+(?:\s\w+)?)', 'LOCATED_IN'),
            (r'(\w+(?:\s\w+)?)\s+founded\s+(\w+(?:\s\w+)?)', 'FOUNDED'),
            (r'(\w+(?:\s\w+)?)\s+is\s+(?:the\s+)?(?:CEO|CTO|founder)\s+of\s+(\w+(?:\s\w+)?)', 'LEADS'),
        ]

    async def extract(
        self,
        text: str,
        entities: List[ExtractedEntity]
    ) -> List[ExtractedRelationship]:
        """Extract relationships using patterns + LLM fallback."""
        relationships = []

        # Rule-based extraction
        for pattern, rel_type in self.patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                source_name = match.group(1)
                target_name = match.group(2)

                # Find matching entities
                source = self.find_entity(entities, source_name)
                target = self.find_entity(entities, target_name)

                if source and target:
                    relationships.append(ExtractedRelationship(
                        source=source,
                        target=target,
                        relation_type=rel_type,
                        confidence=0.85,
                        evidence=match.group(0),
                        metadata={'method': 'pattern'}
                    ))

        # LLM-based extraction (for complex relationships)
        if len(entities) >= 2:
            llm_rels = await self.extract_with_llm(text, entities)
            relationships.extend(llm_rels)

        return relationships

    async def extract_with_llm(
        self,
        text: str,
        entities: List[ExtractedEntity]
    ) -> List[ExtractedRelationship]:
        """Use LLM to extract complex relationships."""
        # This would call Ollama/OpenRouter for relationship extraction
        # Placeholder for actual implementation
        return []

    def find_entity(self, entities: List[ExtractedEntity], name: str) -> Optional[ExtractedEntity]:
        """Find entity by name (case-insensitive partial match)."""
        for entity in entities:
            if name.lower() in entity.name.lower():
                return entity
        return None
```

---

## 5. Entity Resolution Strategy

### 5.1 Resolution Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       Entity Resolution Pipeline                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Stage 1: Candidate Retrieval                      │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │   Exact     │  │   Fuzzy     │  │  Embedding  │                │   │
│  │  │   Match     │  │   Match     │  │  Similarity │                │   │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘                │   │
│  └─────────┼────────────────┼────────────────┼────────────────────────┘   │
│            │                │                │                              │
│            ▼                ▼                ▼                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Stage 2: Similarity Scoring                       │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │   Jaccard   │  │   Cosine    │  │  Context    │                │   │
│  │  │   Index     │  │   Similarity│  │  Overlap    │                │   │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘                │   │
│  └─────────┼────────────────┼────────────────┼────────────────────────┘   │
│            │                │                │                              │
│            ▼                ▼                ▼                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Stage 3: Decision                                 │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │   │
│  │  │   Auto      │  │   Threshold │  │  Manual     │                │   │
│  │  │   Merge     │  │   Review    │  │  Review     │                │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 5.2 Entity Resolution Implementation

```python
# src/nlp/entity_resolver.py

from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass

@dataclass
class ResolutionResult:
    entity: ExtractedEntity
    action: str  # 'create' | 'merge' | 'update'
    matched_entity_id: Optional[str]
    confidence: float
    method: str  # 'exact' | 'fuzzy' | 'embedding' | 'manual'

class EntityResolver:
    """Resolve entities against existing knowledge graph."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.neo4j = Neo4jClient(config['neo4j'])
        self.embedding_threshold = config.get('embedding_threshold', 0.85)
        self.fuzzy_threshold = config.get('fuzzy_threshold', 0.90)

    async def resolve(self, entities: List[ExtractedEntity]) -> List[ExtractedEntity]:
        """Resolve list of entities against the graph."""
        resolved = []
        for entity in entities:
            result = await self.resolve_entity(entity)
            if result.action == 'merge' and result.matched_entity_id:
                # Use existing entity ID
                entity.id = result.matched_entity_id
            resolved.append(entity)
        return resolved

    async def resolve_entity(self, entity: ExtractedEntity) -> ResolutionResult:
        """Resolve a single entity against the graph."""
        # Stage 1: Try exact match
        exact_match = await self.exact_match(entity)
        if exact_match:
            return ResolutionResult(
                entity=entity,
                action='merge',
                matched_entity_id=exact_match,
                confidence=1.0,
                method='exact'
            )

        # Stage 2: Try fuzzy match
        fuzzy_match = await self.fuzzy_match(entity)
        if fuzzy_match and fuzzy_match[1] >= self.fuzzy_threshold:
            return ResolutionResult(
                entity=entity,
                action='merge',
                matched_entity_id=fuzzy_match[0],
                confidence=fuzzy_match[1],
                method='fuzzy'
            )

        # Stage 3: Try embedding similarity
        embedding_match = await self.embedding_match(entity)
        if embedding_match and embedding_match[1] >= self.embedding_threshold:
            return ResolutionResult(
                entity=entity,
                action='merge',
                matched_entity_id=embedding_match[0],
                confidence=embedding_match[1],
                method='embedding'
            )

        # Stage 4: Create new entity
        entity.id = await self.create_entity(entity)
        return ResolutionResult(
            entity=entity,
            action='create',
            matched_entity_id=None,
            confidence=1.0,
            method='create'
        )

    async def exact_match(self, entity: ExtractedEntity) -> Optional[str]:
        """Check for exact name + type match."""
        query = """
        MATCH (e:Entity {name: $name, type: $type})
        RETURN e.id as id
        LIMIT 1
        """
        result = await self.neo4j.run(query, {'name': entity.name, 'type': entity.type})
        return result[0]['id'] if result else None

    async def fuzzy_match(self, entity: ExtractedEntity) -> Optional[Tuple[str, float]]:
        """Check for fuzzy name match using Levenshtein distance."""
        query = """
        MATCH (e:Entity {type: $type})
        RETURN e.id as id, e.name as name
        """
        candidates = await self.neo4j.run(query, {'type': entity.type})

        best_match = None
        best_score = 0

        for candidate in candidates:
            score = self.levenshtein_similarity(entity.name.lower(), candidate['name'].lower())
            if score > best_score:
                best_score = score
                best_match = candidate['id']

        return (best_match, best_score) if best_match and best_score >= self.fuzzy_threshold else None

    async def embedding_match(self, entity: ExtractedEntity) -> Optional[Tuple[str, float]]:
        """Find similar entities using vector similarity."""
        if entity.embedding is None:
            return None

        query = """
        CALL db.index.vector.queryNodes('entity_embedding_vec', 5, $embedding)
        YIELD node, score
        WHERE node.type = $type
        RETURN node.id as id, score
        ORDER BY score DESC
        LIMIT 1
        """
        result = await self.neo4j.run(query, {
            'embedding': entity.embedding.tolist(),
            'type': entity.type
        })

        if result and result[0]['score'] >= self.embedding_threshold:
            return (result[0]['id'], result[0]['score'])
        return None

    def levenshtein_similarity(self, s1: str, s2: str) -> float:
        """Calculate normalized Levenshtein similarity."""
        if len(s1) < len(s2):
            return self.levenshtein_similarity(s2, s1)

        if len(s2) == 0:
            return 0.0

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        distance = previous_row[-1]
        max_len = max(len(s1), len(s2))
        return 1 - (distance / max_len)

    async def create_entity(self, entity: ExtractedEntity) -> str:
        """Create a new entity node in Neo4j."""
        import uuid
        entity_id = str(uuid.uuid4())

        query = """
        CREATE (e:Entity {
          id: $id,
          name: $name,
          type: $type,
          aliases: $aliases,
          confidence: $confidence,
          embedding: $embedding,
          source_ids: $source_ids,
          created_at: datetime(),
          updated_at: datetime()
        })
        RETURN e.id as id
        """
        await self.neo4j.run(query, {
            'id': entity_id,
            'name': entity.name,
            'type': entity.type,
            'aliases': entity.metadata.get('aliases', []),
            'confidence': entity.confidence,
            'embedding': entity.embedding.tolist() if entity.embedding is not None else [],
            'source_ids': entity.metadata.get('source_ids', [])
        })

        return entity_id

    async def merge_entities(self, source_id: str, target_id: str) -> None:
        """Merge source entity into target entity."""
        query = """
        MATCH (source:Entity {id: $source_id})
        MATCH (target:Entity {id: $target_id})

        // Merge aliases
        SET target.aliases = apoc.coll.union(target.aliases, source.aliases)
        SET target.source_ids = apoc.coll.union(target.source_ids, source.source_ids)
        SET target.updated_at = datetime()

        // Create SAME_AS relationship
        CREATE (source)-[:SAME_AS {
          confidence: 1.0,
          resolution_method: 'manual',
          merged_at: datetime()
        }]->(target)

        // Redirect all relationships from source to target
        WITH source, target
        MATCH (source)-[r:RELATES_TO|WORKS_AT|LOCATED_IN|KNOWS]->(other)
        WHERE other <> target
        MERGE (target)-[new_r:RELATES_TO|WORKS_AT|LOCATED_IN|KNOWS]->(other)
        ON CREATE SET new_r = properties(r)
        DELETE r

        WITH source, target
        MATCH (other)-[r:RELATES_TO|WORKS_AT|LOCATED_IN|KNOWS]->(source)
        WHERE other <> target
        MERGE (other)-[new_r:RELATES_TO|WORKS_AT|LOCATED_IN|KNOWS]->(target)
        ON CREATE SET new_r = properties(r)
        DELETE r

        // Delete source node
        DETACH DELETE source
        """
        await self.neo4j.run(query, {'source_id': source_id, 'target_id': target_id})
```

---

## 6. Data Flow and Processing Pipeline

### 6.1 Ingestion Data Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Ingestion Pipeline                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐          │
│  │  Input   │     │  Parse   │     │  Dedupl  │     │  Chunk   │          │
│  │  Source  │────►│  Document│────►│  Check   │────►│  Text    │          │
│  └──────────┘     └──────────┘     └──────────┘     └──────────┘          │
│       │                                                      │              │
│       │                                                      ▼              │
│       │               ┌──────────────────────────────────────────┐          │
│       │               │           NLP Pipeline                    │          │
│       │               │  ┌──────────┐  ┌──────────┐  ┌────────┐ │          │
│       │               │  │   NER    │─►│ Relation │─►│Embed   │ │          │
│       │               │  │          │  │ Extract  │  │        │ │          │
│       │               │  └──────────┘  └──────────┘  └────────┘ │          │
│       │               └──────────────────────────────────────────┘          │
│       │                              │                                      │
│       ▼                              ▼                                      │
│  ┌──────────┐                 ┌──────────┐     ┌──────────┐               │
│  │PostgreSQL│                 │  Neo4j   │     │  Redis   │               │
│  │(Document)│                 │ (Graph)  │     │  (Cache) │               │
│  └──────────┘                 └──────────┘     └──────────┘               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 6.2 Query Data Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Query Pipeline                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐          │
│  │  NL      │     │ Intent   │     │ Cypher   │     │ Graph    │          │
│  │  Query   │────►│ Classify │────►│ Generate │────►│ Traverse │          │
│  └──────────┘     └──────────┘     └──────────┘     └──────────┘          │
│       │                                                      │              │
│       │                                                      ▼              │
│       │               ┌──────────┐     ┌──────────┐     ┌──────────┐       │
│       │               │  Semantic│     │  Result  │     │ Explain  │       │
│       └──────────────►│  Search  │────►│  Rank    │────►│ Generate │       │
│                       └──────────┘     └──────────┘     └──────────┘       │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 6.3 Detailed Data Flow Diagram

```
┌────────┐     ┌────────┐     ┌────────┐     ┌────────┐     ┌────────┐
│ Hermes │     │  API   │     │  NLP   │     │ Neo4j  │     │Postgres│
│  User  │     │Gateway │     │Pipeline│     │        │     │        │
└───┬────┘     └───┬────┘     └───┬────┘     └───┬────┘     └───┬────┘
    │              │              │              │              │
    │ "Ingest this   │              │              │              │
    │  document"     │              │              │              │
    │─────────────►│              │              │              │
    │              │              │              │              │
    │              │ POST /ingest  │              │              │
    │              │─────────────►│              │              │
    │              │              │              │              │
    │              │              │ Parse Document              │
    │              │              │ (PDF/MD/HTML)              │
    │              │              │─────────────►│              │
    │              │              │              │              │
    │              │              │ Chunk Text   │              │
    │              │              │─────────────►│              │
    │              │              │              │              │
    │              │              │ NER + Relations             │
    │              │              │─────────────►│              │
    │              │              │              │              │
    │              │              │ Entity Resolution          │
    │              │              │─────────────►│              │
    │              │              │              │              │
    │              │              │              │ CREATE/MERGE │
    │              │              │              │ Nodes/Edges  │
    │              │              │              │─────────────►│
    │              │              │              │              │
    │              │              │              │ Store Document│
    │              │              │              │─────────────►│
    │              │              │              │              │
    │              │◄─────────────│              │              │
    │              │              │              │              │
    │◄─────────────│              │              │              │
    │              │              │              │              │
    │ "Document    │              │              │              │
    │  ingested ✓" │              │              │              │
```

---

## 7. API Specification

### 7.1 REST API Endpoints

Base URL: `http://localhost:3002/api/v1`

#### Ingestion

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/ingest` | Ingest document (multipart form or JSON) |
| `POST` | `/api/ingest/url` | Ingest from URL |
| `GET` | `/api/ingest/:id` | Get ingestion status |
| `GET` | `/api/ingest/:id/status` | Get processing status with progress |
| `DELETE` | `/api/ingest/:id` | Remove document and associated entities |

#### Query

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/query` | Natural language query |
| `POST` | `/api/query/cypher` | Execute raw Cypher query |
| `POST` | `/api/query/semantic` | Semantic similarity search |

#### Entities

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/entities` | List entities (with filters) |
| `GET` | `/api/entities/:id` | Get entity with relationships |
| `POST` | `/api/entities` | Create entity manually |
| `PUT` | `/api/entities/:id` | Update entity |
| `DELETE` | `/api/entities/:id` | Delete entity |
| `POST` | `/api/entities/merge` | Merge two entities |
| `GET` | `/api/entities/:id/neighbors` | Get neighboring entities |

#### Graph

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/graph` | Get graph data for visualization |
| `GET` | `/api/graph/stats` | Get graph statistics |
| `GET` | `/api/graph/entity-types` | Get entity type distribution |
| `GET` | `/api/graph/relationship-types` | Get relationship type distribution |

#### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/documents` | List documents |
| `GET` | `/api/documents/:id` | Get document details |
| `GET` | `/api/documents/:id/entities` | Get entities in document |
| `GET` | `/api/documents/:id/chunks` | Get chunks of document |

### 7.2 Request/Response Examples

#### Ingest Document

```http
POST /api/v1/api/ingest
Content-Type: multipart/form-data

file: <document.pdf>
metadata: {"tags": ["research", "ai"], "source": "arxiv"}
```

```http
202 Accepted
Content-Type: application/json

{
  "id": "doc_abc123",
  "status": "processing",
  "message": "Document queued for processing",
  "estimated_time_seconds": 15
}
```

#### Natural Language Query

```http
POST /api/v1/api/query
Content-Type: application/json

{
  "query": "What projects is John Doe working on?",
  "max_results": 10,
  "include_explanation": true
}
```

```http
200 OK
Content-Type: application/json

{
  "query": "What projects is John Doe working on?",
  "cypher": "MATCH (p:Person {name: 'John Doe'})-[:WORKS_ON]->(project:Project) RETURN project",
  "results": [
    {
      "entity": {
        "id": "ent_xyz789",
        "name": "Project Alpha",
        "type": "Concept",
        "confidence": 0.92
      },
      "relationships": [
        {
          "type": "WORKS_ON",
          "evidence": "John Doe is leading Project Alpha",
          "confidence": 0.88
        }
      ],
      "sources": ["doc_abc123", "doc_def456"]
    }
  ],
  "explanation": "Found 1 project. John Doe is associated with Project Alpha through a WORKS_ON relationship extracted from 2 documents.",
  "execution_time_ms": 145
}
```

#### Semantic Search

```http
POST /api/v1/api/query/semantic
Content-Type: application/json

{
  "query": "machine learning applications in healthcare",
  "limit": 10,
  "threshold": 0.7
}
```

```http
200 OK
Content-Type: application/json

{
  "results": [
    {
      "chunk": {
        "id": "chunk_123",
        "text": "Machine learning is revolutionizing healthcare through...",
        "document_id": "doc_abc123"
      },
      "similarity": 0.89,
      "entities": [
        {"name": "machine learning", "type": "Concept"},
        {"name": "healthcare", "type": "Concept"}
      ]
    }
  ],
  "total_found": 1,
  "execution_time_ms": 78
}
```

### 7.3 MCP Tool Definitions

```typescript
const MCP_TOOLS = [
  {
    name: 'second_brain_ingest',
    description: 'Ingest a document into the knowledge graph',
    inputSchema: {
      type: 'object',
      properties: {
        file: { type: 'string', description: 'Path to document file' },
        url: { type: 'string', description: 'URL to ingest' },
        text: { type: 'string', description: 'Raw text content' },
        metadata: { type: 'object', description: 'Additional metadata' }
      },
      oneOf: [
        { required: ['file'] },
        { required: ['url'] },
        { required: ['text'] }
      ]
    }
  },
  {
    name: 'second_brain_query',
    description: 'Query the knowledge graph with natural language',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Natural language query' },
        max_results: { type: 'number', default: 10 },
        include_explanation: { type: 'boolean', default: true }
      },
      required: ['query']
    }
  },
  {
    name: 'second_brain_entity',
    description: 'Get entity details with relationships',
    inputSchema: {
      type: 'object',
      properties: {
        entity_id: { type: 'string', description: 'Entity ID' },
        name: { type: 'string', description: 'Entity name (fuzzy search)' },
        depth: { type: 'number', default: 2, description: 'Relationship depth' }
      },
      oneOf: [
        { required: ['entity_id'] },
        { required: ['name'] }
      ]
    }
  },
  {
    name: 'second_brain_graph',
    description: 'Get graph visualization data',
    inputSchema: {
      type: 'object',
      properties: {
        entity_types: { type: 'array', items: { type: 'string' } },
        relationship_types: { type: 'array', items: { type: 'string' } },
        limit: { type: 'number', default: 100 }
      }
    }
  },
  {
    name: 'second_brain_stats',
    description: 'Get knowledge graph statistics',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  },
  {
    name: 'second_brain_merge',
    description: 'Merge two entities',
    inputSchema: {
      type: 'object',
      properties: {
        source_id: { type: 'string', description: 'Source entity ID' },
        target_id: { type: 'string', description: 'Target entity ID' }
      },
      required: ['source_id', 'target_id']
    }
  }
];
```

---

## 8. Module Structure

```
second-brain/
├── src/
│   ├── index.ts                    # Entry point (CLI + API server)
│   │
│   ├── server/
│   │   ├── api-gateway.ts          # Fastify server setup
│   │   ├── middleware/
│   │   │   ├── auth.ts             # Authentication middleware
│   │   │   ├── rate-limit.ts       # Rate limiting
│   │   │   └── validation.ts       # Request validation
│   │   └── routes/
│   │       ├── ingest.ts           # Ingestion endpoints
│   │       ├── query.ts            # Query endpoints
│   │       ├── entities.ts         # Entity endpoints
│   │       ├── graph.ts            # Graph endpoints
│   │       └── documents.ts        # Document endpoints
│   │
│   ├── service/
│   │   ├── ingestion-service.ts    # Document ingestion orchestration
│   │   ├── query-engine.ts         # NL-to-Cypher query engine
│   │   ├── entity-resolver.ts      # Entity resolution orchestration
│   │   └── graph-service.ts        # Graph traversal operations
│   │
│   ├── nlp/                        # Python NLP pipeline
│   │   ├── pipeline.py             # Main NLP pipeline
│   │   ├── entity_extractor.py     # NER extraction
│   │   ├── relation_extractor.py   # Relationship extraction
│   │   ├── entity_resolver.py      # Entity resolution
│   │   ├── embedding.py            # Text embedding generation
│   │   ├── chunking.py             # Text chunking strategies
│   │   ├── preprocessing.py        # Text preprocessing
│   │   └── api.py                  # FastAPI server for NLP
│   │
│   ├── db/
│   │   ├── neo4j.ts                # Neo4j client wrapper
│   │   ├── postgres.ts             # PostgreSQL client wrapper
│   │   ├── redis.ts                # Redis client wrapper
│   │   └── schema.ts               # Database schema definitions
│   │
│   ├── cli/
│   │   ├── cli.ts                  # CLI entry point
│   │   ├── ingest.ts               # Ingest command
│   │   ├── query.ts                # Query command
│   │   ├── entities.ts             # Entity commands
│   │   ├── graph.ts                # Graph commands
│   │   └── stats.ts                # Stats command
│   │
│   ├── utils/
│   │   ├── logger.ts               # Structured logging
│   │   ├── errors.ts               # Error classes
│   │   ├── validation.ts           # Input validation
│   │   └── config.ts               # Configuration management
│   │
│   └── config/
│       ├── defaults.ts             # Default configuration
│       └── schema.ts               # Config validation schema
│
├── tests/
│   ├── unit/
│   │   ├── nlp/
│   │   │   ├── pipeline.test.ts
│   │   │   ├── entity_extractor.test.ts
│   │   │   └── relation_extractor.test.ts
│   │   ├── service/
│   │   │   ├── query_engine.test.ts
│   │   │   └── entity_resolver.test.ts
│   │   └── db/
│   │       └── neo4j.test.ts
│   ├── integration/
│   │   ├── api.test.ts
│   │   ├── ingestion.test.ts
│   │   └── query.test.ts
│   └── fixtures/
│       ├── documents/
│       │   ├── sample.pdf
│       │   ├── sample.md
│       │   └── sample.html
│       └── ics/
│           └── sample.ics
│
├── docker-compose.yml              # Local development stack
├── Dockerfile                      # API server container
├── Dockerfile.nlp                  # NLP pipeline container
├── package.json
├── pyproject.toml                  # Python dependencies
├── tsconfig.json
└── README.md
```

---

## 9. Deployment Architecture

### 9.1 Docker Compose (Local Development)

```yaml
# docker-compose.yml
version: '3.8'

services:
  # API Server (TypeScript)
  api:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "3002:3002"
    environment:
      - NODE_ENV=development
      - NEO4J_URI=bolt://neo4j:7687
      - NEO4J_USER=neo4j
      - NEO4J_PASSWORD=secondbrain
      - POSTGRES_URI=postgresql://postgres:secondbrain@postgres:5432/secondbrain
      - REDIS_URI=redis://redis:6379
      - NLP_SERVICE_URL=http://nlp:8000
    depends_on:
      - neo4j
      - postgres
      - redis
      - nlp
    volumes:
      - ./src:/app/src
    restart: unless-stopped

  # NLP Pipeline (Python)
  nlp:
    build:
      context: .
      dockerfile: Dockerfile.nlp
    ports:
      - "8000:8000"
    environment:
      - MODEL_CACHE_DIR=/models
      - EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
      - NER_MODEL=dslim/bert-base-NER
      - SPACY_MODEL=en_core_web_trf
      - OLLAMA_BASE_URL=http://ollama:11434
    volumes:
      - model-cache:/models
    deploy:
      resources:
        limits:
          memory: 4G
    restart: unless-stopped

  # Neo4j Graph Database
  neo4j:
    image: neo4j:5.23-community
    ports:
      - "7474:7474"  # HTTP
      - "7687:7687"  # Bolt
    environment:
      - NEO4J_AUTH=neo4j/secondbrain
      - NEO4J_PLUGINS=["apoc", "gds"]
      - NEO4J_server_memory_heap_max__size=2G
      - NEO4J_server_memory_pagecache_size=1G
    volumes:
      - neo4j-data:/data
      - neo4j-logs:/logs
    restart: unless-stopped

  # PostgreSQL + pgvector
  postgres:
    image: pgvector/pgvector:pg16
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=secondbrain
      - POSTGRES_DB=secondbrain
    volumes:
      - postgres-data:/var/lib/postgresql/data
    restart: unless-stopped

  # Redis Cache
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data
    restart: unless-stopped

  # Ollama (Local LLM)
  ollama:
    image: ollama/ollama:latest
    ports:
      - "11434:11434"
    volumes:
      - ollama-models:/root/.ollama
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu]
    restart: unless-stopped

volumes:
  neo4j-data:
  neo4j-logs:
  postgres-data:
  redis-data:
  ollama-models:
  model-cache:
```

### 9.2 Production Deployment

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Production Deployment                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Load Balancer (nginx)                         │   │
│  └────────────────────────────┬────────────────────────────────────────┘   │
│                               │                                              │
│  ┌────────────────────────────▼────────────────────────────────────────┐   │
│  │                    API Server (Fastify)                              │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐           │   │
│  │  │  Pod 1   │  │  Pod 2   │  │  Pod 3   │  │  Pod N   │           │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘           │   │
│  └────────────────────────────┬────────────────────────────────────────┘   │
│                               │                                              │
│  ┌────────────────────────────▼────────────────────────────────────────┐   │
│  │                    NLP Pipeline (Python/FastAPI)                     │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐                         │   │
│  │  │  Worker  │  │  Worker  │  │  Worker  │                         │   │
│  │  └──────────┘  └──────────┘  └──────────┘                         │   │
│  └────────────────────────────┬────────────────────────────────────────┘   │
│                               │                                              │
│  ┌────────────────────────────▼────────────────────────────────────────┐   │
│  │                    Message Queue (Redis/RabbitMQ)                    │   │
│  └────────────────────────────┬────────────────────────────────────────┘   │
│                               │                                              │
│  ┌────────────────────────────▼────────────────────────────────────────┐   │
│  │                    Data Layer                                        │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐           │   │
│  │  │  Neo4j   │  │ Postgres │  │  Redis   │  │  Ollama  │           │   │
│  │  │ Cluster  │  │ Cluster  │  │ Cluster  │  │ Cluster  │           │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘           │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 9.3 Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `NODE_ENV` | Environment (development/production) | Yes |
| `PORT` | API server port | Yes (default: 3002) |
| `NEO4J_URI` | Neo4j Bolt connection URI | Yes |
| `NEO4J_USER` | Neo4j username | Yes |
| `NEO4J_PASSWORD` | Neo4j password | Yes |
| `POSTGRES_URI` | PostgreSQL connection URI | Yes |
| `REDIS_URI` | Redis connection URI | Yes |
| `NLP_SERVICE_URL` | NLP pipeline service URL | Yes |
| `OLLAMA_BASE_URL` | Ollama LLM service URL | For LLM features |
| `OPENROUTER_API_KEY` | OpenRouter API key (fallback) | Optional |
| `JWT_SECRET` | JWT signing secret | For auth |
| `LOG_LEVEL` | Logging level (debug/info/warn/error) | Optional |

---

## 10. Configuration

### 10.1 Default Configuration

```typescript
const DEFAULT_CONFIG = {
  // Server
  server: {
    port: 3002,
    host: '0.0.0.0',
    corsOrigins: ['http://localhost:3000'],
  },

  // Neo4j
  neo4j: {
    uri: 'bolt://localhost:7687',
    user: 'neo4j',
    password: 'secondbrain',
    maxConnectionPoolSize: 100,
    connectionAcquisitionTimeout: 30000,
    maxTransactionRetryTime: 30000,
  },

  // PostgreSQL
  postgres: {
    uri: 'postgresql://postgres:secondbrain@localhost:5432/secondbrain',
    maxConnections: 20,
    idleTimeoutMillis: 30000,
  },

  // Redis
  redis: {
    uri: 'redis://localhost:6379',
    ttl: 3600,  // 1 hour default TTL
  },

  // NLP Pipeline
  nlp: {
    serviceUrl: 'http://localhost:8000',
    timeout: 120000,  // 2 minutes
    maxRetries: 3,
  },

  // NLP Models
  models: {
    spacy: 'en_core_web_trf',
    ner: 'dslim/bert-base-NER',
    embedding: 'sentence-transformers/all-mpnet-base-v2',
    llm: 'ollama/llama3.2',  // or 'openrouter/meta-llama/llama-3.1-8b-instruct:free'
  },

  // Chunking
  chunking: {
    maxTokens: 512,
    overlap: 50,
    minChunkSize: 100,
  },

  // Entity Resolution
  resolution: {
    embeddingThreshold: 0.85,
    fuzzyThreshold: 0.90,
    autoMergeThreshold: 0.95,
  },

  // Query
  query: {
    maxResults: 50,
    defaultDepth: 2,
    timeout: 5000,
    cacheResults: true,
    cacheTTL: 300,  // 5 minutes
  },

  // Ingestion
  ingestion: {
    maxFileSize: 50 * 1024 * 1024,  // 50MB
    supportedFormats: ['pdf', 'md', 'html', 'txt', 'docx', 'eml'],
    batchSize: 10,
  },

  // Rate limiting
  rateLimit: {
    windowMs: 60000,    // 1 minute
    maxRequests: 100,   // per window
  },

  // Logging
  logging: {
    level: 'info',
    file: '~/.hermes/second-brain/logs/app.log',
  },
};
```

---

## 11. Error Handling Strategy

### 11.1 Error Categories

| Category | HTTP Code | Example |
|----------|-----------|---------|
| `VALIDATION` | 400 | Missing required field, invalid file format |
| `AUTH_REQUIRED` | 401 | Not authenticated |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Entity/document not found |
| `CONFLICT` | 409 | Duplicate entity, merge conflict |
| `RATE_LIMITED` | 429 | Too many requests |
| `NLP_ERROR` | 502 | NLP pipeline failure |
| `DATABASE_ERROR` | 502 | Database connection failure |
| `INTERNAL` | 500 | Unexpected error |

### 11.2 Retry Strategy

| Error Type | Retries | Backoff |
|------------|---------|---------|
| Network timeout | 3 | Exponential (1s, 2s, 4s) |
| Rate limited (429) | 3 | Respect `Retry-After` header |
| NLP pipeline 5xx | 2 | Exponential |
| Database connection | 3 | Exponential with jitter |
| Validation | 0 | Fail immediately |

---

## 12. Testing Strategy

### 12.1 Test Pyramid

```
              ┌───────────┐
              │   E2E     │  5%  — Full ingestion + query workflows
              ├───────────┤
              │ Integration│  15% — API + DB + NLP interactions
              ├───────────┤
              │   Unit     │  80% — Services, algorithms, utilities
              └───────────┘
```

### 12.2 Key Test Scenarios

| Module | Test Focus |
|--------|-----------|
| NLP Pipeline | NER accuracy, relationship extraction, chunking |
| Entity Resolution | Exact match, fuzzy match, embedding match, merge |
| Query Engine | NL-to-Cypher generation, graph traversal, semantic search |
| Ingestion Service | Document parsing, deduplication, chunking |
| API Gateway | Request validation, error handling, rate limiting |

---

## 13. Implementation Roadmap

### Phase 1: Core Infrastructure (Days 1-2)
- [ ] Set up project structure (TypeScript + Python)
- [ ] Configure Neo4j, PostgreSQL, Redis with Docker Compose
- [ ] Implement database schema and indexes
- [ ] Create basic API gateway with Fastify
- [ ] Implement document ingestion (PDF, Markdown, HTML)

### Phase 2: NLP Pipeline (Days 3-5)
- [ ] Implement NLP pipeline (spaCy + Transformers)
- [ ] Build entity extraction module
- [ ] Build relationship extraction module
- [ ] Implement text embedding generation
- [ ] Create chunking strategies

### Phase 3: Entity Resolution & Graph (Days 6-7)
- [ ] Implement entity resolution pipeline
- [ ] Build graph service for Neo4j operations
- [ ] Create entity merge functionality
- [ ] Implement graph traversal queries

### Phase 4: Query Engine (Days 8-9)
- [ ] Implement NL-to-Cypher generation
- [ ] Build semantic search with pgvector
- [ ] Create query result ranking
- [ ] Implement query explanation generation

### Phase 5: API & CLI (Days 10-11)
- [ ] Complete REST API endpoints
- [ ] Build CLI interface
- [ ] Implement MCP tool definitions
- [ ] Add authentication and rate limiting

### Phase 6: Testing & Polish (Days 12-13)
- [ ] Unit tests for all modules
- [ ] Integration tests for API + DB
- [ ] E2E tests for full workflows
- [ ] Performance optimization

---

## 14. Open Questions for Backend Agent

1. **LLM Integration:** Should we use Ollama (local) or OpenRouter (cloud) as primary LLM? Recommend: Ollama for privacy, OpenRouter as fallback.
2. **Embedding Model:** Which embedding model to use? Recommend: `sentence-transformers/all-mpnet-base-v2` (768-dim, good quality/speed tradeoff).
3. **Entity Types:** Should entity types be fixed or user-configurable? Recommend: Fixed core types with ability to add custom types.
4. **Graph Visualization:** What library for graph visualization? Recommend: D3.js or vis.js for web, ASCII for CLI.
5. **Incremental Updates:** How to handle document updates? Recommend: Content hash comparison, re-ingest only changed chunks.

---

## 15. Acceptance Criteria

The architecture is acceptable when:

- [ ] All PRD features (F1-F6) are addressable within the design
- [ ] Neo4j schema supports all entity and relationship types
- [ ] NLP pipeline achieves >85% entity accuracy, >75% relationship accuracy
- [ ] Entity resolution correctly deduplicates across sources
- [ ] Query engine generates valid Cypher from natural language
- [ ] API contracts are unambiguous and testable
- [ ] Module boundaries are clear with no circular dependencies
- [ ] Error handling covers all failure modes
- [ ] CLI and REST API both work from the same service layer
- [ ] Deployment topology supports local development and production

---

*End of Architecture Document*
