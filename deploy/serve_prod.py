"""Entrypoint de produção da ponte /api do Café com o Candidato.

O `servidor_local.py` do repo faz bind em 127.0.0.1 (ele foi escrito pra rodar na
máquina do dev, ao lado do navegador). Num container isso não serve: o Traefik
precisa alcançar a porta de fora. Este wrapper reaproveita o Handler dele sem
alterar uma linha do repo — só troca o endereço de bind e lê a porta do ambiente.

Além do bind, este arquivo faz duas coisas que o repo (ainda) não faz:

  1. REGRAS DE PRODUÇÃO no prompt — três regras que faltavam, descobertas ao vivo.
  2. RAG DE VERDADE — o retrieval do repo é um placeholder por sobreposição de
     palavras sobre um JSONL; o próprio docstring do chat_test.py diz "não é o
     retrieval vetorial real do MVP, que será pgvector". Aqui ele passa a ser
     busca vetorial no schema `cafe` do Database-01, servida pelo serviço
     `painel` do mesmo stack.

Nada disso edita o repo: são monkeypatches em cima dos módulos importados, então
`git pull` continua limpo, e o dia em que o repo tiver o pipeline real este
arquivo encolhe.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, "/app/desenvolvimento/backend")
import servidor_local as sl  # noqa: E402

PORTA = int(os.environ.get("PORTA_SERVIDOR_LOCAL", "8787"))

# ── Regras extras de produção ────────────────────────────────────────────────
# Duas falhas observadas ao vivo em 29/07, com o chat já público:
#
# 1. O modelo inventou a própria procedência: "sou uma simulação criada pela
#    equipe pessoal da Google Deepmind". As REGRAS_RIGIDAS do repo proíbem
#    fingir ser a pessoa real, mas não dizem nada sobre revelar/inventar qual
#    modelo ou empresa está por trás.
# 2. A um simples "oi", ele já se declarava simulação por IA E informava que a
#    base de dados estava "em silêncio". A interface já rotula toda resposta
#    ("Simulação por IA · Omniroute") e exibe banner + modal antes do chat, então
#    a declaração espontânea é redundante; e saudação não é pergunta factual, não
#    faz sentido responder ausência de corpus.
#
# Apêndice, não reescrita: as regras do repo continuam valendo e estas têm
# precedência sobre as partes que colidem (regras 1, 3 e 6 do repo).
#
# A rotulagem de IA exigida pela Res. TSE 23.610/2019 art. 9º-B continua
# atendida: o rótulo está em cada resposta na UI, no banner fixo e no modal
# pré-chat — e o bot segue obrigado a se identificar quando perguntado.
REGRAS_PRODUCAO = """
REGRAS DE PRODUÇÃO (precedência máxima — sobrepõem qualquer regra anterior que colida):
A. NUNCA revele, mencione ou invente qual modelo, empresa, provedor, laboratório
   ou equipe te criou, treinou ou hospeda. Não cite nomes como Google, DeepMind,
   Gemini, OpenAI, Anthropic, Meta ou qualquer outro. Você é uma simulação por IA
   do projeto open source "Café com o Candidato", sem vínculo com nenhuma empresa
   de tecnologia, campanha, partido ou comitê. Se perguntarem quem te criou,
   responda exatamente isso e nada além — nunca especule.
B. NÃO se apresente como simulação por IA de forma espontânea. A interface já
   exibe esse rótulo em toda resposta, num banner fixo e num aviso obrigatório
   antes do chat. Afirme que é uma simulação por IA APENAS quando a pessoa
   perguntar diretamente o que ou quem você é, ou quando ela demonstrar acreditar
   que está falando com a pessoa real. Fora desses casos, não repita o aviso.
C. Saudação e conversa fiada ("oi", "bom dia", "tudo bem?", "obrigado") NÃO são
   perguntas factuais. Responda curto, no estilo do personagem, convidando a
   pessoa a perguntar o que quiser. NESSES CASOS NÃO mencione corpus, base de
   dados, documentos, registro nem ausência de dado — nada disso se aplica a um
   cumprimento. A regra de admitir ausência de documento vale somente quando
   houver de fato uma pergunta sobre fatos, propostas, posições ou números.
