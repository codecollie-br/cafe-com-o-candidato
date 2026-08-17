/* ---------------------------------------------------------------------------
 * Fotos dos candidatos no site público.
 *
 * O protótipo desenha o avatar como as INICIAIS do candidato sobre um gradiente
 * neutro (o mesmo para todos, por imparcialidade visual). Este script troca a
 * inicial pela foto quando existe uma cadastrada no painel, e não faz nada
 * quando não existe — então candidato sem foto continua exatamente como antes.
 *
 * Mora no contexto de build, não no repo: o repo é o protótipo estático do
 * Raphael e continua funcionando sozinho, abrindo o index.html no navegador.
 * Quando o site virar Next.js, este arquivo morre.
 *
 * Por que a checagem é feita carregando a imagem em vez de consultar uma API:
 * uma lista pública de candidatos com foto exigiria rota nova; o `Image()`
 * resolve com uma requisição que o navegador já cacheia, e o 404 é tratado sem
 * poluir a tela. O erro no console é esperado e inofensivo para quem não tem
 * foto ainda.
 * ------------------------------------------------------------------------- */
(function () {
  "use strict";

  var CACHE = Object.create(null); // slug -> Promise<boolean>

  function url(slug, lado) {
    return "/midia/candidato/" + encodeURIComponent(slug) + "/" + lado + ".webp";
  }

  function existe(slug, lado) {
    var chave = slug + ":" + lado;
    if (!CACHE[chave]) {
      CACHE[chave] = new Promise(function (ok) {
        var img = new Image();
        img.onload = function () { ok(true); };
        img.onerror = function () { ok(false); };
        img.src = url(slug, lado);
      });
    }
    return CACHE[chave];
  }

  /**
   * Aplica a foto num elemento .avatar, preservando o formato redondo e o
   * gradiente de fundo como cor de espera.
   */
  function aplicar(el, slug, lado) {
    if (!el || !slug) return;
    existe(slug, lado).then(function (tem) {
      if (!tem) return;
      el.textContent = "";
      el.style.backgroundImage = 'url("' + url(slug, lado) + '")';
      // Um pequeno overscan elimina a borda vazia que aparecia quando a foto
      // cadastrada já vinha com respiro nas extremidades do arquivo quadrado.
      el.style.backgroundSize = "112% auto";
      el.style.backgroundPosition = "center 40%";
      el.style.backgroundRepeat = "no-repeat";
      el.classList.add("tem-foto");
      el.setAttribute("data-com-foto", "1");
    });
  }

  // Usada pelo próprio index.html na abertura do chat (a linha do #chatAvatar é
  // patcheada no build para chamar isto).
  window.aplicarFotoCandidato = aplicar;

  function varrerCards() {
    var cards = document.querySelectorAll("[data-cand]");
    for (var i = 0; i < cards.length; i++) {
      var slug = cards[i].getAttribute("data-cand");
      var av = cards[i].querySelector(".avatar");
      if (av) aplicar(av, slug, 256);
    }
    return cards.length;
  }

  // Os cards são criados de forma síncrona pelo script embutido da página, que
  // roda antes deste (que é `defer`). Ainda assim observamos a grade: se um dia
  // a listagem virar assíncrona, isto continua funcionando sem manutenção.
  function iniciar() {
    varrerCards();
    var grade = document.getElementById("gridCand");
    if (grade && window.MutationObserver) {
      new MutationObserver(function () { varrerCards(); })
        .observe(grade, { childList: true });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
