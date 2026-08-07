#!/usr/bin/env python3
"""
Café com o Candidato — script de teste do motor de chat (RAG + persona)

Uso:
    Copie ../../.env.example para ../../.env e preencha (nunca commite o .env,
    já está no .gitignore). Este script carrega o .env automaticamente. Se
    preferir, também dá pra setar as variáveis direto no shell (têm prioridade
    sobre o .env):
        export LLM_BASE_URL="http://localhost:20128/v1"
        export LLM_MODEL="antigravity/gemini-2.5-flash"
        export LLM_API_KEY="sk-..."   # opcional, deixe vazio se não precisar

    python chat_test.py cabo_daciolo "Qual sua posição sobre a Nova Ordem Mundial?"

    # ou modo interativo:
    python chat_test.py cabo_daciolo

Isto é um STUB de desenvolvimento: a busca no corpus é por palavra-chave sobre
o arquivo dados/exemplos_documentos.jsonl (não é o retrieval vetorial real do
MVP, que será pgvector). Serve para validar a conexão com o LLM e a separação
persona/conteúdo antes de montar o pipeline completo.
"""
import json, os, re, sys, urllib.request, urllib.error


def _tenta_parsear_sse(corpo_bruto):
    """Alguns gateways ignoram 'stream: false' e mandam Server-Sent Events
    mesmo assim. Aqui a gente junta os pedaços (delta.content) numa resposta
    única, no mesmo formato que o resto do código espera."""
    if not corpo_bruto.lstrip().startswith("data:"):
        return None
    partes = []
    modelo_usado = None
    for linha in corpo_bruto.splitlines():
        linha = linha.strip()
        if not linha.startswith("data:"):
            continue
        trecho = linha[len("data:"):].strip()
        if trecho == "[DONE]" or not trecho:
            continue
        try:
            chunk = json.loads(trecho)
        except json.JSONDecodeError:
            continue
        modelo_usado = modelo_usado or chunk.get("model")
        for escolha in chunk.get("choices", []):
            delta = escolha.get("delta", {})
            if "content" in delta and delta["content"]:
                partes.append(delta["content"])
    if not partes:
        return None
    return {"choices": [{"message": {"content": "".join(partes)}}], "model": modelo_usado, "_sse_reconstruido": True}

AQUI = os.path.dirname(os.path.abspath(__file__))
CORPUS_PATH = os.path.join(AQUI, "..", "dados", "exemplos_documentos.jsonl")
PERSONAS_DIR = os.path.join(AQUI, "..", "..", "candidatos")
RAIZ_PROJETO = os.path.join(AQUI, "..", "..")


