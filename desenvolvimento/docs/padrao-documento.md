# Padrão de Documento do Corpus (RAG)

Todo item ingerido no corpus — discurso, trecho de plano de governo, entrevista transcrita, postagem pública — é armazenado como um **documento** no formato JSON abaixo. Este é o contrato entre o pipeline de ingestão, o banco vetorial e o motor de chat.

## Exemplo canônico

```json
{
  "id": "doc_12345",
  "politico_id": "jair_bolsonaro",
  "nome_politico": "Jair Bolsonaro",
  "texto": "Acredito que a reforma tributária deve focar na isenção do imposto de renda para a classe média...",
  "fonte_tipo": "DISCURSO_CAMARA",
  "fonte_url": "https://www.camara.leg.br/discursos/12345",
  "data_declaracao": "2023-05-14",
  "contexto_original": "Sessão Plenária Deliberativa Extraordinária"
}
```

## Campos obrigatórios

| Campo | Tipo | Regra |
|---|---|---|
| `id` | string | Único no corpus, prefixo `doc_`. |
| `politico_id` | string | Slug estável do político (`snake_case`, sem acentos). É a chave de filtro do retrieval — o chat de um candidato **só** recupera documentos com o seu `politico_id`. |
| `nome_politico` | string | Nome público como será exibido nas citações. |
| `texto` | string | O trecho declarado, já limpo (sem HTML, sem taquigrafia). É o que vira embedding e o que o LLM recebe como contexto. |
| `fonte_tipo` | enum | Ver lista abaixo. Exibido na citação e usado no balanceamento de cobertura. |
| `fonte_url` | string (URL) | Link direto e público para a fonte original. **Sem URL pública, o documento não entra no corpus.** |
| `data_declaracao` | string (`YYYY-MM-DD`) | Data em que a declaração foi feita (não a data da coleta). |
| `contexto_original` | string | Onde/como a declaração ocorreu (sessão, veículo, evento). Aparece na citação. |

## Campos opcionais (recomendados)

| Campo | Tipo | Uso |
|---|---|---|
| `coletado_em` | string (ISO 8601) | Data/hora da ingestão — auditoria do pipeline. |
| `hash_conteudo` | string | SHA-256 de `texto` — deduplicação e verificação de integridade. |
| `tema` | string[] | Tags de pauta (`tributacao`, `saude`, `seguranca`...) para métricas de cobertura. |
| `parent_id` | string | Quando o documento é um chunk de um material maior (ex.: plano de governo fatiado), aponta para o documento-pai. |

## Valores de `fonte_tipo`

`PLANO_GOVERNO` · `DISCURSO_CAMARA` · `DISCURSO_SENADO` · `VOTACAO` · `ENTREVISTA` · `SABATINA` · `DEBATE` · `REDE_SOCIAL` · `DIARIO_OFICIAL` · `LIVRO` · `OUTRO`

(`OUTRO` exige justificativa no PR de ingestão.)

## Regras de qualidade

1. **Rastreabilidade total**: todo documento precisa ser verificável por qualquer pessoa via `fonte_url`.
2. **Fidelidade**: `texto` reproduz a declaração; edições limitam-se a limpeza técnica. Cortes são marcados com `...`.
3. **Atribuição direta**: só entra o que o político disse/escreveu/assinou — nada de "aliados afirmam que...".
4. **Equilíbrio**: os mesmos `fonte_tipo` e o mesmo esforço de coleta para todos os candidatos.
5. A lista completa de documentos por candidato é publicada na página "Como funciona" (corpus auditável).

O schema formal para validação automática está em [`../schema/documento.schema.json`](../schema/documento.schema.json). Exemplos válidos em [`../dados/exemplos_documentos.jsonl`](../dados/exemplos_documentos.jsonl).
