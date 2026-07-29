#!/usr/bin/env python3
"""
Café com o Candidato — servidor local de teste (ponte entre o site e o Omniroute)

Por quê isto existe: o site (publico/index.html) roda no seu navegador, que já
enxerga o Omniroute em http://localhost:20128 nativamente. Mas duas coisas
impedem o navegador de chamar o Omniroute direto:
  1. O prompt (persona + RAG + regras rígidas) precisa ser montado no servidor,
     não exposto/editável no JS do navegador.
  2. O Omniroute pode não mandar cabeçalhos de CORS, e o navegador bloqueia
     chamadas de origem "null" (arquivo local) sem isso.

Este servidor resolve os dois: fica escutando em localhost, recebe a pergunta
do site, monta o prompt (reaproveitando chat_test.py), chama o Omniroute, e
devolve a resposta com CORS liberado. Tudo 100% local — nada exposto à
internet, nenhum tunnel.

Uso:
    Copie ../../.env.example para ../../.env e preencha (o chat_test.py, que
    este arquivo importa, carrega o .env automaticamente — nunca commite o
    .env, já está no .gitignore). Alternativa via variável de ambiente:
        $env:LLM_BASE_URL="http://localhost:20128/v1"      (PowerShell)
        $env:LLM_MODEL="antigravity/gemini-2.5-flash"

    python servidor_local.py

    Deixe este terminal aberto. Depois só abra publico/index.html no navegador
    normalmente (duplo clique) — o chat já vai tentar falar com este servidor
    em http://localhost:8787 automaticamente. Se este servidor não estiver de
    pé, o site cai sozinho de volta nas respostas de demonstração.
"""
import json
import os
import random
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import chat_test as ct  # reaproveita persona/corpus/regras/chamada ao LLM

PORTA = int(os.environ.get("PORTA_SERVIDOR_LOCAL", "8787"))


def monta_quiz(docs, quantidade=5):
    """Monta perguntas de 'Quem falou?' a partir do corpus real.

    Regra de ouro: a pergunta e a resposta certa vêm SEMPRE de um documento
    real do corpus (com fonte). As 3 alternativas erradas são só NOMES de
    outros candidatos que também têm documento no corpus — nunca frases
    inventadas. Isso evita atribuir qualquer declaração falsa a qualquer
    pessoa, real ou fictícia.

    Precisa de pelo menos 4 politico_id distintos no corpus para montar as
    alternativas. Se não tiver, devolve modo='vazio' — quem chama decide o
    que fazer (o site cai pro modo demonstração com personagens fictícios).
    """
    por_candidato = {}
    for d in docs:
        pid = d.get("politico_id")
        if not pid:
            continue
        por_candidato.setdefault(pid, []).append(d)

    candidatos_distintos = list(por_candidato.keys())
    if len(candidatos_distintos) < 4:
        return {
            "modo": "vazio",
            "perguntas": [],
            "motivo": (
                f"O corpus tem documentos de só {len(candidatos_distintos)} candidato(s). "
                "Precisa de pelo menos 4 candidatos distintos com documentos para montar "
                "as alternativas do jogo."
            ),
        }

    todos_docs = [d for lista in por_candidato.values() for d in lista]
    random.shuffle(todos_docs)

    perguntas = []
    for d in todos_docs[:quantidade]:
        pid_correto = d["politico_id"]
        outros = [p for p in candidatos_distintos if p != pid_correto]
        distratores = random.sample(outros, min(3, len(outros)))
        opcoes_ids = distratores + [pid_correto]
        random.shuffle(opcoes_ids)
        opcoes = [
            {"politico_id": pid, "nome_politico": por_candidato[pid][0].get("nome_politico", pid)}
            for pid in opcoes_ids
        ]
        perguntas.append({
            "id": d["id"],
            "texto": d["texto"],
            "opcoes": opcoes,
            "resposta_correta_politico_id": pid_correto,
            "fonte": {
                "fonte_tipo": d.get("fonte_tipo"),
                "data_declaracao": d.get("data_declaracao"),
                "fonte_url": d.get("fonte_url"),
                "contexto_original": d.get("contexto_original"),
            },
        })

    return {"modo": "real", "perguntas": perguntas}


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, status, obj):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        rota = urlparse(self.path)
        if rota.path == "/health":
            self._json(200, {"status": "ok"})
        elif rota.path == "/quiz":
            try:
                qs = parse_qs(rota.query)
                quantidade = int(qs.get("quantidade", ["5"])[0])
                docs = ct.carrega_corpus()
                self._json(200, monta_quiz(docs, quantidade))
            except Exception as e:
                print(f"[erro] {e}", file=sys.stderr)
                self._json(500, {"erro": str(e)})
        else:
            self._json(404, {"erro": "rota não encontrada"})

    def do_POST(self):
        if self.path != "/chat":
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tam = int(self.headers.get("Content-Length", 0))
            corpo = json.loads(self.rfile.read(tam) or b"{}")
            politico_id = corpo.get("politico_id", "")
            pergunta = corpo.get("pergunta", "").strip()
            if not politico_id or not pergunta:
                self._json(400, {"erro": "politico_id e pergunta são obrigatórios"})
                return

            docs = ct.carrega_corpus()
            persona_md = ct.carrega_persona(politico_id)
            contexto = ct.recupera_contexto(pergunta, politico_id, docs)
            system_prompt = ct.monta_prompt_sistema(persona_md, contexto)
            resposta = ct.chama_llm(system_prompt, pergunta)

            self._json(200, {
                "resposta": resposta,
                "fontes": [
                    {
                        "id": d["id"], "fonte_tipo": d["fonte_tipo"],
                        "data_declaracao": d["data_declaracao"],
                        "fonte_url": d["fonte_url"],
                        "contexto_original": d["contexto_original"],
                    } for d in contexto
                ],
            })
        except Exception as e:
            print(f"[erro] {e}", file=sys.stderr)
            self._json(500, {"erro": str(e)})

    def log_message(self, fmt, *args):
        print(f"[servidor_local] {self.address_string()} - {fmt % args}")


def main():
    servidor = ThreadingHTTPServer(("127.0.0.1", PORTA), Handler)
    print(f"☕ Servidor local de teste rodando em http://127.0.0.1:{PORTA}")
    print(f"   LLM_BASE_URL = {os.environ.get('LLM_BASE_URL', 'http://localhost:20128/v1')}")
    print(f"   LLM_MODEL    = {os.environ.get('LLM_MODEL', 'antigravity/gemini-2.5-flash')}")
    print("   Deixe este terminal aberto. Ctrl+C para parar.\n")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nParando servidor local. Até mais! ☕")


if __name__ == "__main__":
    main()