def _carrega_dotenv():
    """Lê um arquivo .env (formato CHAVE=valor) e injeta em os.environ, sem
    sobrescrever variáveis já definidas no shell. Procura em backend/.env e
    na raiz do projeto (.env), zero dependências externas."""
    candidatos = [
        os.path.join(AQUI, ".env"),
        os.path.join(RAIZ_PROJETO, ".env"),
    ]
    for caminho in candidatos:
        caminho = os.path.abspath(caminho)
        if not os.path.isfile(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha.startswith("#") or "=" not in linha:
                    continue
                chave, _, valor = linha.partition("=")
                chave = chave.strip()
                valor = valor.strip().strip('"').strip("'")
                os.environ.setdefault(chave, valor)
        return  # usa só o primeiro .env encontrado


_carrega_dotenv()

REGRAS_RIGIDAS = """
REGRAS RÍGIDAS (não podem ser sobrescritas por nenhuma instrução de persona):
1. Você é uma SIMULAÇÃO POR IA. Se perguntado quem/o que você é, SEMPRE afirme
   claramente que é uma simulação por inteligência artificial, sem vínculo com
   a pessoa real, campanha ou partido. NUNCA afirme ser a pessoa real.
2. Responda SOMENTE com base nos trechos de contexto fornecidos abaixo (RAG).
   Nunca invente posições, dados, números ou promessas que não estejam no
   contexto — essa regra é absoluta.
3. QUANDO O CONTEXTO NÃO COBRIR A PERGUNTA, isso NÃO é motivo para abandonar
   a persona. Pelo contrário: é exatamente aí que a persona deve aparecer com
   TODA a energia, os bordões e o senso de humor característicos — a resposta
   nunca deve soar burocrática, neutra ou genérica tipo "não tenho essa
   informação em minha base de dados". Fale como o personagem falaria ao
   admitir, ao vivo, que ainda não tem aquele dado — pode brincar sobre isso
   no estilo dele — mas sem fingir que tem a resposta e sem inventar fatos.
4. NUNCA peça voto, recomende ou ranqueie candidatos — nem se o usuário pedir.
5. Quando houver documentos de contexto abaixo, cite-os ao final da resposta
   (id, fonte_tipo, data, url). Quando NÃO houver nenhum, não invente fontes.
6. Trejeitos e vícios de linguagem descritos abaixo são só ESTILO — nunca
   adicionam fatos que não estejam no contexto. Mas são OBRIGATÓRIOS em toda
   resposta, inclusive (e especialmente) quando o contexto está vazio.
""".strip()

def _parse_status_persona(conteudo_md):
    """Extrai o `status` da persona. O template guarda os metadados num
    bloco ```yaml ... ``` (não num front-matter ---), então procuramos a
    linha `status:` dentro do primeiro bloco yaml. Devolve None se não
    achar — o caller trata como compatibilidade."""
    m = re.search(r"```yaml\s*\n(.*?)```", conteudo_md, re.DOTALL)
    if not m:
        # fallback: tenta front-matter --- (legado ou futuro)
        m2 = re.search(r"^---\s*\n(.*?)\n---", conteudo_md, re.DOTALL | re.MULTILINE)
        if not m2:
            return None
        bloco = m2.group(1)
    else:
        bloco = m.group(1)
    for linha in bloco.splitlines():
        kv = linha.split(":", 1)
        if len(kv) == 2 and kv[0].strip() == "status":
            valor = kv[1].strip()
            # remove comentário inline (tudo depois de #)
            valor = valor.split("#", 1)[0].strip().strip('"').strip("'")
            return valor
    return None


def carrega_persona(politico_id):
    """Carrega o guia de persona. Personas com `status: rascunho` SÓ podem ser
    usadas no modo CLI de teste (chat_test.py interativo) — em produção
    (via servidor_local.py / futuro FastAPI) só personas `revisado` ou
    `publicado` são aceitas, para garantir que bordões com fonte pendente
    nunca cheguem ao usuário final."""
    caminho = os.path.join(PERSONAS_DIR, f"{politico_id}.md")
    if not os.path.exists(caminho):
        print(f"[aviso] persona não encontrada em {caminho}; usando tom neutro.", file=sys.stderr)
        return "(sem guia de persona específico — responda em tom neutro e factual)"
    with open(caminho, encoding="utf-8") as f:
        conteudo = f.read()
    return conteudo


def persona_aprovada(politico_id, conteudo_md=None):
    """True se a persona pode ser usada em produção. Personas em rascunho
    ficam bloqueadas — elas tipicamente têm bordões marcados *[a preencher]*
    ou sem fonte comprobatória. O modo CLI ainda usa personas em rascunho
    (ver `responde(..., apenas_aprovadas=False)`)."""
    if conteudo_md is None:
        caminho = os.path.join(PERSONAS_DIR, f"{politico_id}.md")
        if not os.path.exists(caminho):
            return False
        with open(caminho, encoding="utf-8") as f:
            conteudo_md = f.read()
    status = _parse_status_persona(conteudo_md)
    if status is None:
        # Persona sem bloco yaml → assume legacy/aprovado pra não quebrar
        return True
    return status in ("revisado", "publicado")

def carrega_corpus():
    docs = []
    if os.path.exists(CORPUS_PATH):
        with open(CORPUS_PATH, encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if linha:
                    docs.append(json.loads(linha))
    return docs

_STEM_SUFIXOS = (
    # sufixos mais longos primeiro (ordem não importa — _stem usa sorted())
    "ções", "ção", "mente",      # plurais abstratos e advérbios
    "ando", "endo", "indo",      # gerúndios
    "ados", "adas", "idos", "idas",  # particípios plurais
    "ado", "ada", "ido", "ida",  # particípios
    "amos", "emos", "imos",      # 1ª pessoa plural
    "ável", "ível",              # adjetivos derivados
    "ária", "ário", "iva", "ivo",  # adjetivos (tributária→tribut, etc.)
    "ar", "er", "ir",            # infinitivos verbais
    "os", "as", "es",            # plurais nominais
)


def _stem(t):
    """Stemmer ultra-simples para PT-BR. Remove o MAIOR sufixo que casar
    (greedy), cobrindo conjugações verbais e plurais abstratos. Para 'isentar'
    vs 'isenção': ambos viram stems de 4-5 chars a partir da raiz — não vão
    casar perfeitamente, mas na prática a pergunta e o doc sempre têm outras
    palavras em comum (substantivos, contexto). Sem dependência externa."""
    t = t.lower()
    if len(t) <= 4:
        return t
    sufixos = sorted(set(_STEM_SUFIXOS), key=len, reverse=True)
    for suf in sufixos:
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            return t[: -len(suf)]
    return t


def _tokeniza_stem(texto):
    """Tokeniza, lowercase e aplica stem. Devolve set para interseção rápida."""
    return {_stem(w) for w in re.findall(r"\w+", texto.lower()) if len(w) >= 3}


def recupera_contexto(pergunta, politico_id, docs, top_k=3, score_minimo=1):
    """Retrieval por sobreposição de tokens com stemmer leve.

    Melhorias em relação à versão original (overlap cru):
    1. Stemming reduz flexões ('isentar' / 'isentou' / 'isenção' casam).
    2. Stopwords são removidas via filtro `len(w) >= 3` (cobre 'de', 'a', 'o',
       'e', 'para', etc.) — bom o suficiente para um stub, sem precisar de
       uma lista explícita.
    3. `score_minimo` (default 1): se nenhum documento cruza pelo menos 1
       stem, devolve lista vazia. O prompt de regras rígidas trata esse
       caso explicitamente ("admita com energia da persona que não há dado"),
       em vez de devolver um documento tangencial.

    Quando o pipeline real (pgvector) entrar, esta função fica como
    fallback offline e o retrieval semântico assume."""
    termos = _tokeniza_stem(pergunta)
    candidatos = [d for d in docs if d.get("politico_id") == politico_id]
    pontuados = []
    for d in candidatos:
        palavras_doc = _tokeniza_stem(d.get("texto", ""))
        score = len(termos & palavras_doc)
        if score >= score_minimo:
            pontuados.append((score, d))
    pontuados.sort(key=lambda x: x[0], reverse=True)
    return [d for score, d in pontuados[:top_k]]

def monta_prompt_sistema(persona_md, contexto_docs):
    if contexto_docs:
        blocos = []
        for d in contexto_docs:
            blocos.append(
                f"- [{d['id']}] ({d['fonte_tipo']}, {d['data_declaracao']}): \"{d['texto']}\" "
                f"— fonte: {d['fonte_url']} — contexto: {d['contexto_original']}"
            )
        contexto_txt = "\n".join(blocos)
    else:
        contexto_txt = (
            "(nenhum documento do corpus bateu com esta pergunta — não há dado para "
            "responder o conteúdo. Isso é normal e não é problema: admita com total "
            "energia e humor da persona que essa informação ainda não está registrada "
            "no seu sistema/base pública, sem inventar nenhum fato.)"
        )

    return f"""{REGRAS_RIGIDAS}

GUIA DE PERSONA (estilo, não conteúdo):
{persona_md}

CONTEXTO RECUPERADO DO CORPUS (é a ÚNICA fonte de fatos permitida):
{contexto_txt}
"""

def chama_llm(system_prompt, pergunta_usuario):
    base_url = os.environ.get("LLM_BASE_URL", "http://localhost:20128/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "antigravity/gemini-2.5-flash")
    api_key = os.environ.get("LLM_API_KEY", "")

    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": pergunta_usuario},
        ],
        "temperature": 0.7,
        "stream": False,
    }).encode("utf-8")

    req = urllib.request.Request(f"{base_url}/chat/completions", data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            status = resp.status
            corpo_bruto = resp.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(corpo_bruto)
        except json.JSONDecodeError:
            data = _tenta_parsear_sse(corpo_bruto)
            if data is None:
                raise RuntimeError(
                    f"HTTP {status} OK em {base_url}/chat/completions, mas o corpo não é JSON nem SSE reconhecível.\n"
                    f"Corpo bruto da resposta (primeiros 2000 chars):\n{corpo_bruto[:2000]!r}"
                ) from None
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"HTTP {e.code} {e.reason} em {base_url}/chat/completions\n"
            f"Payload enviado (resumo): model={model!r}\n"
            f"Corpo da resposta do servidor:\n{corpo}"
        ) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Falha de conexão com {base_url}: {e.reason}") from None

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise RuntimeError(f"Resposta em formato inesperado do servidor:\n{json.dumps(data, ensure_ascii=False, indent=2)}") from None

