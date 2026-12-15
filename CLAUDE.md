# datasus-ai-search

## Estado e turno da noite
- Estado: ler TODO.md (EM PROGRESSO, depois PROXIMOS PASSOS NA ORDEM) e BACKLOG.md na raiz antes de agir. A /stop atualiza o TODO.md.
- Turno da noite (/night-review): branch noite/AAAA-MM-DD, relatório NOITE-AAAA-MM-DD.md na raiz, só commit local.
- Push de branch própria e PR em rascunho, quando o Fabiano pediu o trabalho: ok. Push na main, merge, deploy, publicação e envio externo: só com ok explícito dele (no turno da noite, nada disso).
- Segredo, .env e dado de paciente nunca entram em TODO, BACKLOG, CLAUDE.md ou relatório.

## Sobre
DATASUS em linguagem natural: o LLM gera o SQL e o DuckDB executa. Backend FastAPI (backend/main.py, com src/ no path), frontend Next.js 14 (frontend/), CLI em src/cli.py. A branch padrão do repositório é master.

## Comandos
- Backend: `python -m uvicorn backend.main:app --reload --port 8000` (rotas /health, /search, /tables, /init-db, /init-db/status, /upload-db).
- Frontend: `npm run dev` dentro de frontend (porta 3000, ver .claude/launch.json).
- Testes: `python -m pytest tests/ -v` (precisa de `pip install -r requirements.txt`; sem as dependências a coleta falha com ModuleNotFoundError).
- Variáveis em .env.example (nunca versionar o .env). Deploy: Dockerfile, Procfile, railway.toml, render.yaml.

## Estrutura
- backend/main.py: API. src/: ai_engine.py, query_executor.py, data_manager.py, importador.py, cli.py, app.py.
- frontend/app: páginas (inclui /mcp); frontend/components, lib, types.
- scripts/: init_local.py, upload_to_railway.py. tests/: 5 arquivos de teste.
- data/ (banco DuckDB) fica fora do git.
