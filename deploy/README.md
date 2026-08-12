# Infraestrutura de produção

O que serve `www.cafecomcandidato.com.br` hoje. Até aqui estes arquivos viviam
só na VPS-04, fora do git — o que significava que o site em produção não tinha
fonte versionada.

| Arquivo | Papel |
|---|---|
| `Dockerfile` | Imagem da área pública: nginx + `publico/*.html`, com as costuras de produção aplicadas no build |
| `nginx.conf` | Configuração do nginx: `try_files`, `/healthz`, gzip, cache e cabeçalhos de segurança |
| `Dockerfile.api` | Imagem da ponte `/api`, que liga o chat do site ao OmniRoute |
| `serve_prod.py` | Entrypoint da ponte: bind de container, regras extras de prompt e RAG vetorial |
| `fotos.js` | Troca o avatar de iniciais pela foto do candidato, quando ela existe |
| `checar-ancoras.py` | Confere, antes do build, se `publico/index.html` ainda tem as linhas que os `sed` procuram |

## Antes de mexer em `publico/index.html`

```bash
python deploy/checar-ancoras.py
```

O `Dockerfile` aplica quatro `sed` no `index.html` e verifica cada um com um
`grep -q`. É comparação **literal**: até um espaço a mais em
`el.className = 'card-cand glass'` faz a âncora sumir. Quando isso acontece o
build falha e nenhuma imagem é gerada — que é o comportamento desejado, mas é
tarde para descobrir.

Este script antecipa a falha e sai com código 1, então serve em CI ou num hook
de pre-push. As quatro âncoras:

| Âncora | Se sumir |
|---|---|
| `const BACKEND_URL='http://127.0.0.1:8787';` | o chat aponta para a máquina do visitante |
| `el.className='card-cand glass';` | nenhum card recebe foto |
| linha do `#chatAvatar` com `av.textContent=candidatoAtual.ini` | o chat fica só com iniciais |
| `</body>` | o `fotos.js` nunca carrega |

Se você precisa mesmo mudar uma dessas linhas, ajuste o `sed` e o `grep`
correspondentes no `Dockerfile` **no mesmo PR**.

## Contexto de build

Os `COPY` apontam para `repo/...` porque o build roda num diretório que tem o
clone do repositório dentro dele:

```
/opt/codecollie/builds/cafecomcandidato/
├── Dockerfile          ← cópia deste diretório
├── Dockerfile.api      ←
├── nginx.conf          ←
├── serve_prod.py       ←
├── fotos.js            ←
└── repo/               ← clone deste repositório
```

Para reproduzir:

```bash
mkdir -p build/cafecomcandidato && cd build/cafecomcandidato
git clone https://github.com/codecollie-br/cafe-com-o-candidato.git repo
cp repo/deploy/* .
docker build -t site-cafecomcandidato:latest .
docker build -f Dockerfile.api -t site-cafecomcandidato-api:latest .
```

O layout existe porque o protótipo é HTML de arquivo único e as adaptações de
produção são feitas por `sed` no build, cada uma seguida de um `grep` que falha
o build se a linha esperada mudar no repo — melhor quebrar em voz alta do que
publicar um site sem chat ou sem foto. Quando `publico/` migrar para Next.js
(ver `publico/README.md`), o `Dockerfile` passa a morar na raiz e este arranjo
desaparece.

## O que NÃO está aqui

Nada de segredo nem de endereço interno. A ponte lê tudo do ambiente
(`LLM_BASE_URL`, `LLM_API_KEY`, `PAINEL_INTERNO_URL`, `CAFE_TOKEN_INTERNO`), e o
stack do Swarm resolve os valores no deploy a partir do Infisical.

O painel de administração (`/painel`, `/midia`, `/publico`) é outro serviço, em
repositório próprio e privado: `codecollie-br/cafe-com-o-candidato-painel`. Ele
é privado porque descreve a topologia interna que este repositório, sendo
público, não deve carregar.