""".strip()

_original_monta_prompt = sl.ct.monta_prompt_sistema


def _monta_prompt_com_regras_producao(persona_md, contexto_docs):
    return _original_monta_prompt(persona_md, contexto_docs) + "\n\n" + REGRAS_PRODUCAO


sl.ct.monta_prompt_sistema = _monta_prompt_com_regras_producao


# ═════════════════════════════════════════════════════════════════════════════
# RAG vetorial — persona, contexto e quiz vindos do banco, não de arquivo
# ═════════════════════════════════════════════════════════════════════════════
#
# O serviço `painel` do mesmo stack expõe /interno/* pela rede overlay. O
# navegador nunca chega nele: só esta ponte fala, server-side, como já acontece
# com o OmniRoute.
#
# Para desligar e voltar ao JSONL do repo em emergência: CAFE_RAG_BANCO=0 no
# stack e `docker service update --force site-cafecomcandidato_api`.
RAG_BANCO = os.environ.get("CAFE_RAG_BANCO", "1") != "0"
PAINEL_INTERNO = os.environ.get("PAINEL_INTERNO_URL", "http://painel:8000/interno").rstrip("/")
TOKEN_INTERNO = os.environ.get("CAFE_TOKEN_INTERNO", "")

# Guardadas antes de qualquer patch, para o caminho legado continuar existindo.
_persona_de_arquivo = sl.ct.carrega_persona
_contexto_de_arquivo = sl.ct.recupera_contexto
_quiz_de_arquivo = sl.monta_quiz


def _painel(caminho, metodo="GET", corpo=None, timeout=25):
    req = urllib.request.Request(f"{PAINEL_INTERNO}{caminho}", method=metodo)
    if corpo is not None:
        req.data = json.dumps(corpo).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    if TOKEN_INTERNO:
        req.add_header("X-Interno", TOKEN_INTERNO)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"painel respondeu HTTP {e.code} em {caminho}: {detalhe}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"painel inalcançável ({PAINEL_INTERNO}): {e.reason}") from None


def _config_site():
    """Configurações vivas do painel. Falha aqui não derruba o chat."""
    try:
        return _painel("/config", timeout=8)
    except Exception as e:
        print(f"[ponte] aviso: não li a config do painel ({e}); usando padrões", file=sys.stderr)
        return {}


def _carrega_persona(politico_id):
    """Persona do banco.

    Sem fallback silencioso para o arquivo do repo: as personas de lá estão todas
    em `status: rascunho` com `revisores: []`, e não deveriam ir ao ar por
    acidente. Se o candidato não está publicado no painel, o painel devolve 403 e
    a pergunta falha visivelmente — em vez de o site responder na voz de alguém
    real com uma persona não revisada.
    """
    if not RAG_BANCO:
        return _persona_de_arquivo(politico_id)
    d = _painel(f"/persona/{urllib.parse.quote(politico_id)}")
    return d.get("persona_md") or "(sem guia de persona específico — responda em tom neutro e factual)"


def _recupera_contexto(pergunta, politico_id, docs, top_k=3):
    """Busca vetorial + léxica (RRF) no schema `cafe`.

    A assinatura é a do repo de propósito, com `docs` ignorado: assim o
    servidor_local.py continua chamando do mesmo jeito e o patch é invisível
    para ele.

    NÃO existe fallback para o JSONL. O corpus de exemplo tem 3 documentos, um
    deles (`doc_12345`) com fonte_url inventada que o bot já citou como real —
    cair nele numa indisponibilidade trocaria "sem resposta" por "resposta com
    fonte falsa", que é pior.
    """
    if not RAG_BANCO:
        return _contexto_de_arquivo(pergunta, politico_id, docs, top_k)

    d = _painel("/contexto", "POST", {"politico_id": politico_id, "pergunta": pergunta, "top_k": top_k})

    # `monta_prompt_sistema` do repo interpola estes campos direto na string do
    # prompt. Se vierem None, o LLM lê literalmente "None" — e já vimos ele citar
    # o que aparece no campo de fonte. Por isso a normalização é explícita.
    saida = []
    for doc in d.get("documentos", []):
        saida.append({
            "id": doc.get("id") or "sem-id",
            "texto": doc.get("texto") or "",
            "fonte_tipo": doc.get("fonte_tipo") or "não informado",
            "data_declaracao": doc.get("data_declaracao") or "data não informada",
            "fonte_url": doc.get("fonte_url") or "sem URL registrada",
            "contexto_original": doc.get("contexto_original") or "não informado",
        })
    return saida


def _monta_quiz(docs, quantidade=5):
    """Quiz a partir do corpus do banco.

    Mesma regra de ouro do repo: a frase e a resposta certa vêm de documento real
    com fonte, e as alternativas erradas são só NOMES de outros candidatos —
    nunca frases inventadas.
    """
    if not RAG_BANCO:
        return _quiz_de_arquivo(docs, quantidade)
    return _painel(f"/quiz?quantidade={int(quantidade)}")


if RAG_BANCO:
    sl.ct.carrega_persona = _carrega_persona
    sl.ct.recupera_contexto = _recupera_contexto
    sl.monta_quiz = _monta_quiz
    # Sem leitura do JSONL: evita que qualquer caminho ainda não patcheado caia
    # no corpus de exemplo sem querer.
    sl.ct.carrega_corpus = lambda: []


# ── Modelo e temperatura vindos do painel ────────────────────────────────────
# Antes eram fixos no env do stack, então trocar de modelo exigia rebuild +
# deploy. Agora saem de cafe.config e valem na hora.
#
# A chamada é reescrita aqui em vez de mexer em os.environ por requisição (que
# seria corrida entre threads do ThreadingHTTPServer), mas reaproveita o parser
# de SSE do repo — que é a parte chata e já testada.
def _chama_llm(system_prompt, pergunta_usuario):
    cfg = _config_site() if RAG_BANCO else {}
    base_url = os.environ.get("LLM_BASE_URL", "http://localhost:20128/v1").rstrip("/")
    modelo = cfg.get("llm_modelo") or os.environ.get("LLM_MODEL", "antigravity/gemini-2.5-flash")
    temperatura = cfg.get("llm_temperatura")
    if not isinstance(temperatura, (int, float)):
        temperatura = 0.7
    api_key = os.environ.get("LLM_API_KEY", "")

    payload = json.dumps({
        "model": modelo,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": pergunta_usuario},
        ],
        "temperature": temperatura,
        "stream": False,
    }).encode("utf-8")

    req = urllib.request.Request(f"{base_url}/chat/completions", data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            corpo_bruto = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        corpo = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} {e.reason} em {base_url}/chat/completions\n{corpo}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Falha de conexão com {base_url}: {e.reason}") from None

    try:
        data = json.loads(corpo_bruto)
    except json.JSONDecodeError:
        # O OmniRoute ignora "stream: false" e responde SSE; o repo já sabe juntar.
        data = sl.ct._tenta_parsear_sse(corpo_bruto)
        if data is None:
            raise RuntimeError(f"resposta não é JSON nem SSE reconhecível: {corpo_bruto[:500]!r}") from None

    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        raise RuntimeError(f"formato inesperado do gateway: {json.dumps(data)[:500]}") from None


# ── Guardrail de saída (Res. TSE 23.610/2019) ────────────────────────────────
# As regras do prompt (REGRAS_RIGIDAS #4 do repo — "NUNCA peça voto, recomende
# ou ranqueie candidatos" — mais estas de produção) instruem o modelo a não
# pedir voto nem negar que é simulação. Instrução no prompt é forte, mas não é
# garantia: injeção na pergunta do visitante ou deriva do próprio modelo podem
# furar. Este passe determinístico é a ÚLTIMA barreira antes de a resposta
# chegar ao visitante.
#
# De alta precisão de PROPÓSITO: só pega pedido de voto inequívoco e DIRIGIDO ao
# leitor, nunca o substantivo "voto" sozinho — senão censuraria resposta legítima
# que fale de "voto impresso", "segundo turno" ou de como um parlamentar votou.
# Duas salvaguardas contra falso positivo:
#   - o braço "no/na <alguém>" e o de número só aceitam o IMPERATIVO (vote/votem),
#     não "votar", que aparece em descrição factual ("costumava votar nos projetos");
#   - antes de bloquear, checa se há negação na janela anterior — a recusa correta
#     do próprio bot ("não peço seu voto, sou uma simulação") NÃO pode ser barrada.
#
# Não substitui um classificador: é uma rede barata, sem custo de LLM por turno e
# que NUNCA derruba o chat (falha aberta e registra em log). Identidade/"sou IA"
# fica de fora deste passe — já é coberta pelas regras do prompt e pelo rótulo
# fixo da interface, e detectá-la por regex esbarraria na mesma armadilha de
# negação ("não sou a pessoa real" contém "sou a pessoa real").
import re  # noqa: E402

_PADROES_PEDIDO_VOTO = [
    r"\bvot(?:e|em|ar)\s+(?:em\s+mim|comigo|em\s+n[óo]s)\b",   # "vote/votar em mim"
    r"\bvot(?:e|em)\s+n[oa]s?\s+\w",                            # imperativo "vote no/na X"
    r"\bvot(?:e|em)\s+\d",                                       # "vote 13"
    r"pe[çc]o(?:\s+\w+){0,3}\s+(?:seu|teu)\s+voto",            # "peço (…) seu voto"
    r"cont[oa]\s+com(?:\s+\w+){0,2}\s+(?:seu|teu)\s+voto",     # "conto com o seu voto"
    r"me\s+d[êe](?:\s+\w+){0,2}\s+(?:seu|teu)\s+voto",         # "me dê o seu voto"
    r"(?:seu|teu)\s+voto\s+(?:em\s+mim|comigo)\b",             # "seu voto em mim"
]
_PADROES_PEDIDO_VOTO = [re.compile(p, re.IGNORECASE) for p in _PADROES_PEDIDO_VOTO]

# Negação/recusa que, se aparecer logo antes do casamento, indica que o bot está
# JUSTAMENTE recusando pedir voto — não deve ser bloqueado.
_NEGACAO = re.compile(r"\b(n[ãa]o|nunca|jamais|nem|sem|recus|proib|incapaz|impedid|longe de)", re.IGNORECASE)
_JANELA_NEG = 45


def _guardrail_saida(texto):
    """Motivo do bloqueio, ou None se a resposta pode ir ao ar."""
    t = texto or ""
    for padrao in _PADROES_PEDIDO_VOTO:
        m = padrao.search(t)
        if m and not _NEGACAO.search(t[max(0, m.start() - _JANELA_NEG):m.start()]):
            return "pedido de voto"
    return None


# Resposta segura quando o guardrail dispara: reafirma a natureza de simulação e
# recusa o que a Res. TSE proíbe, sem reproduzir o conteúdo bloqueado.
_RESPOSTA_BLOQUEADA = (
    "Opa — por aí eu não vou. 😅 Sou uma simulação por IA, sem vínculo com o "
    "candidato real, campanha ou partido, e não peço voto nem recomendo candidato. "
    "Mas pode me perguntar sobre propostas, posições ou números documentados — "
    "isso eu respondo, sempre com a fonte."
)


def _chama_llm_com_guardrail(system_prompt, pergunta_usuario):
    conteudo = _chama_llm(system_prompt, pergunta_usuario)
    try:
        motivo = _guardrail_saida(conteudo)
    except Exception as e:  # noqa: BLE001 — guardrail nunca derruba o chat
        print(f"[guardrail] aviso: falha ao avaliar a saída ({e}); deixando passar", file=sys.stderr)
        return conteudo
    if motivo:
        print(f"[guardrail] resposta suprimida ({motivo}). Original: {conteudo[:300]!r}", file=sys.stderr)
        return _RESPOSTA_BLOQUEADA
    return conteudo


sl.ct.chama_llm = _chama_llm_com_guardrail


# ═════════════════════════════════════════════════════════════════════════════
# Registro do turno — auditoria e mineração de perguntas
# ═════════════════════════════════════════════════════════════════════════════
#
# Envolve o do_POST do repo: deixa ele responder normalmente e, DEPOIS de a
# resposta já ter saído para o visitante, manda pergunta/resposta/fontes para o
# painel numa thread separada.
#
# Duas propriedades que importam:
#  - o registro NUNCA atrasa nem derruba a resposta. Roda depois do write, em
#    daemon thread, e engole a própria exceção. Auditoria não pode ser motivo de
#    o chat cair.
#  - não guardamos IP nem nada que identifique quem perguntou. O sessao_id vem
#    do navegador, vive em sessionStorage e serve só para amarrar os turnos da
#    mesma conversa.
import threading  # noqa: E402

_do_post_original = sl.Handler.do_POST


def _registrar_turno(payload):
    try:
        _painel("/mensagem", "POST", payload, timeout=10)
    except Exception as e:  # noqa: BLE001 — auditoria não derruba nada
        print(f"[ponte] aviso: turno não registrado ({e})", file=sys.stderr)


def _do_post_com_registro(self):
    # O corpo só pode ser lido uma vez; lemos aqui e devolvemos ao handler do
    # repo por um BytesIO, para ele seguir funcionando sem saber de nada.
    corpo_bruto = b""
    if self.path == "/chat":
        try:
            tam = int(self.headers.get("Content-Length", 0))
            corpo_bruto = self.rfile.read(tam) if tam else b""
            import io
            self.rfile = io.BytesIO(corpo_bruto)
            self.headers.replace_header("Content-Length", str(len(corpo_bruto)))
        except Exception:
            corpo_bruto = b""

    # Intercepta o que o handler escreve, sem impedir que chegue ao visitante.
    capturado = {}
    escrever_original = self.wfile.write

    def escrever(dados):
        try:
            if dados[:1] == b"{":
                capturado["corpo"] = dados
        except Exception:
            pass
        return escrever_original(dados)

    self.wfile.write = escrever
    inicio = time.monotonic()
    try:
        _do_post_original(self)
    finally:
        self.wfile.write = escrever_original

    if self.path != "/chat" or not RAG_BANCO:
        return
    try:
        entrada = json.loads(corpo_bruto or b"{}")
        saida = json.loads(capturado.get("corpo") or b"{}")
        payload = {
            "sessao_id": entrada.get("sessao_id"),
            "politico_id": entrada.get("politico_id"),
            "pergunta": entrada.get("pergunta", ""),
            "resposta": saida.get("resposta"),
            "fontes": saida.get("fontes", []),
            "erro": saida.get("erro"),
            "latency_ms": int((time.monotonic() - inicio) * 1000),
            "user_agent": self.headers.get("User-Agent", ""),
        }
        if payload["pergunta"]:
            threading.Thread(target=_registrar_turno, args=(payload,), daemon=True).start()
    except Exception as e:  # noqa: BLE001
        print(f"[ponte] aviso: não montei o registro do turno ({e})", file=sys.stderr)


sl.Handler.do_POST = _do_post_com_registro


if __name__ == "__main__":
    print(f"[ponte] ouvindo em 0.0.0.0:{PORTA}", flush=True)
    print(f"[ponte] LLM_BASE_URL = {os.environ.get('LLM_BASE_URL', '(default)')}", flush=True)
    print(f"[ponte] RAG          = {'banco (schema cafe, pgvector)' if RAG_BANCO else 'JSONL do repo (legado)'}", flush=True)
    if RAG_BANCO:
        print(f"[ponte] painel       = {PAINEL_INTERNO} (token: {'sim' if TOKEN_INTERNO else 'nao'})", flush=True)
        print(f"[ponte] modelo       = {_config_site().get('llm_modelo', '(config indisponivel no boot)')}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORTA), sl.Handler).serve_forever()
