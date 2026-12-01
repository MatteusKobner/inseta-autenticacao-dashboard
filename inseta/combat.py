"""Regras compartilhadas pela Arena e pelas simulações de balanceamento.

Risco médico não é força de combate. Nenhum resultado é decidido pelo cliente.
"""
SPECIAL_COST = 3
ENEMY_DAMAGE_SCALE = {"attack": .98, "heavy": 2.65, "break": 1.15, "recover": 0}


def intent(turn, guard_streak=0):
    phase = (turn - 1) % 4
    if phase == 3:
        return dict(key="recover", label="Recuperando o fôlego", hint="Não ataca neste turno. Está exposto: recebe +6 de dano.")
    if phase == 2:
        return dict(key="heavy", label="Investida forte", hint="Dano alto neste turno. Defender pode evitar boa parte do impacto.")
    if guard_streak:
        return dict(key="break", label="Pressão sobre a guarda", hint="O adversário percebeu sua defesa. Defender de novo bloqueia menos.")
    return dict(key="attack", label="Ataque de aproximação", hint="Dano moderado." + (" Uma investida forte virá no próximo turno." if phase == 1 else ""))


def resolve(player, enemy, state, chosen, rng):
    """Resolve um turno válido sem banco, preservando os limites de vida e carga."""
    if chosen not in {"attack", "defend", "special"}:
        raise ValueError("Ação inválida.")
    charge = state["charge"]
    if chosen == "special" and charge < SPECIAL_COST:
        raise ValueError("Ataque para acumular 3 cargas antes de usar o especial. Defender não carrega o especial.")
    hp, enemy_hp, turn = state["player_hp"], state["opponent_hp"], state["turn"]
    planned = intent(turn, state["guard_streak"])
    log = []
    player_damage = enemy_damage = 0
    if chosen == "defend":
        log.append(f"Turno {turn}: você firmou a guarda, sem recuperar vida ou gerar carga.")
    else:
        player_damage = max(4, player["attack"] + rng.randint(-2, 2) - enemy["defense"])
        if chosen == "special":
            player_damage += 12
            charge = 0
        else:
            charge = min(SPECIAL_COST, charge + 1)
        if planned["key"] == "recover":
            player_damage += 6
        player_damage = min(enemy_hp, player_damage)
        enemy_hp -= player_damage
        move = player["skill"] if chosen == "special" else "Ataque"
        log.append(f"Turno {turn}: {move} causou {player_damage} de dano.")
    if enemy_hp and planned["key"] != "recover":
        multiplier = ENEMY_DAMAGE_SCALE[planned["key"]]
        enemy_damage = max(3, round(enemy["attack"] * multiplier) + rng.randint(-2, 2) - player["defense"] // 2)
        if chosen == "defend":
            # Repetir a guarda perde eficiência; o oponente pressiona a postura.
            enemy_damage = max(1, round(enemy_damage * (.65 if state["guard_streak"] else .4)))
        enemy_damage = min(hp, enemy_damage)
        hp -= enemy_damage
        log.append(f'{enemy["name"]} respondeu e causou {enemy_damage} de dano ({planned["label"].lower()}).')
    elif enemy_hp:
        log.append(f'{enemy["name"]} recuperou o fôlego, sem atacar ou recuperar vida.')
    status = "won" if enemy_hp == 0 else "lost" if hp == 0 else "active"
    return dict(player_hp=hp, opponent_hp=enemy_hp, charge=charge,
                guard_streak=state["guard_streak"] + 1 if chosen == "defend" else 0,
                turn=turn + 1, status=status, log=log,
                player_damage=player_damage, enemy_damage=enemy_damage)


def preview(player, enemy, state):
    planned = intent(state["turn"], state["guard_streak"])
    damage = [max(4, player["attack"] + roll - enemy["defense"]) + (6 if planned["key"] == "recover" else 0) for roll in (-2, 2)]
    multiplier = ENEMY_DAMAGE_SCALE[planned["key"]]
    incoming = [max(3, round(enemy["attack"] * multiplier) + roll - player["defense"] // 2) for roll in (-2, 2)] if multiplier else [0, 0]
    return dict(attack=damage, special=[value + 12 for value in damage], incoming=incoming,
                block_percent=35 if state["guard_streak"] else 60)
