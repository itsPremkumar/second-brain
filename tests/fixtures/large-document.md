# Large Document Test (100+ pages)

This file is a placeholder. For actual testing, generate a 200-page PDF programmatically.

## Generation Script

```python
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

c = canvas.Canvas("large-document.pdf", pagesize=letter)
for i in range(200):
    c.drawString(100, 700, f"Page {i+1} - Technology Conference 2024")
    c.drawString(100, 650, f"Entity John Smith works at Google - mentioned on page {i+1}")
    c.drawString(100, 600, f"Entity Jane Doe works at Microsoft - mentioned on page {i+1}")
    c.drawString(100, 550, f"Entity Alice Johnson works at OpenAI - mentioned on page {i+1}")
    c.showPage()
c.save()
```

## Expected Results
- All 200 pages ingested
- Entities extracted from all pages
- No timeout or memory overflow
- Ingestion time < 1000 seconds (5s per page)
