# ☕ Café com o Candidato

**Plataforma open source onde qualquer pessoa pode "conversar" com uma simulação por IA de um presidenciável — construída inteiramente sobre declarações públicas documentadas, com fonte, e mantida só por doação.**

> ⚠️ **Aviso antes de qualquer coisa:** tudo que este bot diz é uma **simulação gerada por inteligência artificial**. Ele não é, não representa, e não fala pelos candidatos reais. Não tem vínculo com nenhuma campanha, partido ou comitê eleitoral. Este projeto não faz propaganda eleitoral, não recomenda candidatos e não pede voto — em nenhuma hipótese.

---

## Por que este projeto existe

O debate político brasileiro é cheio de recorte, viés de quem está contando e informação difícil de verificar. A ideia do Café com o Candidato é simples: pegar **o que os candidatos já disseram publicamente** — planos de governo, discursos, entrevistas, sabatinas — e deixar qualquer pessoa perguntar diretamente sobre isso, numa conversa, com a fonte de cada resposta à mão pra conferir.

A parte divertida é que o bot responde com os **trejeitos e vícios de linguagem** de cada candidato — mas isso é só a embalagem. O conteúdo vem sempre do que está documentado, nunca do que o modelo "acha" que o candidato pensaria.

### Isto **não é**

- Uma ferramenta de campanha, marketing político ou propaganda eleitoral.
- Um jeito de "descobrir" a opinião real de um candidato sobre algo que ele nunca declarou publicamente.
- Um substituto pra ler o plano de governo, assistir ao debate ou acompanhar o trabalho de fact-checking de veículos jornalísticos — pelo contrário, a ideia é te dar a fonte pra você ir direto na origem.
- Afiliado a qualquer candidato, partido, campanha ou comitê eleitoral.

### Isto **é**

- Uma ferramenta educativa, jornalística e de pesquisa, de acesso livre, sobre declarações públicas de figuras políticas.
- Um projeto onde **imparcialidade é regra de arquitetura**, não promessa de marketing: os mesmos critérios de coleta valem para candidatos de qualquer espectro político.
- Um exercício de transparência radical: o código, os prompts, os critérios de coleta e a lista de documentos usados por cada candidato são **todos públicos e auditáveis**.

---

## Princípios inegociáveis

1. **100% open source.** Código, prompts de sistema, guias de persona, scrapers e a lista de documentos indexados por candidato são públicos.
2. **Imparcialidade por construção.** Todo presidenciável com candidatura registrada entra sob os mesmos critérios de coleta, volume e qualidade de dados. Nenhum tratamento diferenciado.
3. **RAG estrito, sem alucinação.** O bot responde só com base em documentos do corpus, com citação de fonte. Quando não há dado sobre um tema, ele diz isso claramente — nunca inventa posição.
4. **Persona é estilo, nunca conteúdo.** Os trejeitos de fala de cada candidato vêm de um guia de persona auditável; o conteúdo factual vem exclusivamente do corpus documentado.
5. **O bot nunca pede voto, nem recomenda ou ranqueia candidatos** — em nenhuma hipótese, mesmo se o usuário pedir.
6. **Simulação declarada em toda parte.** Aviso antes do chat, rótulo em cada resposta, banner fixo durante a conversa. O bot se identifica como IA sempre que perguntado.
7. **Monetização exclusiva por doação.** Sem anúncios, sem planos pagos, sem API comercial, sem patrocínio político. O botão "☕ Compre-nos um café" existe, mas no MVP está intencionalmente inativo.

O racional completo — modelo de produto, arquitetura, roadmap — está em [`plano_cafe_com_o_candidato.md`](./plano_cafe_com_o_candidato.md).

---

## Conformidade legal (Brasil)

Regras seguidas voluntariamente, mesmo o projeto não sendo comunicação de campanha (Res. TSE nº 23.610/2019, alterada pelas Res. nº 23.732/2024 e nº 23.755/2026):

- **Rotulagem obrigatória de IA** (art. 9º-B): toda resposta traz o rótulo "Simulação por IA", com banner e modal de aviso antes do chat.
- **Vedação de deep fake** (art. 9º-C): a interação é **exclusivamente em texto** — sem clonagem de voz, avatar ou vídeo sintetizado, para sempre.
- **Sem simulação de interlocução com campanha**: o projeto não tem vínculo, financiamento ou coordenação com nenhum candidato, partido ou comitê.
- **Pausa em período crítico**: o chat é pausado nas 72h antes até 24h depois da votação.
- **LGPD**: coleta limitada a dados de vida pública de agentes políticos no exercício de suas funções ou em declarações públicas.

