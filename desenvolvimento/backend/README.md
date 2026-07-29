# Backend — script de teste do motor de chat

`chat_test.py` é um **stub de desenvolvimento**, não o backend final (que será FastAPI + pgvector, conforme o plano). Serve para validar, com o LLM real via Omniroute, que:

1. A conexão OpenAI-compatible funciona;
2. A separação **persona (estilo) × corpus (conteúdo)** está sendo respeitada pelo modelo;
3. A regra de nunca esconder que é uma IA está sendo obedecida mesmo com uma persona forte como a do Cabo Daciolo;
4. Quando o corpus não tem dado sobre o tema perguntado, o bot admite isso em vez de inventar.

## Como rodar

No seu terminal (Windows, com o Omniroute rodando):

```bash
export LLM_BASE_URL="http://localhost:20128/v1"
export LLM_MODEL="antigravity/gemini-2.5-flash"
# export LLM_API_KEY="..."   # só se o Omniroute exigir

python chat_test.py cabo_daciolo "Qual sua posição sobre a Nova Ordem Mundial?"
```

Ou modo interativo: `python chat_test.py cabo_daciolo`

## Nota importante sobre os dados de teste

O `dados/exemplos_documentos.jsonl` **não tem nenhum documento real do Cabo Daciolo** — de propósito. Perguntar sobre ele hoje deve fazer o bot responder que não há registro público no corpus (é o comportamento correto do RAG estrito). Não inserimos citações fabricadas atribuídas a uma pessoa real, mesmo como teste — isso violaria o princípio de "sem alucinação" do projeto. Para testar com conteúdo real, colete declarações verdadeiras com fonte e adicione ao `.jsonl` seguindo `desenvolvimento/docs/padrao-documento.md`.