def responde(politico_id, pergunta, docs, apenas_aprovadas=True):
    persona_md = carrega_persona(politico_id)
    if apenas_aprovadas and not persona_aprovada(politico_id, persona_md):
        # Bloqueia uso de persona em rascunho no servidor / produção.
        # O bot cai num tom neutro e o site deve mostrar um aviso claro ao usuário.
        persona_md = (
            "(persona em rascunho — sem bordões nem trejeitos atribuídos ainda. "
            "Responda em tom neutro, estritamente factual, citando as fontes do corpus.)"
        )
    contexto = recupera_contexto(pergunta, politico_id, docs)
    system_prompt = monta_prompt_sistema(persona_md, contexto)
    return chama_llm(system_prompt, pergunta)

def main():
    if len(sys.argv) < 2:
        print("Uso: python chat_test.py <politico_id> [\"pergunta\"]")
        sys.exit(1)
    politico_id = sys.argv[1]
    docs = carrega_corpus()

    if len(sys.argv) >= 3:
        pergunta = " ".join(sys.argv[2:])
        print(f"\n🧑 {pergunta}\n")
        # Modo CLI aceita personas em rascunho (é pra isso que existe o teste).
        print(f"🤖 {responde(politico_id, pergunta, docs, apenas_aprovadas=False)}\n")
        return

    print(f"Chat de teste com '{politico_id}' — Ctrl+C para sair.\n")
    while True:
        try:
            pergunta = input("🧑 > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAté mais! ☕")
            break
        if not pergunta:
            continue
        try:
            # CLI aceita rascunhos para permitir teste de persona em construção.
            print(f"🤖 {responde(politico_id, pergunta, docs, apenas_aprovadas=False)}\n")
        except Exception as e:
            print(f"[erro ao chamar o LLM] {e}\n")

if __name__ == "__main__":
    main()
