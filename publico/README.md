# ☕ Café com o Candidato — Área Pública (protótipo)

`index.html` é o **protótipo navegável** do site público: um único arquivo, sem dependências — basta abrir no navegador.

## O que já está implementado (visual/UX)

- Paleta da bandeira (verde, amarelo, azul, branco) com estética **glassmorphism**
- Página viva: partículas que reagem ao mouse, blobs com parallax, brilho que segue o cursor, cards com tilt 3D, botão magnético, reveal on scroll
- Seleção de candidato com **ordem aleatória a cada visita** (imparcialidade visual)
- **Modal pré-chat obrigatório** ("Entendi, é uma simulação")
- Chat com rótulo **"🤖 Simulação por IA"** em cada resposta, fontes de exemplo e botão **🚩 Reportar**
- Painel lateral **"🔥 Perguntas mais realizadas"** (top 10 clicável)
- Botão **"☕ Compre-nos um café" inativo** (toast "em breve")
- Seções "Como funciona" e **Ouvidoria** (formulário demonstrativo)
- Disclaimers em 5 camadas: faixa no topo, card, modal, banner do chat, rodapé

## O que é demonstração (aguarda backend)

- Cards com os **pré-candidatos divulgados publicamente** (lista de 29/07/2026, a confirmar nos registros do TSE em agosto/2026); avatares usam o mesmo gradiente neutro para todos — nada de cor "de partido"
- Respostas do chat são canned (RAG não conectado); fontes exibidas são placeholders
- Ranking de perguntas com números fictícios — o real virá agregado do banco
- Formulário de ouvidoria e botão de doação sem destino

## Próximo passo técnico

Migrar este protótipo para **Next.js** consumindo a API FastAPI (`/chat`, `/perguntas-top`, `/ouvidoria`), conforme o plano (`../plano_cafe_com_o_candidato.md`).
