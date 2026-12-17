"""Real PostgreSQL/PostGIS and privilege acceptance; writes are rolled back."""
import os
import unittest
import uuid

import psycopg


def connect(admin=False):
    return psycopg.connect(
        host=os.environ['POSTGRES_HOST'], port=int(os.environ.get('POSTGRES_PORT', '5432')),
        dbname=os.environ['POSTGRES_DB'],
        user=os.environ['THERMA_TEST_ADMIN_USER' if admin else 'POSTGRES_USER'],
        password=os.environ['THERMA_TEST_ADMIN_PASSWORD' if admin else 'POSTGRES_PASSWORD'],
        connect_timeout=3, options='-c statement_timeout=5000 -c search_path=therma,public',
    )


class DatabaseAcceptance(unittest.TestCase):
    def test_01_connectivity_and_real_postgis(self):
        with connect() as db:
            self.assertEqual(db.execute('SELECT current_database(), current_user, current_schema()').fetchone(),
                             ('therma', os.environ['POSTGRES_USER'], 'therma'))
            self.assertTrue(db.execute('SELECT public.PostGIS_Version()').fetchone()[0])
            valid, srid, x, y, area = db.execute("""
                SELECT ST_IsValid(g), ST_SRID(g), ST_X(ST_PointOnSurface(g)),
                       ST_Y(ST_PointOnSurface(g)), ST_Area(ST_Transform(g,32640))
                FROM (SELECT ST_GeomFromText(
                  'POLYGON((54.4 24.4,54.401 24.4,54.401 24.401,54.4 24.401,54.4 24.4))',4326) g) q
            """).fetchone()
            self.assertTrue(valid)
            self.assertEqual(srid, 4326)
            self.assertTrue(54.4 < x < 54.401 and 24.4 < y < 24.401)
            self.assertTrue(10000 < area < 12000)  # Explicit synthetic geometry; metric sanity check.

    def test_02_application_permissions_and_rollback(self):
        with connect() as db:
            self.assertEqual(db.execute('SELECT rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls '
                                        'FROM pg_roles WHERE rolname=current_user').fetchone(), (False,) * 5)
            for schema in ('control', 'therma', 'public'):
                self.assertEqual(db.execute('SELECT has_schema_privilege(current_user,%s,\'USAGE\'), '
                                            'has_schema_privilege(current_user,%s,\'CREATE\')',
                                            (schema, schema)).fetchone(), (True, False))
            marker = uuid.uuid4()
            db.execute('INSERT INTO therma.infrastructure_marker (id) VALUES (%s)', (marker,))
            self.assertEqual(db.execute('SELECT id FROM therma.infrastructure_marker WHERE id=%s', (marker,)).fetchone()[0], marker)
            project = uuid.uuid4()
            db.execute("INSERT INTO control.project (id,name,data_mode) VALUES (%s,'Rollback permission fixture','SYNTHETIC')", (project,))
            db.execute("UPDATE control.project SET name='Updated rollback fixture' WHERE id=%s", (project,))
            db.execute('DELETE FROM control.project WHERE id=%s', (project,))
            db.rollback()
            self.assertIsNone(db.execute('SELECT id FROM therma.infrastructure_marker WHERE id=%s', (marker,)).fetchone())

    def test_03_ddl_and_history_tampering_denied(self):
        statements = [
            'CREATE SCHEMA therma_permission_probe',
            'CREATE TABLE therma.permission_probe (id integer)',
            'CREATE ROLE therma_permission_probe',
            'UPDATE control.flyway_schema_history SET success=false WHERE false',
            'SELECT * FROM control.flyway_schema_history',
        ]
        for statement in statements:
            with self.subTest(statement=statement), connect() as db:
                with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                    db.execute(statement)
                db.rollback()

    def test_04_single_preserved_flyway_history(self):
        with connect(admin=True) as db:
            rows = db.execute('SELECT version,checksum,success FROM control.flyway_schema_history '
                              "WHERE version IS NOT NULL ORDER BY installed_rank").fetchall()
            self.assertEqual([r[0] for r in rows], ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11'])
            self.assertEqual([r[1] for r in rows[:3]], [-2112569208, -1918076433, -623048069])
            self.assertTrue(all(r[2] for r in rows))
            self.assertEqual(db.execute("SELECT n.nspname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                                        "WHERE c.relname='flyway_schema_history'").fetchall(), [('control',)])
            self.assertEqual(db.execute("SELECT count(*) FROM pg_tables WHERE tablename='alembic_version'").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT count(*) FROM pg_default_acl WHERE defaclnamespace IN "
                                       "('therma'::regnamespace,'control'::regnamespace)").fetchone()[0], 4)


if __name__ == '__main__':
    unittest.main(verbosity=2)
