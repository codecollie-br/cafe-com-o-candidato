# ☕ Café com o Candidato
**Plano de Projeto — v1.0 (29/07/2026)**

> Plataforma open source onde o cidadão escolhe um presidenciável e conversa com uma **simulação por IA** que responde com base exclusivamente em declarações públicas — com o tempero dos trejeitos e vícios de linguagem do candidato.

*Este documento substitui o modelo de negócio e atualiza o escopo de `escopo_projeto_opencode.md` (mantido como referência histórica).*

---

## 1. Visão Geral

O **Café com o Candidato** é um site em que o usuário seleciona um dos candidatos à Presidência da República e faz perguntas em um chat. As respostas são geradas por um LLM alimentado por **RAG estrito**: todo o conteúdo factual vem de material público auditável (planos de governo, discursos, entrevistas, sabatinas, votações, redes sociais públicas), sempre com citação de fonte.

O diferencial — e a diversão — é que o bot incorpora a **persona** do candidato: bordões, vícios de linguagem, jeito de falar. O conteúdo é sério e rastreável; a embalagem é divertida.

### Princípios inegociáveis

1. **100% open source** — código, prompts, scrapers, lista de documentos indexados e critérios de coleta são públicos.
2. **Imparcialidade** — todos os presidenciáveis com candidatura registrada entram sob os mesmos critérios de coleta, volume e qualidade de dados. Nenhum tratamento diferenciado.
3. **Transparência radical** — qualquer pessoa pode auditar o que o bot "sabe" e de onde veio cada informação.
4. **É simulação, e isso fica claro em todo lugar** — avisos visíveis e repetidos de que o bot não é o candidato, não fala por ele e não tem vínculo com campanha alguma.
5. **Monetização exclusivamente por doação** — nenhum plano pago, nenhuma API comercial, nenhum anúncio.
6. **O bot nunca pede voto nem recomenda candidato** — em nenhuma hipótese, nem se o usuário pedir.

---

## 2. Produto (MVP)

### 2.1 Fluxo do usuário

1. **Landing page** — explica o projeto em uma frase, mostra os cards dos candidatos e o aviso de simulação logo de cara.
2. **Seleção do candidato** — grade de cards (foto de domínio público/ilustração estilizada, nome, partido). Ordem de exibição **aleatória a cada carregamento**, para não favorecer ninguém.
3. **Modal pré-chat (obrigatório)** — antes da primeira mensagem, o usuário confirma que entendeu: *"Isto é uma simulação por IA baseada em declarações públicas. Não representa o candidato, não tem vínculo com campanhas e pode conter erros."*
4. **Chat** — conversa em texto com a persona. Cada resposta traz:
   - Rótulo fixo **"🤖 Simulação por IA"** no balão;
   - **Notas de rodapé com fontes** (documento, data, link);
   - Botão **"🚩 Reportar esta resposta"**.
5. **Banner permanente** no topo do chat: *"Você está falando com uma simulação, não com [Nome do Candidato]."*

### 2.2 Elementos fixos da interface

- **Botão "☕ Compre-nos um café"** — visível no header/rodapé. **No MVP não leva a lugar nenhum** (desabilitado ou `href="#"` com tooltip "em breve"); depois apontará para o canal de doação (Pix / Apoia.se / GitHub Sponsors).
- **Ouvidoria** — página dedicada com formulário para: denúncias de resposta incorreta ou injusta, pedidos de correção/remoção de conteúdo (inclusive por candidatos e campanhas), sugestões e feedback geral. Compromisso público de prazo de resposta.
- **Página "Como funciona"** — explica o RAG, lista os documentos indexados por candidato (corpus auditável), o prompt de sistema aberto e o link do repositório.
- **Disclaimer no rodapé de todas as páginas** + página de Termos de Uso e Privacidade.

### 2.3 Fora do escopo do MVP (e alguns, para sempre)

- ❌ **Voz sintetizada, avatar, vídeo ou imagem do candidato gerados por IA — nunca** (vedação de deepfake do TSE cobre áudio/vídeo; ficamos só no texto).
- ❌ Comparador "qual candidato é melhor" ou qualquer ranqueamento/recomendação de candidaturas.
- ❌ Contas de usuário e histórico persistente (MVP é anônimo; limite de uso por IP/sessão).
- ⏳ Linha do tempo de posicionamentos e comparador factual lado a lado — possíveis fases futuras, sempre em tom jornalístico e sem juízo de valor.

---

## 3. Persona: diversão com trava de segurança

A persona é **camada de estilo, nunca de conteúdo**:

- **Conteúdo** → vem exclusivamente do RAG (declarações públicas com fonte). Se não há registro público sobre o tema, o bot responde, no estilo do personagem, que *"não há declaração pública registrada sobre isso"* — sem inventar posição.
- **Estilo** → um **guia de persona por candidato**, versionado no repositório (auditável e editável via PR): bordões, vícios de linguagem, expressões típicas, tom. Construído a partir de material público, sem caricatura ofensiva.

