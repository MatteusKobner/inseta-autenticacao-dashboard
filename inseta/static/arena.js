"use strict";

// Melhoria progressiva: sem JavaScript, os formulários continuam funcionando.
(() => {
  let busy = false;
  const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  const pause = (ms) => new Promise((resolve) => setTimeout(resolve, reducedMotion() ? 0 : ms));
  const animate = async (element, frames, duration) => {
    if (!element || reducedMotion()) return;
    await element.animate(frames, { duration, easing: "ease-in-out" }).finished;
  };
  function floating(fighter, text, healing = false) {
    const number = document.createElement("span");
    number.className = `combat-number${healing ? " is-heal" : ""}`;
    number.textContent = text;
    fighter.append(number);
    number.addEventListener("animationend", () => number.remove(), { once: true });
    setTimeout(() => number.remove(), 1400);
  }
  async function health(progress, target) {
    const initial = progress.value;
    const label = progress.previousElementSibling.querySelector("strong");
    const update = (value) => {
      progress.value = value;
      label.textContent = `${Math.round(value)} / ${progress.max}`;
    };
    if (reducedMotion()) { update(target); return; }
    await new Promise((resolve) => {
      const start = performance.now();
      function frame(now) {
        const fraction = Math.min(1, (now - start) / 180);
        update(initial + (target - initial) * fraction);
        if (fraction < 1) requestAnimationFrame(frame);
        else resolve();
      }
      requestAnimationFrame(frame);
    });
  }
  async function strike(attacker, target, damage, special = false, force = false) {
    if (!damage && !force) return;
    const sprite = attacker.querySelector(".specimen");
    const targetSprite = target.querySelector(".specimen");
    const base = getComputedStyle(sprite).transform;
    const direction = attacker.classList.contains("enemy") ? -1 : 1;
    const distance = Math.min(50, innerWidth * .07) * direction;
    attacker.classList.toggle("using-special", special);
    await animate(sprite, [
      { transform: `translateX(0) ${base}` },
      { transform: `translateX(${-distance * .2}px) ${base}`, offset: .3 },
      { transform: `translateX(${distance}px) ${base}` },
    ], 260);
    target.classList.add("taking-hit");
    if (damage) floating(target, `−${damage}`);
    await animate(targetSprite, [
      { filter: "brightness(2)" }, { filter: "brightness(.7)" }, { filter: "brightness(1)" },
    ], 220);
    target.classList.remove("taking-hit");
    attacker.classList.remove("using-special");
  }
  async function playTurn(oldBoard, nextBoard, action) {
    if (!oldBoard || !nextBoard || oldBoard.dataset.battleId !== nextBoard.dataset.battleId || oldBoard.dataset.turn === nextBoard.dataset.turn) return;
    const player = oldBoard.querySelector(".fighter:not(.enemy)");
    const enemy = oldBoard.querySelector(".enemy");
    const oldHp = oldBoard.querySelector("#player-health");
    const oldEnemyHp = oldBoard.querySelector("#enemy-health");
    const newHp = nextBoard.querySelector("#player-health");
    const newEnemyHp = nextBoard.querySelector("#enemy-health");
    const announcer = oldBoard.querySelector(".battle-announcer");
    if (action === "defend") {
      announcer.textContent = "Guarda firme. Bloqueando parte do impacto, sem recuperar vida.";
      player.classList.add("is-defending");
      await pause(300);
    } else {
      announcer.textContent = action === "special" ? "Especial em ação!" : "Seu inseto avança!";
      await strike(player, enemy, oldEnemyHp.value - newEnemyHp.value, action === "special");
    }
    await health(oldEnemyHp, newEnemyHp.value);
    if (newEnemyHp.value > 0 && oldBoard.dataset.enemyIntent !== "recover") {
      announcer.textContent = oldBoard.dataset.enemyIntent === "heavy" ? "O adversário dispara uma investida forte!" : "O adversário responde…";
      await pause(160);
      const damage = Math.max(0, oldHp.value - newHp.value);
      await strike(enemy, player, damage, oldBoard.dataset.enemyIntent === "heavy");
    } else if (newEnemyHp.value > 0) {
      announcer.textContent = "O adversário recupera o fôlego e fica exposto.";
      await pause(200);
    }
    await health(oldHp, newHp.value);
    player.classList.remove("is-defending");
    await pause(180);
  }
  document.addEventListener("click", (event) => {
    if (event.target.closest("[data-reload-arena]")) location.reload();
  });
  document.addEventListener("submit", async (event) => {
    const form = event.target;
    if (!form.matches(".battle-actions, .fighter-selection form")) return;
    event.preventDefault();
    if (busy) return;
    const submitter = event.submitter;
    const action = submitter?.value;
    const data = new FormData(form);
    if (submitter?.name) data.set(submitter.name, submitter.value);
    if (action === "abandon" && !confirm("Desistir desta batalha? Suas conquistas serão mantidas.")) return;
    busy = true;
    const controls = [...form.querySelectorAll("button, input")];
    const disabled = controls.map((control) => control.disabled);
    controls.forEach((control) => { control.disabled = true; });
    const oldBoard = document.querySelector("#battle");
    const main = document.querySelector(".dashboard-main");
    main.setAttribute("aria-busy", "true");
    document.querySelector(".arena-feedback").hidden = true;
    const timeout = new AbortController();
    const timer = setTimeout(() => timeout.abort(), 12000);
    try {
      const response = await fetch(form.getAttribute("action"), { method: "POST", body: data, signal: timeout.signal });
      const html = await response.text();
      clearTimeout(timer);
      if (new URL(response.url).pathname === "/login") {
        location.assign(response.url);
        return;
      }
      const page = new DOMParser().parseFromString(html, "text/html");
      const next = page.querySelector(".dashboard-main");
      if (!response.ok || !next) throw new Error("invalid-response");
      const nextBoard = next.querySelector("#battle");
      if (action !== "abandon") await playTurn(oldBoard, nextBoard, action);
      main.replaceWith(next);
      document.title = page.title;
      history.replaceState(null, "", "/arena" + (nextBoard ? "#battle" : ""));
      const focus = next.querySelector(".battle-actions button:not(:disabled), .start-battle");
      focus?.focus({ preventScroll: true });
      if (!oldBoard && nextBoard) nextBoard.scrollIntoView({ behavior: reducedMotion() ? "instant" : "smooth", block: "start" });
      if (nextBoard?.dataset.status === "won") nextBoard.classList.add("celebrate-win");
    } catch (error) {
      console.warn("Arena:", error.message);
      const feedback = document.querySelector(".arena-feedback");
      feedback.querySelector("span").textContent = "Não foi possível confirmar a jogada. Atualize a partida para ver o estado salvo antes de continuar.";
      feedback.hidden = false;
      feedback.scrollIntoView({ block: "nearest" });
      // Nunca repete um POST automaticamente: o servidor pode já ter salvo o turno.
      controls.forEach((control, index) => { control.disabled = disabled[index]; });
    } finally {
      clearTimeout(timer);
      document.querySelector(".dashboard-main")?.removeAttribute("aria-busy");
      busy = false;
    }
  });
})();
