# Café com o Candidato — área pública (protótipo estático, sem build step).
# O repo (codecollie-br/cafe-com-o-candidato) não traz Dockerfile próprio:
# publico/ é HTML de arquivo único. Quando o protótipo migrar para Next.js
# (ver publico/README.md), este Dockerfile sai e passa a valer o do repo.
FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY repo/publico/index.html      /usr/share/nginx/html/index.html
COPY repo/publico/quem-falou.html /usr/share/nginx/html/quem-falou.html
COPY repo/publico/assets/         /usr/share/nginx/html/assets/
COPY repo/publico/favicon.ico \
     repo/publico/favicon-16x16.png \
     repo/publico/favicon-32x32.png \
     repo/publico/apple-touch-icon.png \
     repo/publico/android-chrome-192x192.png \
     repo/publico/android-chrome-512x512.png \
     repo/publico/site.webmanifest \
     /usr/share/nginx/html/

# O protótipo aponta o chat pra http://127.0.0.1:8787 — o servidor de teste que
# o dev roda na própria máquina. Em produção a ponte vive em /api (mesma origem,
# então sem CORS). Trocamos aqui, no build, pra não divergir o repo.
#
# Chat real LIGADO para todo visitante — decisão explícita do Raphael em
# 2026-07-29, depois de eu reportar o estado do corpus (3 documentos, nenhum
# para os candidatos que têm persona) e a citação de fonte inventada no
# doc_12345. O gate por `?chat` que existia antes foi removido.
#
# Para voltar ao demo canned, é só apagar este RUN (o repo aponta pra
# http://127.0.0.1:8787, que não existe pro visitante, e o front cai no demo).
RUN sed -i \
  "s|const BACKEND_URL='http://127.0.0.1:8787';|const BACKEND_URL='/api';|" \
  /usr/share/nginx/html/index.html \
  && grep -q "const BACKEND_URL='/api';" /usr/share/nginx/html/index.html

# ---------------------------------------------------------------------------
# Fotos dos candidatos vindas do painel.
#
# O protótipo desenha o avatar como as iniciais do candidato. O fotos.js troca
# pela imagem de /midia/candidato/<slug>/<lado>.webp quando ela existe, e não
# mexe em nada quando não existe.
#
# São três costuras mínimas, cada uma com `grep` de verificação logo depois —
# se o repo mudar essas linhas, o build QUEBRA em vez de gerar silenciosamente
# um site sem foto:
#   1. marca cada card com o slug do candidato (data-cand);
#   2. aplica a foto também no avatar do cabeçalho do chat;
#   3. carrega o script no fim do body.
# ---------------------------------------------------------------------------
COPY fotos.js /usr/share/nginx/html/fotos.js

RUN sed -i \
      "s|el.className='card-cand glass';|el.className='card-cand glass';el.dataset.cand=c.id;|" \
      /usr/share/nginx/html/index.html \
 && grep -q "el.dataset.cand=c.id;" /usr/share/nginx/html/index.html \
 && sed -i \
      "s|const av=\$('#chatAvatar');av.textContent=candidatoAtual.ini;av.style.background=candidatoAtual.cor;|const av=\$('#chatAvatar');av.textContent=candidatoAtual.ini;av.style.background=candidatoAtual.cor;av.style.backgroundImage='';window.aplicarFotoCandidato\&\&window.aplicarFotoCandidato(av,candidatoAtual.id,256);|" \
      /usr/share/nginx/html/index.html \
 && grep -q "window.aplicarFotoCandidato(av,candidatoAtual.id,256)" /usr/share/nginx/html/index.html \
 && sed -i \
      "s|</body>|<script src=\"/fotos.js?v=20260817\" defer></script>\n</body>|" \
      /usr/share/nginx/html/index.html \
 && grep -q '<script src="/fotos.js?v=20260817" defer></script>' /usr/share/nginx/html/index.html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1