Isso não é aconselhamento jurídico — é a nossa interpretação de boa-fé, documentada para que qualquer pessoa possa auditar e apontar erros pela ouvidoria ou por uma issue.

---

## Estrutura do repositório

```
.
├── plano_cafe_com_o_candidato.md   # plano completo de produto e roadmap
├── escopo_projeto_opencode.md      # escopo original (referência histórica)
├── .env.example                    # template de configuração (copie para .env)
│
├── publico/                        # protótipo do site (frontend)
│   ├── index.html                  # chat principal com os candidatos
│   ├── quem-falou.html             # jogo "Quem falou?" (adivinhe quem disse a proposta)
│   └── README.md
│
├── candidatos/                     # um arquivo de persona por candidato
│   └── <politico_id>.md            # trejeitos e vícios de linguagem, com fonte
│
└── desenvolvimento/
    ├── docs/padrao-documento.md    # formato de todo documento do corpus (RAG)
    ├── schema/documento.schema.json# validação automática do formato acima
    ├── personas/_template.persona.md # template para criar a persona de um novo candidato
    ├── dados/exemplos_documentos.jsonl
    └── backend/
        ├── chat_test.py           # script CLI de teste do motor RAG + persona
        └── servidor_local.py      # servidor local (ponte entre o site e o LLM)
```

---

## Como rodar localmente

Pré-requisitos: Python 3.10+ e acesso a um endpoint de LLM compatível com a API da OpenAI (local ou de algum provedor).

```bash
# 1. Configure suas variáveis de ambiente
cp .env.example .env
# edite o .env com a URL/modelo/chave do seu provedor de LLM

# 2. Suba o servidor local (ponte entre o site e o LLM)
cd desenvolvimento/backend
python servidor_local.py
# fica escutando em http://127.0.0.1:8787 — 100% local, nada exposto à internet

# 3. Abra o site
# publico/index.html — dê duplo clique ou sirva com qualquer servidor estático
```

Sem o servidor local rodando, o site cai automaticamente em **modo demonstração**, com respostas de exemplo claramente marcadas — ele nunca finge ter dado real quando não tem.

Também dá pra testar o motor de RAG + persona direto no terminal, sem o site:

```bash
python desenvolvimento/backend/chat_test.py <politico_id> "sua pergunta aqui"
```

---

## Como contribuir

Este projeto só funciona com gente colaborando na coleta e na auditoria. Formas de ajudar:

1. **Adicionar documentos ao corpus** — declarações públicas com fonte, seguindo [`desenvolvimento/docs/padrao-documento.md`](./desenvolvimento/docs/padrao-documento.md). Toda entrada precisa de link público verificável.
2. **Criar ou revisar uma persona** — copie [`desenvolvimento/personas/_template.persona.md`](./desenvolvimento/personas/_template.persona.md), preencha os trejeitos com fonte, e abra um PR. Nenhum bordão entra sem link comprovando que é característico do candidato.
3. **Apontar viés ou desequilíbrio de cobertura** — abra uma issue. Auditoria da comunidade é parte do produto, não um extra.
4. **Reportar bug ou resposta problemática** — pela ouvidoria no site ou por issue aqui.

Todo PR de persona ou corpus passa por revisão — o objetivo é manter o padrão de imparcialidade e rastreabilidade em qualquer contribuição.

---

## Licença

Este projeto é distribuído sob a **GNU Affero General Public License v3.0** ([texto completo](./LICENSE)). Resumindo: você pode usar, estudar, modificar e redistribuir livremente — inclusive comercialmente — desde que qualquer versão modificada, mesmo rodando só como serviço de rede, também tenha seu código-fonte disponível publicamente. Escolhemos a AGPL justamente para proteger a transparência do projeto: nenhum fork hospedado pode virar caixa-preta.

## Ouvidoria e contato

Erros, respostas fora do tom, ou contestação de conteúdo por parte de algum candidato/campanha: use o formulário de ouvidoria no site ou abra uma issue neste repositório.

---

*Café com o Candidato é um projeto independente, apartidário, sem fins lucrativos e mantido por doações voluntárias.*
