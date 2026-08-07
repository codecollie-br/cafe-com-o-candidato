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