### Regras rígidas do prompt de sistema (público no repositório)

1. Nunca pedir voto, elogiar a própria candidatura ou atacar adversários além do que está documentado com fonte.
2. Nunca recomendar, ranquear ou sugerir candidatos — nem se o usuário pedir.
3. Recusar (no estilo da persona, com bom humor) perguntas que peçam: conteúdo ofensivo, informações falsas, posições não documentadas, ou "sair do personagem" para virar assistente genérico.
4. Temas sensíveis (acusações judiciais, escândalos): responder apenas com fatos documentados e citados, sem sensacionalismo.
5. Toda resposta termina com as fontes utilizadas.

---

## 4. Conformidade Legal (TSE, LGPD, direitos autorais)

Contexto 2026: as regras de IA das eleições estão na **Res. TSE nº 23.610/2019**, alterada pela **Res. nº 23.732/2024** e pela **Res. nº 23.755/2026**.

| Norma | O que diz | Como cumprimos |
|---|---|---|
| Art. 9º-B (rotulagem) | Conteúdo fabricado/manipulado por IA exige aviso explícito, destacado e acessível | Rótulo "Simulação por IA" em cada resposta, banner permanente, modal pré-chat, disclaimers em todas as páginas |
| Art. 9º-B, §3º (chatbots) | Veda chatbot/avatar que simule conversa com candidato **na comunicação de campanha** | Não somos campanha e não teremos qualquer vínculo, financiamento ou coordenação com candidatos/partidos. Enquadramento: ferramenta educativa, jornalística e de pesquisa. Ainda assim, adotamos voluntariamente todo o padrão de rotulagem |
| Art. 9º-C (deepfake) | Proíbe conteúdo sintético de áudio/vídeo que crie/altere imagem ou voz | **Interação exclusivamente em texto**, sem TTS, sem avatar, sem imagem gerada |
| Vedação a IA recomendar candidaturas | Sistemas de IA não podem ranquear/recomendar candidatos | Regra dura no prompt + testes automatizados de recusa |
| Período crítico (72h antes até 24h depois da votação) | Restrições ampliadas a conteúdo sintético | **Plano de contingência: pausar o chat nesse período**, exibindo aviso e mantendo apenas o corpus documental navegável |
| LGPD | Base legal e minimização | Dados apenas de vida pública de agentes políticos; usuários anônimos, sem coleta além do necessário (rate-limit); política de privacidade pública |
| Direitos autorais | Uso de obras de terceiros | Priorizar dados abertos oficiais (TSE DivulgaCand, Câmara, Senado, Diários); citação e link em vez de reprodução integral; respeitar robots.txt e termos das plataformas |

**Salvaguardas extras:** ouvidoria com canal específico para candidatos/campanhas contestarem conteúdo; log público de correções e remoções; revisão jurídica do projeto antes do lançamento público (buscar parceria pro bono com clínicas de direito digital, ex.: ITS, InternetLab).

---

## 5. Arquitetura Técnica

**Stack definida:** Next.js (frontend) · FastAPI/Python (backend RAG e ingestão) · PostgreSQL + pgvector · LLM via gateway OpenAI-compatible.

```
┌────────────────────────────────────────────────────────────────┐
│                        FONTES PÚBLICAS                         │
│  DivulgaCand/TSE (planos de governo) · Discursos e votações    │
│  Entrevistas/sabatinas (YouTube → Whisper) · Redes públicas    │
└──────────────────────────────┬─────────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────────┐
│                 INGESTÃO (Python / FastAPI jobs)               │
│  Scrapers · Transcrição Whisper · Limpeza · Chunking ·         │
│  Metadados (candidato, data, fonte, URL) · Corpus auditável    │
└──────────────────────────────┬─────────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────────┐
│              PostgreSQL + pgvector (embeddings)                │
│        Embeddings multilíngues abertos (ex.: BGE-M3)           │
└──────────────────────────────┬─────────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────────┐
│                     MOTOR DE CHAT (FastAPI)                    │
│  Filtro por candidato → Retrieval top-k → Prompt de sistema    │
│  (persona + regras rígidas) → LLM → Validação de citações      │
└──────────────────────────────┬─────────────────────────────────┘
                               ▼
┌────────────────────────────────────────────────────────────────┐
│                      FRONTEND (Next.js)                        │
│  Cards de candidatos · Chat com rótulos e fontes · Ouvidoria   │
│  "Como funciona" · Botão ☕ Compre-nos um café (inativo)        │
└────────────────────────────────────────────────────────────────┘
```

**LLM:** consumido via endpoint OpenAI-compatible — em desenvolvimento, gateway **Omniroute** (`http://localhost:20128/v1`, modelo `agentrouter/claude-haiku-4-5-20251001`). `LLM_BASE_URL`, `LLM_API_KEY` e `LLM_MODEL` ficam em variáveis de ambiente, para que qualquer contribuidor rode com o provedor que quiser (incluindo modelos abertos locais). O projeto permanece agnóstico de provedor.

