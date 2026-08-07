"""Confere se publico/index.html ainda tem as 4 âncoras que o build de produção
exige (deploy/Dockerfile aplica um `sed` em cada uma, seguido de `grep -q`).

Se qualquer uma sumir, o build FALHA — de propósito, em voz alta. Este script
antecipa essa falha, para você descobrir agora e não no deploy.

Uso (de qualquer diretório):
    python deploy/checar-ancoras.py
    python deploy/checar-ancoras.py caminho/para/index.html

Sai com código 1 se alguma âncora quebrou, para poder entrar em CI ou num
hook de pre-push.
"""
import sys
import pathlib

ANCORAS = [
    (
        "URL do backend",
        "const BACKEND_URL='http://127.0.0.1:8787';",
        "vira '/api' no build; sem isso o chat aponta para a máquina do visitante",
    ),
    (
        "slug no card",
        "el.className='card-cand glass';",
        "ganha data-cand=c.id; sem isso nenhum card recebe foto",
    ),
    (
        "avatar do chat",
        "const av=$('#chatAvatar');av.textContent=candidatoAtual.ini;"
        "av.style.background=candidatoAtual.cor;",
        "ganha a chamada de aplicarFotoCandidato; sem isso o chat fica só com iniciais",
    ),
    (
        "tag do fotos.js",
        "</body>",
        "recebe <script src=\"/fotos.js\">; sem isso nada de foto carrega",
    ),
]

# Sem argumento, resolve a partir da raiz do repositório (o pai de deploy/), não
# do diretório de onde o script foi chamado — assim `python deploy/checar-ancoras.py`
# funciona igual de qualquer lugar.
if len(sys.argv) > 1:
    alvo = pathlib.Path(sys.argv[1])
else:
    alvo = pathlib.Path(__file__).resolve().parent.parent / "publico" / "index.html"

if not alvo.is_file():
    print(f"ERRO: não achei {alvo}")
    raise SystemExit(2)

html = alvo.read_text(encoding="utf-8")
falhou = 0
print(f"conferindo {alvo}\n")
for nome, ancora, porque in ANCORAS:
    n = html.count(ancora)
    if n == 1:
        print(f"  OK     {nome}")
    elif n == 0:
        falhou += 1
        print(f"  QUEBRA {nome} — âncora sumiu")
        print(f"         {porque}")
        print(f"         esperado: {ancora}")
    else:
        falhou += 1
        print(f"  QUEBRA {nome} — âncora aparece {n}x, o sed trocaria todas")

print()
if falhou:
    print(f"{falhou} de {len(ANCORAS)} âncoras quebradas — o build de produção VAI FALHAR.")
    print("Ou preserve a string literal, ou ajuste deploy/Dockerfile no mesmo PR.")
    raise SystemExit(1)
print(f"{len(ANCORAS)}/{len(ANCORAS)} âncoras intactas — o build passa.")
