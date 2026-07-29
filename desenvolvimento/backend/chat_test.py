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

def carrega_persona(politico_id):
    caminho = os.path.join(PERSONAS_DIR, f"{politico_id}.md")
    if not os.path.exists(caminho):
        print(f"[aviso] persona não encontrada em {caminho}; usando tom neutro.", file=sys.stderr)
        return "(sem guia de persona específico — responda em tom neutro e factual)"
    with open(caminho, encoding="utf-8") as f:
        return f.read()

def carrega_corpus():
    docs = []
    if os.path.exists(CORPUS_PATH):
        with open(CORPUS_PATH, encoding="utf-8") as f:
            for linha in f:
                linha = linha.strip()
                if linha:
                    docs.append(json.loads(linha))
    return docs

def recupera_contexto(pergunta, politico_id, docs, top_k=3):
    """Retrieval-lite por sobreposição de palavras — placeholder para pgvector."""
    termos = set(re.findall(r"\w+", pergunta.lower()))
    candidatos = [d for d in docs if d.get("politico_id") == politico_id]
    pontuados = []
    for d in candidatos:
        palavras_doc = set(re.findall(r"\w+", d["texto"].lower()))
        score = len(termos & palavras_doc)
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

def responde(politico_id, pergunta, docs):
    persona_md = carrega_persona(politico_id)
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
        print(f"🤖 {responde(politico_id, pergunta, docs)}\n")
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
            print(f"🤖 {responde(politico_id, pergunta, docs)}\n")
        except Exception as e:
            print(f"[erro ao chamar o LLM] {e}\n")

if __name__ == "__main__":
    main()
