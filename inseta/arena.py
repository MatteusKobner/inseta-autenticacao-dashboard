"""Batalhas por turnos e desbloqueios, calculados e persistidos no servidor."""
import json
import random
import time
import uuid

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .auth import login_required
from .db import get_db
from .species import BY_ID, SPECIES, STARTER_COUNT, available_species
from .combat import intent, resolve, preview, SPECIAL_COST

bp = Blueprint("arena", __name__)
RNG = random.SystemRandom()


def progress(database):
    results = database.execute(
        "SELECT status, COUNT(*) AS total FROM battles WHERE user_id = ? GROUP BY status", (g.user["id"],)
    ).fetchall()
    counts = {row["status"]: row["total"] for row in results}
    wins = counts.get("won", 0)
    return {"wins": wins, "losses": counts.get("lost", 0), "available": available_species(wins)}


@bp.get("/conquistas")
@login_required
def achievements():
    database = get_db()
    stats = progress(database)
    wins_by_species = {
        row["player_species"]: row["total"] for row in database.execute(
            "SELECT player_species, COUNT(*) AS total FROM battles WHERE user_id = ? AND status = 'won' GROUP BY player_species",
            (g.user["id"],),
        )
    }
    return render_template(
        "achievements.html", active_page="achievements", species=SPECIES, stats=stats,
        unlocked_ids={item["id"] for item in stats["available"]}, wins_by_species=wins_by_species,
        starter_count=STARTER_COUNT,
    )


@bp.get("/arena")
@login_required
def index():
    database = get_db()
    stats = progress(database)
    battle = database.execute(
        "SELECT * FROM battles WHERE user_id = ? "
        "ORDER BY (status = 'active') DESC, created_at DESC, rowid DESC LIMIT 1", (g.user["id"],)
    ).fetchone()
    if battle and battle["status"] == "abandoned":
        battle = None
    selected = request.args.get("especie", stats["available"][0]["id"])
    if selected not in {item["id"] for item in stats["available"]}:
        selected = stats["available"][0]["id"]
    return render_template(
        "arena.html", active_page="arena", stats=stats, battle=battle, selected=selected,
        by_id=BY_ID, log=json.loads(battle["log"]) if battle else [],
        enemy_intent=intent(battle["turn"], battle["guard_streak"]) if battle else None,
        special_cost=SPECIAL_COST,
        damage_preview=preview(BY_ID[battle["player_species"]], BY_ID[battle["opponent_species"]], battle) if battle else None,
    )


@bp.post("/arena/iniciar")
@login_required
def start():
    database = get_db()
    selected = request.form.get("species", "")
    with database:
        # Serializa mudanças de turno e criação de partidas entre abas concorrentes.
        database.execute("BEGIN IMMEDIATE")
        stats = progress(database)
        if selected not in {item["id"] for item in stats["available"]}:
            flash("Escolha uma espécie que você já desbloqueou.", "error")
            return redirect(url_for("arena.index"), code=303)
        if database.execute("SELECT 1 FROM battles WHERE user_id = ? AND status = 'active'", (g.user["id"],)).fetchone():
            flash("Você já tem uma batalha em andamento. Termine ou desista para começar outra.", "info")
            return redirect(url_for("arena.index"), code=303)
        player = BY_ID[selected]
        enemy = RNG.choice([item for item in SPECIES if item["id"] != selected])
        database.execute(
            "INSERT INTO battles (id, user_id, player_species, opponent_species, player_hp, opponent_hp, log, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, g.user["id"], selected, enemy["id"], player["hp"], enemy["hp"],
             json.dumps([f'{player["name"]} entrou na arena contra {enemy["name"]}.'], ensure_ascii=False), int(time.time())),
        )
    return redirect(url_for("arena.index") + "#battle", code=303)


@bp.post("/arena/acao")
@login_required
def action():
    database = get_db()
    chosen = request.form.get("action")
    expected_turn = request.form.get("turn", type=int)
    with database:
        database.execute("BEGIN IMMEDIATE")
        battle = database.execute(
            "SELECT * FROM battles WHERE id = ? AND user_id = ?",
            (request.form.get("battle_id", ""), g.user["id"]),
        ).fetchone()
        if not battle or battle["status"] != "active" or battle["turn"] != expected_turn:
            flash("A partida foi atualizada. Confira o turno atual antes de jogar.", "info")
            return redirect(url_for("arena.index") + "#battle", code=303)
        if chosen not in {"attack", "defend", "special", "abandon"}:
            flash("Escolha uma das ações disponíveis.", "error")
            return redirect(url_for("arena.index") + "#battle", code=303)
        if chosen == "abandon":
            database.execute("UPDATE battles SET status = 'abandoned' WHERE id = ?", (battle["id"],))
            flash("Batalha encerrada. Escolha seu próximo inseto para tentar novamente.", "info")
            return redirect(url_for("arena.index"), code=303)
        player, enemy = BY_ID[battle["player_species"]], BY_ID[battle["opponent_species"]]
        try:
            result = resolve(player, enemy, battle, chosen, RNG)
        except ValueError as error:
            flash(str(error), "info")
            return redirect(url_for("arena.index") + "#battle", code=303)
        log = json.loads(battle["log"])
        log.extend(result["log"])
        status, unlocked = result["status"], None
        if status == "won":
            wins_before = progress(database)["wins"]
            next_index = STARTER_COUNT + wins_before
            if next_index < len(SPECIES):
                unlocked = SPECIES[next_index]["id"]
            log.append("Vitória! Você venceu esta batalha.")
        elif status == "lost":
            log.append("Desta vez o adversário venceu. Seu progresso está preservado; tente de novo!")
        database.execute(
            "UPDATE battles SET player_hp = ?, opponent_hp = ?, turn = ?, cooldown = 0, charge = ?, guard_streak = ?, "
            "status = ?, log = ?, unlocked_species = ? WHERE id = ?",
            (result["player_hp"], result["opponent_hp"], result["turn"], result["charge"], result["guard_streak"], status, json.dumps(log[-14:], ensure_ascii=False), unlocked, battle["id"]),
        )
    return redirect(url_for("arena.index") + "#battle", code=303)
