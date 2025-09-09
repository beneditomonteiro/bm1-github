# BM1 AI CodeCopilot

AI-powered Odoo development assistant with 5-layer intelligence.

## Quick Start

1. Ensure Docker is running
2. Run deployment: `./scripts/deploy.sh`
3. Access dashboard: http://localhost

## Services

- **Gateway** (8000): API orchestration
- **LLM** (8001): Code generation
- **RAG** (8002): Duplicate detection
- **Auditor** (8003): Completeness checking
- **Feedback** (8004): User corrections
- **LibreChat** (3001): Chat interface
- **Odoo** (8069): ERP system
- **VS Code** (8443): Web IDE

## Architecture

The system uses a 5-layer analysis process:
1. Duplicate Prevention (RAG)
2. Pattern Recognition (LLM)
3. Knowledge Validation (RAG)
4. Code Generation (LLM)
5. Self-Auditor (Completeness Check)
