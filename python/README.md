# Second Brain — Python NLP Pipeline

This module provides the natural language processing pipeline for Second Brain.
It uses spaCy for named entity recognition (NER) and Hugging Face Transformers
for relationship extraction.

## Setup

```bash
pip install -r requirements.txt
python -m spacy download en_core_web_trf  # or en_core_web_sm for faster/lightweight
```

## Usage

```python
from nlp.pipeline import NLPPipeline

pipeline = NLPPipeline()

# Extract entities
entities = pipeline.extract_entities("John works at Google in Mountain View.")
# [{"text": "John", "label": "PERSON", "start": 0, "end": 4}, ...]

# Extract relationships
relationships = pipeline.extract_relationships("John works at Google.")
# [{"subject": "John", "predicate": "works_at", "object": "Google", "confidence": 0.92}]

# Full extraction from document
result = pipeline.process_document("Long text here...")
# {"entities": [...], "relationships": [...], "chunks": [...]}
```

## Entity Types

- **PERSON**: People, including fictional
- **ORG**: Companies, agencies, institutions
- **GPE**: Countries, cities, states
- **LOC**: Non-GPE locations
- **PRODUCT**: Objects, vehicles, foods (not services)
- **EVENT**: Named hurricanes, battles, wars, sports events
- **WORK_OF_ART**: Titles of books, songs, etc.
- **LAW**: Named documents, laws
- **DATE**: Absolute or relative dates
- **TIME**: Times smaller than a day
- **MONEY**: Monetary values
- **PERCENT**: Percentage

## Relationship Types

- **works_at**: Person → Organization
- **located_in**: Entity → Location
- **part_of**: Entity → Entity (parent/child)
- **related_to**: Generic relationship
- **created**: Person → Work/Product
- **mentioned_in**: Entity → Document

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `SPACY_MODEL` | `en_core_web_sm` | spaCy model to use |
| `HF_MODEL` | `dsbert-base-uncased` | Hugging Face model for NER |
| `MAX_DOCUMENT_LENGTH` | `100000` | Max chars per document |
| `CHUNK_SIZE` | `1000` | Characters per chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
