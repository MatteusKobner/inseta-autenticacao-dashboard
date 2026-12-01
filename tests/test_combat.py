import random
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from inseta import create_app
from inseta.combat import intent, preview, resolve
from inseta.species import SPECIES


def state(player=SPECIES[0], enemy=SPECIES[1], **extra):
    result = dict(player_hp=player['hp'], opponent_hp=enemy['hp'], turn=1, charge=0, guard_streak=0)
    result.update(extra)
    return result


class CombatTests(unittest.TestCase):
    def test_tactical_play_outperforms_spam_without_guaranteed_victory(self):
        scores = {'spam': 0, 'tactical': 0}
        games = 0
        for player in SPECIES:
            for enemy in SPECIES:
                if player['id'] == enemy['id']:
                    continue
                for seed in range(5):
                    games += 1
                    for policy in scores:
                        rng = random.Random(seed)
                        current = state(player, enemy)
                        for _ in range(50):
                            planned = intent(current['turn'], current['guard_streak'])
                            damage = preview(player, enemy, current)['attack'][0]
                            action = 'special' if current['charge'] == 3 else 'attack'
                            if policy == 'tactical':
                                if current['opponent_hp'] <= damage:
                                    action = 'attack'
                                elif current['charge'] == 3 and current['opponent_hp'] <= damage + 12:
                                    action = 'special'
                                elif planned['key'] == 'heavy':
                                    action = 'defend'
                            current = resolve(player, enemy, current, action, rng)
                            if current['status'] != 'active':
                                break
                        self.assertNotEqual(current['status'], 'active')
                        scores[policy] += current['status'] == 'won'
        self.assertLess(scores['spam'] / games, .5)
        self.assertGreater(scores['tactical'] / games, scores['spam'] / games + .25)
        self.assertGreater(scores['tactical'] / games, .55)
        self.assertLess(scores['tactical'] / games, .9)

    def test_special_starts_empty_and_consumes_three_attacks(self):
        player, enemy = SPECIES[:2]
        with self.assertRaises(ValueError):
            resolve(player, enemy, state(), 'special', random.Random(0))
        current = state(player_hp=1000, opponent_hp=1000)
        for expected in (1, 2, 3, 3):
            current = resolve(player, enemy, current, 'attack', random.Random(0))
            self.assertEqual(current['charge'], expected)
        current = resolve(player, enemy, current, 'special', random.Random(0))
        self.assertEqual(current['charge'], 0)

    def test_defense_never_heals_or_charges_and_cannot_win(self):
        for player in SPECIES:
            current = state(player, SPECIES[3])
            for _ in range(100):
                previous = current
                current = resolve(player, SPECIES[3], current, 'defend', random.Random(0))
                self.assertLessEqual(current['player_hp'], previous['player_hp'])
                self.assertEqual(current['charge'], 0)
                self.assertEqual(current['opponent_hp'], SPECIES[3]['hp'])
                if current['status'] != 'active':
                    break
            self.assertEqual(current['status'], 'lost')

    def test_repeated_guard_is_weaker_on_the_same_heavy_attack(self):
        first = resolve(SPECIES[0], SPECIES[1], state(turn=3), 'defend', random.Random(0))
        repeated = resolve(SPECIES[0], SPECIES[1], state(turn=3, guard_streak=1), 'defend', random.Random(0))
        self.assertGreater(repeated['enemy_damage'], first['enemy_damage'])
        self.assertEqual(first['charge'], 0)

    def test_telegraphed_recovery_exposes_enemy_without_healing(self):
        normal = resolve(SPECIES[0], SPECIES[1], state(), 'attack', random.Random(0))
        recovery = resolve(SPECIES[0], SPECIES[1], state(turn=4), 'attack', random.Random(0))
        self.assertEqual(recovery['player_damage'], normal['player_damage'] + 6)
        self.assertEqual(recovery['enemy_damage'], 0)
        self.assertEqual(recovery['player_hp'], SPECIES[0]['hp'])
        self.assertEqual(intent(2)['key'], 'attack')
        self.assertIn('próximo turno', intent(2)['hint'])
        self.assertEqual(intent(3)['key'], 'heavy')

    def test_visible_damage_ranges_cover_real_results(self):
        for player in SPECIES:
            for enemy in SPECIES:
                for turn in range(1, 5):
                    current = state(player, enemy, player_hp=1000, opponent_hp=1000, turn=turn, charge=3)
                    shown = preview(player, enemy, current)
                    for action in ('attack', 'special'):
                        result = resolve(player, enemy, current, action, random.Random(turn))
                        self.assertLessEqual(shown[action][0], result['player_damage'])
                        self.assertLessEqual(result['player_damage'], shown[action][1])
                        self.assertLessEqual(shown['incoming'][0], result['enemy_damage'])
                        self.assertLessEqual(result['enemy_damage'], shown['incoming'][1])

    def test_old_database_is_migrated_without_losing_accounts_or_battles(self):
        schema = (Path(__file__).resolve().parents[1] / 'schema.sql').read_text(encoding='utf-8')
        old_schema = '\n'.join(line for line in schema.splitlines() if not line.strip().startswith(('charge INTEGER', 'guard_streak INTEGER')))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'old.sqlite3'
            with closing(sqlite3.connect(path)) as database:
                database.executescript(old_schema)
                database.execute("INSERT INTO users (name, email, password_hash, created_at) VALUES ('Ana', 'ana@example.com', 'preserved-hash', 1)")
                database.execute("INSERT INTO battles (id, user_id, player_species, opponent_species, player_hp, opponent_hp, cooldown, created_at) VALUES ('old-battle', 1, 'aedes-aegypti', 'apis-mellifera', 47, 22, 2, 1)")
                database.commit()
            config = dict(TESTING=True, DATABASE=str(path), SECRET_KEY='migration-test')
            create_app(config)
            create_app(config)
            with closing(sqlite3.connect(path)) as database:
                battle = database.execute('SELECT id, player_hp, opponent_hp, cooldown, charge, guard_streak FROM battles').fetchone()
                self.assertEqual(battle, ('old-battle', 47, 22, 2, 0, 0))
                self.assertEqual(database.execute('SELECT password_hash FROM users').fetchone()[0], 'preserved-hash')
