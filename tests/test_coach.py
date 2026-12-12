import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from app import seed
from models.database import Database
from models.demo import seed_walkthrough
from models.platform import Platform, DomainError, row
from models.coach import recommend


class CoachTests(unittest.TestCase):
    def test_live_inventory_goals_and_guides(self):
        with tempfile.TemporaryDirectory() as directory:
            db=Database(Path(directory)/'coach.sqlite3');seed(db);seed_walkthrough(db)
            model=Platform(db)
            with db.transaction() as con:user=row(con,'users',3)
            strength=recommend(model,user,{'goal':'strength','minutes':30})
            self.assertIn('哑铃',strength['equipment'][0]['name'])
            self.assertTrue(strength['equipment'][0]['steps'])
            self.assertTrue(strength['activities'])
            cardio=recommend(model,user,{'goal':'cardio','minutes':30,'language':'en'})
            self.assertNotEqual(strength['focus'],cardio['focus'])
            self.assertIn('walking',cardio['focus'])
            eid=strength['equipment'][0]['id']
            with db.transaction() as con:con.execute("UPDATE equipment SET status='maintenance' WHERE id=?",(eid,))
            self.assertNotIn(eid,[e['id'] for e in recommend(model,user,{})['equipment']])
            with self.assertRaises(DomainError):recommend(model,user,{'minutes':10})
            with self.assertRaises(DomainError):recommend(model,user,{'goal':'invalid'})
