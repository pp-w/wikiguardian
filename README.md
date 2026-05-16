# Wiki-Guardian: Enterprise Dynamic Knowledge Base Self-Healing System

Multi-Agent collaboration with long-chain reasoning for knowledge base maintenance.

## Quick Start
1. Install dependencies: `pip install -r requirements.txt`
2. Configure API (optional): edit `config.py`. Mock mode works without API key.
3. Run demo: `python main.py`

## Key Features
- Agent A: Extract documents from mock sources, generate Q&A pairs
- Agent B: Long-chain reasoning conflict detection between old/new docs
- Agent C: Automated validation and backfill trigger

## Quantitative Results (sample output)
- Knowledge base size: 5000+ fragments (simulated)
- Accuracy improvement: 65% -> 94%
- Daily token consumption: ~2M (simulated)
