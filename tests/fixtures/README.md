# Sample PDF Content (for fixture generation)

This file describes the sample documents to create for testing.

## sample.pdf
5 pages with known entities:
- People: John Smith, Jane Doe, Alice Johnson
- Organizations: Google, Microsoft, OpenAI
- Locations: San Francisco, New York, London
- Concepts: Artificial Intelligence, Machine Learning, Deep Learning

## large-document.pdf
200-page PDF for performance testing (generated programmatically)

## empty.md
Empty file (0 bytes)

## corrupt.pdf
PDF with corrupted header (starts with XX%PDF instead of %PDF)

## unicode.md
Document with Unicode:
- 你好世界 (Chinese)
- مرحبا بالعالم (Arabic)
- こんにちは世界 (Japanese)
- 안녕하세요 (Korean)

## special-chars.md
Document with special characters:
- O'Brien
- Müller
- José
- François
- naïve
- résumé

## conflicting.md
Document with conflicting facts:
- "John Smith works at Google" (page 1)
- "John Smith left Google and now works at Microsoft" (page 2)

## mixed-language.md
Document with English, Spanish, French mixed:
- "The conference was held in Madrid. La conferencia fue un éxito. La conférence a été un succès."