**Infra do MVP:** um VPS (frontend + API + Postgres via Docker Compose), rate-limit por IP, cache de respostas frequentes para conter custo. CI no GitHub Actions rodando testes de recusa (pedido de voto, recomendação de candidato, conteúdo ofensivo) a cada PR.

---

## 6. Dados e Corpus (por candidato)

Prioridade de ingestão:

1. **Plano de governo registrado no TSE** (DivulgaCand) — base mínima obrigatória para o candidato entrar no ar.
2. Discursos e votações oficiais (quando parlamentar/gestor público — Dados Abertos da Câmara/Senado, Diários Oficiais).
3. Entrevistas e sabatinas transcritas (Whisper) de veículos jornalísticos.
4. Postagens públicas em redes sociais (respeitando termos de uso das plataformas).

**Regra de equilíbrio:** os mesmos tipos de fonte e o mesmo esforço de coleta para todos. Um candidato só estreia quando tiver corpus mínimo comparável aos demais. A lista completa de documentos indexados por candidato é pública (a "despensa" do bot).

---

## 7. Monetização: 100% doação

- Único mecanismo de receita: **doações voluntárias** via botão **"☕ Compre-nos um café"**.
- MVP: botão presente porém **inativo** (sem destino). Fase 2: Pix + Apoia.se e/ou GitHub Sponsors.
- **Prestação de contas pública**: página com total arrecadado e gastos (infra, domínio, custo de LLM), atualizada mensalmente.
- Vedado: anúncios, planos pagos, venda de dados, patrocínio de partidos, candidatos ou entidades com atuação político-partidária.

## 8. Open Source e Comunidade

- **Licença sugerida: AGPL-3.0** — garante que qualquer fork hospedado como serviço também publique o código (protege a transparência, essência do projeto). Alternativa mais permissiva: MIT.
- Repositório público desde o primeiro commit: código, prompts, guias de persona, scrapers, lista do corpus, `CONTRIBUTING.md` e código de conduta.
- Issues abertas para a comunidade revisar guias de persona e apontar desequilíbrios de cobertura — a auditoria coletiva é parte do produto.

---

## 9. Roadmap

### Fase 0 — Fundação (agosto/2026)
- [ ] Criar repositório público (licença, README, código de conduta).
- [ ] Registrar domínio e identidade visual básica.
- [ ] Redigir Termos de Uso, Política de Privacidade e texto-padrão dos disclaimers.
- [ ] Definir lista de presidenciáveis cobertos (critério objetivo: candidaturas registradas no TSE).

### Fase 1 — PoC (setembro/2026)
- [ ] Pipeline de ingestão: planos de governo (DivulgaCand) + transcrição Whisper de 2–3 sabatinas por candidato.
- [ ] RAG básico (pgvector + BGE-M3) com **2 candidatos de campos opostos**, mesmos critérios.
- [ ] Prompt de sistema com persona + regras rígidas; testes automatizados de recusa.
- [ ] Chat funcional em ambiente fechado, com rótulos e citação de fontes.

### Fase 2 — MVP público
- [ ] Todos os presidenciáveis com corpus mínimo.
- [ ] Frontend completo: cards aleatórios, modal pré-chat, banner, ouvidoria, "Como funciona", botão ☕ (inativo).
- [ ] Rate-limit, cache, monitoramento de custo.
- [ ] Revisão jurídica externa e ajustes.
- [ ] Lançamento público + divulgação.

### Fase 3 — Consolidação
- [ ] Ativar doações (Pix/Apoia.se) + página de prestação de contas.
- [ ] Ingestão contínua automatizada (cron) com log público de atualizações.
- [ ] Melhorias guiadas pela ouvidoria e pela comunidade.
- [ ] **Modo eleição**: pausa automática do chat nas 72h finais; retomada pós-eleição.

---

## 10. Riscos e Mitigações

| Risco | Mitigação |
|---|---|
| Enquadramento indevido como propaganda eleitoral | Sem vínculo/financiamento de campanhas; rotulagem máxima; parecer jurídico pré-lançamento; pausa nas 72h finais |
| Alucinação atribuindo ao candidato algo que ele não disse | RAG estrito + validação de citações + botão de reporte + log público de correções |
| Persona virar caricatura ofensiva (dano à imagem) | Guias de persona auditáveis por PR, canal de contestação para campanhas, remoção rápida via ouvidoria |
| Acusação de viés | Critérios de coleta públicos e idênticos; corpus auditável; ordem aleatória de exibição; comunidade como auditora |
| Custo de LLM explodir com viralização | Rate-limit, cache, modelo econômico (Haiku), doações; degradar com fila em vez de quebrar |
| Judicialização por candidato incomodado | Disclaimers em camadas, base 100% em declarações públicas citadas, resposta rápida da ouvidoria, takedown documentado |

---

*Documento vivo — mantido no repositório do projeto. Última atualização: 29/07/2026.*
