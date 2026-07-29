# Escopo do Projeto: OpenCode Political RAG
**Plataforma Open-Source de Simulação e Transparência Política via RAG**

---

## 1. Visão Geral do Projeto

O **OpenCode Political RAG** é uma plataforma *open-source* projetada para permitir que cidadãos, jornalistas, pesquisadores e eleitores interajam com assistentes virtuais que simulam os posicionamentos oficiais e o histórico público de figuras políticas brasileiras.

A solução utiliza uma arquitetura baseada em **Retrieval-Augmented Generation (RAG)** estrito, garantindo que todas as respostas geradas sejam fundamentadas exclusivamente em dados públicos auditáveis — como discursos oficiais da Câmara/Senado, propostas legislativas, entrevistas transcritas, livros e postagens em redes sociais.

### Objetivos Principais
- **Acessibilidade:** Democratizar o acesso ao histórico de posicionamentos e discursos políticos.
- **Imparcialidade e Auditabilidade:** Eliminar viés ideológico do modelo garantindo citações diretas e links de origem para cada declaração.
- **Conformidade Legal:** Atuar estritamente dentro da legislação brasileira (LGPD, TSE e Direitos Autorais).

---

## 2. Funcionalidades Principais

### 2.1 Interface do Usuário (Chat & Pesquisa)
- **Chat Interativo por Político:** Interface de conversa em texto onde o usuário seleciona um candidato/político e faz perguntas sobre pautas específicas.
- **Citação Obrigatória de Fontes:** Cada resposta gerada exibe notas de rodapé com a fonte original, data da declaração e link direto.
- **Linha do Tempo de Posicionamentos:** Visualização de como o discurso do político mudou ao longo dos anos sobre um mesmo tema.
- **Comparador Lado a Lado (Pro):** Funcionalidade para comparar as declarações de dois ou mais políticos sobre a mesma pauta.

### 2.2 Pipeline de Dados e Ingestão (ETL & RAG)
- **Coleta Automatizada (Scraping/APIs):** Ingestão diária de dados abertos governamentais (Câmara e Senado) e postagens públicas.
- **Transcrição de Vídeo/Áudio:** Integração com OpenAI Whisper para conversão de entrevistas e podcasts do YouTube em texto indexável.
- **Chunking e Indexação Vetorial:** Divisão inteligente de textos mantendo contexto e metadados estruturados (data, fonte, contexto).

### 2.3 Painel Administrativo e Transparência
- **Logs de Auditoria Publicamente Acessíveis:** Código do scraper e lista de documentos indexados abertos para auditoria da comunidade.
- **Dashboard de Moderação:** Interface para adicionar manualmente documentos específicos (PDFs de livros, planos de governo).

---

## 3. Arquitetura Técnica

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           FONTES DE DADOS                               │
│  [API Câmara/Senado]   [YouTube / Whisper]   [Redes Sociais]   [PDFs]   │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      PIPELINE DE INGESTÃO (ETL)                         │
│   Limpeza de Texto ──> Chunking ──> Extração de Metadados (Data/Fonte)  │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         ARMANZENAMENTO & VETORES                        │
│             [Vector Database: Qdrant / Pgvector / ChromaDB]             │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                            MOTOR DE CHAT                                │
│       Filtro por Político ──> Retrieval (Top-K) ──> LLM Prompt Rígido   │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                              INTERFACE                                  │
│             [Frontend Web / Next.js / Streamlit / NiceGUI]              │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Requisitos de Imparcialidade, Segurança e Compliance

### 4.1 Garantia de Imparcialidade
1. **RAG Estrito sem Alucinação:** O modelo é instruído a responder apenas com base no contexto recuperado. Caso a base não possua a informação, o sistema deve informar explicitamente a ausência de registro público.
2. **Equilíbrio de Cobertura:** O projeto deve ser lançado cobrindo simultaneamente políticos de diferentes vertentes ideológicas (esquerda, centro, direita) sob os mesmos critérios de raspagem.
3. **Isenção de Opinião:** O sistema não emite opiniões de valor, limitando-se a resumir declarações documentadas.

### 4.2 Conformidade Legal (Legislação Brasileira)
- **Direito de Imagem / Deepfake:** Restrição estrita a interações em **texto**. Proibido o uso de clonagem de voz (TTS) ou avatares em vídeo sintetizados.
- **Legislação Eleitoral (TSE):** Enquadramento exclusivo como **ferramenta de pesquisa acadêmica e jornalística**. Proibido o uso como plataforma de campanha ou marketing político.
- **Isenção Clara (Disclaimer):** Exibição de aviso antes de qualquer sessão de chat informando que se trata de uma simulação computacional baseada em dados públicos e sem vínculo oficial com o político.
- **LGPD:** Coleta limitada a dados de vida pública de agentes políticos no exercício de suas funções ou em declarações públicas.

---

## 5. Modelo de Negócio e Monetização

Como projeto *open-source*, o foco de receita é voltado a serviços B2B, pesquisa e planos avançados:

1. **APIs B2B para Imprensa e Fact-Checkers:** Acesso pago a APIs de busca semântica e checagem de histórico para veículos de comunicação.
2. **Plano Pro / Freemium:**
   - *Gratuito:* Acesso ao chat com limite diário de requisições.
   - *Pago:* Acesso ao comparador de políticos, relatórios em PDF, exportação de dados e consultas ilimitadas.
3. **SaaS White-Label / B2G:** Licenciamento da tecnologia para consultorias de risco político, *think tanks* e instâncias acadêmicas.
4. **Grants e Financiamento Coletivo:** Captação de recursos junto a ONGs e fundações internacionais de incentivo ao jornalismo e transparência democrática.

---

## 6. Fases de Desenvolvimento e Cronograma (Roadmap)

### Fase 1: Prova de Conceito (PoC)
- [x] Definição de arquitetura e escopo.
- [ ] Construção do scraper para API da Câmara dos Deputados (Dados Abertos).
- [ ] Implementação da ingestão de áudio via Whisper (YouTube).
- [ ] Configuração do Banco Vetorial e RAG básico para 2 políticos de vertentes opostas.

### Fase 2: MVP Open-Source
- [ ] Desenvolvimento da interface web de chat com citação de fontes.
- [ ] Automação do pipeline via Cron / Airflow.
- [ ] Publicação do repositório GitHub com documentação e licença open-source.
- [ ] Lançamento público da PoC.

### Fase 3: Expansão e Monetização
- [ ] Inclusão do módulo de comparação lado a lado.
- [ ] Criação de APIs de integração B2B.
- [ ] Lançamento dos planos Premium/Pro.
- [ ] Expansão da base para candidatos a cargos executivos e estaduais.
