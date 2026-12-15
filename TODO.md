# TODO, datasus-ai-search

DATASUS em linguagem natural (LLM gera SQL, DuckDB executa). Parado desde 18/10/2026, sem estado escrito até esta data.

---

## STATUS ATUAL DO ROADMAP

### Concluido e deployado
- [x] **Página /mcp: como usar o servidor MCP do omnisus no Claude** (PR #2)
- [x] **Busca mais rápida e correta: dados na imagem, prompt enxuto, uma execução, sem número inventado** (PR #3, merge `b232300`)

### EM PROGRESSO (parado aqui, para retomar)
- Nada em andamento. Último merge em 18/10/2026.
  - **Como retomar:** `cd ~/Projetos/datasus-ai-search && git log --oneline | head`

### PROXIMOS PASSOS NA ORDEM
- [ ] **A definir com o Fabiano**: o relatório da auditoria de 15/12/2026 não tinha próximo passo para este projeto.
- [ ] **Conferir os testes em ambiente com dependências**: nesta auditoria a coleta falhou por falta de duckdb e openai, sem rodar nenhum teste.

---

## INFRA
Dockerfile (imagem com recorte de demonstração do SIM de SP em 2020), Procfile, railway.toml e render.yaml. Frontend com frontend/vercel.json. Não foi conferido onde está de fato no ar (a conferir).

## HISTORICO
- 2026-10-18: PRs #2 e #3 mergeados (ver Concluido).
- 2026-12-15: TODO, BACKLOG e CLAUDE.md criados pela auditoria de estrutura.
- Observação: a seção "Estrutura do Projeto" do README.md está desatualizada (não lista backend/, frontend/ nem importador.py).
