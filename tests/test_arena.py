import random
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from tests import test_auth as auth_helpers
from inseta import create_app
from inseta.species import SPECIES, available_species
from inseta.db import get_db


class ArenaTests(unittest.TestCase):
    setUp = auth_helpers.AuthenticationTests.setUp
    tearDown = auth_helpers.AuthenticationTests.tearDown
    csrf = auth_helpers.AuthenticationTests.csrf
    signup = auth_helpers.AuthenticationTests.signup
    login = auth_helpers.AuthenticationTests.login
    query = auth_helpers.AuthenticationTests.query

    def prepare(self):
        self.signup()
        self.login()

    def start(self, species="aedes-aegypti"):
        return self.client.post('/arena/iniciar', data={'species': species, 'csrf_token': self.csrf(path='/arena')})

    def move(self, action='attack', battle=None):
        battle = battle or self.query("SELECT * FROM battles ORDER BY rowid DESC")[0]
        return self.client.post('/arena/acao', data={'csrf_token': self.csrf(path='/arena'), 'battle_id': battle['id'], 'turn': battle['turn'], 'action': action})

    def win(self):
        # Fixture de finalização: balanceamento é testado separadamente, sem HTTP.
        with self.app.app_context():
            database = get_db()
            with database:
                database.execute("UPDATE battles SET opponent_hp = 1 WHERE status = 'active'")
        self.move('attack')
        return self.query('SELECT * FROM battles ORDER BY rowid DESC')[0]

    def test_private_pages_and_twenty_unique_species(self):
        for path in ('/arena', '/conquistas'):
            self.assertEqual(self.client.get(path).location, '/login')
        self.prepare()
        page = self.client.get('/conquistas')
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.data.count(b'data-species-card'), 20)
        self.assertEqual(len({item['scientific'] for item in SPECIES}), 20)
        self.assertEqual(len(available_species(0)), 3)
        self.assertEqual(len(available_species(50)), 20)

    def test_locked_species_and_duplicate_active_match_are_rejected(self):
        self.prepare()
        self.start(SPECIES[-1]['id'])
        self.assertEqual(len(self.query('SELECT * FROM battles')), 0)
        self.start()
        self.start()
        self.assertEqual(len(self.query('SELECT * FROM battles')), 1)

    def test_win_unlocks_exactly_one_species_and_persists(self):
        self.prepare()
        self.start()
        result = self.win()
        self.assertEqual(result['status'], 'won')
        self.assertEqual(result['unlocked_species'], SPECIES[3]['id'])
        self.assertIn(SPECIES[3]['id'].encode(), self.client.get('/arena').data)
        restarted = create_app(self.config).test_client()
        self.login(client=restarted)
        self.assertIn(SPECIES[3]['id'].encode(), restarted.get('/arena').data)

    def test_old_turn_and_finished_match_cannot_award_twice(self):
        self.prepare()
        self.start()
        old = self.query('SELECT * FROM battles')[0]
        self.move(battle=old)
        self.move(battle=old)
        self.assertEqual(self.query('SELECT turn FROM battles')[0]['turn'], 2)
        result = self.win()
        self.move(battle=result)
        self.assertEqual(len(self.query("SELECT * FROM battles WHERE status='won'")), 1)

    def test_special_requires_attacks_and_defense_does_not_charge(self):
        self.prepare()
        self.start()
        self.move('special')
        battle = self.query('SELECT * FROM battles')[0]
        self.assertEqual(battle['turn'], 1)
        self.assertEqual(battle['charge'], 0)
        self.move('attack')
        before = self.query('SELECT * FROM battles')[0]
        self.move('defend')
        current = self.query('SELECT * FROM battles')[0]
        self.assertEqual(current['charge'], 1)
        self.assertLess(current['player_hp'], before['player_hp'])
        self.assertEqual(current['opponent_hp'], before['opponent_hp'])
        self.move('special')
        self.assertEqual(self.query('SELECT turn FROM battles')[0]['turn'], current['turn'])

    def test_users_cannot_change_another_accounts_battle(self):
        self.prepare()
        self.start()
        victim = self.query('SELECT * FROM battles')[0]
        other = self.app.test_client()
        self.signup(client=other, email='bruno@example.com', name='Bruno')
        self.login(client=other, email='bruno@example.com')
        other.post('/arena/acao', data={'csrf_token': self.csrf(other, '/arena'), 'battle_id': victim['id'], 'turn': 1, 'action': 'special'})
        self.assertEqual(self.query('SELECT turn FROM battles')[0]['turn'], 1)
        self.assertNotIn(victim['id'].encode(), other.get('/arena').data)

    def test_mutations_require_csrf_and_abandon_preserves_unlocks(self):
        self.prepare()
        for path in ('/arena/iniciar', '/arena/acao'):
            self.assertEqual(self.client.post(path, data={}).status_code, 400)
        self.start()
        self.move('abandon')
        self.assertEqual(self.query('SELECT status FROM battles')[0]['status'], 'abandoned')
        self.start()
        self.assertEqual(len(self.query("SELECT * FROM battles WHERE status='active'")), 1)

    def test_concurrent_moves_only_apply_one_turn(self):
        self.prepare()
        self.start()
        battle = self.query('SELECT * FROM battles')[0]
        token = self.csrf(path='/arena')
        cookie = self.client.get_cookie('session').value
        def play(_):
            client = self.app.test_client()
            client.set_cookie('session', cookie)
            return client.post('/arena/acao', data={'csrf_token': token, 'battle_id': battle['id'], 'turn': 1, 'action': 'attack'}).status_code
        with ThreadPoolExecutor(max_workers=2) as executor:
            self.assertEqual(list(executor.map(play, range(2))), [303, 303])
        self.assertEqual(self.query('SELECT turn FROM battles')[0]['turn'], 2)

    def test_final_hit_reports_actual_damage_without_counterattack(self):
        self.prepare()
        self.start()
        with self.app.app_context():
            database = get_db()
            with database:
                database.execute('UPDATE battles SET opponent_hp = 2, player_hp = 3, charge = 3')
        self.move('special')
        battle = self.query('SELECT * FROM battles')[0]
        self.assertEqual(battle['status'], 'won')
        self.assertEqual(battle['player_hp'], 3)
        self.assertEqual(battle['opponent_hp'], 0)
        self.assertIn('causou 2 de dano', battle['log'])

    def test_lethal_counterattack_reports_only_remaining_health(self):
        self.prepare()
        self.start()
        with self.app.app_context():
            database = get_db()
            with database:
                database.execute('UPDATE battles SET player_hp = 1')
        self.move()
        battle = self.query('SELECT * FROM battles')[0]
        self.assertEqual(battle['status'], 'lost')
        self.assertEqual(battle['player_hp'], 0)
        self.assertIn('respondeu e causou 1 de dano', battle['log'])
        self.assertIsNone(battle['unlocked_species'])
