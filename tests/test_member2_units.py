import unittest

from database.singleton import DatabaseManagerSingleton
from notifications.retry_strategy import RetryStrategy, deliver_with_retry
from repositories.base_repo import BaseRepository
from repositories.user_repo import UserRepository
from repositories.workspace_repo import WorkspaceRepository

try:
    from sqlalchemy import Column, ForeignKey, Integer, String, create_engine
    from sqlalchemy.orm import declarative_base, sessionmaker
    HAS_SQLALCHEMY = True
except ImportError:
    HAS_SQLALCHEMY = False


class Member2LogicTests(unittest.TestCase):
    def test_singleton_same_instance(self):
        first = DatabaseManagerSingleton()
        second = DatabaseManagerSingleton()
        self.assertIs(first, second)

    def test_retry_strategy_does_three_retries_after_initial(self):
        calls = {"count": 0}

        def always_fail():
            calls["count"] += 1
            raise RuntimeError("SMTP error")

        result = deliver_with_retry(always_fail, RetryStrategy(max_retries=3))
        self.assertFalse(result["ok"])
        self.assertEqual(result["retries_used"], 3)
        self.assertEqual(calls["count"], 4)

    def test_retry_strategy_succeeds_after_two_retries(self):
        calls = {"count": 0}

        def flaky_send():
            calls["count"] += 1
            if calls["count"] < 3:
                raise RuntimeError("Temporary error")

        result = deliver_with_retry(flaky_send, RetryStrategy(max_retries=3))
        self.assertTrue(result["ok"])
        self.assertEqual(result["retries_used"], 2)
        self.assertEqual(calls["count"], 3)


if HAS_SQLALCHEMY:
    Base = declarative_base()

    class DemoUser(Base):
        __tablename__ = "users"
        id = Column(Integer, primary_key=True)
        name = Column(String(100), nullable=False)
        email = Column(String(255), unique=True, nullable=False)
        password_hash = Column(String(255), nullable=False)

    class DemoWorkspace(Base):
        __tablename__ = "workspaces"
        id = Column(Integer, primary_key=True)
        name = Column(String(150), nullable=False)
        description = Column(String(500))
        owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    class Member2RepositoryTests(unittest.TestCase):
        def make_session(self):
            engine = create_engine("sqlite:///:memory:")
            Base.metadata.create_all(engine)
            return sessionmaker(bind=engine)()

        def test_user_repository_create_and_reject_duplicate(self):
            session = self.make_session()
            repo = UserRepository(session, DemoUser)
            user = repo.create_user("Ahmed", "AHMED@zewailcity.edu.eg", "hashed_pw")
            self.assertEqual(user.email, "ahmed@zewailcity.edu.eg")

            with self.assertRaises(ValueError):
                repo.create_user("Ahmed 2", "ahmed@zewailcity.edu.eg", "hashed_pw2")

        def test_workspace_repository_list_and_find(self):
            session = self.make_session()
            user_repo = UserRepository(session, DemoUser)
            user = user_repo.create_user("Lead", "lead@zewailcity.edu.eg", "hashed_pw")

            ws_repo = WorkspaceRepository(session, DemoWorkspace)
            ws = DemoWorkspace(name="Lab Board", description="Test", owner_id=user.id)
            ws_repo.save(ws)

            found = ws_repo.find_by_name_and_owner("Lab Board", user.id)
            self.assertIsNotNone(found)
            self.assertEqual(len(ws_repo.list_by_owner(user.id)), 1)

        def test_base_repository_get_and_list(self):
            session = self.make_session()
            repo = BaseRepository(session, DemoUser)
            u1 = DemoUser(name="A", email="a@test.com", password_hash="h1")
            repo.save(u1)
            self.assertEqual(repo.get_by_id(u1.id).email, "a@test.com")
            self.assertEqual(len(repo.list_all()), 1)


if __name__ == "__main__":
    unittest.main()
