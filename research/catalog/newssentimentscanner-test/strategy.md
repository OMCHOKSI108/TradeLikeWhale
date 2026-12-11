# News sentiment feature research

Status: **research-only**. This bundle preserves the exact original research source.
It is not advertised as a worker-executable or broker-validated strategy.

## Architecture and logic

The notebook is the authoritative specification for its data transformations, entry
conditions, exits, sizing assumptions, and simulation. `default.json` records its
source path, definitions, architecture, and source digest. `implementation.py` is a
read-only reference adapter; it does not execute cells or load serialized models.

Definitions: get_vader_polarity.

Canonical notebook: `research/notebooks/experiments/NewsSentimentScanner/test.ipynb`.

## Preserved implementation

```python
text = "Gold Bull Market: Trading Expert Issues Warning - And Huge Opportunity"

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

def get_vader_polarity(text):
    scores = analyzer.polarity_scores(text)
    return scores['compound']  # Compound score: -1 (neg) to +1 (pos)

# usage...
sentence = text
polarity = get_vader_polarity(sentence)
print(f"VADER Polarity (Compound Score): {polarity:.2f}")



```

## Promotion requirements

Extract a pure signal implementation, supply validated trading parameters, and test
its outputs against the notebook before registering it with the worker. Research
results alone do not establish broker compatibility or future profitability.
