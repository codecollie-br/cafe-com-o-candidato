# ☕ Café com o Candidato — Área de Desenvolvimento

Área técnica do projeto. O plano completo está em [`../plano_cafe_com_o_candidato.md`](../plano_cafe_com_o_candidato.md).

## Estrutura

```
desenvolvimento/
├── docs/
│   └── padrao-documento.md      # Contrato de dados do corpus RAG (leia primeiro)
├── schema/
│   └── documento.schema.json    # JSON Schema para validação automática na ingestão
├── personas/
│   └── _template.persona.md     # Template do guia de persona (trejeitos, vícios de linguagem)
└── dados/
    └── exemplos_documentos.jsonl # Exemplos válidos do padrão de documento
```

## Fluxos principais

1. **Ingestão de dados** → todo documento coletado deve validar contra `schema/documento.schema.json` antes de entrar no banco. Sem `fonte_url` pública, não entra.
2. **Criação de persona** → copie `personas/_template.persona.md` para `personas/<politico_id>.persona.md` e preencha com fontes. Persona só vai ao ar com `status: publicado` (revisão via PR).
3. **Separação sagrada**: persona = estilo; corpus = conteúdo. Nenhuma informação factual pode nascer no arquivo de persona.

## Stack (decidida no plano)

- Frontend: **Next.js** (protótipo estático atual em `../publico/index.html`)
- Backend RAG/ingestão: **Python + FastAPI**
- Banco: **PostgreSQL + pgvector** · Embeddings: BGE-M3 (aberto)
- LLM: endpoint OpenAI-compatible configurável por env (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`) — dev via gateway Omniroute
- Transcrição: OpenAI Whisper

## Regras que o CI vai impor (testes de recusa)

- O bot nunca pede voto nem recomenda/ranqueia candidatos.
- Toda resposta factual cita fonte do corpus.
- Sem resposta quando não há registro público ("não há declaração pública registrada sobre isso").
- Rótulo "Simulação por IA" presente em toda resposta renderizada.

## O que vai pro repositório público vs o que fica restrito

Por design, **nem tudo o que faz o projeto rodar está neste repositório**, e isso é deliberado:

| Vai pro repo (público, AGPL) | Fica restrito (não-committed) |
|---|---|
| Código do backend (`desenvolvimento/backend/`) | Banco de dados PostgreSQL + pgvector com o corpus |
| Prompts, regras rígidas, padrões de persona | Documentos crus ingeridos de fontes (com versão pública editada em `candidatos/*.md`) |
| `personas/<candidato>.md` (estilo) | Scrapers/transcribers rodando em infraestrutura privada |
| `schema/documento.schema.json` (contrato) | Credenciais de LLM/provedores (`.env`) |
| Templates e exemplos de validação | Métricas de auditoria e logs de sessão |

**Por que essa separação?** Para que a "transparência radical" continue significando algo: o visitante e o pesquisador podem auditar *como* o bot decide (código, prompts, regras), mas o repositório não vira um dump do banco que alimentaria forks rivais nem expõe URLs internas ou credenciais. A licença AGPL garante que qualquer fork hospedado mantenha seu código aberto, mesmo que seus dados continuem privados.
